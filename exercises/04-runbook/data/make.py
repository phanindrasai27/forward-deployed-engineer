"""The customer's order export for the runbook exercise.

    python3 data/make.py

Nothing here is a trap. The trap is the handover: an operator who has never seen
your code, at 2am, with a file that arrived truncated.
"""

from __future__ import annotations

import csv
import os
import random

SEED = 20261228
FIELDS = ["order_id", "customer_id", "amount_paise", "qty", "status"]
STATUSES = ["paid", "shipped", "cancelled", "refunded"]
COUNTS = {"paid": 30, "shipped": 18, "cancelled": 8, "refunded": 4}
COUNTED = ("paid", "shipped")


def build():
    rng = random.Random(SEED)
    rows = []
    counter = 0
    for status, count in COUNTS.items():
        for _ in range(count):
            counter += 1
            rows.append(
                {
                    "order_id": "O%04d" % counter,
                    "customer_id": "C%03d" % rng.randrange(1, 40),
                    "amount_paise": rng.randrange(10000, 500000, 100),
                    "qty": rng.randrange(1, 5),
                    "status": status,
                }
            )
    rng.shuffle(rows)
    truth = {
        "orders": len(rows),
        "revenue_paise": sum(row["amount_paise"] * row["qty"] for row in rows if row["status"] in COUNTED),
        "by_status": {status: sum(1 for row in rows if row["status"] == status) for status in STATUSES},
        "counted_statuses": list(COUNTED),
    }
    return rows, truth


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    rows, _ = build()
    with open(os.path.join(here, "orders.csv"), "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    print("wrote orders.csv with %d rows" % len(rows))


if __name__ == "__main__":
    main()
