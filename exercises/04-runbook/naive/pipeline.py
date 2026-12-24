"""The plausible first attempt: aggregate, append, and let exceptions out."""

from __future__ import annotations

import csv
import json
import os
import sys

COUNTED = ("paid", "shipped")


def main(argv):
    input_dir, out_dir = argv[1], argv[2]
    with open(os.path.join(input_dir, "orders.csv"), newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    by_status = {}
    for row in rows:
        by_status[row["status"]] = by_status.get(row["status"], 0) + 1
    revenue = sum(int(row["amount_paise"]) * int(row["qty"]) for row in rows if row["status"] in COUNTED)
    os.makedirs(out_dir, exist_ok=True)
    target = os.path.join(out_dir, "summary.json")
    existing = {"orders": 0, "revenue_paise": 0}
    if os.path.exists(target):
        with open(target, encoding="utf-8") as fh:
            existing = json.load(fh)
    summary = {
        "orders": existing["orders"] + len(rows),
        "revenue_paise": existing["revenue_paise"] + revenue,
        "by_status": by_status,
    }
    with open(target, "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2, sort_keys=True)
    print("wrote %s" % target)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
