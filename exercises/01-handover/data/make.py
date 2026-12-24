"""The customer's export, and the ground truth recorded while building it.

Run it to rewrite the committed files:

    python3 data/make.py

The truth in this file is recorded when a defect is injected, not recomputed by
reading the data back. That is the point: the reference solution and the ground
truth are written independently, so agreeing is evidence rather than tautology.
"""

from __future__ import annotations

import csv
import json
import os
import random
import unicodedata

SEED = 20261225
FX = {"USD": 83.2, "GBP": 105.4, "EUR": 90.1}
CITIES = ["Ahmedabad", "Bengaluru", "Chennai", "Delhi", "Hyderabad", "Kochi", "Kolkata", "Mumbai", "Pune"]
STAGES = ["Applied", "Screening", "Interview", "Offer", "Rejected"]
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
DEFECT_KEYS = [
    "date_format",
    "date_offset",
    "salary_text",
    "city_variant",
    "name_whitespace",
    "name_unicode",
    "phone_format",
    "stage_typo",
    "duplicate_id",
    "missing_required",
    "ambiguous_identity",
]
FIRST = ["Anjali", "Rahul", "Meera", "Vikram", "Sneha", "Arjun", "Divya", "Karthik", "Priya", "Naveen",
         "Lakshmi", "Suresh", "Kavya", "Ravi", "Ananya", "Hari", "Deepa", "Manoj", "Swati", "Vijay"]
LAST = ["Rao", "Sharma", "Iyer", "Nair", "Menon", "Reddy", "Patel", "Gupta", "Krishnan", "Pillai",
        "Bose", "Chandra", "Das", "Joshi", "Kumar", "Mehta", "Nair", "Prasad", "Sethi", "Varma"]


def build():
    rng = random.Random(SEED)
    rows = []
    for i in range(40):
        cid = "C%04d" % (i + 1)
        name = "%s %s" % (rng.choice(FIRST), rng.choice(LAST))
        email = "candidate%d.%s@example.com" % (i + 1, name.split()[1].lower())
        phone = "+91%010d" % (9845000000 + i)
        city = rng.choice(CITIES)
        applied = "2026-%02d-%02d" % (rng.randrange(1, 13), rng.randrange(1, 28))
        salary = rng.choice([600000, 850000, 950000, 1200000, 1500000, 1800000, 2000000, 2400000])
        stage = rng.choice(STAGES)
        updated = "2026-12-%02d" % rng.randrange(1, 24)
        rows.append(
            {
                "candidate_id": cid,
                "name": name,
                "email": email,
                "phone": phone,
                "city": city,
                "applied_on": applied,
                "expected_salary": str(salary),
                "stage": stage,
                "updated_at": updated,
            }
        )

    truth = {
        "rows_in": 0,
        "fx": dict(FX),
        "canonical_cities": list(CITIES),
        "canonical_stages": list(STAGES),
        "defects": {key: 0 for key in DEFECT_KEYS},
        "duplicates": {"count": 0, "kept": {}},
        "ambiguous": {"ids": [], "email": ""},
        "missing_required": {"ids": []},
        "expected": {"dates": {}, "salary": {}, "cities": {}, "names": {}, "phones": {}, "stages": {}},
    }

    def bump(key):
        truth["defects"][key] += 1

    # Dates written the way a human types them in a spreadsheet.
    for idx in (1, 14, 26):
        row = rows[idx]
        iso = row["applied_on"]
        y, m, d = iso.split("-")
        truth["expected"]["dates"][row["candidate_id"]] = iso
        row["applied_on"] = "%s/%s/%s" % (d, m, y)
        bump("date_format")

    # Dates carrying a timezone offset, from an API export.
    for idx in (7, 18):
        row = rows[idx]
        truth["expected"]["dates"][row["candidate_id"]] = row["applied_on"]
        row["applied_on"] = row["applied_on"] + "T00:00:00+05:30"
        bump("date_offset")

    # Salary as free text, five different shapes.
    salary_text = {
        2: ("12L", 1200000),
        8: ("\u20b99,50,000", 950000),
        15: ("$95k", int(round(95000 * FX["USD"]))),
        23: ("\u00a372k", int(round(72000 * FX["GBP"]))),
        30: ("85,000 INR", 85000),
    }
    for idx, (text, value) in salary_text.items():
        row = rows[idx]
        row["expected_salary"] = text
        truth["expected"]["salary"][row["candidate_id"]] = value
        bump("salary_text")

    # City written the way people say it.
    for idx, variant in ((3, "Bangalore"), (10, "BLR"), (21, "bangalore"), (34, "Bangalore ")):
        row = rows[idx]
        row["city"] = variant
        truth["expected"]["cities"][row["candidate_id"]] = "Bengaluru"
        bump("city_variant")

    # Names with trailing spaces, and two pasted in a decomposed unicode form.
    for idx in (5, 13, 28):
        row = rows[idx]
        row["name"] = row["name"] + "  "
        truth["expected"]["names"][row["candidate_id"]] = row["name"].strip()
        bump("name_whitespace")
    for idx, name in ((9, "A\u00f1jali Rao"), (19, "Jos\u00e9 D\u00edaz")):
        row = rows[idx]
        row["name"] = unicodedata.normalize("NFD", name)
        truth["expected"]["names"][row["candidate_id"]] = name
        bump("name_unicode")

    # Phone numbers in the shapes a recruiter types them, each keeping its own digits.
    for idx, style in ((6, "spaced"), (17, "country"), (25, "bare")):
        row = rows[idx]
        digits = row["phone"][3:]
        if style == "spaced":
            row["phone"] = digits[:5] + " " + digits[5:]
        elif style == "country":
            row["phone"] = "+91 " + digits[:5] + " " + digits[5:]
        else:
            row["phone"] = digits
        truth["expected"]["phones"][row["candidate_id"]] = "+91" + digits
        bump("phone_format")

    # Stage misspelled once.
    row = rows[22]
    row["stage"] = "Interveiw"
    truth["expected"]["stages"][row["candidate_id"]] = "Interview"
    bump("stage_typo")

    # Two rows with a required field empty.
    for idx, field in ((12, "email"), (29, "applied_on")):
        row = rows[idx]
        row[field] = ""
        truth["missing_required"]["ids"].append(row["candidate_id"])
        bump("missing_required")

    # One identity shared by two different candidate ids: a merge decision the
    # data cannot settle, so it is refused rather than guessed.
    shared_email = "shared.identity@example.com"
    truth["ambiguous"]["email"] = shared_email
    for idx in (35, 36):
        row = rows[idx]
        row["email"] = shared_email
        row["phone"] = "+919845099999"
        truth["ambiguous"]["ids"].append(row["candidate_id"])
        bump("ambiguous_identity")

    # Four candidate ids that appear twice, the later row being the true one.
    for idx in (4, 11, 20, 32):
        row = dict(rows[idx])
        row["updated_at"] = "2026-12-30"
        row["stage"] = "Screening"
        rows.append(row)
        truth["duplicates"]["kept"][row["candidate_id"]] = "2026-12-30"
        truth["duplicates"]["count"] += 1
        bump("duplicate_id")

    truth["rows_in"] = len(rows)
    truth["refused_rows"] = len(truth["missing_required"]["ids"]) + len(truth["ambiguous"]["ids"])
    truth["duplicates_dropped"] = truth["duplicates"]["count"]
    truth["cleaned_rows"] = truth["rows_in"] - truth["refused_rows"] - truth["duplicates_dropped"]
    return rows, truth


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    rows, _ = build()
    with open(os.path.join(here, "candidates.csv"), "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    with open(os.path.join(here, "fx.json"), "w", encoding="utf-8") as fh:
        json.dump({"base": "INR", "rates": FX, "note": "Rates the customer's finance team gave for this export."}, fh, indent=2)
        fh.write("\n")
    with open(os.path.join(here, "cities.json"), "w", encoding="utf-8") as fh:
        json.dump({"cities": CITIES, "note": "The only city spellings the customer's reporting accepts."}, fh, indent=2)
        fh.write("\n")
    print("wrote candidates.csv, fx.json, cities.json")


if __name__ == "__main__":
    main()
