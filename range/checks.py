"""The check primitive, and the assertions a referee writes checks with.

A check is a question about the artefacts a solution produced. It returns
(passed, detail); detail is empty when it passed and names the difference when
it did not, because a referee that says only "failed" teaches nobody.
"""

from __future__ import annotations


class Check:
    def __init__(self, check_id, what, fn):
        self.id = check_id
        self.what = what
        self.fn = fn

    def run(self, ctx):
        return self.fn(ctx)


def eq(actual, expected, label="value"):
    if actual != expected:
        return False, "%s: expected %r, got %r" % (label, expected, actual)
    return True, ""


def close(actual, expected, tol, label="value"):
    try:
        if abs(float(actual) - float(expected)) <= tol:
            return True, ""
    except (TypeError, ValueError):
        return False, "%s: expected a number near %r, got %r" % (label, expected, actual)
    return False, "%s: expected %r +/- %g, got %r" % (label, expected, tol, actual)


def true(value, detail):
    if not value:
        return False, detail
    return True, ""


def file_present(ctx, name):
    import os

    path = ctx.path(name)
    if not os.path.exists(path):
        return False, "expected %s in the work directory; it was not written" % name
    return True, ""
