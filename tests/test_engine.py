"""The engine's own tests: the exercises load, the data matches its generator,
and every referee can fail on a solution that is nearly right."""

from __future__ import annotations

import csv
import json
import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from range import runner, spec  # noqa: E402

EXERCISES = os.path.join(ROOT, "exercises")


class ExerciseManifest(unittest.TestCase):
    def test_every_exercise_loads(self):
        found = spec.discover(EXERCISES)
        self.assertGreaterEqual(len(found), 5)
        ids = [exercise.id for exercise in found]
        self.assertEqual(ids, sorted(ids), "exercise directories must sort by id")
        self.assertEqual(len(ids), len(set(ids)), "exercise ids must be unique")

    def test_every_exercise_has_what_it_declares(self):
        for exercise in spec.discover(EXERCISES):
            with self.subTest(exercise=exercise.id):
                self.assertTrue(os.path.isdir(exercise.data), "no data directory")
                self.assertTrue(os.path.exists(exercise.referee), "no referee.py")
                self.assertTrue(os.path.exists(exercise.notes), "no NOTES.md")
                for kind in ("reference", "naive"):
                    self.assertTrue(os.path.exists(exercise.solution(kind)), "no %s" % kind)
                self.assertTrue(exercise.naive_fails, "the manifest declares no naive failures")


class DataMatchesItsGenerator(unittest.TestCase):
    """The committed data is what data/make.py builds, so the truth cannot drift."""

    def test_01_handover(self):
        from range.runner import load_module

        folder = os.path.join(EXERCISES, "01-handover", "data")
        make = load_module(os.path.join(folder, "make.py"), "make_handover")
        rows, _ = make.build()
        with open(os.path.join(folder, "candidates.csv"), newline="", encoding="utf-8") as fh:
            committed = list(csv.DictReader(fh))
        self.assertEqual(committed, [{key: str(value) for key, value in row.items()} for row in rows])

    def test_02_eval(self):
        from range.runner import load_module

        folder = os.path.join(EXERCISES, "02-eval", "data")
        make = load_module(os.path.join(folder, "make.py"), "make_eval")
        rows, _ = make.build()
        with open(os.path.join(folder, "labelled.csv"), newline="", encoding="utf-8") as fh:
            committed = list(csv.DictReader(fh))
        self.assertEqual(committed, [{key: str(value) for key, value in row.items()} for row in rows])

    def test_03_drift(self):
        from range.runner import load_module

        folder = os.path.join(EXERCISES, "03-drift", "data")
        make = load_module(os.path.join(folder, "make.py"), "make_drift")
        days, _ = make.build()
        snapshots = os.path.join(folder, "snapshots")
        names = sorted(os.listdir(snapshots))
        self.assertEqual(len(names), len(days))
        for index, rows in enumerate(days, start=1):
            with open(os.path.join(snapshots, "day-%02d.csv" % index), newline="", encoding="utf-8") as fh:
                committed = list(csv.DictReader(fh))
            self.assertEqual(committed, [{key: str(value) for key, value in row.items()} for row in rows])

    def test_04_runbook(self):
        from range.runner import load_module

        folder = os.path.join(EXERCISES, "04-runbook", "data")
        make = load_module(os.path.join(folder, "make.py"), "make_runbook")
        rows, _ = make.build()
        with open(os.path.join(folder, "orders.csv"), newline="", encoding="utf-8") as fh:
            committed = list(csv.DictReader(fh))
        self.assertEqual(committed, [{key: str(value) for key, value in row.items()} for row in rows])

    def test_05_demo(self):
        from range.runner import load_module

        folder = os.path.join(EXERCISES, "05-demo", "data")
        make = load_module(os.path.join(folder, "make.py"), "make_demo")
        cases, _ = make.build()
        written = os.path.join(folder, "cases")
        names = sorted(os.listdir(written))
        self.assertEqual(len(names), len(cases))
        for case in cases:
            with open(os.path.join(written, "%s.json" % case["id"]), encoding="utf-8") as fh:
                self.assertEqual(json.load(fh), case)


    def test_06_mcp(self):
        from range.runner import load_module

        folder = os.path.join(EXERCISES, "06-mcp", "data")
        make = load_module(os.path.join(folder, "make.py"), "make_mcp")
        store, tokens = make.build()
        with open(os.path.join(folder, "store.json"), encoding="utf-8") as fh:
            self.assertEqual(json.load(fh), store)
        with open(os.path.join(folder, "tokens.json"), encoding="utf-8") as fh:
            self.assertEqual(json.load(fh), tokens)


class RefereesCanFail(unittest.TestCase):
    """A referee that cannot fail is decoration. Each mutation is a small, real
    mistake in the reference, and the check that should notice it is named."""

    MUTATIONS = [
        ("01-handover", "reference.py", 'unicodedata.normalize("NFC", raw_name).strip()', "raw_name.strip()", "names"),
        ("02-eval", "reference.py", "z=1.96", "z=1.0", "interval"),
        ("03-drift", "reference.py", "FACTOR = 10", "FACTOR = 1000", "unit"),
        ("04-runbook", "reference/run.sh", 'exec python3 "$here/pipeline.py" "$@"', 'python3 pipeline.py "$@"', "path_independent"),
        ("05-demo", "reference/demo.py", "for case_id, results in failing:", "for case_id, results in passing:", "failure_first"),
        ("06-mcp", "reference/server.py", 'if name in WRITE_TOOLS and role != "recruiter":', "if False:", "role_permission"),
    ]

    def test_each_mutation_is_caught(self):
        for exercise_id, filename, old, new, check_id in self.MUTATIONS:
            with self.subTest(exercise=exercise_id, check=check_id):
                exercise = [e for e in spec.discover(EXERCISES) if e.id == exercise_id][0]
                source = exercise.solution("reference")
                work = tempfile.mkdtemp()
                try:
                    if os.path.isdir(source):
                        target = os.path.join(work, "reference")
                        shutil.copytree(source, target)
                        path = os.path.join(target, os.path.basename(filename))
                    else:
                        target = None
                        path = os.path.join(work, "mutated.py")
                        shutil.copyfile(source, path)
                    with open(path, encoding="utf-8") as fh:
                        text = fh.read()
                    self.assertIn(old, text, "the mutation no longer applies to %s" % exercise_id)
                    with open(path, "w", encoding="utf-8") as fh:
                        fh.write(text.replace(old, new))
                    outcomes, _ = runner.run(exercise, target or path)
                finally:
                    shutil.rmtree(work, ignore_errors=True)
                failed = {outcome.check_id for outcome in outcomes if not outcome.ok}
                self.assertIn(check_id, failed, "the mutation was not caught by %s" % check_id)


if __name__ == "__main__":
    unittest.main()
