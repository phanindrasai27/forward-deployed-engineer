# Maintaining this repo

For whoever is merging and publishing. Nothing here is needed to contribute.

## Publishing without reverting somebody else

If you push through a route that rebuilds the tree from a local copy, such as the
GitHub contents or git data API, check the remote head before you push and abort
unless your base is that head. A whole-tree publish from a clone that is behind
reverts every commit that landed since the clone, and the commit that does it
looks normal: correct message, correct author, green checks. `range verify` will
not catch it, because the tree it reverts to was itself verified. The only
symptom is somebody else's work disappearing, and by then it is in the history.

Compare the tree of your base commit to the tree of the remote head rather than
comparing shas: a commit published through the API gets a different sha from the
same commit made locally, so a sha comparison aborts on your own last push.

## Before a merge

- `python3 -m range verify` green, and the README's numbers block moved with the
  code if the change added or removed a check
- `python3 -m unittest discover -s tests` green, including the mutation that
  names each new check
- a new check has a mutation in `tests/test_engine.py` that turns the reference
  into the hole it is meant to catch, and the mutation test names it
- the exercise's `naive_fails` list matches what the naive solution actually
  fails, because `verify` compares the two sets and fails on any difference

## Answering an ask

Every issue gets an answer. Picking one up means applying `needs: owner`, which
is how a reader knows whose hands it is in, and which is the only claim the label
makes. An ask that sits with no reply for two days is a miss here, not a verdict
on the ask: when it is commented on again, answer it first.
