# CausalTape-1 — run results (summary)

**Run date:** 2026-09-27 · **Repository under test:** `codontrace-genesis` at `5a161081` (clean working tree; nothing was written to git and nothing was pushed to GitHub)
**Environment:** Python 3.14.4, numpy 2.4.4, pytest 9.1.1
**Raw output:** `results/benchmark_results.json`, `results/harness_gates.json`, `summary.txt`

## Question

In a mutation-accumulation process, how large is the error of the estimators that actually use the data (simple conditioning and regression adjustment) for the causal effect of one mutation, when the correct interventional contrast is computable by exact replay?

Because the tape is deterministic and the counterfactual arm advances the same RNG stream, `Y(0)` exists for every lineage and identification assumptions are not required. The seed is the only randomization unit; n=300 confirmatory paired seeds in each configuration; the set of focal mutations and every threshold were locked **before the run** in `PREREG.md`.

## Instrument gates (R1) — all PASS

| Gate | Test | Result |
|---|---|---|
| A | digest equality on a rerun (determinism floor) | PASS |
| B | intervention minimality: the RNG-stream digest does not change and only one bit flips | PASS to 1e-12 (also with selection on) |
| C | fast draw path == engine `Mutation.apply` path | PASS |
| D | different seeds produce genuinely different tapes | PASS (6 of 6 digests unique) |

Gate B is load-bearing: the do-operator does not rewind the RNG stream and does not reseed it; the suppressed event consumes the same draw and is simply not applied, so later generations stay bit-for-bit the same as the factual arm.

## Preregistered rules and the literal result

| Rule | Prediction | Result |
|---|---|---|
| R2 | at `ε=0`, `|adjusted − ATT| ≤ 1e-9` | **PASS** — maximum 1.13e-14 |
| R3 | at `ε=0`, median `selection_bias > 1e-3` (positive) | **FAIL on sign** — the sign is negative |
| R4 | at `ε=0` the effect variance is zero and at `ε=0.8` it is positive | **literal FAIL** (see the section below) |
| R5 | median `|specification bias|` grows with ε | **PASS** — monotone, from 1.3e-15 to 0.79 |
| R7 | at `ε=0`, `|τ_epi| ≤ 1e-9` | **PASS** — maximum 6.7e-16 |
| R8 | at `ε=0.8`, median `|τ_epi|` > the between-locus null band | **PASS** — 3.13 > 2.60 |

## Three headline numbers (depth 40, 300 paired seeds, 8 focal mutations)

| ε | innovation rate | exact `ATT` | exact `ATT` dispersion | median conditioning bias | median `|spec bias|` | median `|τ_epi|` | null band |
|---|---|---|---|---|---|---|---|
| 0.0 | 0.997 | 1.165 | 1.2e-15 | **−0.246** | **1.3e-15** | 0.0 | 0.658 |
| 0.2 | 0.993 | 1.211 | 0.324 | −0.551 | 0.0709 | 0.488 | 1.463 |
| 0.8 | 0.997 | 4.078 | 1.810 | −0.550 | **0.7925** | 3.128 | 2.596 |

1. **Specification bias is exactly zero in the additive case and grows monotonically with epistasis** (R2 and R5). At `ε=0` the OLS coefficient reproduces the unit causal effect to 1e-14; the estimator comparison is therefore valid, and its failure at `ε>0` is a property of the process, not of the code.

2. **Simple conditioning is biased even without epistasis** (R3, sign aside): median selection bias −0.246 against an exact effect of 1.165, about **21% error at `ε=0`**. At the single-mutation level the error is much larger: for `4:0>1` the naive estimate is 0.105 while the exact effect is 0.628 — an **83% under-estimate**.

3. **The dispersion of one mutation's causal effect is exactly zero in the additive case and large in the epistatic case** (R4/R6): from 1.2e-15 to 1.81. This is not "sampling error"; it is the exact dispersion of the same mutation across different realized histories — the quantity that replicate-based studies estimate only through noise. The exact identity `naive = ATT + selection_bias` holds in every configuration to **8e-15**, which independently confirms the counterfactual machine.

## Two deviations from the preregistration (reported honestly)

**R3 — the sign was wrong.** I expected simple conditioning to over-estimate the effect. It under-estimates it. The mechanism is visible in the exact identity: `selection_bias = E[Y(0)|m] − E[Y(0)|¬m] = −0.246`; lineages in which the mutation occurred have a weaker counterfactual than lineages in which the mutation never occurred. The main claim (that conditioning is biased) stands; the directional prediction was rejected.

**R4 — the issue was a numerical threshold, not the substance.** The rule was written as `sd == 0`; it fails literally because the maximum across 24 mutations is `1.565e-15` (floating-point summation noise). With a threshold of 1e-12 it would pass. The literal result was recorded as FAIL, and the correction is declared here rather than by rewriting the preregistration text.

## Engine-native port (substrate A) — unsuccessful, and why

ATP-ledger output (a `WhiteBoxAgent` run in `World2D`, 8 steps, 100 seeds, depth 20) was **identical for every seed** (mean 19.20, deviation zero) and no point mutation improved fitness, so there is no counterfactual contrast. This port is reported as **uninformative**, not as a negative result about the engine. Two likely causes: (a) the all-zero ancestor genome with `CodonTable.default_minimal()`, whose point mutations execute with no effect in this world, and (b) a per-step ATP cost that does not depend on the codon that was executed.

## What was established and what was not

**Established (at benchmark level, inside this model):** exact, noiseless measurement of one mutation's causal effect and of its dispersion across histories; an exact decomposition of conventional-estimator bias (bias even without epistasis, and regression bias that is zero without epistasis and monotone with it); and a validated pipeline with known ground truth.

**Not established, and must not be claimed:** no biological result; novelty of "applying do-calculus to evolution" (already published and cited as prior art); no claim about engine fidelity or about CodonTrace's scientific claims; and no result about mutation order (this version estimated only one of the five intervention types).

## Claim-pipeline defect (outside this experiment, confirmed in code)

`causal_validation.py:754` builds the confidence interval as `(mean, mean)` (width zero) and `claim_eligible` has no minimum n; `claimgate/auditor.py:135-138` treats any interval with `low > 0` or `high < 0` as "away from zero"; and `auditor.py:150` returns `True` when there is neither an interval nor a p-value. This function can therefore set `claim_eligible=True` from a single pair of runs. **The current exposure is small but not zero:** its only call site is a science-gate test with n=1, and the comparison-construction sites that were sampled (specific files named in the English document) either set `effect_size=None`, or a zero-width interval, or `claim_downgraded=True` — that is, fail-closed. So this is a loaded gun, not a proven false label; but any future path that connects this report to a comparison is accepted automatically.
