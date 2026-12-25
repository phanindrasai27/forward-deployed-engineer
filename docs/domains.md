# Domains the range wants next

The six exercises drill six failures that show up in one kind of deployment: a
recruiting agency's export, its eval, its metrics, its runbook, its demo, and an
MCP server in front of its records. The failure is what makes an exercise worth
writing, and the failure has to be real. That means the domain needs published
rules a reader can check, the way exercise 06 ends in a submission record the
agency can audit and the README points at tau2-bench, CRMArena and SOPBench for
the shape of a scored end state.

Three domains below meet that bar. Each one names the published workflow it is
drawn from, the failure a deployment actually meets there, the artefact an
exercise would score, and the checks a first version could carry. Any of them is
a good exercise. None of them is written yet.

## 1. Billing webhooks

**The customer.** A subscription business whose finance team reconciles invoices
against the product's own record of who is paying.

**The published workflow.** Stripe's
[idempotency keys](https://docs.stripe.com/api/idempotent_requests): a retried
request with the same key returns the first response instead of performing the
operation twice. Stripe's
[webhook delivery](https://docs.stripe.com/webhooks): events are retried for up
to three days with exponential backoff, and the endpoint is expected to tolerate
a duplicate and to not assume arrival order.

**The failure.** The endpoint handles each event type once and appends. A
replayed `invoice.paid` grants a second month. An `invoice.payment_failed`
revokes access on the first attempt, before dunning has run, so a customer whose
card expired for a day loses their workspace. Two events about one subscription
arrive in the opposite order from the one they happened in, and the older one
wins because it was applied last.

**The artefact an exercise would score.** `handle(events, store)`: a function
that takes a list of webhook events and a seeded store of customers,
subscriptions and invoices, applies them, and returns the store. The referee
reads the end state, not the log line.

**Checks a first version could carry.**

- the same event id delivered three times is one grant, one invoice line, one
  ledger entry
- the same two events in either order end in the same state
- an `invoice.payment_failed` inside the retry window leaves access on, and the
  end of dunning turns it off
- an event type the handler does not know is ignored, and the rest of the batch
  still applies
- the ledger's total equals the sum of the paid invoices, so a double grant
  cannot hide

**The naive baseline.** A `dict` from event type to handler, no dedupe, access
revoked on the first failed payment. It passes the happy path and the unknown
event, and fails the replay, the order swap and the dunning window.

## 2. Identity provisioning

**The customer.** An IT team whose people are created, moved and removed in the
customer's identity provider, and whose app has to follow without a ticket.

**The published workflow.** SCIM 2.0,
[RFC 7644](https://www.rfc-editor.org/rfc/rfc7644): the `/Users` and `/Groups`
resources, `PATCH` with a filter, `DELETE`, and pagination with `startIndex` and
`count`. Okta's
[SCIM provisioning](https://developer.okta.com/docs/concepts/scim/) is the
client on the other end, including what it does when a server answers 429.

**The failure.** The app implements create and delete, treats `PATCH` as
optional, and ignores filters. A deactivated employee keeps access because the
IdP sends `PATCH {"active": false}` and the app only understands `DELETE`. A
rehire with the same address inherits the old account's groups. The audit asks
for the user list, the app returns the first page, and the auditor signs off on
100 of 2,000 people.

**The artefact an exercise would score.** A SCIM endpoint over a seeded user
store: request in, response and store out. The referee sends the sequence an IdP
sends for a join, a move and a leave, then reads the store.

**Checks a first version could carry.**

- `PATCH` with `active: false` removes access, and the second one is not an
  error
- `DELETE` twice returns 404 the second time, not 500
- a rehire with the same `userName` starts with no groups
- `GET /Users?filter=userName eq "..."` returns that one user, not the directory
- pagination with `count=2` walks the whole set without repeating or skipping
- a group push that removes a member takes the app access with it

**The naive baseline.** Create, read, delete, and a filter that is accepted and
ignored. It passes the create and the delete, and fails the patch, the rehire,
the filter and the pagination.

## 3. Support SLAs

**The customer.** A support desk with business hours in two timezones, a holiday
calendar, and a contractual first-reply target.

**The published workflow.** Zendesk's
[SLA policies](https://support.zendesk.com/hc/en-us/articles/4408829459866-Defining-SLA-policies):
targets on first reply time, next reply time, periodic updates and resolution
time. Zendesk's
[business hours and holidays](https://support.zendesk.com/hc/en-us/articles/4408842938522-Setting-your-schedule-with-business-hours-and-holidays):
the schedule the clock runs on, and what a holiday does to it.

**The failure.** The clock runs on wall time. A ticket opened at 6pm on Friday
breaches over the weekend and the report blames the agent who answered at 9am on
Monday. A reopened ticket resets the first reply target, so the metric looks
healthy on exactly the tickets that came back. A ticket waiting on the customer
counts as agent time, and the desk hires against a number that was never theirs.

**The artefact an exercise would score.** `clock(events, schedule)`: a function
that takes a ticket's history and a business-hours schedule and returns the
first-reply and resolution breach times, or the remaining time at the moment it
is asked.

**Checks a first version could carry.**

- a ticket opened Friday 6pm with a four-business-hour target breaches Monday
  noon, not Saturday
- time in `pending` does not count against the agent
- a reopen keeps the original first-reply target and starts a new resolution
  target
- the holiday in the calendar is skipped, and the target moves by exactly its
  length
- a ticket answered inside the window reports no breach, so the clock can say
  "fine" as well as "late"

**The naive baseline.** Adds hours to the open time and ignores the schedule.
It gets the weekday ticket right and fails the weekend, the pause, the reopen
and the holiday.

## What makes a domain a domain

- **Published rules.** Somebody outside this repo wrote down how the system
  behaves, and the exercise's brief can point at it. If the rules are only in
  your head, a reader cannot tell whether your check is right.
- **A customer-shaped dataset that can be generated.** `data/make.py` has to
  build it and record the truth as it injects the defects, so the data and the
  code that explains it cannot drift.
- **A failure a plausible solution has.** Not a straw man: the naive baseline
  should be what a competent person writes in twenty minutes, and it should pass
  the checks that are arithmetic.
- **Checks that name a difference.** The referee's output is read by someone who
  has never seen the exercise. `expected Monday 12:00, got Saturday 10:00` is
  the whole value.

## Proposing one

Open a "new domain" issue with the published workflow linked, the failure in two
sentences, and the artefact you would score. If the workflow is public and the
failure is one a deployment meets, the exercise is the next step, and the brief
is the hard part.
