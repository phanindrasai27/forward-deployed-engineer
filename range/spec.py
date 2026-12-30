"""Exercise manifests."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass

EXERCISE_FILE = "exercise.json"
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@dataclass
class Exercise:
    root: str
    id: str
    title: str
    minutes: int
    failure_mode: str
    task: str
    interface: str
    reference: str
    naive: str
    naive_fails: list

    @property
    def data(self):
        return os.path.join(self.root, "data")

    @property
    def referee(self):
        return os.path.join(self.root, "referee.py")

    def solution(self, kind):
        """Solutions live outside the exercise directory, so the directory a
        candidate is handed does not contain the answer."""
        name = self.reference if kind == "reference" else self.naive
        return os.path.join(REPO_ROOT, name)

    @property
    def notes(self):
        return os.path.join(self.root, "NOTES.md")


def load(root):
    with open(os.path.join(root, EXERCISE_FILE), encoding="utf-8") as fh:
        spec = json.load(fh)
    return Exercise(
        root=root,
        id=spec["id"],
        title=spec["title"],
        minutes=spec["minutes"],
        failure_mode=spec["failure_mode"],
        task=spec["task"],
        interface=spec.get("interface", "module"),
        reference=spec.get("reference", "reference.py"),
        naive=spec.get("naive", "naive.py"),
        naive_fails=list(spec.get("naive_fails", [])),
    )


def discover(root):
    """Every exercise directory under root, in name order."""
    found = []
    for name in sorted(os.listdir(root)):
        path = os.path.join(root, name)
        if os.path.isdir(path) and os.path.exists(os.path.join(path, EXERCISE_FILE)):
            found.append(load(path))
    return found
