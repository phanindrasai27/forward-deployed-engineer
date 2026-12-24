"""The customer's seeded ATS, their tokens, and the job they want filled.

    python3 data/make.py

One job with a two-person shortlist, three candidates in the database, and two
tokens: a viewer who may read and a recruiter who may submit. The third
candidate is deliberately not on the shortlist.
"""

from __future__ import annotations

import json
import os

STORE = {
    "jobs": {
        "J1": {
            "client_id": "ACME",
            "title": "Backend engineer",
            "stage": "sourcing",
            "shortlist": ["C1", "C2"],
        }
    },
    "candidates": {
        "C1": {"name": "Asha Rao", "email": "asha.rao@example.com", "years": 6},
        "C2": {"name": "Vikram Menon", "email": "vikram.menon@example.com", "years": 4},
        "C3": {"name": "Leela Iyer", "email": "leela.iyer@example.com", "years": 9},
    },
    "submissions": [],
    "activity": [],
}

TOKENS = {
    "tok-viewer": {"role": "viewer", "label": "read-only integration"},
    "tok-recruiter": {"role": "recruiter", "label": "the recruiter who owns the job"},
}


def build():
    return json.loads(json.dumps(STORE)), json.loads(json.dumps(TOKENS))


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    store, tokens = build()
    for name, payload in (("store.json", store), ("tokens.json", tokens)):
        with open(os.path.join(here, name), "w", encoding="utf-8") as fh:
            json.dump(payload, fh, indent=2, sort_keys=True)
            fh.write("\n")
    print("wrote store.json and tokens.json")


if __name__ == "__main__":
    main()
