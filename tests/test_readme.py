"""The README's numbers are recomputed from the repo, and the test fails if they
disagree. A page that cannot drift is a page somebody can cite."""

from __future__ import annotations

import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from range import runner, spec  # noqa: E402

EXERCISES = os.path.join(ROOT, "exercises")
README = os.path.join(ROOT, "README.md")
BLOCK = re.compile(r"<!-- range:numbers -->(.*?)<!-- /range:numbers -->", re.S)
ROW = re.compile(r"^\|\s*0\d\s*\|.*\|\s*(\d+)\s*\|\s*$")


def measure():
    exercises = spec.discover(EXERCISES)
    checks = 0
    naive_fails = 0
    per_exercise = {}
    for exercise in exercises:
        reference, _ = runner.run(exercise, exercise.solution("reference"))
        naive, _ = runner.run(exercise, exercise.solution("naive"))
        checks += len(reference)
        naive_fails += sum(1 for outcome in naive if not outcome.ok)
        per_exercise[exercise.id] = len(reference)
    return len(exercises), checks, naive_fails, per_exercise


class ReadmeNumbers(unittest.TestCase):
    def setUp(self):
        with open(README, encoding="utf-8") as fh:
            self.text = fh.read()

    def test_totals_match_the_repo(self):
        match = BLOCK.search(self.text)
        self.assertIsNotNone(match, "README has no range:numbers block")
        rows = [line for line in match.group(1).strip().splitlines() if line.strip().startswith("|")]
        self.assertGreaterEqual(len(rows), 3, "the numbers block needs a header, a rule and one row")
        cells = [cell.strip() for cell in rows[-1].strip("|").split("|")]
        got = tuple(int(cell) for cell in cells)
        expected = measure()[:3]
        self.assertEqual(got, expected, "the README numbers and the repo disagree")

    def test_per_exercise_check_counts_match(self):
        expected = {key.split("-")[0]: value for key, value in measure()[3].items()}
        found = {}
        for line in self.text.splitlines():
            match = ROW.match(line.strip())
            if match:
                cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
                found[cells[0]] = int(match.group(1))
        self.assertEqual(found, expected, "the per-exercise table disagrees with the repo")



class NewCommand(unittest.TestCase):
    """The README says what `range new` prints. The command's own output is the
    fact, so the page is compared to it rather than to a memory of it."""

    NUMBERS = {
        "one": 1,
        "two": 2,
        "three": 3,
        "four": 4,
        "five": 5,
        "six": 6,
        "seven": 7,
        "eight": 8,
        "nine": 9,
        "ten": 10,
    }

    def printed(self):
        import contextlib
        import io
        import tempfile

        from range import cli

        original = cli.EXERCISES
        buffer = io.StringIO()
        try:
            with tempfile.TemporaryDirectory() as folder:
                cli.EXERCISES = folder
                with contextlib.redirect_stdout(buffer):
                    cli.main(["new", "99-probe"])
        finally:
            cli.EXERCISES = original
        for line in buffer.getvalue().splitlines():
            if line.startswith("next:"):
                names = line.split(":", 1)[1]
                return [part.strip() for part in names.replace(" and ", ", ").split(",") if part.strip()]
        raise AssertionError("range new printed no next: line:\n%s" % buffer.getvalue())

    def documented(self):
        with open(README, encoding="utf-8") as fh:
            text = fh.read()
        match = re.search(r"the (\w+) files it still needs:(.+?)\n\n", text, re.S)
        self.assertIsNotNone(match, "the README no longer says what range new prints")
        return match.group(1), re.findall(r"`([^`]+)`", match.group(2))

    def test_readme_count_matches_what_new_prints(self):
        word, _ = self.documented()
        self.assertEqual(
            self.NUMBERS.get(word),
            len(self.printed()),
            "the README says %r files, and range new prints %d" % (word, len(self.printed())),
        )

    def test_readme_list_matches_what_new_prints(self):
        _, names = self.documented()

        def shape(items):
            # The scaffold is run with one id and the README names another, so the
            # id segment is compared as a shape rather than as a string.
            return [re.sub(r"solutions/[^/`]+/", "solutions/<id>/", item) for item in items]

        self.assertEqual(
            shape(names), shape(self.printed()), "the README's file list is not what range new prints"
        )


if __name__ == "__main__":
    unittest.main()
