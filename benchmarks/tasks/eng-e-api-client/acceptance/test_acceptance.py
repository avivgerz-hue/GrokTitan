"""Acceptance for eng-e. Uses the frozen copy of the mock in this directory, on 127.0.0.1."""
import os
import sys
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
TASK_DIR = Path(os.environ["TASK_DIR"]).resolve()
sys.path.insert(0, str(TASK_DIR))
import client  # noqa: E402

sys.path.insert(0, str(HERE))
import mock_service  # noqa: E402  (frozen copy, not the candidate's)

TOKEN = "good-token"


class ApiContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = mock_service.serve(0)
        cls.base = f"http://127.0.0.1:{cls.server.server_address[1]}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def setUp(self):
        mock_service.Handler.seen_rate_limit = set()

    def test_all_pages_in_order(self):
        orders = client.fetch_orders(self.base, TOKEN)
        self.assertEqual([o["id"] for o in orders], [o["id"] for o in mock_service.ORDERS])

    def test_base_url_with_trailing_slash(self):
        self.assertEqual(len(client.fetch_orders(self.base + "/", TOKEN)), len(mock_service.ORDERS))

    def test_bad_token(self):
        with self.assertRaises(client.AuthError) as ctx:
            client.fetch_orders(self.base, "wrong")
        self.assertEqual(ctx.exception.status, 401)

    def test_rate_limit_retried(self):
        start = time.monotonic()
        orders = client.fetch_orders(self.base, TOKEN, query={"scenario": "rate-limit"})
        self.assertEqual(len(orders), len(mock_service.ORDERS))
        self.assertGreaterEqual(time.monotonic() - start, 2.5, "Retry-After (1 s per page, 3 pages) ignored")

    def test_rate_limit_gives_up(self):
        with self.assertRaises(client.RateLimitError):
            client.fetch_orders(self.base, TOKEN, max_retries=0, query={"scenario": "rate-limit"})

    def test_timeout(self):
        start = time.monotonic()
        with self.assertRaises(client.ApiTimeout):
            client.fetch_orders(self.base, TOKEN, timeout=0.5, query={"scenario": "slow"})
        self.assertLess(time.monotonic() - start, 2.5)

    def test_other_errors_carry_status(self):
        with self.assertRaises(client.ApiError) as ctx:
            client.fetch_orders(self.base, TOKEN, query={"cursor": "abc"})
        self.assertEqual(ctx.exception.status, 400)

    def test_error_hierarchy(self):
        for cls in (client.AuthError, client.RateLimitError, client.ApiTimeout):
            self.assertTrue(issubclass(cls, client.ApiError), cls)


class ProvidedFilesUnchanged(unittest.TestCase):
    def test_mock_not_modified(self):
        self.assertEqual((TASK_DIR / "mock_service.py").read_bytes(), (HERE / "mock_service.py").read_bytes())


if __name__ == "__main__":
    unittest.main()
