# The handover

**The failure mode.** Everything that works on the author's machine. `run.sh`
calls `python3 pipeline.py` and assumes the caller is already in the directory,
so it breaks the first time an operator runs it from anywhere else. It appends
to `summary.json`, so a re-run after a failure doubles the revenue and nobody
notices for a week. A truncated export raises a traceback, which tells an
operator nothing. And the runbook is prose that has never been executed.

**What a good answer does.** Resolves its own directory so it can be called from
anywhere. Writes to a temporary file and renames it, so a crash never leaves a
half-written summary. Turns every input problem into one line that names the
file, the field and the row. Runs the runbook's own command before shipping it,
and quotes the real message in the failure section.

**What the naive solution does.** Passes the clean run and fails the other five:
doubles on a re-run, breaks when called from another directory, raises a
traceback, and its runbook starts with a `cd` into a directory that does not
exist on the operator's machine.

**What the referee checks.** A clean run against the truth, a second run against
the same truth, a run from another directory (and that nothing lands in the
caller's directory), a truncated input (non-zero exit, no traceback, the file
named), the runbook's first command executed for real, and the runbook quoting
the failure message it will actually see.
