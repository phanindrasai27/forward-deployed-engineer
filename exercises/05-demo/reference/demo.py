"""The demo: run every case through the customer's checks and print what happened.

One command, no arguments needed. The failing case comes first, because a demo
that opens with five green lines has shown the customer nothing about whether
the pipeline looks at anything.

    python3 demo.py [data directory]
"""

from __future__ import annotations

import json
import os
import sys


def load_cases(data_dir):
    folder = os.path.join(data_dir, "cases")
    cases = []
    for name in sorted(os.listdir(folder)):
        if name.endswith(".json"):
            with open(os.path.join(folder, name), encoding="utf-8") as fh:
                cases.append(json.load(fh))
    return cases


def main(argv):
    here = os.path.dirname(os.path.abspath(__file__))
    data_dir = argv[1] if len(argv) > 1 else os.path.join(here, "data")
    sys.path.insert(0, data_dir)
    from checker import check_case

    rows = [(case["id"], check_case(case)) for case in load_cases(data_dir)]
    failing = [(case_id, results) for case_id, results in rows if not all(ok for _, ok, _ in results)]
    passing = [(case_id, results) for case_id, results in rows if all(ok for _, ok, _ in results)]

    for case_id, results in failing:
        broken = [detail for _, ok, detail in results if not ok]
        print(
            "case %s: FAIL %d of %d checks failed - %s" % (case_id, len(broken), len(results), broken[0])
        )
    for case_id, _ in passing:
        print("case %s: PASS" % case_id)

    checks = sum(len(results) for _, results in rows)
    failed_checks = sum(1 for _, results in rows for _, ok, _ in results if not ok)
    print(
        "summary cases=%d passed=%d failed=%d checks=%d failed_checks=%d"
        % (len(rows), len(passing), len(failing), checks, failed_checks)
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
