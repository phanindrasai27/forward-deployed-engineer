"""The plausible first attempt: diff the column names.

It catches the rename, which is the visible half, and misses the unit change
entirely because the column kept its name and its type. It also calls the new
optional column a break, because a column it has never seen looks like a problem
when the only question you ask is whether the columns match.
"""

from __future__ import annotations

import csv
import json
import os


def fields_of(path):
    with open(path, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        return list(reader.fieldnames or [])


def solve(data_dir, work_dir):
    folder = os.path.join(data_dir, "snapshots")
    paths = sorted(os.path.join(folder, name) for name in os.listdir(folder) if name.endswith(".csv"))
    flagged, clean_days = [], []
    previous = None
    for path in paths:
        day = int(os.path.basename(path)[4:6])
        fields = fields_of(path)
        if previous is None:
            clean_days.append(day)
            previous = fields
            continue
        added = [column for column in fields if column not in previous]
        removed = [column for column in previous if column not in fields]
        if added or removed:
            detail = "added %s, removed %s" % (", ".join(added) or "nothing", ", ".join(removed) or "nothing")
            flagged.append(
                {
                    "day": day,
                    "changes": [
                        {"kind": "columns_changed", "column": ", ".join(removed + added), "detail": detail}
                    ],
                }
            )
        else:
            clean_days.append(day)
        previous = fields

    with open(os.path.join(work_dir, "drift_report.json"), "w", encoding="utf-8") as fh:
        json.dump({"flagged_days": flagged, "clean_days": clean_days}, fh, indent=2, sort_keys=True)
        fh.write("\n")
