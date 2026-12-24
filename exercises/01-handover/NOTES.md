# The handover

**The failure mode.** The demo ran on tidy data. The customer's export has dates
in three shapes, salaries typed the way a human types them, four spellings of
one city, names pasted in a decomposed unicode form, and two rows that are
genuinely undecidable. The fast path is `try: parse except: drop`, which
produces a clean-looking file, a smaller row count nobody checks, and a customer
who finds out in the review meeting.

**What a good answer does.** Refuses the two undecidable rows and says why.
Counts the defect classes instead of silently fixing them, because the count is
what lets the customer fix it at the source. Keeps the row arithmetic closed:
rows in equals cleaned plus refused plus dropped duplicates.

**What the referee checks.** Ten things, each one a claim you would have to make
to the customer: the arithmetic closes, dates are ISO, salaries are whole
rupees, cities are canonical, names are composed, phones are E.164, stages are
one of five, one row per candidate with the later update surviving, the four
refusals are the right four with reasons that name the problem, and the defect
report matches the data exactly.

**Why the naive solution fails.** It parses two date shapes, drops the rest,
dedupes by email (so it merges the two different people the customer warned
about), leaves cities and stages as typed, does not compose names, and never
writes a refusal. It passes the phone check and the date check and fails the
other eight. That is the shape of a plausible twenty-minute attempt.
