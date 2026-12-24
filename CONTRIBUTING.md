# Contributing

The bar is one sentence: **the reference solution passes every check, the naive
solution fails exactly the checks the manifest declares, and
`python3 -m range verify` stays green.**

Everything else follows from that. If your exercise cannot express its failure
mode as a set of checks that a plausible solution fails and a careful one
passes, it is a blog post, not an exercise.

## Run the repo

```sh
python3 -m range verify                    # every exercise, reference and naive
python3 -m unittest discover -s tests -v   # the engine, the data, the README
```

No dependencies. Python 3.9 or newer. Nothing here touches the network.

## Add an exercise

```sh
python3 -m range new 06-your-idea
```

That writes the skeleton. Fill in five things:

| file | what it is |
| ---- | ---------- |
| `exercise.json` | the id, the failure mode in one line, the customer's brief, the interface, and the exact list of checks the naive solution fails |
| `data/make.py` | builds the data and **records the ground truth as it injects each defect**. Run it to write the committed files. |
| `referee.py` | `truth(data_dir)` and `checks()`. Each check returns `(passed, detail)`, and the detail names the difference. |
| `reference.py` (or a directory) | a solution written as if the truth did not exist. It must not import `make.py`. |
| `naive.py` (or a directory) | the plausible twenty-minute attempt, not a straw man. It should pass the checks that are arithmetic and fail the ones that are judgement. |

Then `NOTES.md`: the failure mode, what a good answer does, what the naive
solution does, and what the referee checks. Four short sections, no marketing.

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

## When you change a check

Update the exercise's `naive_fails` list in the same commit. `verify` compares
the declared set to the actual set and fails on any difference, which is the
point: the numbers in the README are the claim, and the claim is checked.

If a change moves the totals, `tests/test_readme.py` fails until the README
matches. That is also the point.
