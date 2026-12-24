# The eval

**The failure mode.** A classifier that looks like it works. The labelled sample
has duplicate groups, and 82 of those groups sit on both sides of the tune/test
split, so a careless test set is full of items the tune set already saw. One
queue exists only in tune, so a per-class table can print 0.0 for a queue
nobody measured. And 48 usable test items support a point estimate of 0.83 with
an interval whose lower bound is below the customer's 0.80 bar, which is the
whole answer.

**What a good answer does.** Removes the leak and says how many groups spanned.
Excludes the three disputed labels and counts them. Measures on what is left.
Reports the interval, not the point. Reports the untested queue as untested.
Concludes "do not ship" and names both reasons: the bound and the coverage.

**What the naive solution does.** Every count right. Correct dedupe, correct
exclusion, correct accuracy, and then a normal approximation instead of a
Wilson interval, 0.0 for the queue with no items, and "ship" because 0.83 is
above 0.80. It fails four of the seven checks and passes the three that are
arithmetic. That is the point: the arithmetic was never the problem.

**What the referee checks.** The dedupe and the leak count, the exclusion count,
the exact test set (by id, so a different split fails even if the size matches),
accuracy against an independent count, the Wilson bounds against an independent
computation, per-queue numbers including the null for the untested queue, and
whether the verdict follows from the interval and the coverage.
