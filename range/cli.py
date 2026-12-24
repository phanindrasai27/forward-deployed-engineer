"""Command line: list the exercises, score one solution, or re-prove the repo."""

from __future__ import annotations

import argparse
import os
import sys

from . import report, runner, spec

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXERCISES = os.path.join(ROOT, "exercises")


def _exercises():
    return spec.discover(EXERCISES)


def _find(exercise_id):
    for ex in _exercises():
        if ex.id == exercise_id:
            return ex
    raise SystemExit("no exercise %r. Run: python3 -m range list" % exercise_id)


def cmd_list(args):
    print(report.exercise_table(_exercises()))
    return 0


def cmd_check(args):
    ex = _find(args.exercise)
    solution = args.solution or ex.solution("reference")
    outcomes, _ = runner.run(ex, solution, keep=args.keep)
    print(report.outcome_table(ex, outcomes))
    return 0 if all(o.ok for o in outcomes) else 1


def cmd_show(args):
    ex = _find(args.exercise)
    print("%s  (%s minutes)" % (ex.title, ex.minutes))
    print()
    print("failure mode: %s" % ex.failure_mode)
    print()
    print(ex.task)
    print()
    print("checks the referee runs:")
    referee = runner.load_module(ex.referee, "fde_referee_show_%s" % ex.id.replace("-", "_"))
    for check in referee.checks():
        print("  %-24s %s" % (check.id, check.what))
    print()
    print("solution: a module with solve(data_dir, work_dir), or a directory, as the task says.")
    print("score it: python3 -m range check %s --solution path/to/yours" % ex.id)
    return 0


def cmd_verify(args):
    results = []
    problems = []
    for ex in _exercises():
        ref, _ = runner.run(ex, ex.solution("reference"))
        naive, _ = runner.run(ex, ex.solution("naive"))
        results.append((ex, ref, naive))

        failed_ref = [o for o in ref if not o.ok]
        if failed_ref:
            for out in failed_ref:
                problems.append("%s: the reference solution fails %s (%s)" % (ex.id, out.check_id, out.detail))

        naive_failed = sorted(o.check_id for o in naive if not o.ok)
        declared = sorted(ex.naive_fails)
        if naive_failed != declared:
            problems.append(
                "%s: naive fails %r but the manifest declares %r" % (ex.id, naive_failed, declared)
            )

    print(report.verify_table(results))
    if problems:
        print()
        for line in problems:
            print("FAIL", line)
        return 1
    print()
    print("Every exercise: the reference passes every check, and the naive solution fails exactly the checks it declares.")
    return 0


def cmd_new(args):
    target = os.path.join(EXERCISES, args.exercise)
    if os.path.exists(target):
        raise SystemExit("%s already exists" % target)
    os.makedirs(os.path.join(target, "data"))
    with open(os.path.join(target, "exercise.json"), "w", encoding="utf-8") as fh:
        fh.write(
            '{\n'
            '  "id": "%s",\n'
            '  "title": "One line: what the exercise is",\n'
            '  "minutes": 30,\n'
            '  "failure_mode": "the real-world failure this drills",\n'
            '  "task": "What the customer asked for, and the artefacts you must produce.",\n'
            '  "interface": "module",\n'
            '  "reference": "reference.py",\n'
            '  "naive": "naive.py",\n'
            '  "naive_fails": ["check_id"]\n'
            '}\n' % args.exercise
        )
    print("wrote %s" % target)
    print("next: data/make.py, referee.py, reference.py, naive.py, NOTES.md")
    print("the bar is in CONTRIBUTING.md: the reference passes, the naive fails exactly what the manifest declares.")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(prog="range", description="A practice range for forward-deployed engineering.")
    sub = parser.add_subparsers(dest="command")

    p_list = sub.add_parser("list", help="show the exercises")
    p_list.set_defaults(func=cmd_list)

    p_check = sub.add_parser("check", help="score one solution against one exercise")
    p_check.add_argument("exercise")
    p_check.add_argument("--solution", help="path to a solution (default: the exercise's reference)")
    p_check.add_argument("--keep", action="store_true", help="leave the work directory on disk and print its path")
    p_check.set_defaults(func=cmd_check)

    p_show = sub.add_parser("show", help="print one exercise's brief and its checks")
    p_show.add_argument("exercise")
    p_show.set_defaults(func=cmd_show)

    p_verify = sub.add_parser("verify", help="re-prove every exercise: reference passes, naive fails what it declares")
    p_verify.set_defaults(func=cmd_verify)

    p_new = sub.add_parser("new", help="scaffold a new exercise")
    p_new.add_argument("exercise")
    p_new.set_defaults(func=cmd_new)

    args = parser.parse_args(argv)
    if not getattr(args, "func", None):
        parser.print_help()
        return 2
    return args.func(args)
