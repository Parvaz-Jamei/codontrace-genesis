# Paired statistical replay and a one-bit transfer diagnostic

Run in a checkout with the package installed. Reports are JSON on stdout.
Keep historical artifacts unchanged. All new examples are exploratory.

## Recompute the HE lock

```bash
python -m codontrace.claimgate verify-he --experiment he01 docs/hard_experiment_01/results_v7.json --exact-sensitivity
python -m codontrace.claimgate verify-he --experiment he02 docs/hard_experiment_02/results_v1.json --exact-sensitivity
python -m codontrace.claimgate challenge-he01 docs/hard_experiment_01/results_v7.json
```

The standard auditor now caps inconsistent recognized families at observation or
lower. The new verification command returns 0 for consistent statistics, 1
for unsupported or inconsistent evidence, and 2 for invalid input. A successful
recalculation does not imply a positive experiment. Check audit.achieved_level.
A campaign marked as an invalid assay cannot be promoted in the first place.

The two profiles cover HE01's three lock contrasts against source_bias_off,
capsules_off and capsules_content_null, and HE02 against content_null,
channel_off and capsules_shuffled. The input is the adapter projection, not
an authenticated archive. Legacy anonymous rows can only be paired by position.
HE02's old missing summaries are reconstructed from its own rows by the
existing adapter. Checks do not certify every field of the original JSON.
Campaign schema metadata added by the adapters may change bundle digests.

The deterministic replay uses A minus B, signed Cohen dz with sample SD,
a two-sided sign-flip test with inferential seed 20260911, and Holm over
the complete three-comparison family. It reproduces 95% BCa intervals for
HE01 using 10,000 resamples. HE02 does not require an interval, but one
supplied under this profile must match. Undefined dz or incomplete rows
cannot certify the family. The local replay limit is 2–256 pairs, a resource
policy rather than a recommended sample size. Pairing, independent units
and the sign-exchangeability assumption require experimental justification.

Above 20 pairs the original calculation uses 20,000 random sign vectors for the vector
of paired differences, with (extreme + 1)/(draws + 1). The optional secondary
analysis enumerates sign sums by splitting the sample, limited here to 32 pairs.
It never changes the reported claim. It is an alternative computation on
the same outcomes and does not provide independent replication. Floating-point
tie handling follows the package protocol. The same underlying analysis
library is used for replay; bugs shared with the producer can escape detection.

The challenge runs three consistency-preserving transformations and seven
faults on one HE01 lock. Only the statistical relationship is assessed.
Translating the raw vectors is not a valid modification of an archived
artifact. Do not interpret checks on related examples as a false-positive
rate. Reserve independent source campaigns and unseen defect families for a
future benchmark. Predefine estimands, precision and the unit of replication.

## Reference experiment

```bash
python -m codontrace.experiments.delayed_xor --seeds 1000 1001 1002 --budget 64 --html transfer.html > xor.json
python -m codontrace.experiments.delayed_xor --check xor.json > recomputed.json
```

Use a new HTML filename. The offline table is a standalone diagnostic.
The eight controller bits encode a two-entry write table, two-entry blank
transition table and four-entry read table. The controller does not receive
the target, elapsed time or the first input again. Each blank applies the
same state update. Erasure, inversion or a sham copy occurs immediately
before reading the second input. Every delay has four equally weighted
input pairs. The fixed positive controller is 01010110.

Both searches share a founder for each seed. The existing QD emitters supply
a single bit flip or an independent random candidate. Each search retains
the best training candidate, accepting ties, for the same evaluation count.
The design compares odd-only training delays 1 and 3 with mixed delays 1
and 2. Transfer uses delays 4, 5, 7 and 12 for both. The independent unit is
the search seed. Report paired differences across seeds, not across trials.
The exhaustive count of all 256 controllers is a separate calibration
and never feeds selection. There are only four input combinations; the
experiment tests temporal transfer, not transfer to unseen Boolean rules.

This reference model uses the project's RNG, emitters and canonical digest.
It does not run the Genesis ecology, debit ATP, deploy a sensor, or award an
intelligence claim. The training comparison was developed during exploration.
Use new preregistered seeds and a locked design for confirmatory work.

## Sources

- [Holm (1979), sequentially rejective multiple testing](https://www.ime.usp.br/~abe/lista/pdf4R8xPVzCnX.pdf)
- [Phipson and Smyth, permutation p-values](https://arxiv.org/abs/1603.05766)
- [SciPy, paired permutation conventions](https://docs.scipy.org/doc/scipy-1.16.0/reference/generated/scipy.stats.permutation_test.html)
- [SciPy, bootstrap and BCa limitations](https://docs.scipy.org/doc/scipy-1.15.1/reference/generated/scipy.stats.bootstrap.html)
- [Morris, White and Crowther, simulation studies](https://doi.org/10.1002/sim.8086)
- [Memory and nonlinearity in delay networks](https://pmc.ncbi.nlm.nih.gov/articles/PMC11672939/)

The particular controller encoding, search budget, interventions and delay
splits are engineering choices for this diagnostic.
