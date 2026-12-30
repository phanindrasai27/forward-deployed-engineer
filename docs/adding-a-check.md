# Adding a check

This is the cheapest way to make the range harder, and the one most likely to
come from someone who knows a domain better than the six exercises do. It takes
about an hour, and this page is the whole path, with the real output of each
command.

The example adds one check to `03-drift`: the two changes the report accepts
have to carry different reasons, each naming what was accepted. A report that
records both as "looked at, fine" passed every check before this, which is the
hole the check closes.

**This check has since landed**, in `accepted_reasons` on the `03-drift`
referee, so the page now reads as the diff as it went in. Every step is the same
for a check you add, including the ones this page does not have to invent: the
open ones are the issues labelled `kind: check`.

## 0. What a check is

A check is a question about the artefacts a solution produced. It gets a `ctx`
with the exercise's data directory, the solution's work directory, whatever the
solution returned, and the ground truth recorded by `data/make.py`. It returns
`(passed, detail)`, and the detail names the difference.

The engine calls every check in `checks()` and prints one line per check. A
check that raises is a failure, so a broken check cannot look like a pass.

## 1. Read the brief and the checks it already has

```sh
python3 -m range show 03-drift
```

That prints the customer's brief, the interface, and the six checks the referee
runs today. Read the exercise's `NOTES.md` next: it says what a good answer does
and what the naive solution does, and your check has to be about something one
of them states.

For this example the brief says the report must record the two allowed changes
as accepted, and `NOTES.md` says the report has to distinguish "I looked and it
is fine" from "I did not look".

## 2. Write the check

Open `exercises/03-drift/referee.py`. It already has a `_report(ctx)` helper that
reads `drift_report.json` and fails with a readable message when the solution
did not write it. Add the check above `checks()`:

```python
def check_reasons(ctx):
    report = _report(ctx)
    accepted = {
        int(entry.get("day", -1)): str(entry.get("reason", "")).strip()
        for entry in report.get("accepted_days") or []
    }
    for day, text in ctx.truth["accepted"].items():
        if not accepted.get(day):
            return False, "day %d is accepted with no reason" % day
        subject = text.split(":", 1)[1].strip()
        if subject not in accepted[day]:
            return False, "day %d's reason does not name %s: %r" % (day, subject, accepted[day])
    if accepted[4].lower() == accepted[11].lower():
        return False, "day 4 and day 11 carry the same reason %r, so the report does not say what was accepted" % accepted[4]
    return True, ""
```

Three things make it a good check:

- it reads the truth (`ctx.truth["accepted"]`), not the reference's logic, so a
  solution cannot pass it by copying the reference
- every failure names the day and the reason it found
- it fails for a reason a reader can act on: "day 4's reason does not name notes"

## 3. Register it

At the bottom of the same file, add one line to `checks()`:

```python
        Check("reasons", "the two accepted changes carry different reasons, each naming what was accepted", check_reasons),
```

The description is what a stranger reads in `range show` and in every failure
table, so write it as a sentence about the artefact, not about the code.

## 4. Prove it, and watch the naive baseline

```sh
python3 -m range prove 03-drift
```

```text
check       reference  naive  manifest
-----       ---------  -----  --------
flags       pass       FAIL   naive fails this
rename      pass       pass
unit        pass       FAIL   naive fails this
additive    pass       FAIL   naive fails this
enum        pass       FAIL   naive fails this
clean_days  pass       FAIL   naive fails this
reasons     pass       FAIL

declared naive failures: additive, clean_days, enum, flags, unit
actual naive failures:   additive, clean_days, enum, flags, reasons, unit

add to naive_fails in exercise.json: reasons
```

The reference passes the new check. The naive solution fails it, so the check
now belongs to the claim the README makes, and `prove` says exactly what to do
about it. Add `"reasons"` to `naive_fails` in `exercises/03-drift/exercise.json`,
keeping the list sorted.

Run it again:

```text
declared naive failures: additive, clean_days, enum, flags, reasons, unit
actual naive failures:   additive, clean_days, enum, flags, reasons, unit

the manifest matches the naive solution
```

If the naive had passed the new check, the manifest would stay as it was and
`prove` would print `the manifest matches the naive solution` on the first run.
That is the normal case and it is not a problem: most new checks catch a wrong
answer the naive solution does not have. Leave the manifest alone and go on.

## 5. Let the README tell you what moved

```sh
python3 -m range verify
python3 -m unittest discover -s tests
```

`verify` is green, and the test suite is not:

```text
AssertionError: Tuples differ: (6, 40, 29) != (6, 41, 30) : the README numbers and the repo disagree
...
AssertionError: {'01': 10, '02': 7, '03': 6, ...} != {'01': 10, '02': 7, '03': 7, ...} : the per-exercise table disagrees with the repo
```

Two places in `README.md`:

- the `03` row of the table of exercises: `6` becomes `7`
- the totals block between `<!-- range:numbers -->` and `<!-- /range:numbers -->`:
  `6 | 40 | 29` becomes `6 | 41 | 30`

Fix both, run the tests again, and they pass. The test recomputes the numbers
from the repo, so the page cannot drift from the code. Do not edit the test.

## 6. Add the mistake your check exists to catch

`tests/test_engine.py` has a `MUTATIONS` list: each entry breaks a reference
solution in a small, real way and names the check that has to notice. For this
check, the mutation is the hole itself, a report that records both accepted
changes with the same generic reason:

```python
        (
            "03-drift",
            "solutions/03-drift/reference.py",
            'accepted.append("optional column added: %s" % column)',
            'accepted.append("looked at, fine")',
            "accepted_reasons",
        ),
```

Add it to the list, run the tests, and confirm your check is the one that
notices. A referee nobody has tried to fool is decoration.

## 7. Commit

```sh
git add exercises/03-drift README.md tests/test_engine.py
git commit -m "03-drift: a check that the accepted changes carry different reasons"
```

One exercise per commit. The message says what changed, in the imperative. In
the pull request, paste the `prove` output before and after, and say what a
wrong solution looks like that your check now catches.

## When your check is the only thing that fails

If the reference fails your check, the check is wrong about the brief, or the
reference is. Read the brief again before you change either. A check that
disagrees with the reference is usually a check that invented a rule the
customer never stated, and rule 5 in
[CONTRIBUTING.md](../CONTRIBUTING.md) is the one that decides it: if the rule
matters, it is in the brief or in the data.

## What a review will ask

- does the detail name a difference a person can act on?
- does the check read the truth, or the reference's own logic?
- is it stable across machines, with no clock and no network?
- did the manifest and the README move with it, or does `prove` still say the
  lists disagree?
