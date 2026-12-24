# The silent change

**The failure mode.** Two failures wearing one coat. The monitor that compares
column names catches the rename on day 9 and misses the real damage, which is
that `amount_paise` kept its name and its type while its values fell by a factor
of a hundred. The monitor that flags any difference catches the rename, the new
optional column on day 4 and the announced status value on day 11, and gets
muted by the customer in week two, so nobody reads it on the day it matters.

**What a good answer does.** Compares each day to the one before it on three
axes: the columns that leave, the enum values that appear without being
announced, and the numeric columns whose median moves by a factor of ten or
more. Records the two allowed changes as accepted with a reason, so the report
distinguishes "I looked and it is fine" from "I did not look".

**What the naive solution does.** Diffs the column list. It catches the rename,
flags the optional column, and reports nothing about the unit. It passes the
rename check and fails the other five, including the two false alarms.

**What the referee checks.** Exactly one flagged day, both names of the rename,
the unit column and its factor, no flag on the optional column, no flag on the
announced enum value, and every other day reported clean.
