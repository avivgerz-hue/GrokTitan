"""Local mock of the Orders API (see API.md). Binds 127.0.0.1 only; no external calls.

Run: python3 mock_service.py [PORT]   (Ctrl+C to stop)
Tokens: "good-token" is valid. Behaviour switches (query string, for testing):
  ?scenario=rate-limit  first request per page answers 429 with Retry-After: 1
  ?scenario=slow        pages after the first sleep 3 s before answering
"""
from __future__ import annotations

import json
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

ORDERS = [{"id": f"ord_{n:03d}", "total_cents": 1000 + n * 7, "status": "paid" if n % 3 else "refunded"}
          for n in range(1, 24)]
PAGE_SIZE = 10
VALID_TOKEN = "good-token"


class Handler(BaseHTTPRequestHandler):
    server_version = "MockOrders/1"
    seen_rate_limit: set = set()
    lock = threading.Lock()

    def log_message(self, *args):  # keep test output quiet
        pass

    def _send(self, status, body, headers=None):
        data = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        url = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(url.query).items()}
        if url.path != "/v1/orders":
            return self._send(404, {"error": "not_found"})
        if self.headers.get("Authorization") != f"Bearer {VALID_TOKEN}":
            return self._send(401, {"error": "invalid_token"})
        cursor = q.get("cursor", "0")
        if not cursor.isdigit() or int(cursor) > len(ORDERS):
            return self._send(400, {"error": "bad_cursor"})
        scenario = q.get("scenario", "")
        if scenario == "rate-limit":
            with self.lock:
                first = cursor not in self.seen_rate_limit
                self.seen_rate_limit.add(cursor)
            if first:
                return self._send(429, {"error": "rate_limited"}, {"Retry-After": "1"})
        if scenario == "slow" and cursor != "0":
            time.sleep(3)
        start = int(cursor)
        page = ORDERS[start:start + PAGE_SIZE]
        nxt = start + PAGE_SIZE
        self._send(200, {"data": page, "next_cursor": str(nxt) if nxt < len(ORDERS) else None})


def serve(port: int = 0) -> ThreadingHTTPServer:
    Handler.seen_rate_limit = set()
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


if __name__ == "__main__":
    srv = serve(int(sys.argv[1]) if len(sys.argv) > 1 else 8765)
    print(f"mock Orders API on http://127.0.0.1:{srv.server_address[1]}")
    try:
        while True:
            time.sleep(3600)
    except KeyboardInterrupt:
        srv.shutdown()
