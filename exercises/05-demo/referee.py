"""The referee for the demo exercise.

It runs the demo, reads what it printed, and then changes the data underneath it
and runs it again. A demo whose numbers do not move when the data moves was
never a demo; it was a screenshot.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import time

from range.checks import Check, eq

CASE_LINE = re.compile(r"^case (\S+): (PASS|FAIL)")
SUMMARY = re.compile(r"^summary (.+)$")


def truth(data_dir):
    from range.runner import load_module

    checker = load_module(os.path.join(data_dir, "checker.py"), "fde_checker_truth")
    folder = os.path.join(data_dir, "cases")
    rows = []
    for name in sorted(os.listdir(folder)):
        if not name.endswith(".json"):
            continue
        with open(os.path.join(folder, name), encoding="utf-8") as fh:
            case = json.load(fh)
        results = checker.check_case(case)
        rows.append((case["id"], results))
    failing = [case_id for case_id, results in rows if not all(ok for _, ok, _ in results)]
    return {
        "cases": len(rows),
        "failing": failing,
        "checks": sum(len(results) for _, results in rows),
        "failed_checks": sum(1 for _, results in rows for _, ok, _ in results if not ok),
        "ids": [case_id for case_id, _ in rows],
    }


def _run(ctx, data_dir):
    solution = ctx.path("solution")
    started = time.time()
    proc = subprocess.run(
        ["python3", "demo.py", data_dir], cwd=solution, capture_output=True, text=True, timeout=120
    )
    return proc, time.time() - started


def _parse(stdout):
    cases, summary = [], {}
    for line in stdout.splitlines():
        match = CASE_LINE.match(line.strip())
        if match:
            cases.append((match.group(1), match.group(2)))
            continue
        match = SUMMARY.match(line.strip())
        if match:
            for part in match.group(1).split():
                if "=" in part:
                    key, value = part.split("=", 1)
                    try:
                        summary[key] = int(value)
                    except ValueError:
                        summary[key] = value
    return cases, summary


def check_runs(ctx):
    proc, seconds = _run(ctx, ctx.data)
    if proc.returncode != 0:
        return False, "python3 demo.py exited %d: %s" % (proc.returncode, (proc.stderr or "").strip()[:300])
    if seconds > 20:
        return False, "the demo took %.1f seconds, and it has to fit in a conversation" % seconds
    cases, summary = _parse(proc.stdout)
    if not cases:
        return False, "the demo printed no case lines"
    if not summary:
        return False, "the demo printed no summary line"
    return True, ""


def check_failure_first(ctx):
    proc, _ = _run(ctx, ctx.data)
    cases, _ = _parse(proc.stdout)
    if not cases:
        return False, "the demo printed no case lines"
    first_id, first_result = cases[0]
    if first_result != "FAIL":
        return False, "the first case printed is %s and it passed; the failing case has to come first" % first_id
    if first_id not in ctx.truth["failing"]:
        return False, "the first line claims %s failed, and the data says %s" % (first_id, ctx.truth["failing"])
    return True, ""


def check_numbers(ctx):
    proc, _ = _run(ctx, ctx.data)
    _, summary = _parse(proc.stdout)
    t = ctx.truth
    for key in ("cases", "passed", "failed", "checks", "failed_checks"):
        if key not in summary:
            return False, "the summary line has no %s=" % key
    ok, detail = eq(summary["cases"], t["cases"], "summary cases")
    if not ok:
        return False, detail
    ok, detail = eq(summary["failed"], len(t["failing"]), "summary failed")
    if not ok:
        return False, detail
    ok, detail = eq(summary["checks"], t["checks"], "summary checks")
    if not ok:
        return False, detail
    return eq(summary["failed_checks"], t["failed_checks"], "summary failed_checks")


def _perturbed(ctx):
    folder = ctx.path("perturbed-data")
    if not os.path.isdir(folder):
        shutil.copytree(ctx.data, folder)
        source = os.path.join(folder, "cases", "case-01.json")
        with open(source, encoding="utf-8") as fh:
            case = json.load(fh)
        case["id"] = "case-07"
        case["expect"]["total_paise"] = case["expect"]["total_paise"] + 100
        with open(os.path.join(folder, "cases", "case-07.json"), "w", encoding="utf-8") as fh:
            json.dump(case, fh, indent=2, sort_keys=True)
            fh.write("\n")
    return folder


def check_no_hardcoding(ctx):
    folder = _perturbed(ctx)
    proc, _ = _run(ctx, folder)
    if proc.returncode != 0:
        return False, "with one extra case the demo exited %d: %s" % (
            proc.returncode,
            (proc.stderr or "").strip()[:300],
        )
    _, summary = _parse(proc.stdout)
    ok, detail = eq(summary.get("cases"), ctx.truth["cases"] + 1, "summary cases with one extra case")
    if not ok:
        return False, "the numbers did not move when the data did: " + detail
    ok, detail = eq(summary.get("failed"), len(ctx.truth["failing"]) + 1, "summary failed with one extra case")
    if not ok:
        return False, "the numbers did not move when the data did: " + detail
    return eq(
        summary.get("failed_checks"),
        ctx.truth["failed_checks"] + 1,
        "summary failed_checks with one extra case",
    )


def check_complete(ctx):
    proc, _ = _run(ctx, ctx.data)
    cases, _ = _parse(proc.stdout)
    got = [case_id for case_id, _ in cases]
    if sorted(got) != sorted(ctx.truth["ids"]):
        return False, "the demo printed cases %s, and the data has %s" % (sorted(got), sorted(ctx.truth["ids"]))
    if len(got) != len(set(got)):
        return False, "at least one case is printed twice"
    return True, ""


def checks():
    return [
        Check("runs", "the demo runs, under twenty seconds, and prints a summary", check_runs),
        Check("failure_first", "the failing case is printed before any passing one", check_failure_first),
        Check("numbers", "the summary numbers match an independent run of the same checks", check_numbers),
        Check("no_hardcoding", "add a case and the numbers move", check_no_hardcoding),
        Check("complete", "every case is printed exactly once", check_complete),
    ]
