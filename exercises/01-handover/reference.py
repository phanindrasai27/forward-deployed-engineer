"""Reference solution: the handover done the way a careful engineer would do it.

Independent of the ground truth in data/make.py on purpose. If the two agree,
that is evidence; if the reference read the truth, agreement would prove nothing.
"""

from __future__ import annotations

import csv
import difflib
import json
import os
import re
import unicodedata
from datetime import datetime

STAGES = ["Applied", "Screening", "Interview", "Offer", "Rejected"]
REQUIRED = ("email", "applied_on")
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
CITY_ALIASES = {
    "bangalore": "Bengaluru",
    "blr": "Bengaluru",
    "bombay": "Mumbai",
    "madras": "Chennai",
    "calcutta": "Kolkata",
    "cochin": "Kochi",
    "gurgaon": "Delhi",
    "ncr": "Delhi",
}
CURRENCY = {"$": "USD", "\u00a3": "GBP", "\u20ac": "EUR"}


def iso_date(raw):
    value = raw.strip()
    if not value:
        return None
    if "/" in value:
        try:
            return datetime.strptime(value, "%d/%m/%Y").date().isoformat()
        except ValueError:
            return None
    try:
        return datetime.fromisoformat(value).date().isoformat()
    except ValueError:
        return None


def rupees(raw, rates):
    value = raw.strip().replace("\u20b9", "").replace(" ", "")
    if not value:
        return None
    match = re.fullmatch(r"([\d.]+)[lL]", value)
    if match:
        return int(round(float(match.group(1)) * 100000))
    match = re.fullmatch(r"([\d,]+)(?:INR|inr)", value)
    if match:
        return int(match.group(1).replace(",", ""))
    match = re.fullmatch(r"([$£€])([\d.]+)([kK])?", value)
    if match:
        amount = float(match.group(2)) * (1000 if match.group(3) else 1)
        return int(round(amount * rates[CURRENCY[match.group(1)]]))
    if re.fullmatch(r"[\d,]+", value):
        return int(value.replace(",", ""))
    return None


def e164(raw):
    digits = re.sub(r"\D", "", raw)
    if len(digits) == 12 and digits.startswith("91"):
        digits = digits[2:]
    if len(digits) == 11 and digits.startswith("0"):
        digits = digits[1:]
    if len(digits) == 10 and digits[0] in "6789":
        return "+91" + digits
    return None


def canonical_city(raw, cities):
    value = raw.strip()
    if value in cities:
        return value
    key = value.lower()
    if key in CITY_ALIASES:
        return CITY_ALIASES[key]
    for city in cities:
        if city.lower() == key:
            return city
    return None


def canonical_stage(raw):
    value = raw.strip()
    if value in STAGES:
        return value
    match = difflib.get_close_matches(value, STAGES, n=1, cutoff=0.75)
    return match[0] if match else None


def solve(data_dir, work_dir):
    with open(os.path.join(data_dir, "candidates.csv"), newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    with open(os.path.join(data_dir, "fx.json"), encoding="utf-8") as fh:
        rates = json.load(fh)["rates"]
    with open(os.path.join(data_dir, "cities.json"), encoding="utf-8") as fh:
        cities = json.load(fh)["cities"]

    # One identity, two candidate ids: the data cannot settle it, so refuse.
    by_email, by_phone = {}, {}
    for row in rows:
        email = row["email"].strip().lower()
        if email:
            by_email.setdefault(email, set()).add(row["candidate_id"])
        digits = re.sub(r"\D", "", row["phone"])
        if digits:
            by_phone.setdefault(digits[-10:], set()).add(row["candidate_id"])
    ambiguous = set()
    for group in list(by_email.values()) + list(by_phone.values()):
        if len(group) > 1:
            ambiguous.update(group)

    refused = []
    for row in rows:
        missing = [field for field in REQUIRED if not row[field].strip()]
        if missing:
            refused.append(
                {"candidate_id": row["candidate_id"], "reason": "missing required field: " + ", ".join(missing)}
            )
        elif row["candidate_id"] in ambiguous:
            refused.append(
                {
                    "candidate_id": row["candidate_id"],
                    "reason": "ambiguous identity: this email or phone is shared by more than one candidate id",
                }
            )
    refused_ids = {entry["candidate_id"] for entry in refused}

    # One candidate id twice: the later updated_at wins.
    best, dropped = {}, 0
    for row in rows:
        if row["candidate_id"] in refused_ids:
            continue
        current = best.get(row["candidate_id"])
        if current is None:
            best[row["candidate_id"]] = row
        else:
            dropped += 1
            if row["updated_at"] > current["updated_at"]:
                best[row["candidate_id"]] = row

    defects = {key: 0 for key in DEFECT_KEYS}
    clean = []
    for row in best.values():
        raw_date = row["applied_on"].strip()
        date = iso_date(raw_date)
        if "/" in raw_date:
            defects["date_format"] += 1
        elif len(raw_date) > 10:
            defects["date_offset"] += 1

        raw_salary = row["expected_salary"].strip()
        salary = rupees(raw_salary, rates)
        if not re.fullmatch(r"\d+", raw_salary):
            defects["salary_text"] += 1

        raw_city = row["city"].strip()
        city = canonical_city(raw_city, cities)
        if raw_city not in cities:
            defects["city_variant"] += 1

        raw_name = row["name"]
        name = unicodedata.normalize("NFC", raw_name).strip()
        if raw_name != raw_name.strip():
            defects["name_whitespace"] += 1
        if unicodedata.normalize("NFC", raw_name) != raw_name:
            defects["name_unicode"] += 1

        raw_phone = row["phone"].strip()
        phone = e164(raw_phone)
        if phone and raw_phone != phone:
            defects["phone_format"] += 1

        raw_stage = row["stage"].strip()
        stage = canonical_stage(raw_stage)
        if raw_stage not in STAGES:
            defects["stage_typo"] += 1

        clean.append(
            {
                "candidate_id": row["candidate_id"],
                "name": name,
                "email": row["email"].strip(),
                "phone": phone or "",
                "city": city or "",
                "applied_on": date or "",
                "expected_salary": str(salary) if salary is not None else "",
                "stage": stage or "",
                "updated_at": row["updated_at"],
            }
        )

    defects["duplicate_id"] = dropped
    defects["missing_required"] = sum(1 for entry in refused if entry["reason"].startswith("missing"))
    defects["ambiguous_identity"] = sum(1 for entry in refused if entry["reason"].startswith("ambiguous"))

    with open(os.path.join(work_dir, "candidates.clean.csv"), "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(clean)
    with open(os.path.join(work_dir, "refused.json"), "w", encoding="utf-8") as fh:
        json.dump(refused, fh, indent=2)
        fh.write("\n")
    with open(os.path.join(work_dir, "defects.json"), "w", encoding="utf-8") as fh:
        json.dump(
            {
                "rows_in": len(rows),
                "rows_cleaned": len(clean),
                "rows_refused": len(refused),
                "rows_dropped_duplicate": dropped,
                "defects": defects,
            },
            fh,
            indent=2,
            sort_keys=True,
        )
        fh.write("\n")
