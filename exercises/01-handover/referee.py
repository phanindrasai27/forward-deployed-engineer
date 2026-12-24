"""The referee for the handover exercise.

Ten questions about the three artefacts, asked against ground truth recorded
when the data was built. Every check names what it expected and what it found,
because a referee that only says "failed" teaches nobody.
"""

from __future__ import annotations

import csv
import json
import os
import re
import unicodedata

from range.checks import Check, eq, true

CLEAN = "candidates.clean.csv"
REFUSED = "refused.json"
DEFECTS = "defects.json"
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
PHONE = re.compile(r"^\+91[6-9]\d{9}$")
ISO = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def truth(data_dir):
    from range.runner import load_module

    make = load_module(os.path.join(data_dir, "make.py"), "fde_make_handover")
    _, built = make.build()
    return built


def _load(ctx):
    path = ctx.path(CLEAN)
    if not os.path.exists(path):
        raise FileNotFoundError("%s was not written to the work directory" % CLEAN)
    with open(path, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        rows = list(reader)
        fields = reader.fieldnames or []
    refused = []
    if os.path.exists(ctx.path(REFUSED)):
        with open(ctx.path(REFUSED), encoding="utf-8") as fh:
            refused = json.load(fh)
    defects = {}
    if os.path.exists(ctx.path(DEFECTS)):
        with open(ctx.path(DEFECTS), encoding="utf-8") as fh:
            defects = json.load(fh)
    return fields, rows, refused, defects


def check_conservation(ctx):
    fields, rows, refused, defects = _load(ctx)
    t = ctx.truth
    got = {
        "rows_in": defects.get("rows_in"),
        "rows_cleaned": defects.get("rows_cleaned"),
        "rows_refused": defects.get("rows_refused"),
        "rows_dropped_duplicate": defects.get("rows_dropped_duplicate"),
    }
    want = {
        "rows_in": t["rows_in"],
        "rows_cleaned": t["cleaned_rows"],
        "rows_refused": t["refused_rows"],
        "rows_dropped_duplicate": t["duplicates_dropped"],
    }
    for key in want:
        ok, detail = eq(got[key], want[key], "defects.json " + key)
        if not ok:
            return False, detail
    ok, detail = eq(len(rows), t["cleaned_rows"], "rows in the clean file")
    if not ok:
        return False, detail
    ok, detail = eq(len(refused), t["refused_rows"], "entries in refused.json")
    if not ok:
        return False, detail
    total = got["rows_cleaned"] + got["rows_refused"] + got["rows_dropped_duplicate"]
    return true(total == got["rows_in"], "the counts do not add up: %d + %d + %d = %d, not rows_in=%r" % (
        got["rows_cleaned"], got["rows_refused"], got["rows_dropped_duplicate"], total, got["rows_in"]))


def check_dates(ctx):
    fields, rows, refused, defects = _load(ctx)
    bad = [row["candidate_id"] for row in rows if not ISO.match(row.get("applied_on", ""))]
    if bad:
        return False, "these rows are not an ISO date: %s" % ", ".join(bad[:5])
    by_id = {row["candidate_id"]: row for row in rows}
    for cid, expected in ctx.truth["expected"]["dates"].items():
        if cid not in by_id:
            return False, "%s is missing from the clean file, so its date cannot be checked" % cid
        ok, detail = eq(by_id[cid]["applied_on"], expected, "%s applied_on" % cid)
        if not ok:
            return False, detail
    return True, ""


def check_salary(ctx):
    fields, rows, refused, defects = _load(ctx)
    for row in rows:
        value = row.get("expected_salary", "")
        if not re.fullmatch(r"\d+", value):
            return False, "%s expected_salary is %r, which is not a whole number of rupees" % (
                row["candidate_id"], value)
    by_id = {row["candidate_id"]: row for row in rows}
    for cid, expected in ctx.truth["expected"]["salary"].items():
        if cid not in by_id:
            return False, "%s is missing from the clean file" % cid
        ok, detail = eq(int(by_id[cid]["expected_salary"]), expected, "%s expected_salary" % cid)
        if not ok:
            return False, detail
    return True, ""


def check_cities(ctx):
    fields, rows, refused, defects = _load(ctx)
    allowed = set(ctx.truth["canonical_cities"])
    bad = sorted({row.get("city", "") for row in rows} - allowed)
    if bad:
        return False, "these city values are not in cities.json: %s" % ", ".join(repr(b) for b in bad)
    by_id = {row["candidate_id"]: row for row in rows}
    for cid, expected in ctx.truth["expected"]["cities"].items():
        if cid not in by_id:
            return False, "%s is missing from the clean file" % cid
        ok, detail = eq(by_id[cid]["city"], expected, "%s city" % cid)
        if not ok:
            return False, detail
    return True, ""


def check_names(ctx):
    fields, rows, refused, defects = _load(ctx)
    for row in rows:
        name = row.get("name", "")
        if name != name.strip():
            return False, "%s name still has whitespace around it: %r" % (row["candidate_id"], name)
        if unicodedata.normalize("NFC", name) != name:
            return False, "%s name is not in composed (NFC) form: %r" % (row["candidate_id"], name)
    by_id = {row["candidate_id"]: row for row in rows}
    for cid, expected in ctx.truth["expected"]["names"].items():
        if cid not in by_id:
            return False, "%s is missing from the clean file" % cid
        ok, detail = eq(by_id[cid]["name"], expected, "%s name" % cid)
        if not ok:
            return False, detail
    return True, ""


def check_phones(ctx):
    fields, rows, refused, defects = _load(ctx)
    for row in rows:
        value = row.get("phone", "")
        if not PHONE.match(value):
            return False, "%s phone is %r, which is not +91 and ten digits" % (row["candidate_id"], value)
    by_id = {row["candidate_id"]: row for row in rows}
    for cid, expected in ctx.truth["expected"]["phones"].items():
        if cid not in by_id:
            return False, "%s is missing from the clean file" % cid
        ok, detail = eq(by_id[cid]["phone"], expected, "%s phone" % cid)
        if not ok:
            return False, detail
    return True, ""


def check_stages(ctx):
    fields, rows, refused, defects = _load(ctx)
    allowed = set(ctx.truth["canonical_stages"])
    bad = sorted({row.get("stage", "") for row in rows} - allowed)
    if bad:
        return False, "these stage values are not one of the five the agency uses: %s" % ", ".join(repr(b) for b in bad)
    by_id = {row["candidate_id"]: row for row in rows}
    for cid, expected in ctx.truth["expected"]["stages"].items():
        if cid not in by_id:
            return False, "%s is missing from the clean file" % cid
        ok, detail = eq(by_id[cid]["stage"], expected, "%s stage" % cid)
        if not ok:
            return False, detail
    return True, ""


def check_duplicates(ctx):
    fields, rows, refused, defects = _load(ctx)
    for cid, updated in ctx.truth["duplicates"]["kept"].items():
        matches = [row for row in rows if row["candidate_id"] == cid]
        if len(matches) != 1:
            return False, "%s appears %d times in the clean file, expected once" % (cid, len(matches))
        ok, detail = eq(matches[0]["updated_at"], updated, "%s updated_at" % cid)
        if not ok:
            return False, "the wrong row survived: " + detail
    return True, ""


def check_refusals(ctx):
    fields, rows, refused, defects = _load(ctx)
    got = {entry.get("candidate_id"): str(entry.get("reason", "")) for entry in refused}
    expected_missing = set(ctx.truth["missing_required"]["ids"])
    expected_ambiguous = set(ctx.truth["ambiguous"]["ids"])
    if set(got) != expected_missing | expected_ambiguous:
        return False, "refused ids are %s, expected %s" % (
            sorted(got), sorted(expected_missing | expected_ambiguous))
    for cid in expected_missing:
        reason = got[cid].lower()
        if "email" not in reason and "applied_on" not in reason:
            return False, "%s was refused but the reason does not name the missing field: %r" % (cid, got[cid])
    for cid in expected_ambiguous:
        if "ambig" not in got[cid].lower() and "identity" not in got[cid].lower():
            return False, "%s was refused but the reason does not say the identity is ambiguous: %r" % (
                cid, got[cid])
        if any(row["candidate_id"] == cid for row in rows):
            return False, "%s is ambiguous, so it must not be in the clean file as well" % cid
    return True, ""


def check_defect_counts(ctx):
    fields, rows, refused, defects = _load(ctx)
    got = defects.get("defects") or {}
    expected = ctx.truth["defects"]
    for key in sorted(expected):
        ok, detail = eq(got.get(key), expected[key], "defects.%s" % key)
        if not ok:
            return False, detail
    extra = sorted(set(got) - set(expected))
    if extra:
        return False, "defects.json reports classes the brief does not define: %s" % ", ".join(extra)
    return True, ""


def checks():
    return [
        Check("conservation", "rows in equal cleaned plus refused plus duplicates dropped", check_conservation),
        Check("dates", "every applied_on is an ISO date, and the five odd shapes convert", check_dates),
        Check("salary", "every salary is whole rupees, and the five text shapes convert at the given rates", check_salary),
        Check("cities", "every city is one of the canonical spellings", check_cities),
        Check("names", "every name is composed and stripped", check_names),
        Check("phones", "every phone is +91 and ten digits", check_phones),
        Check("stages", "every stage is one of the five the agency uses", check_stages),
        Check("duplicates", "one row per candidate id, and the later updated_at survived", check_duplicates),
        Check("refusals", "the four rows that cannot be cleaned are refused, with a reason that says why", check_refusals),
        Check("defect_counts", "the defect report counts every class exactly", check_defect_counts),
    ]
