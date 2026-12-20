# Inherited delayed XOR, a census experiment

Run with the package installed or PYTHONPATH=src.

```bash
python -m codontrace.experiments.inherited_xor --panel native --seed 2 --episodes 3 --delay 1 --out native.json
python -m codontrace.experiments.inherited_xor --check native.json
```

The optional runner uses PopulationRunner.step_generation from the life-loop
profile. It bypasses engine-level QD, UI and snapshot callbacks. Default
workflows and historical pins are unchanged. The native panel keeps the
profile founders. The random panel independently draws four nine-bit genomes
with replacement. Calibration retains two native eaters and plants XOR and
its inverse. Do not combine these panels or count planted solutions as discoveries.

## Measurement model

Loci 0–1 write from A, 2–3 update the bit per blank tick, 4–7 read from
(state, B), and locus 8 affects only native execution. These overlapping
loci also encode ordinary life-loop actions. The interpreter is external.
Genetic copying and mutation use the native asexual birth path. No RAM is
copied. Newborns wait for the next WRITE. Four balanced lanes per organism
are dependent measurements. One episode has delay + 2 steps. Debits precede
the corresponding ecology step. A missed payment ends that episode for
the actor. A READ pays before ecology, so a response can precede death.
Costs follow population-xor.md. Only the intact response earns external
runtime ATP, at --bonus per correct lane. Other readouts are offline.
This engineered subsidy introduces selection pressure without overriding
birth rules. It is neither calibrated energy nor a guarantee of adaptation.

The contingent arm uses the actor's own code. Permuted reward shuffles the
earned amounts among completing actors within that arm and tick. It preserves
the local budget only. No reward removes the subsidy while retaining fees.
Permuted code shuffles donors at WRITE and freezes that assignment for one
episode. Permutations can be identities. The latter arm disrupts genotype
association temporarily while leaving genetic transmission in place. Inspect
events and variable_reward_opportunities. Tied scores cannot identify
payoff differentiation. Worlds may diverge after the first intervention.

## Interpretation

Census trait z is balanced intact accuracy of the native code, evaluated
offline regardless of funds or assigned donor. For every member of the next
census, map survivors to themselves and new members to their recorded parent.
Let m be the old mean, p the mean old trait over this mapping with repeats,
and n the new mean. Selection = p - m, transmission = n - p. Exact fractions
sum to n - m. Extinction gives null. Birth counts cover new census members
only. Selection includes survival and fecundity, and may reflect ordinary
ecology, linkage or drift. This identity alone cannot establish causation.

The landscape enumerates every binary genome with uniform weight. Directed
edges flip one of nine bits. Neutrality here refers only to the measured
trait. The adjacent delay is a diagnostic of transfer. This uniform measure
is unrelated to the actual distribution of genotypes in a world.

Before confirmatory runs freeze the seed list, delay, horizon, bonus, panel
and contrasts. Keep extinct worlds. Compare within world seed, then summarize
across independent seeds. Report numerator, completion and planned trials.
The planned denominator varies with population size. Track population and
extinction separately. Do not treat lanes, time points or relatives as
independent replicates. Replay verifies deterministic reproduction of the
report, not authorship. Only replay trusted reports.

## Scientific context

- [Lenski et al., digital logic](https://doi.org/10.1038/nature01568)
- [Frank, selection versus transmission](https://pmc.ncbi.nlm.nih.gov/articles/PMC3258362/)
- [Delayed XOR in reservoir computing](https://doi.org/10.1038/s41598-021-82720-4)
- [Environmental change and evolvability in Avida](https://pmc.ncbi.nlm.nih.gov/articles/PMC11725885/)
- [JaxLife, embodied agents](https://arxiv.org/abs/2409.00853)

The decoder, fee schedule and controls are project-specific design choices.

## Supplemental audit

Both population CLIs now create a new output file exclusively. Pick a fresh
filename for every run. Do not mix protocols, founder panels or repeated seeds.

```bash
python -m codontrace.experiments.inherited_xor --panel native --seed 3 --out native3.json
python -m codontrace.experiments.xor_audit native.json native3.json
```

The audit first replays each report, then checks the balanced truth table
against the separate reference interpreter, fee receipts, credited rewards,
Price identity, budget balance and denominators. These are software checks,
not independent experimental replication. The audit counts actual changes
to the reward allocation separately from opportunities to redistribute.
A zero count cannot identify a differential effect of the permutation.
Correct answers per scheduled episode include all actors and change with
population size. Report alongside completion, accuracy, survival and the
number of worlds. Extinct worlds contribute no further correct responses.
No automatic statistical inference or claim promotion is performed.
