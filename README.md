# A practice range for forward-deployed engineering

Six exercises drawn from the ways a deployment actually fails: the customer's
data, the eval, the silent upstream change, the handover, the MCP server that
writes to their records, and the demo. Each one ships messy data with ground
truth, a referee that scores your implementation offline in seconds, a reference
solution that passes, and a naive solution that fails a declared set of checks.

**Checkable is the point.** A repo you cannot verify is a repo you star and
forget, so everything below is re-proved by one command.

```sh
git clone https://github.com/phanindrasai27/forward-deployed-engineer
cd forward-deployed-engineer
python3 -m range verify
```

Python 3.9 or newer. No dependencies, no network, no model, no API key. That
command runs every exercise against its reference and against its naive
solution, and fails if either drifts from what the repo claims.

The range is built to be added to as well as read: a check, an exercise, or a
broken exercise is a contribution, and [CONTRIBUTING.md](CONTRIBUTING.md) is the
whole path from clone to pull request.

<!-- range:numbers -->
| exercises | checks | checks the naive solutions fail |
| --------- | ------ | ------------------------------- |
| 6 | 42 | 30 |
<!-- /range:numbers -->

## Why this form, and not another eval tool

The primitive here is not new. Scored end-state checks on customer-shaped data
exist in research benchmark code: [tau2-bench](https://github.com/sierra-research/tau2-bench)
replays an agent's actions and compares the database against a gold state,
[CRMArena](https://github.com/SalesforceAIResearch/CRMArena) runs professional
CRM tasks against a real org, and
[SOPBench](https://aclanthology.org/2026.emnlp-main.936.pdf) scores whether an
agent followed the procedure rather than only whether it reached the outcome.
All three are benchmarks: they score an agent, and you read the number.

What none of them is, and what the eval tooling around them is not either, is a
place to practise. A benchmark tells you how a system scored. It does not tell
you which of your own habits failed, it does not run in a second with no model
and no key, and it does not ship a naive baseline that fails a declared set of
checks so you can see the difference between a plausible answer and a correct
one. That is the form this repo takes, and it is the whole reason it exists.

## The six

| # | exercise | the failure it drills | checks |
| - | -------- | --------------------- | ------ |
| 01 | handover | the customer's export has four spellings of one city, two rows nobody can resolve, and `try/except: drop` is the fastest route to a clean-looking file | 10 |
| 02 | eval | leaked test items, a queue nobody tested reported as 0.0, and a point estimate that ships what the interval cannot support | 7 |
| 03 | drift | a column keeps its name and changes its unit, so the schema check sees nothing | 7 |
| 04 | runbook | an operator runs it from another directory, twice, with a file that arrived truncated | 6 |
| 05 | demo | five green lines, typed-in totals, and no way for the customer to tell it from a demo that never looks | 5 |
| 06 | mcp | the server answers the protocol, then submits the same candidate twice on a retry and lets a read-only token submit | 7 |

## Do one now

```sh
python3 -m range show 01-handover
```

That prints the customer's brief and the checks you will be scored on. Write a
file with `def solve(data_dir, work_dir)` that produces the artefacts the brief
asks for, then:

```sh
python3 -m range check 01-handover --solution mine.py
```

You get one line per check, with the difference when it fails: `expected 36, got
38`. The first brief is a 45-minute exercise, and the loop from `show` to a
scored solution is one command.

## Why the numbers hold

Three mechanisms, all of them in the repo and all of them run by `verify` or the
test suite:

1. **The ground truth is recorded when the data is built, not recomputed by the
   solution.** Each `data/make.py` writes down what it injected as it injects it.
   The reference solution in `solutions/` is written independently and has
   never read that truth, so the two agreeing is evidence rather than a
   tautology.
2. **Each exercise declares which checks its naive solution fails**, and
   `verify` fails if the actual set differs by even one. The naive solutions are
   plausible, not straw men: `02-eval`'s passes three of seven, because it finds
   the leak and measures on the right set and then reports a normal interval,
   prints 0.0 for the queue it never tested, and ships; `04-runbook`'s passes the
   clean run; `06-mcp`'s passes the handshake and the end state after a single
   submit.
3. **Every referee is mutation-tested.** `tests/test_engine.py` breaks each
   reference in a small, real way (a normalisation dropped, a z-score changed, a
   path assumption restored) and asserts the named check notices. A referee that
   cannot fail is decoration.

The committed data is also checked against its generator, so the CSVs cannot
drift from the code that explains them, and `tests/test_readme.py` recomputes
the table above and fails if this page and the repo disagree.

## Who it is for

- **Someone moving into forward-deployed, solutions or deployment work.** You
  can run all six tonight, offline, and find out which half of the job you have
  never done.
- **A hiring manager.** One exercise is a 60-minute work sample with the rubric
  already written: hand over `exercises/01-handover/` and the check list is the
  rubric. The reference solutions live in `solutions/`, outside the directory you
  hand over, so the brief does not arrive with its answer beside it.
- **A team.** The referees are small enough to adapt into an internal readiness
  check for the parts of the job your team keeps getting wrong.

## What this is not

Not a link list, not a course, not a tutorial. There is no prose to read before
you start and no certificate at the end. The six exercises are not the whole job
either: they are the failures that are cheap to practise and expensive to meet
for the first time in front of a customer.

## The job behind the six

[docs/the-job.md](docs/the-job.md) is the map: seven stages of a deployment, the
failure each stage produces, the exercise that drills it, the six artefacts you
leave behind, and the ten questions to ask in the first hour on a new account.

## Contribute a drill

Six exercises is where this starts, not where it stops. A range gets better the
way a real one does: somebody who has met a failure adds the drill for it. Every
addition is proved by the same command that proves the six, so a contribution
does not need a maintainer's judgement to be checked, only to be read.

- **One check on an existing exercise.** The cheapest contribution, and the one
  that most often comes from someone who knows the domain. The naive solution
  fails a declared number of checks, and a good new check makes the exercise
  harder to pass by accident. [docs/adding-a-check.md](docs/adding-a-check.md)
  walks the whole path, with the real output of each command.
- **An exercise in a domain the six already cover:** data handover, eval, drift,
  runbook, demo, MCP. Follow the shape of the one next to it.
  `python3 -m range new 07-your-idea` writes the exercise manifest, and prints
  the five files it still needs: `data/make.py`, `referee.py`, `NOTES.md`,
  `solutions/07-your-idea/reference.py` and `solutions/07-your-idea/naive.py`.
- **An exercise in a new domain.** [docs/domains.md](docs/domains.md) names the
  three the range wants next, each with the published workflow it is drawn from:
  billing webhooks, identity provisioning, and support SLAs.
- **A broken exercise.** If you can make a check pass when it should fail, that
  is the report we want. The reproduction is the contribution, and the check it
  produces is worth more than ten that pass.
- **A second solution that passes every check**, a translation of this page, or
  a change to the scorer and the runner. The first two are the evidence that the
  range scores artefacts rather than one implementation, and the third is how
  the loop gets shorter.

The ask is not a queue of wishes. Open issues are the shortest path:
[good first issues](https://github.com/phanindrasai27/forward-deployed-engineer/labels/good%20first%20issue)
are the smallest asks, every open issue carries its acceptance inside it, and
the labels say what kind of work it is. The bar itself is one sentence, in
[CONTRIBUTING.md](CONTRIBUTING.md): the reference passes every check, the naive
solution fails exactly the checks the manifest declares, and
`python3 -m range verify` stays green.

## Licence

MIT. See [LICENSE](LICENSE).
