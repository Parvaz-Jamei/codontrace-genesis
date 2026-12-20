# HE01 v7 paired BCa replay

Python 3.12 changed float summation. A sequential reduction can put a bootstrap
mean just below the observed mean when the two would tie under accurate summation.
The protocol uses the strict fraction below the observed mean in its BCa bias
correction. With the committed v7 data, seed 20260911 and 10,000 resamples,
the two capsule controls have 5045 below and zero equal using sequential addition,
versus 5044 below and one equal using math.fsum. The lower endpoint changes
from 26.02935619064644 to 26.025154771853835. The latter matches the lock to
its stored precision. This is a replay of measurements, not a replication.

Use math.fsum consistently in BCa means and jackknife moment sums. The same
routine serves generation and audit. No tolerance, tail convention, resampling
sequence, stored evidence or level rule changed. Other datasets with near ties
can also shift relative to sequential addition. This fix does not guarantee
bitwise identity across all hardware. Percentile and studentized estimators
retain their summation paths. Nonfinite observations are rejected.

Run from the checkout with the project installed:

```bash
python -m codontrace.claimgate verify-he --experiment he01 docs/hard_experiment_01/results_v7.json
python -m pytest tests/test_bca_portability.py tests/test_next_measurements.py
```

The regression test substitutes sequential sum in the statistical module and
clears the replay cache. It also checks that a 0.004 edit to one stored lower
limit still fails. Never choose a summation method by accepting whichever
interval happens to match a submitted report.

- [Python sum change](https://docs.python.org/3.12/library/functions.html#sum)
- [Accurate floating-point summation](https://docs.python.org/3/library/math.html#math.fsum)
- [Efron and Narasimhan, The automatic construction of bootstrap confidence intervals](https://pmc.ncbi.nlm.nih.gov/articles/PMC7958418/)
