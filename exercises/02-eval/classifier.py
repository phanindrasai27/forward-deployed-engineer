"""The customer's support classifier, shipped as it runs in their product.

No model, no network, no randomness: a keyword rule per queue. It is good
enough to look convincing in a demo and wrong often enough to matter, which is
the whole reason the eval in this exercise exists.
"""

from __future__ import annotations

RULES = [
    ("Billing", ("refund", "invoice", "charged", "charge", "payment", "billing", "statement")),
    ("Bug", ("crash", "error", "broken", "fails", "exception", "blank screen")),
    ("Account", ("password", "login", "profile", "sign in", "locked out", "code")),
]


def predict(text):
    lowered = text.lower()
    for label, words in RULES:
        for word in words:
            if word in lowered:
                return label
    return "Other"
