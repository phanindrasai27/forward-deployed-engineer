# The MCP server

**The failure mode.** Everything a demo exercises and nothing a deployment does.
The server answers `initialize`, lists four tools and submits a candidate on the
happy path. Then the client times out and retries, and the candidate is
submitted twice, which at this company is the step where an agency can lose its
fee. A read-only integration token is allowed to submit. A candidate who was
never shortlisted goes out to the client. None of it shows up in the demo,
because the demo has no retry, one token, and a candidate who is on the list.

**What a good answer does.** Resolves the token to a role before it reads the
arguments, refuses an unknown or missing token before anything is written, and
makes `submit_candidate` idempotent on `request_id` so a retry returns the
submission that already exists. It writes the submission, one activity entry and
the job stage in a way that leaves the rest of the customer's records alone.

**What the naive solution does.** The same four tools, no auth check, no
idempotency, no shortlist rule. It passes the handshake and the end-state check
after a single submit, and fails the four checks that only fire when something
goes wrong.

**What the referee checks.** The handshake and the tool schemas, plus that the
handshake writes nothing; that a missing or unknown token is refused with the
store untouched; that a viewer can read and cannot submit; that a retry is one
submission and one activity entry; that after a submit the job reads submitted
and no other candidate record changed; and that a candidate off the shortlist is
refused with the reason named.

**Why this is the one that maps to the job.** The published workflow of the
company this is aimed at ends in a submission record, and that is the step a
buyer can check afterwards. An instrument that scores the transcript cannot tell
whether the candidate went out once or twice. This exercise scores the store.
