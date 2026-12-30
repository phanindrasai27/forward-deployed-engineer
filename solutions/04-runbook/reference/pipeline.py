"""Revenue by status from the order export.

Usage: python3 pipeline.py INPUT_DIR OUT_DIR

Exits 0 on success. Exits 2 with a one-line message naming the file and the row
when the input cannot be read, because the person reading it is an operator at
2am, not the person who wrote this.
"""

from __future__ import annotations

import csv
import json
import os
import sys

COUNTED = ("paid", "shipped")


class BadInput(Exception):
    pass


def read_orders(path):
    if not os.path.exists(path):
        raise BadInput("%s: file is missing" % os.path.basename(path))
    with open(path, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        rows = []
        for number, row in enumerate(reader, start=2):
            missing = [
                field
                for field in ("order_id", "amount_paise", "qty", "status")
                if not (row.get(field) or "").strip()
            ]
            if missing:
                raise BadInput(
                    "%s: %s is missing (row %d)" % (os.path.basename(path), ", ".join(missing), number)
                )
            try:
                row["amount_paise"] = int(row["amount_paise"])
                row["qty"] = int(row["qty"])
            except ValueError:
                raise BadInput("%s: a value is not a number (row %d)" % (os.path.basename(path), number))
            rows.append(row)
    return rows


def summarise(rows):
    by_status = {}
    for row in rows:
        by_status[row["status"]] = by_status.get(row["status"], 0) + 1
    revenue = sum(row["amount_paise"] * row["qty"] for row in rows if row["status"] in COUNTED)
    return {"orders": len(rows), "revenue_paise": revenue, "by_status": by_status}


def main(argv):
    if len(argv) != 3:
        print("usage: bash run.sh INPUT_DIR OUT_DIR", file=sys.stderr)
        return 2
    input_dir, out_dir = argv[1], argv[2]
    try:
        rows = read_orders(os.path.join(input_dir, "orders.csv"))
    except BadInput as problem:
        print(str(problem), file=sys.stderr)
        return 2
    summary = summarise(rows)
    os.makedirs(out_dir, exist_ok=True)
    target = os.path.join(out_dir, "summary.json")
    temporary = target + ".tmp"
    with open(temporary, "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2, sort_keys=True)
        fh.write("\n")
    os.replace(temporary, target)  # a half-written summary is never visible
    print("wrote %s: %d orders, %d paise" % (target, summary["orders"], summary["revenue_paise"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
