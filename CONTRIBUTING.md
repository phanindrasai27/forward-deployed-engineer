# Contributing

This repo is a set of drills, and a range gets better the way a real one does:
somebody who has met a failure adds the drill for it. The cheapest contribution
is one check. The one that matters most is an exercise in a domain the six do
not cover yet.

Everything here is checked by one command, so a contribution is done when that
command is green and the numbers on the front page still match the repo.

**Where to start.** The six exercises are drills from the job itself: take over a
messy handover, grade an eval run, catch a schema drift before the customer does,
write a runbook somebody else can run at 3am, demo a broken build without lying
about it, and hold a protocol contract when the client retries. Each one is a
brief, a data set, a referee that scores the artefact rather than the code, a
reference solution that passes every check and a naive one that fails exactly the
failures the exercise is about. They are drills, not tutorials: you get the brief
and the checks, and the work is the thing in between.

Three ways in, cheapest first. Add one check to an exercise that already exists,
which is an evening and has a walkthrough in
[docs/adding-a-check.md](docs/adding-a-check.md). Write a seventh exercise in a
domain the six do not cover, which is a day and starts from
[docs/domains.md](docs/domains.md). Or take a second solution, a translation or a
change to the scorer, which is an hour to a day. The issues labelled
[`good first issue`](https://github.com/phanindrasai27/forward-deployed-engineer/labels/good%20first%20issue)
are the ones with no thinking left to do about scope, and `kind:` and `size:` on
each say what it is and how long it should take.

**Every ask gets an answer, and nothing here has to be assigned before you
start.** An issue that is picked up carries `needs: owner`, so you can see whose
hands it is in, and you can open the pull request on any issue that does not. If
an ask sits with no reply for two days, that is a miss on my side rather than a
sign to give up: comment again and it goes to the top of the list.

## The bar

**The reference solution passes every check, the naive solution fails exactly
the checks the manifest declares, and `python3 -m range verify` stays green.**

If your exercise cannot express its failure mode as checks that a plausible
solution fails and a careful one passes, it is a blog post, not an exercise.

## Five ways to add to it

| contribution | what it is | how long | start at |
| ------------ | ---------- | -------- | -------- |
| a check on an existing exercise | one more question the referee asks about the artefacts | 30 to 90 minutes | [docs/adding-a-check.md](docs/adding-a-check.md) |
| an exercise in a domain the six cover | a seventh drill next to handover, eval, drift, runbook, demo or MCP | a day | `python3 -m range new 07-your-idea` |
| an exercise in a new domain | the same, with a published workflow and a brief you wrote | a day and a brief | [docs/domains.md](docs/domains.md) |
| a broken exercise | a check that passes when it should fail, with the reproduction | an hour | the "check that passes when it should not" issue template |
| a second solution, a translation, a change to the scorer | see below | an hour to a day | open an issue first for anything in `range/` |

## Run it

```sh
git clone https://github.com/phanindrasai27/forward-deployed-engineer
cd forward-deployed-engineer
python3 -m range verify                    # every exercise, reference and naive
python3 -m unittest discover -s tests -v   # the engine, the data, the README
```

No dependencies. Python 3.9 or newer. Nothing here touches the network, the
clock or the machine it runs on.

A few commands do the rest of the work:

```sh
python3 -m range list                  # the exercises, in order
python3 -m range show 03-drift         # one brief and the checks it is scored on
python3 -m range check 03-drift --solution path/to/yours.py
python3 -m range prove 03-drift        # one exercise: reference, naive, manifest
```

`prove` is the one to run while you write. It prints every check against the
reference and against the naive solution, marks the ones the manifest declares
as naive failures, and exits non-zero if the two lists disagree. That is the bar
in one screen, for one exercise, in under a second.

## Add a check

The full walkthrough, with the real output, is
[docs/adding-a-check.md](docs/adding-a-check.md). The short version:

1. Read the exercise's `exercise.json` brief and its `NOTES.md`. The brief is
   what the solution was asked for; a check may only ask about something the
   brief or the data states.
2. Write a function in `referee.py` that takes `ctx` and returns
   `(passed, detail)`. Use `range.checks`: `eq`, `close`, `true`, `file_present`.
   The detail names the difference, always.
3. Add it to `checks()` with a one-line description a stranger can read.
4. Run `python3 -m range prove <id>` and decide what the naive solution does
   with your check:
   - **the naive fails it**: add the check id to `naive_fails` in
     `exercise.json`, in the same commit. The check is now part of the claim.
   - **the naive passes it**: leave the manifest alone. That is normal and
     useful. Most new checks catch a different wrong answer than the naive
     solution's, and they still make the exercise harder to pass by accident.
5. Run `python3 -m range verify` and the tests. When the totals move,
   `tests/test_readme.py` fails and names the block in the README that has to
   change: the per-exercise row, and the totals under the table.
6. If your check is the only thing that notices a plausible mistake, add that
   mistake to `MUTATIONS` in `tests/test_engine.py`. The mutation test breaks the
   reference in a small, real way and asserts the named check notices.

## Rules a referee has to keep

1. **Ground truth is recorded, not recomputed by the solution.** If `truth()`
   re-derives the answer with the same logic the reference uses, agreement
   proves nothing.
2. **Every check names its difference.** `expected 36, got 38`, not `failed`.
3. **No check depends on wall-clock time, network, or the machine it runs on.**
   A referee that is flaky teaches people to re-run instead of to read.
4. **False alarms count as failures.** If your exercise has a monitor, a checker
   or a verdict, at least one check must fail when it cries wolf. That is what
   `03-drift` and `02-eval` are for.
5. **The brief is the exercise.** If a rule matters, it is in the brief or in the
   data. Nothing load-bearing lives only in the reference solution.
6. **A check scores the artefact, not the implementation.** Two solutions that
   produce the same correct output must both pass.

## Write an exercise

```sh
python3 -m range new 07-your-idea
```

That writes the directory and a manifest with placeholder values. Fill in six
things:

| file | what it is |
| ---- | ---------- |
| `exercise.json` | the id, the failure mode in one line, the customer's brief, the interface, and the exact list of checks the naive solution fails |
| `data/make.py` | builds the data and **records the ground truth as it injects each defect**. Run it to write the committed files. |
| `referee.py` | `truth(data_dir)` and `checks()`. Each check returns `(passed, detail)`, and the detail names the difference. |
| `solutions/<id>/reference.py` (or a directory) | a solution written as if the truth did not exist. It must not import `make.py`. It lives outside the exercise directory, so the directory a candidate is handed does not contain the answer. |
| `solutions/<id>/naive.py` (or a directory) | the plausible twenty-minute attempt, not a straw man. It should pass the checks that are arithmetic and fail the ones that are judgement. |
| `NOTES.md` | four short sections: the failure mode, what a good answer does, what the naive solution does, what the referee checks. No marketing. |

Then register it. Two places, and the suite fails if you miss either:

- `tests/test_engine.py`, `MUTATIONS`: one small, real mistake in your
  reference, and the check that must notice it. A referee nobody has tried to
  fool is decoration, and the suite fails when an exercise has no mutation.
- `README.md`: the row in the table of exercises, and the totals block. The
  README test recomputes both from the repo.

The committed data needs no registration: `DataMatchesItsGenerator` rebuilds
every exercise's `data/make.py` in a temporary copy and fails unless the files
it writes are byte for byte the files in the repo.

Name the exercise with a number and a domain, the way the six are named
(`07-billing`, `08-provisioning`). The number is the reading order, not a rank.

## Break an exercise

The contribution this repo has a slot for and most repos do not: a check that
passes when it should fail.

If you can write a solution that is wrong in a way a customer would care about
and still passes every check, that is a bug in the exercise. Open the "check
that passes when it should not" issue with:

- the wrong solution, as a patch against the reference or a file in the issue
- the command you ran and its output
- which check should have caught it, and what it should have said
- what a correct solution does differently

We fix the check, or the brief if the rule was never stated, and the commit
names the report. This is the contribution that keeps the numbers on the front
page worth citing.

## A second solution

Put it at `solutions/<id>/alternatives/<name>.py`, or a directory if the
exercise's interface is a directory, next to `solutions/<id>/reference`. It must
pass every check, and the test suite proves it does.

The point is independence: a second solution that reaches the same artefacts by
a different design is the evidence that the referee scores the output and not
one implementation. Copying the reference and renaming the variables proves
nothing and will be sent back.

## A translation

`README.<lang>.md`, prose only. Do not copy the numbers block: the numbers are
recomputed from the repo, and a translated copy would drift the first time a
check is added. Link to the English page for the table instead. Docs pages
translate the same way, under `docs/<lang>/`.

## Tooling

Changes to `range/` are welcome when they shorten the loop: `check`, `prove`,
`verify`, `new`, `show`. Keep the output plain text, keep the standard library
as the only dependency, keep Python 3.9 working, and add a test for the new
behaviour in `tests/test_engine.py`. A change that makes a contributor's first
hour shorter is worth more than one that makes the output prettier.

## What a review looks like

- the bar, run by us on your branch
- whether each new check names a difference a person can act on
- whether the brief would let a stranger reproduce the failure without asking
- whether the README's numbers moved with the code
- one exercise per commit, and a message that says what changed and why

## What we will not merge

- a check that depends on the machine, the clock or the network
- a solution that reads the ground truth from `data/make.py`
- a new dependency, or a build step
- an exercise whose failure mode cannot be stated as checks that a plausible
  solution fails
- a check that only fails because of how the reference happens to be written

## Licence

By contributing you agree that your work is released under the MIT licence in
[LICENSE](LICENSE).

This repo is one of a family of drills. [contributing.md](https://github.com/phanindrasai27/evidence/blob/main/contributing.md)
lists the open asks across all of them; nothing here needs it to get started.

Maintainers: [docs/maintaining.md](docs/maintaining.md) has the publishing rule
that stops one lane from reverting another's commits, and the release checklist.
