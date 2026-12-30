"""The referee for the runbook exercise.

It runs the thing the way an operator would: from a copy, from another
directory, twice in a row, and with a file that arrived truncated. Then it takes
the first command out of the runbook and runs that too, because a runbook that
has never been executed is a wish.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess

from range.checks import Check, eq

RUNBOOK = "RUNBOOK.md"
FENCE = re.compile(r"```sh\n(.*?)```", re.S)


def truth(data_dir):
    from range.runner import load_module

    make = load_module(os.path.join(data_dir, "make.py"), "fde_make_runbook")
    _, built = make.build()
    return built


def _run(command, cwd, timeout=120):
    return subprocess.run(command, cwd=cwd, capture_output=True, text=True, timeout=timeout)


def _solution(ctx):
    path = ctx.path("solution")
    if not os.path.isdir(path):
        raise FileNotFoundError("the solution directory is missing")
    return path


def _summary(out_dir):
    path = os.path.join(out_dir, "summary.json")
    if not os.path.exists(path):
        return False, "summary.json was not written to the output directory"
    with open(path, encoding="utf-8") as fh:
        return True, json.load(fh)


def _check_numbers(got, t, label):
    ok, detail = eq(got.get("orders"), t["orders"], "%s orders" % label)
    if not ok:
        return False, detail
    ok, detail = eq(got.get("revenue_paise"), t["revenue_paise"], "%s revenue_paise" % label)
    if not ok:
        return False, detail
    return eq(got.get("by_status"), t["by_status"], "%s by_status" % label)


def check_runs_clean(ctx):
    solution = _solution(ctx)
    out = ctx.path("out")
    proc = _run(["bash", "run.sh", ctx.data, out], cwd=solution)
    if proc.returncode != 0:
        return False, "bash run.sh exited %d: %s" % (proc.returncode, (proc.stderr or proc.stdout).strip()[:300])
    ok, summary = _summary(out)
    if not ok:
        return False, summary
    return _check_numbers(summary, ctx.truth, "first run")


def check_idempotent(ctx):
    solution = _solution(ctx)
    out = ctx.path("out")
    proc = _run(["bash", "run.sh", ctx.data, out], cwd=solution)
    if proc.returncode != 0:
        return False, "the second run exited %d: %s" % (proc.returncode, (proc.stderr or "").strip()[:200])
    ok, summary = _summary(out)
    if not ok:
        return False, summary
    return _check_numbers(summary, ctx.truth, "second run")


def check_path_independent(ctx):
    solution = _solution(ctx)
    out = ctx.path("out-from-elsewhere")
    proc = _run(["bash", os.path.join("solution", "run.sh"), ctx.data, out], cwd=ctx.work)
    if proc.returncode != 0:
        return False, "called from another directory it exited %d: %s" % (
            proc.returncode,
            (proc.stderr or proc.stdout).strip()[:300],
        )
    ok, summary = _summary(out)
    if not ok:
        return False, summary
    ok, detail = _check_numbers(summary, ctx.truth, "run from another directory")
    if not ok:
        return False, detail
    if os.path.exists(os.path.join(ctx.work, "summary.json")):
        return False, "it wrote summary.json into the directory it was called from, not the one it was given"
    return True, ""


def _broken_input(ctx):
    folder = ctx.path("broken-input")
    if not os.path.isdir(folder):
        shutil.copytree(ctx.data, folder)
        path = os.path.join(folder, "orders.csv")
        with open(path, encoding="utf-8") as fh:
            lines = fh.readlines()
        parts = lines[4].split(",")
        parts[2] = ""
        lines[4] = ",".join(parts)
        with open(path, "w", encoding="utf-8") as fh:
            fh.writelines(lines)
    return folder


def check_bad_input(ctx):
    solution = _solution(ctx)
    folder = _broken_input(ctx)
    proc = _run(["bash", "run.sh", folder, ctx.path("out-broken")], cwd=solution)
    if proc.returncode == 0:
        return False, "a truncated export exited 0, so the operator is told a broken run succeeded"
    stderr = proc.stderr or ""
    if "Traceback" in stderr:
        return False, "the operator got a Python traceback instead of a message"
    if "orders.csv" not in stderr:
        return False, "the message does not name the file that is wrong: %r" % stderr.strip()[:200]
    return True, ""


def check_runbook_runs(ctx):
    solution = _solution(ctx)
    path = os.path.join(solution, RUNBOOK)
    if not os.path.exists(path):
        return False, "the solution has no %s" % RUNBOOK
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    blocks = FENCE.findall(text)
    if not blocks:
        return False, "the runbook has no fenced sh block to copy"
    first = blocks[0].strip().splitlines()[0].strip()
    tokens = first.split()
    if len(tokens) != 4 or tokens[0] != "bash":
        return False, "the first command an operator copies is %r; it must be bash <script> <input> <output>" % first
    script = os.path.normpath(os.path.join(solution, tokens[1]))
    if not os.path.exists(script):
        return False, "the runbook's command runs %r, and there is no such file beside it" % tokens[1]
    out = ctx.path("out-from-runbook")
    # The script the runbook names, with the operator's two paths, run from a
    # directory that is not the solution: that is the 2am situation.
    proc = _run(["bash", script, ctx.data, out], cwd=ctx.work)
    if proc.returncode != 0:
        return False, "the runbook's own first command failed: %s" % (proc.stderr or proc.stdout).strip()[:300]
    ok, summary = _summary(out)
    if not ok:
        return False, summary
    return _check_numbers(summary, ctx.truth, "the runbook's command")


def check_runbook_names_failure(ctx):
    solution = _solution(ctx)
    path = os.path.join(solution, RUNBOOK)
    if not os.path.exists(path):
        return False, "the solution has no %s" % RUNBOOK
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    folder = _broken_input(ctx)
    proc = _run(["bash", "run.sh", folder, ctx.path("out-broken")], cwd=solution)
    lines = [line.strip() for line in (proc.stderr or "").splitlines() if line.strip()]
    if not lines:
        return False, "the pipeline printed nothing on a bad input, so there is nothing to document"
    for line in lines:
        stem = line.split(" (row")[0].strip()
        if len(stem) >= 15 and stem in text:
            return True, ""
    return False, "the runbook does not quote the message the operator will see: %r" % lines[0][:160]


def checks():
    return [
        Check("runs_clean", "bash run.sh on a clean input writes the right totals", check_runs_clean),
        Check("idempotent", "running it twice does not double the totals", check_idempotent),
        Check("path_independent", "it works when called from another directory", check_path_independent),
        Check("bad_input", "a truncated export exits non-zero with a message, not a traceback", check_bad_input),
        Check("runbook_runs", "the first command in the runbook actually works", check_runbook_runs),
        Check(
            "runbook_names_failure",
            "the runbook quotes the message the operator will see",
            check_runbook_names_failure,
        ),
    ]
