"""The plausible first attempt: twenty minutes, no refusal list, no unicode.

It parses the easy shapes and drops what it cannot parse, which is the mistake
this exercise exists to make visible: a clean-looking file with the hard rows
missing is worse than a short file that says what it could not do.
"""

from __future__ import annotations

import csv
import json
import os
import re
from datetime import datetime

FIELDS = [
    "candidate_id",
    "name",
    "email",
    "phone",
    "city",
    "applied_on",
    "expected_salary",
    "stage",
    "updated_at",
]


def parse_date(value):
    value = value.strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(value[:10], fmt).date().isoformat()
        except ValueError:
            continue
    return None


def solve(data_dir, work_dir):
    with open(os.path.join(data_dir, "candidates.csv"), newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    with open(os.path.join(data_dir, "fx.json"), encoding="utf-8") as fh:
        json.load(fh)

    # Dedupe by email, keeping the first one seen.
    seen, unique = set(), []
    for row in rows:
        key = row["email"].strip().lower()
        if key and key in seen:
            continue
        seen.add(key)
        unique.append(row)

    clean = []
    for row in unique:
        date = parse_date(row["applied_on"])
        if date is None:
            continue
        salary = row["expected_salary"].strip()
        try:
            salary = int(float(salary.replace(",", "")))
        except ValueError:
            salary = 0
        digits = re.sub(r"\D", "", row["phone"])
        if len(digits) == 12:
            digits = digits[2:]
        phone = "+91" + digits if len(digits) == 10 else ""
        clean.append(
            {
                "candidate_id": row["candidate_id"],
                "name": row["name"].strip(),
                "email": row["email"].strip(),
                "phone": phone,
                "city": row["city"].strip(),
                "applied_on": date,
                "expected_salary": str(salary),
                "stage": row["stage"].strip(),
                "updated_at": row["updated_at"],
            }
        )

    with open(os.path.join(work_dir, "candidates.clean.csv"), "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(clean)
    with open(os.path.join(work_dir, "defects.json"), "w", encoding="utf-8") as fh:
        json.dump(
            {"rows_in": len(rows), "rows_cleaned": len(clean), "rows_dropped": len(rows) - len(clean)},
            fh,
            indent=2,
        )
        fh.write("\n")
