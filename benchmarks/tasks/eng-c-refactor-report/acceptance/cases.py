"""Deterministic report inputs for eng-c (seeded; no external data)."""
import random


def cases():
    rnd = random.Random(20261216)
    regions = ["North", "South", "East", "West", "Ålesund"]
    products = ["Widget", "Gadget", "Gizmo", "Doohickey", "A very long product name x"]
    out = [("empty", [], "2026-01", "EUR"),
           ("single", [{"region": "North", "product": "Widget", "units": 3, "unit_price": 2.5,
                        "refunded": False}], "2026-02", "EUR"),
           ("only-refund", [{"region": "South", "product": "Gizmo", "units": 1, "unit_price": 9.99,
                             "refunded": True}], "2026-03", "USD")]
    for n in range(12):
        rows = []
        for _ in range(rnd.randint(1, 40)):
            rows.append({"region": rnd.choice(regions), "product": rnd.choice(products),
                         "units": rnd.randint(0, 50), "unit_price": round(rnd.uniform(0.1, 99.9), 2),
                         "refunded": rnd.random() < 0.2})
        out.append((f"random-{n}", rows, f"2026-{(n % 12) + 1:02d}", rnd.choice(["EUR", "USD", "NOK"])))
    return out
