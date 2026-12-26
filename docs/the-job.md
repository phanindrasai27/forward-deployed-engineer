# The job this range trains for

A forward-deployed engineer takes something that works in a demo and makes it
work inside a customer's environment, on their data, under their security
review, for an operator who did not write it. The engineering is real and the
hard part is not the engineering: it is that everything you depend on belongs to
someone else and can change without telling you.

This page is the map the exercises hang on. Every stage below names the failure
that stage produces and the exercise that drills it. The exercises are the
useful part; this page is just the reason they are the six they are.

## A week, in seven stages

**1. Discovery.** Two days of conversations that decide whether the next two
months are possible. What decision does the customer make today, with what
information, and how long does it take them? If nobody can answer that, there is
no deployment to do, only a prototype to admire. The failure here is building
the thing you know how to build instead of the thing the decision needs.

**2. Data access.** The export arrives, or a sample of it does. This is where
most timelines die: the schema in the deck is not the schema in the warehouse,
the "customer id" is three columns, and a third of the rows are missing the one
field the model needs. **Exercise 01.** The skill is not cleaning data. It is
refusing the rows you cannot clean, counting what you saw, and telling the
customer what to fix at the source so the next export is better.

**3. Build, then expose.** The part that is engineering as usual, with one
difference: it has to run inside their network, against their identity provider,
with their logging and their approval for every dependency. Then it becomes
tools an agent can call, and the boundaries stop being theoretical: a retry that
submits the same record twice, a token that was only meant to read, a row that
was never meant to leave. **Exercise 06.** The skill is resolving the caller's
role before the arguments, and making every write idempotent on a request id,
because the client retries and the customer's records are what you are being
trusted with.

**4. Eval.** The customer will ask whether it works. "It looked good in the
meeting" is not an answer, and neither is 94% on a test set that shares rows
with the tuning set. **Exercise 02.** The skill is a test set that contains
nothing the tuning set saw, an interval that says how little 48 items can prove,
and the honesty to report a queue you never tested as untested rather than 0.0.

**5. Deploy, then watch.** Something upstream will change. A column will be
renamed, a unit will move, a status will gain a value. The schema will look
identical while the numbers are wrong by a factor of a hundred. **Exercise 03.**
The skill is a check that catches the change without crying wolf on the changes
that are allowed, because a monitor that flags everything is a monitor nobody
reads.

**6. Handover.** You leave, or you move to the next account, and someone else
runs it at 2am. **Exercise 04.** The skill is a runbook whose first command has
been executed, a pipeline that works from any directory, a re-run that does not
double the totals, and an error message that names the file and the field
instead of raising a traceback.

**7. Expansion.** The account grows or it does not. Either way the artefact that
decides it is the demo: ten minutes, one command, a real failure shown before
the green lines, and numbers that were computed rather than typed. **Exercise
05.** A demo that cannot be re-run on the customer's data is a screenshot.

## What you leave behind

Six artefacts, and each one is a deliverable in its own right:

- a **scope note** that says what decision this supports and what it does not
- an **eval report** with the split, the exclusions, the interval and the verdict
- a **drift report** that separates "I looked and it is fine" from "I did not look"
- a **runbook** an operator can follow without you
- a **tool surface** with the permissions written down: who may read, who may
  write, and what a retry does
- a **demo** that runs on their data in one command

## The first hour on a new account

Ten questions, in this order, because each one can cancel the ones after it:

1. What decision does this change, and who makes it?
2. What do they do today instead, and what does that cost them?
3. Where does the data live, who owns it, and how does it get to me?
4. What does a correct answer look like, and who can label ten examples?
5. What happens if the system is wrong: who notices, and how quickly?
6. Who operates this when I am not here?
7. What is the security review, and what does it forbid?
8. What is the smallest thing that would be worth deploying?
9. What would make this project a failure in three months?
10. Who else inside the customer wants this to fail?

If questions 1, 4 and 6 have no answer, the rest are decoration.

## What it is not

Forward-deployed work is often templated: the same integration, the same
dashboard, the same three customer-specific rules, deployed again at the next
account. That is not a criticism of the role, it is what makes it a business.
The craft is in the last mile, which is the part that cannot be templated: the
data that does not match the schema, the eval that has to survive a review, the
handover nobody planned for.

It is also a good place to see many systems quickly, and a common route into
product or core engineering work, because you spend your days watching where a
product's assumptions meet a customer's reality. It is not a substitute for
depth in one of those, and it does not become one on its own.

## Practising it

The failures above are cheap to rehearse and expensive to meet for the first
time in front of a customer. That is the whole argument for this repo:
`python3 -m range verify` runs all six in about a second, offline, with no model
and no key, and tells you which one you have not done.
