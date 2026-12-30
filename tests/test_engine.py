"""The engine's own tests: the exercises load, the data matches its generator,
and every referee can fail on a solution that is nearly right."""

from __future__ import annotations

import os
import shutil
import subprocess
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

    def test_every_exercise_has_a_mutation(self):
        """A referee nobody has tried to fool is decoration, so every exercise
        carries at least one small, real mistake it has to notice."""
        covered = {entry[0] for entry in RefereesCanFail.MUTATIONS}
        missing = [exercise.id for exercise in spec.discover(EXERCISES) if exercise.id not in covered]
        self.assertEqual(missing, [], "these exercises have no mutation in RefereesCanFail.MUTATIONS")


class DataMatchesItsGenerator(unittest.TestCase):
    """Every exercise's committed data is exactly what `python3 data/make.py`
    writes, so the truth cannot drift from the code that explains it. A new
    exercise is covered without registering anything."""

    def test_every_exercise_rebuilds_to_its_committed_data(self):
        for exercise in spec.discover(EXERCISES):
            with self.subTest(exercise=exercise.id):
                work = tempfile.mkdtemp()
                try:
                    copy = os.path.join(work, exercise.id)
                    shutil.copytree(exercise.root, copy, ignore=shutil.ignore_patterns("__pycache__"))
                    generator = os.path.join(copy, "data", "make.py")
                    self.assertTrue(os.path.exists(generator), "no data/make.py")
                    proc = subprocess.run(
                        [sys.executable, generator], cwd=copy, capture_output=True, text=True, timeout=120
                    )
                    self.assertEqual(
                        proc.returncode,
                        0,
                        "data/make.py exited %d: %s" % (proc.returncode, (proc.stderr or "").strip()[:500]),
                    )
                    built = self._tree(os.path.join(copy, "data"))
                    committed = self._tree(os.path.join(exercise.root, "data"))
                    self.assertEqual(
                        sorted(built), sorted(committed), "the generator writes a different set of files"
                    )
                    for name in sorted(committed):
                        self.assertEqual(built[name], committed[name], "%s is not what data/make.py writes" % name)
                finally:
                    shutil.rmtree(work, ignore_errors=True)

    @staticmethod
    def _tree(folder):
        found = {}
        for root, _, names in os.walk(folder):
            for name in names:
                if name.endswith(".pyc"):
                    continue
                path = os.path.join(root, name)
                with open(path, "rb") as fh:
                    found[os.path.relpath(path, folder)] = fh.read()
        return found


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
        (
            "03-drift",
            "reference.py",
            'accepted.append("optional column added: %s" % column)',
            'accepted.append("looked at, fine")',
            "accepted_reasons",
        ),
        (
            "06-mcp",
            "reference/server.py",
            'if existing["request_id"] == request_id:',
            'if existing["job_id"] == job_id and existing["candidate_id"] == candidate_id:',
            "distinct_requests",
        ),
        (
            "06-mcp",
            "reference/server.py",
            'print(json.dumps({"jsonrpc": "2.0", "id": identifier, "result": result}), flush=True)',
            'print(json.dumps({"jsonrpc": "2.0", "id": 1, "result": result}), flush=True)',
            "handshake",
        ),
        (
            "04-runbook",
            "reference/RUNBOOK.md",
            "bash run.sh /srv/orders/in /srv/orders/out",
            "bash missing.sh /srv/orders/in /srv/orders/out",
            "runbook_runs",
        ),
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


class AlternativesPass(unittest.TestCase):
    """A second solution with a different design is the evidence that a referee
    scores the artefact and not one implementation. Anything under
    solutions/<id>/alternatives/ has to pass every check, and a directory there
    that holds nothing is a failure rather than a green tick.

    No exercise has one yet: the first is issue #9. Until then this test skips,
    because a slot with nothing in it proves nothing, and a pass would say it
    did."""

    def test_alternatives_pass_every_check(self):
        checked = 0
        for exercise in spec.discover(EXERCISES):
            folder = os.path.join(os.path.dirname(exercise.solution("reference")), "alternatives")
            if not os.path.isdir(folder):
                continue
            names = [name for name in sorted(os.listdir(folder)) if not name.startswith(".")]
            self.assertTrue(
                names,
                "%s/alternatives exists and holds no solution, so it asserts nothing" % exercise.id,
            )
            for name in names:
                checked += 1
                with self.subTest(exercise=exercise.id, alternative=name):
                    outcomes, _ = runner.run(exercise, os.path.join(folder, name))
                    failed = ["%s (%s)" % (out.check_id, out.detail) for out in outcomes if not out.ok]
                    self.assertEqual(failed, [], "the alternative fails checks the reference passes")
        if not checked:
            self.skipTest("no solution under alternatives/ yet; the first is issue #9")


class Translations(unittest.TestCase):
    """The numbers on the front page are recomputed from the repo. A translated
    copy of that table cannot be, so translations link to it instead."""

    def test_translations_do_not_carry_the_numbers(self):
        for name in sorted(os.listdir(ROOT)):
            if not name.startswith("README.") or name == "README.md" or not name.endswith(".md"):
                continue
            with self.subTest(page=name):
                with open(os.path.join(ROOT, name), encoding="utf-8") as fh:
                    text = fh.read()
                self.assertNotIn("range:numbers", text, "%s copies the numbers block, which cannot be checked" % name)



class SolutionShape(unittest.TestCase):
    """A solution with the wrong shape gets one line that says so. Issue #11."""

    def test_a_function_named_run_is_explained(self):
        import contextlib
        import io

        from range import cli, spec

        exercise = spec.discover(EXERCISES)[0]
        work = tempfile.mkdtemp()
        try:
            path = os.path.join(work, "mine.py")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write("def run(data_dir, work_dir):\n    return None\n")
            buffer = io.StringIO()
            with contextlib.redirect_stdout(buffer):
                code = cli.main(["check", exercise.id, "--solution", path])
        finally:
            shutil.rmtree(work, ignore_errors=True)
        output = buffer.getvalue()
        self.assertEqual(code, 2, "a wrong shape is a usage error, not a failed check")
        self.assertNotIn("Traceback", output)
        self.assertIn("solve", output)
        self.assertLessEqual(len(output.strip().splitlines()), 2, "the message is longer than two lines")

    def test_both_shapes_say_what_they_take(self):
        import contextlib
        import io

        from range import cli, spec

        work = tempfile.mkdtemp()
        try:
            given_dir = os.path.join(work, "a-directory")
            given_file = os.path.join(work, "a-file.py")
            os.makedirs(given_dir)
            with open(given_file, "w", encoding="utf-8") as fh:
                fh.write("def solve(data_dir, work_dir):" + chr(10) + "    return None" + chr(10))
            cases = [
                (given_dir, "01-handover", "is a directory, and this exercise takes a file"),
                (given_file, "06-mcp", "is not a directory, and this exercise takes one"),
            ]
            for given, exercise_id, expected in cases:
                buffer = io.StringIO()
                with contextlib.redirect_stdout(buffer):
                    code = cli.main(["check", exercise_id, "--solution", given])
                output = buffer.getvalue()
                self.assertEqual(code, 2, "%s: %s" % (exercise_id, output))
                self.assertNotIn("Traceback", output, "%s: %s" % (exercise_id, output))
                self.assertIn(expected, output, "%s: %s" % (exercise_id, output))
                self.assertLessEqual(len(output.strip().splitlines()), 2)
        finally:
            shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
