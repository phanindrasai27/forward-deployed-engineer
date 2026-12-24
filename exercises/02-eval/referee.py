"""The referee for the eval exercise.

Seven questions about eval_report.json. The two that matter most are the test
set identity (did you measure on items the tune set never saw) and the verdict
(does the decision follow from the interval and the coverage, or from the point
estimate alone).
"""

from __future__ import annotations

import json
import os

from range.checks import Check, close, eq, true

REPORT = "eval_report.json"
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


def truth(data_dir):
    from range.runner import load_module

    make = load_module(os.path.join(data_dir, "make.py"), "fde_make_eval")
    rows, built = make.build()
    classifier = load_module(os.path.join(os.path.dirname(data_dir), "classifier.py"), "fde_classifier_truth")
    by_id = {row["id"]: row for row in rows}
    test = [by_id[i] for i in built["test_ids"]]
    correct = sum(1 for row in test if classifier.predict(row["text"]) == row["label"])
    low, high = wilson(correct, len(test))
    per_class = {}
    for label in LABELS:
        items = [row for row in test if row["label"] == label]
        hits = sum(1 for row in items if classifier.predict(row["text"]) == label)
        per_class[label] = {"n": len(items), "accuracy": (hits / len(items)) if items else None}
    built.update(
        {
            "rows_labelled": len(rows),
            "rows_after_dedupe": len(built["tune_ids"]) + len(built["test_ids"]),
            "accuracy": correct / len(test),
            "wilson_low": low,
            "wilson_high": high,
            "per_class": per_class,
            "correct": correct,
            "test_size": len(test),
        }
    )
    return built


def _report(ctx):
    path = ctx.path(REPORT)
    if not os.path.exists(path):
        raise FileNotFoundError("%s was not written to the work directory" % REPORT)
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def check_dedupe(ctx):
    report, t = _report(ctx), ctx.truth
    ok, detail = eq(report.get("rows_after_dedupe"), t["rows_after_dedupe"], "rows_after_dedupe")
    if not ok:
        return False, detail
    ok, detail = eq(report.get("duplicate_rows_dropped"), t["duplicate_rows"], "duplicate_rows_dropped")
    if not ok:
        return False, detail
    return eq(report.get("groups_spanning_splits"), t["groups_spanning_splits"], "groups_spanning_splits")


def check_ambiguous(ctx):
    report, t = _report(ctx), ctx.truth
    return eq(report.get("rows_excluded_ambiguous"), len(t["unclear_ids"]), "rows_excluded_ambiguous")


def check_test_set(ctx):
    report, t = _report(ctx), ctx.truth
    got = sorted(report.get("test_ids") or [])
    if got != t["test_ids"]:
        extra = sorted(set(got) - set(t["test_ids"]))
        missing = sorted(set(t["test_ids"]) - set(got))
        return False, "the test set is not the one the data supports: %d extra (e.g. %s), %d missing (e.g. %s)" % (
            len(extra),
            ", ".join(extra[:3]) or "-",
            len(missing),
            ", ".join(missing[:3]) or "-",
        )
    return True, ""


def check_accuracy(ctx):
    report, t = _report(ctx), ctx.truth
    return close(report.get("accuracy"), t["accuracy"], 1e-6, "accuracy")


def check_interval(ctx):
    report, t = _report(ctx), ctx.truth
    ok, detail = close(report.get("wilson_low"), t["wilson_low"], 1e-6, "wilson_low")
    if not ok:
        return False, detail
    return close(report.get("wilson_high"), t["wilson_high"], 1e-6, "wilson_high")


def check_per_class(ctx):
    report, t = _report(ctx), ctx.truth
    got = report.get("per_class") or {}
    for label in LABELS:
        entry = got.get(label) or {}
        ok, detail = eq(entry.get("n"), t["per_class"][label]["n"], "%s n" % label)
        if not ok:
            return False, detail
        if t["per_class"][label]["n"] == 0:
            if entry.get("accuracy") is not None:
                return False, "%s has no test items, so its accuracy must be null, not %r" % (
                    label,
                    entry.get("accuracy"),
                )
            if not str(entry.get("note", "")).strip():
                return False, "%s has no test items and the entry does not say so" % label
        else:
            ok, detail = close(entry.get("accuracy"), t["per_class"][label]["accuracy"], 1e-4, "%s accuracy" % label)
            if not ok:
                return False, detail
    return True, ""


def check_verdict(ctx):
    report, t = _report(ctx), ctx.truth
    ok, detail = eq(report.get("verdict"), "do not ship", "verdict")
    if not ok:
        return False, detail
    reasons = " ".join(str(r) for r in report.get("reasons") or []).lower()
    if not reasons.strip():
        return False, "the verdict is right and no reason is given"
    uncovered = [label for label in LABELS if t["per_class"][label]["n"] < MIN_TEST_PER_CLASS]
    for label in uncovered:
        if label.lower() not in reasons:
            return False, "no reason names %s, which the test set never measured" % label
    if not any(word in reasons for word in ("interval", "bound", "confidence", "0.8", "80")):
        return False, "no reason mentions the interval or the threshold the decision turns on"
    return True, ""


def checks():
    return [
        Check("dedupe", "one row per duplicate group, and the leak is counted", check_dedupe),
        Check("ambiguous", "the three disputed labels are excluded and counted", check_ambiguous),
        Check("test_set", "the test set contains nothing the tune set saw", check_test_set),
        Check("accuracy", "accuracy matches an independent count on that test set", check_accuracy),
        Check("interval", "the 95% Wilson interval matches an independent computation", check_interval),
        Check("per_class", "per-queue numbers are right, and an untested queue is not reported as 0.0", check_per_class),
        Check("verdict", "the verdict follows from the interval and the coverage", check_verdict),
    ]
