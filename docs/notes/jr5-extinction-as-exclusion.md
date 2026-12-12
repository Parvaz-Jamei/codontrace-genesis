# Note: extinction before T as an exclusion, not as an automatic fail

Recorded 2026-11-29 00:02 UTC+3 (Asia/Amman). Written after the rule was
set and after the disclosure correction of the same date, to record why
extinction before the horizon is treated as an exclusion that counts
toward the existing cap, rather than as an automatic cell failure.

The registered E1 cell rule already had an exclusion cap (20% of the
cell) for early fixation. Extinction before T is a missing fit input,
not a measured w. Counting it toward that same cap leaves the bounds,
the estimator and the cap itself unchanged. Automatic failure on any
extinction would have been a new decision rule, not an application of
the cap already written down.

The choice does not move this realised-w pilot's outcome: none of the
40 populations were extinct, and dropping the most favourable values
up to the cap still fails the interval test. The same rule is used
wherever `_evaluate_cell` is called with `extinct_generation` set,
including later E1 calibration cells, so a pilot-only exception is
not introduced.
