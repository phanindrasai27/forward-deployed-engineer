"""The customer's four checks. This is the spec the demo has to run, not write."""

from __future__ import annotations


def check_case(case):
    """Return a list of (check_name, passed, detail) for one case."""
    records = case["records"]
    expect = case["expect"]
    results = []

    total = sum(record["amount_paise"] for record in records)
    results.append(
        (
            "total_matches",
            total == expect["total_paise"],
            "total is %d, expected %d" % (total, expect["total_paise"]),
        )
    )

    counts = {}
    for record in records:
        counts[record["status"]] = counts.get(record["status"], 0) + 1
    results.append(
        (
            "status_counts",
            counts == expect["by_status"],
            "counts are %r, expected %r" % (counts, expect["by_status"]),
        )
    )

    ids = [record["id"] for record in records]
    results.append(
        (
            "unique_ids",
            len(ids) == len(set(ids)),
            "ids repeat: %s" % ", ".join(sorted({i for i in ids if ids.count(i) > 1})),
        )
    )

    results.append(
        (
            "positive_amounts",
            all(record["amount_paise"] > 0 for record in records),
            "at least one amount is zero or negative",
        )
    )
    return results
