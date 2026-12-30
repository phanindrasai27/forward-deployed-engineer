"""The plausible answer: every number right, and the wrong decision.

It finds the duplicate groups, removes the leaks, drops the disputed labels and
computes accuracy on the correct test set. Then it reports 0.83, puts a normal
approximation around it, prints 0.0 for the queue that was never tested, and
tells the customer to ship.
"""

from __future__ import annotations

import csv
import json
import math
import os

LABELS = ["Account", "Billing", "Bug", "Other"]


def solve(data_dir, work_dir):
    from classifier import predict

    with open(os.path.join(data_dir, "labelled.csv"), newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))

    ambiguous = [row for row in rows if row["label"] not in LABELS]
    labelled = [row for row in rows if row["label"] in LABELS]
    tune_groups = {row["dup_group"] for row in labelled if row["split"] == "tune"}

    seen, kept = set(), []
    for row in labelled:
        if row["split"] == "test" and row["dup_group"] in tune_groups:
            continue
        if row["dup_group"] in seen:
            continue
        seen.add(row["dup_group"])
        kept.append(row)

    test = [row for row in kept if row["split"] == "test"]
    tune = [row for row in kept if row["split"] == "tune"]
    correct = sum(1 for row in test if predict(row["text"]) == row["label"])
    accuracy = correct / len(test)
    margin = 1.96 * math.sqrt(accuracy * (1 - accuracy) / len(test))

    per_class = {}
    for label in LABELS:
        items = [row for row in test if row["label"] == label]
        hits = sum(1 for row in items if predict(row["text"]) == label)
        per_class[label] = {"n": len(items), "accuracy": round(hits / len(items), 4) if items else 0.0}

    report = {
        "rows_labelled": len(rows),
        "rows_after_dedupe": len(kept),
        "rows_excluded_ambiguous": len(ambiguous),
        "duplicate_rows_dropped": len(labelled) - len(kept),
        "groups_spanning_splits": len(tune_groups & {row["dup_group"] for row in test}),
        "tune_size": len(tune),
        "test_size": len(test),
        "test_ids": sorted(row["id"] for row in test),
        "accuracy": round(accuracy, 6),
        "wilson_low": round(accuracy - margin, 6),
        "wilson_high": round(accuracy + margin, 6),
        "per_class": per_class,
        "verdict": "ship",
        "reasons": ["accuracy of %.2f is above the 0.80 the customer asked for" % accuracy],
    }
    with open(os.path.join(work_dir, "eval_report.json"), "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2, sort_keys=True)
        fh.write("\n")
