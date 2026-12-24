"""Six cases for the demo, one of which fails a check.

    python3 data/make.py

The failing case is the point of the demo: a demo that shows only green has
shown nothing, because the customer cannot tell a working pipeline from one that
never looks.
"""

from __future__ import annotations

import json
import os
import random

SEED = 20261229
STATUSES = ["paid", "shipped", "cancelled"]
FAILING = "case-04"


def _case(rng, index):
    records = []
    for position in range(1, 9):
        records.append(
            {
                "id": "R%03d" % position,
                "amount_paise": rng.randrange(10000, 200000, 100),
                "status": rng.choice(STATUSES),
            }
        )
    counts = {}
    for record in records:
        counts[record["status"]] = counts.get(record["status"], 0) + 1
    case = {
        "id": "case-%02d" % index,
        "records": records,
        "expect": {"total_paise": sum(r["amount_paise"] for r in records), "by_status": counts},
    }
    if case["id"] == FAILING:
        duplicate = dict(records[2])
        case["records"].append(duplicate)
        case["expect"]["total_paise"] = sum(r["amount_paise"] for r in case["records"])
        case["expect"]["by_status"] = dict(counts)
        case["expect"]["by_status"][duplicate["status"]] = counts[duplicate["status"]] + 1
    return case


def build():
    rng = random.Random(SEED)
    cases = [_case(rng, index) for index in range(1, 7)]
    truth = {
        "cases": len(cases),
        "failing": [case["id"] for case in cases if case["id"] == FAILING],
        "checks_per_case": 4,
    }
    return cases, truth


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    folder = os.path.join(here, "cases")
    os.makedirs(folder, exist_ok=True)
    cases, _ = build()
    for case in cases:
        with open(os.path.join(folder, "%s.json" % case["id"]), "w", encoding="utf-8") as fh:
            json.dump(case, fh, indent=2, sort_keys=True)
            fh.write("\n")
    print("wrote %d cases" % len(cases))


if __name__ == "__main__":
    main()
