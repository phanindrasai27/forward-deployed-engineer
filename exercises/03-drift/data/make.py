"""Fourteen nightly snapshots from a customer's sync job, and the truth.

    python3 data/make.py

Day 9 is the day the upstream team shipped a change nobody told the customer
about: the account column was renamed, and the amount column kept its name and
its type while its unit went from paise to rupees. Day 4 added an optional
column, day 11 added a status value the contract already announced. Two days
that look like changes and are not, one day that does not look like a change
and is.
"""

from __future__ import annotations

import csv
import json
import os
import random

SEED = 20261227
DAYS = 14
ROWS = 40
BREAK_DAY = 9
STATUSES = ["active", "paused", "closed"]
CONTRACT = {
    "dataset": "accounts",
    "columns": {
        "account_id": {"type": "string", "required": True},
        "amount_paise": {"type": "integer", "unit": "paise", "required": True},
        "status": {"type": "enum", "values": STATUSES, "required": True},
        "created_on": {"type": "date", "required": True},
    },
    "allowed_changes": {
        "additive_optional_columns": True,
        "announced_enum_values": {"status": ["on_hold"]},
    },
    "notes": (
        "An optional column may be added without notice. A new status value is allowed only if it is "
        "listed in allowed_changes.announced_enum_values. A renamed column, a changed type, or a changed "
        "unit is a break, and so is a column whose values move by a factor of ten or more."
    ),
}


def build():
    rng = random.Random(SEED)
    base = []
    for i in range(ROWS):
        base.append(
            {
                "account_id": "A%04d" % (i + 1),
                "amount_paise": rng.randrange(100000, 900000, 500),
                "status": rng.choice(STATUSES),
                "created_on": "2026-11-%02d" % rng.randrange(1, 29),
            }
        )

    days = []
    for day in range(1, DAYS + 1):
        rows = [dict(row) for row in base]
        for _ in range(3):
            rng.choice(rows)["status"] = rng.choice(STATUSES)
        if day >= 4:
            for row in rows:
                row["notes"] = ""
        if day >= 11:
            rows[0]["status"] = "on_hold"
        if day >= BREAK_DAY:
            for row in rows:
                row["customer_id"] = row.pop("account_id")
                row["amount_paise"] = row["amount_paise"] // 100
        days.append(rows)

    truth = {
        "break_day": BREAK_DAY,
        "accepted": {4: "optional column added: notes", 11: "announced enum value added: on_hold"},
        "clean_days": [d for d in range(1, DAYS + 1) if d not in (BREAK_DAY, 4, 11)],
        "days": DAYS,
        "changes": {
            "rename": {"from": "account_id", "to": "customer_id"},
            "unit": {"column": "amount_paise", "factor": 100},
        },
    }
    return days, truth


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    days, _ = build()
    folder = os.path.join(here, "snapshots")
    os.makedirs(folder, exist_ok=True)
    for index, rows in enumerate(days, start=1):
        fields = list(rows[0].keys())
        with open(os.path.join(folder, "day-%02d.csv" % index), "w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)
    with open(os.path.join(here, "contract.json"), "w", encoding="utf-8") as fh:
        json.dump(CONTRACT, fh, indent=2)
        fh.write("\n")
    print("wrote %d snapshots and contract.json" % len(days))


if __name__ == "__main__":
    main()
