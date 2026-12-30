"""Reference solution: the check that catches the day upstream changed under you.

It compares each snapshot to the one before it, and it treats three things as a
break: a column that leaves, an enum value that was not announced, and a numeric
column whose median moves by a factor of ten or more. Everything the contract
allows is recorded as accepted rather than dropped, so the report says what it
saw and what it decided about it.
"""

from __future__ import annotations

import csv
import json
import os

FACTOR = 10


def load(path):
    with open(path, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        rows = list(reader)
        return rows, list(reader.fieldnames or [])


def median(rows, column):
    values = []
    for row in rows:
        try:
            values.append(float(row[column]))
        except (KeyError, TypeError, ValueError):
            continue
    if not values:
        return None
    values.sort()
    middle = len(values) // 2
    if len(values) % 2:
        return values[middle]
    return (values[middle - 1] + values[middle]) / 2.0


def snapshot(rows, fields):
    return {
        "fields": fields,
        "medians": {column: median(rows, column) for column in fields},
        "values": {column: {row.get(column, "") for row in rows} for column in fields},
    }


def compare(rows, fields, previous, contract):
    changes, accepted = [], []
    removed = [column for column in previous["fields"] if column not in fields]
    added = [column for column in fields if column not in previous["fields"]]

    if len(removed) == 1 and len(added) == 1:
        changes.append(
            {"kind": "rename", "column": removed[0], "detail": "%s was renamed to %s" % (removed[0], added[0])}
        )
    else:
        for column in removed:
            changes.append({"kind": "missing_column", "column": column, "detail": "%s is gone" % column})
        for column in added:
            if column not in contract["columns"]:
                if contract["allowed_changes"].get("additive_optional_columns"):
                    accepted.append("optional column added: %s" % column)
                else:
                    changes.append({"kind": "unexpected_column", "column": column, "detail": "%s appeared" % column})

    for column, spec in contract["columns"].items():
        if spec.get("type") != "enum" or column not in fields:
            continue
        seen = {row.get(column, "") for row in rows}
        appeared = seen - previous["values"].get(column, set())
        announced = set(contract["allowed_changes"].get("announced_enum_values", {}).get(column, []))
        for value in sorted(appeared - set(spec.get("values", []))):
            if value in announced:
                accepted.append("announced enum value added: %s" % value)
            else:
                changes.append({"kind": "enum_value", "column": column, "detail": "unexpected value %r" % value})

    for column, spec in contract["columns"].items():
        if not spec.get("unit") or column not in fields or column not in previous["fields"]:
            continue
        before = previous["medians"].get(column)
        today = median(rows, column)
        if not before or not today:
            continue
        ratio = max(before / today, today / before)
        if ratio >= FACTOR:
            changes.append(
                {
                    "kind": "unit_shift",
                    "column": column,
                    "detail": "median moved by a factor of %.0f, from %g to %g" % (ratio, before, today),
                }
            )
    return changes, accepted


def solve(data_dir, work_dir):
    with open(os.path.join(data_dir, "contract.json"), encoding="utf-8") as fh:
        contract = json.load(fh)
    folder = os.path.join(data_dir, "snapshots")
    paths = sorted(os.path.join(folder, name) for name in os.listdir(folder) if name.endswith(".csv"))

    flagged, accepted_days, clean_days = [], [], []
    previous = None
    for path in paths:
        day = int(os.path.basename(path)[4:6])
        rows, fields = load(path)
        if previous is None:
            clean_days.append(day)
            previous = snapshot(rows, fields)
            continue
        changes, accepted = compare(rows, fields, previous, contract)
        if changes:
            flagged.append({"day": day, "changes": changes})
        elif accepted:
            accepted_days.append({"day": day, "reason": "; ".join(accepted)})
        else:
            clean_days.append(day)
        previous = snapshot(rows, fields)

    with open(os.path.join(work_dir, "drift_report.json"), "w", encoding="utf-8") as fh:
        json.dump(
            {"flagged_days": flagged, "accepted_days": accepted_days, "clean_days": clean_days},
            fh,
            indent=2,
            sort_keys=True,
        )
        fh.write("\n")
