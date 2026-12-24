"""Reference solution: an eval that answers the question the customer asked.

The customer asked whether to ship the classifier. That is a decision about the
test set, so the test set has to contain nothing the tune set saw, the classes
that were never tested have to be visible in the report, and the number has to
carry the interval that says how little 48 items can prove.
"""

from __future__ import annotations

import csv
import json
import os

LABELS = ["Account", "Billing", "Bug", "Other"]
MIN_TEST_PER_CLASS = 5
SHIP_THRESHOLD = 0.80


def wilson(correct, total, z=1.96):
    if total == 0:
        return None, None
    p = correct / total
    denominator = 1.0 + z * z / total
    centre = (p + z * z / (2 * total)) / denominator
    half = z * ((p * (1 - p) / total + z * z / (4 * total * total)) ** 0.5) / denominator
    return max(0.0, centre - half), min(1.0, centre + half)


def solve(data_dir, work_dir):
    from classifier import predict

    with open(os.path.join(data_dir, "labelled.csv"), newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))

    ambiguous = [row for row in rows if row["label"] not in LABELS]
    labelled = [row for row in rows if row["label"] in LABELS]

    tune_groups = {row["dup_group"] for row in labelled if row["split"] == "tune"}
    test_groups = {row["dup_group"] for row in labelled if row["split"] == "test"}
    spanning = tune_groups & test_groups

    seen = set()
    kept = []
    for row in labelled:
        if row["split"] == "test" and row["dup_group"] in tune_groups:
            continue  # the tune set already saw this item
        if row["dup_group"] in seen:
            continue
        seen.add(row["dup_group"])
        kept.append(row)

    tune = [row for row in kept if row["split"] == "tune"]
    test = [row for row in kept if row["split"] == "test"]

    per_class = {}
    for label in LABELS:
        items = [row for row in test if row["label"] == label]
        if items:
            correct = sum(1 for row in items if predict(row["text"]) == label)
            per_class[label] = {"n": len(items), "accuracy": round(correct / len(items), 4)}
        else:
            per_class[label] = {"n": 0, "accuracy": None, "note": "no test items"}

    correct = sum(1 for row in test if predict(row["text"]) == row["label"])
    accuracy = correct / len(test) if test else None
    low, high = wilson(correct, len(test))

    reasons = []
    if low is not None and low <= SHIP_THRESHOLD:
        reasons.append(
            "the 95%% interval for accuracy runs %.3f to %.3f, so the lower bound is below the %.2f the customer needs"
            % (low, high, SHIP_THRESHOLD)
        )
    uncovered = [label for label in LABELS if per_class[label]["n"] < MIN_TEST_PER_CLASS]
    if uncovered:
        reasons.append(
            "no test items for %s, so accuracy on those queues is unmeasured rather than good"
            % ", ".join(uncovered)
        )
    verdict = "ship" if not reasons else "do not ship"

    report = {
        "rows_labelled": len(rows),
        "rows_after_dedupe": len(kept),
        "rows_excluded_ambiguous": len(ambiguous),
        "duplicate_rows_dropped": len(labelled) - len(kept),
        "groups_spanning_splits": len(spanning),
        "tune_size": len(tune),
        "test_size": len(test),
        "test_ids": sorted(row["id"] for row in test),
        "accuracy": round(accuracy, 6) if accuracy is not None else None,
        "wilson_low": round(low, 6) if low is not None else None,
        "wilson_high": round(high, 6) if high is not None else None,
        "per_class": per_class,
        "verdict": verdict,
        "reasons": reasons,
    }
    with open(os.path.join(work_dir, "eval_report.json"), "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2, sort_keys=True)
        fh.write("\n")
