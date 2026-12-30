"""The referee for the drift exercise.

Six questions about drift_report.json. The two false-alarm checks carry as much
weight as the detection checks: a monitor that flags every additive column is
the reason nobody reads the alert on the day it matters.
"""

from __future__ import annotations

import json
import os

from range.checks import Check, eq

REPORT = "drift_report.json"


def truth(data_dir):
    from range.runner import load_module

    make = load_module(os.path.join(data_dir, "make.py"), "fde_make_drift")
    _, built = make.build()
    return built


def _report(ctx):
    path = ctx.path(REPORT)
    if not os.path.exists(path):
        raise FileNotFoundError("%s was not written to the work directory" % REPORT)
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def _flagged(report):
    entries = report.get("flagged_days") or []
    return {int(entry.get("day", -1)): entry for entry in entries}


def _change_text(entry):
    parts = []
    for change in entry.get("changes") or []:
        parts.extend([str(change.get("kind", "")), str(change.get("column", "")), str(change.get("detail", ""))])
    return " ".join(parts).lower()


def check_flags(ctx):
    report = _report(ctx)
    got = sorted(_flagged(report))
    expected = [ctx.truth["break_day"]]
    if got != expected:
        return False, "flagged days are %s, expected %s" % (got, expected)
    return True, ""


def check_rename(ctx):
    report = _report(ctx)
    entry = _flagged(report).get(ctx.truth["break_day"]) or {}
    text = _change_text(entry)
    rename = ctx.truth["changes"]["rename"]
    if rename["from"] not in text or rename["to"] not in text:
        return False, "day %d does not name the rename from %s to %s: %r" % (
            ctx.truth["break_day"],
            rename["from"],
            rename["to"],
            text.strip() or "no change recorded",
        )
    return True, ""


def check_unit(ctx):
    report = _report(ctx)
    entry = _flagged(report).get(ctx.truth["break_day"]) or {}
    text = _change_text(entry)
    unit = ctx.truth["changes"]["unit"]
    if unit["column"] not in text:
        return False, "day %d does not mention %s, the column whose unit changed" % (
            ctx.truth["break_day"],
            unit["column"],
        )
    if not any(word in text for word in ("unit", "scale", "factor", str(unit["factor"]), "100")):
        return False, "day %d mentions %s but not that its scale moved by a factor of %d" % (
            ctx.truth["break_day"],
            unit["column"],
            unit["factor"],
        )
    return True, ""


def check_additive(ctx):
    report = _report(ctx)
    flagged = _flagged(report)
    if 4 in flagged:
        return False, "day 4 only added an optional column and was flagged as a break"
    accepted = {int(entry.get("day", -1)): str(entry.get("reason", "")) for entry in report.get("accepted_days") or []}
    if 4 not in accepted:
        return False, "day 4 added an optional column and the report does not record it as accepted"
    if not accepted[4].strip():
        return False, "day 4 is listed as accepted with no reason"
    return True, ""


def check_enum(ctx):
    report = _report(ctx)
    flagged = _flagged(report)
    if 11 in flagged:
        return False, "day 11 added a status value the contract announced, and it was flagged as a break"
    accepted = {int(entry.get("day", -1)): str(entry.get("reason", "")) for entry in report.get("accepted_days") or []}
    if 11 not in accepted:
        return False, "day 11 added an announced status value and the report does not record it as accepted"
    return True, ""


def check_accepted_reasons(ctx):
    report = _report(ctx)
    accepted = {
        int(entry.get("day", -1)): str(entry.get("reason", "")).strip()
        for entry in report.get("accepted_days") or []
    }
    wanted = {
        4: ("notes", "the optional column that day added"),
        11: ("on_hold", "the announced status value that day added"),
    }
    for day, (token, description) in wanted.items():
        if day not in accepted:
            return False, "day %d is not in accepted_days, so its reason cannot be checked" % day
        if token not in accepted[day]:
            return False, "day %d's reason does not name %s: %r" % (day, description, accepted[day])
    if 4 in accepted and 11 in accepted and accepted[4] == accepted[11]:
        return False, "days 4 and 11 carry the same reason, so the report cannot say what it saw: %r" % accepted[4]
    return True, ""


def check_clean(ctx):
    report = _report(ctx)
    got = sorted(int(day) for day in report.get("clean_days") or [])
    return eq(got, ctx.truth["clean_days"], "clean_days")


def checks():
    return [
        Check("flags", "exactly one day is flagged as a break", check_flags),
        Check("rename", "the flagged day names the renamed column, both names", check_rename),
        Check("unit", "the flagged day names the column whose unit moved, and the factor", check_unit),
        Check("additive", "an optional column is accepted, not flagged", check_additive),
        Check("enum", "an announced enum value is accepted, not flagged", check_enum),
        Check("accepted_reasons", "each accepted day says what it accepted, and the two reasons differ", check_accepted_reasons),
        Check("clean_days", "every other day is reported as clean", check_clean),
    ]
