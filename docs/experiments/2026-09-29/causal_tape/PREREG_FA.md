# CausalTape-1 — preregistration (summary)

**Date:** 2026-09-27 · **Status:** written before any confirmatory number was seen
**Substrate:** CodonTrace Genesis, local clone (`5a161081`); nothing was written to or pushed to GitHub.

## What this study is and is not

**It is:** a known-ground-truth instrument. Because the mutation tape is deterministic and the counterfactual arm advances the same RNG stream as the factual arm, `do(m suppressed)` is exact and `Y(0)` is computable for every lineage. Two quantities that are usually *estimated* are therefore **computed** here:

* the exact causal effect of one mutation in each lineage, and therefore its exact dispersion across lineages (the contribution of historical fate / genetic background).
* an exact decomposition of the same estimator everyone computes from data:
  `E[Y | m] − E[Y | ¬m] = ATT + selection_bias`.

**It is not:** a claim of "a new application of do-calculus to evolution". Díaz-Uriarte and colleagues (arXiv:2606.12597) already carried out this formalization for evolutionary accumulation models and showed that conditioning on "absence of the mutation" gives the wrong prediction. That claim is not repeated here; the only question is **how large the error is, and how it grows with epistasis and depth**. There is no biological claim. `red_queen_proved` and the other refuse flags stay untouched and false.

## Substrate and the meaning of the intervention

* **S (primary, analytic):** an 18-bit genome (6 codons × 3 bits), fitness
  `F(x) = Σ w_i x_i + ε Σ_{i<j} J_ij x_i x_j` with `J` symmetric and zero diagonal. The marginal effect of a mutation on the all-zero ancestor is exactly `w_i`, and that is the validation reference.
* **A (secondary, engine-native):** the genome is executed by `WhiteBoxAgent` in `World2D`, and the outcome is remaining ATP from the `ATPAccount` ledger.
* Tape: one point mutation per generation from `RNGManager(seed).fork("tape")`, using the engine's draw order (codon index, bit index, substitute symbol), accepted only on a strict fitness improvement.
* **Intervention:** when the draw is exactly `m`, it is not applied; the RNG stream is **not rewound and not reseeded**, so every later draw matches the factual arm (Gate B checks that the stream digest is identical).

## Estimators

* `ATT_m`: the exact effect on lineages that carry the mutation (ground truth).
* `naive_m`: `E[Y|m] − E[Y|¬m]` (what is computed from the data).
* `adjusted_m`: the OLS coefficient on that same bit, with all 18 bits as covariates.
* `τ_direct = w_i` (ancestor contrast) and `τ_epi = ATT_m − w_i`; the reference is the **ancestor** contrast, not the mean over random backgrounds.
* Null band: the 95th percentile of `|ATT_i − ATT_j|` across focal loci.

## Preregistered rules

| Rule | Condition | If it does not hold |
|---|---|---|
| R1 | instrument gates (determinism, intervention minimality, fast-path equivalence, digest inequality across seeds) | instrument invalid; report the failure only |
| R2 | `ε=0`: `|adjusted − ATT| ≤ 1e-9` | estimator comparison is invalid |
| R3 | `ε=0`: `median(selection_bias) > 1e-3` | the expected direction is rejected |
| R4 | `ε=0`: `sd(τ_total)=0` and `ε=0.8`: `median sd > 0` | instrument/design is in question |
| R5 | median `|specification bias|` grows with ε | honest negative news |
| R6 | between-lineage effect dispersion is reported | — |
| R7 | `ε=0`: `|τ_epi| ≤ 1e-9` | additivity inconsistency |
| R8 | at `ε=0.8`, median `|τ_epi|` > null band | honest negative news |

## Seeds and power

Pilot seeds `0…149` are used only to choose the 8 focal mutations; confirmatory seeds `1000…1299` (n=300, paired). Confidence intervals use 1000 paired resamples. The experiment grid is `ε ∈ {0, 0.05, 0.1, 0.2, 0.4, 0.8}` × depth `G ∈ {20, 40, 80}`. No seed is dropped, and no run is repeated in order to obtain a prettier number.

## Scope limits (declared in advance)

The environment is fixed (no niche construction and no frequency-dependent evolution); a mutation-order intervention is not implemented in this version because, without a "matched mutation-timing digest", the order effect inflates by up to 52× (red-team review point D5); only one of the five possible interventions is estimated; the randomization unit is the seed only, not the tick or the individual.
