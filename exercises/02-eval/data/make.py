"""The customer's labelled sample, and the ground truth recorded while building it.

    python3 data/make.py

Three traps live in this data, all of them ordinary:
  * duplicate groups, some of which span the tune and test splits, so the test
    set contains items the tune set has already seen;
  * one class that exists only in tune, so a per-class table reports a number
    for a class the test set cannot measure;
  * three labels the customer's own annotators disagreed on.
"""

from __future__ import annotations

import csv
import os
import random

SEED = 20261226
FIELDS = ["id", "text", "label", "split", "dup_group", "label_source"]
TEMPLATES = {
    "Billing": [
        "I was charged twice for the {thing} plan and I want a refund",
        "The invoice for {month} is wrong, the amount does not match my plan",
        "My card was charged after I cancelled, please refund the payment",
        "There is an extra charge on my billing statement this month",
        "I need a copy of the invoice for {month} for my accounts team",
        "The payment failed but the amount still shows as taken",
    ],
    "Bug": [
        "The app crashes every time I open the {thing} screen",
        "I get an error when I try to export the {thing} report",
        "The {thing} page is broken after the last update",
        "It fails with a server error when I upload a file",
        "The dashboard shows a blank screen and an exception in the console",
        "Syncing stops halfway and the app has to be restarted",
    ],
    "Account": [
        "I cannot reset my password, the link expires immediately",
        "Please update the email address on my profile",
        "My login stopped working after I changed my phone",
        "I need to add a second user to my account",
        "The one time code never arrives so I cannot sign in",
        "Please close my old profile and keep the new one",
    ],
    "Other": [
        "Do you have an office in {city}",
        "What are your support hours on the weekend",
        "Can you send me a case study for the {thing} team",
        "Is there a partner programme for small agencies",
        "Do you offer training for new users",
        "Where can I download the desktop client",
    ],
}
NEUTRAL = {
    "Billing": [
        "The statement I downloaded does not look right to me",
        "Something is off with the money side of my account",
    ],
    "Bug": [
        "It does not work after the update and nobody has replied yet",
        "This has been happening for three days now",
    ],
    "Account": [
        "I am locked out and the usual route does not help",
        "Nobody can get into the shared login since yesterday",
    ],
    "Other": [
        "Just checking whether you are still active in this region",
        "A quick question before we renew",
    ],
}
THINGS = ["reports", "billing", "contacts", "pipeline", "settings", "import"]
MONTHS = ["January", "February", "March", "April", "May", "June"]
CITIES = ["Pune", "Chennai", "Kolkata", "Hyderabad"]
COUNTS = {"Billing": 75, "Bug": 60, "Account": 45, "Other": 20}


def _text(rng, label):
    if rng.random() < 0.22:
        return rng.choice(NEUTRAL[label])
    template = rng.choice(TEMPLATES[label])
    return template.format(thing=rng.choice(THINGS), month=rng.choice(MONTHS), city=rng.choice(CITIES))


def build():
    rng = random.Random(SEED)
    rows = []
    truth = {
        "rows": 0,
        "unclear_ids": [],
        "groups_spanning_splits": 0,
        "duplicate_rows": 0,
        "test_ids": [],
        "tune_ids": [],
        "classes_in_test": [],
        "classes_without_test": [],
    }
    counter = 0
    for label, count in COUNTS.items():
        for _ in range(count):
            counter += 1
            group = "g%03d" % counter
            split = "test" if rng.random() < 0.4 else "tune"
            if label == "Other":
                split = "tune"
            rows.append(
                {
                    "id": "T%04d" % counter,
                    "text": _text(rng, label),
                    "label": label,
                    "split": split,
                    "dup_group": group,
                    "label_source": "annotator",
                }
            )

    # A duplicate group that lands in the other split: the leak.
    duplicates = []
    for row in list(rows):
        if rng.random() < 0.4:
            counter += 1
            copy = dict(row)
            copy["id"] = "T%04d" % counter
            copy["split"] = "tune" if row["split"] == "test" else "test"
            duplicates.append(copy)
    rows.extend(duplicates)

    # Three labels the annotators disagreed on.
    for text in (
        "The app charged me and then crashed while I was paying",
        "My login is fine but the invoice is for the wrong account",
        "Nobody replies and the whole workspace is broken for my team",
    ):
        counter += 1
        row = {
            "id": "T%04d" % counter,
            "text": text,
            "label": "unclear",
            "split": "test" if rng.random() < 0.5 else "tune",
            "dup_group": "g%03d" % counter,
            "label_source": "disputed",
        }
        rows.append(row)
        truth["unclear_ids"].append(row["id"])

    rng.shuffle(rows)

    # Recorded from the construction, not recomputed from the file.
    tune_groups = {row["dup_group"] for row in rows if row["split"] == "tune" and row["label"] != "unclear"}
    test_groups = {row["dup_group"] for row in rows if row["split"] == "test" and row["label"] != "unclear"}
    truth["groups_spanning_splits"] = len(tune_groups & test_groups)
    truth["duplicate_rows"] = len(rows) - len({row["dup_group"] for row in rows})
    for row in rows:
        if row["label"] == "unclear":
            continue
        if row["split"] == "tune":
            truth["tune_ids"].append(row["id"])
        elif row["dup_group"] not in tune_groups:
            truth["test_ids"].append(row["id"])
    truth["test_ids"].sort()
    truth["tune_ids"].sort()
    labels_in_test = {row["label"] for row in rows if row["id"] in set(truth["test_ids"])}
    truth["classes_in_test"] = sorted(labels_in_test)
    truth["classes_without_test"] = sorted(set(COUNTS) - labels_in_test)
    truth["rows"] = len(rows)
    return rows, truth


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    rows, _ = build()
    with open(os.path.join(here, "labelled.csv"), "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    print("wrote labelled.csv with %d rows" % len(rows))


if __name__ == "__main__":
    main()
