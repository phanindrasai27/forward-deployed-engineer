"""Terminal output. Plain text, no colour, no dependencies."""

from __future__ import annotations


def exercise_table(exercises):
    rows = [("id", "minutes", "failure mode"), ("--", "-------", "------------")]
    for ex in exercises:
        rows.append((ex.id, str(ex.minutes), ex.failure_mode))
    return _table(rows)


def outcome_table(exercise, outcomes):
    rows = [("check", "result", "what"), ("-----", "------", "----")]
    for out in outcomes:
        mark = "pass" if out.ok else "FAIL"
        rows.append((out.check_id, mark, out.what if out.ok else "%s: %s" % (out.what, out.detail)))
    passed = sum(1 for o in outcomes if o.ok)
    rows.append(("", "", "%d of %d checks pass on %s" % (passed, len(outcomes), exercise.id)))
    return _table(rows)


def prove_table(exercise, reference, naive):
    declared = set(exercise.naive_fails)
    by_id = {out.check_id: out for out in naive}
    rows = [("check", "reference", "naive", "manifest"), ("-----", "---------", "-----", "--------")]
    for out in reference:
        other = by_id.get(out.check_id)
        rows.append(
            (
                out.check_id,
                "pass" if out.ok else "FAIL",
                "pass" if other is not None and other.ok else "FAIL",
                "naive fails this" if out.check_id in declared else "",
            )
        )
    return _table(rows)


def verify_table(results):
    rows = [("exercise", "checks", "reference", "naive", "naive fails"), ("--------", "------", "---------", "-----", "-----------")]
    for ex, ref, naive in results:
        ref_ok = sum(1 for o in ref if o.ok)
        naive_fail = [o.check_id for o in naive if not o.ok]
        rows.append(
            (
                ex.id,
                str(len(ref)),
                "%d/%d" % (ref_ok, len(ref)),
                "%d/%d" % (len(naive) - len(naive_fail), len(naive)),
                ", ".join(naive_fail) if naive_fail else "none",
            )
        )
    return _table(rows)


def _table(rows):
    widths = [0] * len(rows[0])
    for row in rows:
        for i, cell in enumerate(row):
            widths[i] = max(widths[i], len(cell))
    lines = []
    for row in rows:
        lines.append("  ".join(cell.ljust(widths[i]) for i, cell in enumerate(row)).rstrip())
    return "\n".join(lines)
