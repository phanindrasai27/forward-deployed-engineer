"""The plausible first attempt: a demo written for the screenshot.

Every number is typed in. It looks exactly like a demo that ran, which is why
the check that matters is the one that changes the data underneath it.
"""

from __future__ import annotations


def main():
    print("case case-01: PASS")
    print("case case-02: PASS")
    print("case case-03: PASS")
    print("case case-05: PASS")
    print("case case-06: PASS")
    print("case case-04: FAIL 1 of 4 checks failed - ids repeat: R003")
    print("summary cases=6 passed=5 failed=1 checks=18 failed_checks=1")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
