# Heritable capacity, composed logic and lifetime adaptation

The package is opt-in. The sole adapter to the Genesis population and its
world ledger is world.py. No core hook, default task, reproduction rule,
firmware or historical evidence changes. The independent analytic model in
distribution.py never runs the engine.

## Protocol

Run in a fresh directory with the package installed. Reports are exclusive
creates. Check reruns the whole experiment before CSV export.

```bash
app=codontrace.experiments.logic_lifetime
python -m "$app" plan --seeds 20 21 22 23 24 25 26 27 --ticks 8 --out plan.json
python -m "$app" run plan.json --out result.json
python -m "$app" check plan.json result.json --csv pairs.csv
python -m "$app" model plan.json --generations 24 --mutation-permille 50 --out model.json
python -m "$app" check-model plan.json model.json --generations 24 --mutation-permille 50
```

Record plan, code tree, model parameters and endpoints externally before
confirmatory use. A digest detects discrepancies relative to a saved file.
It cannot establish who registered a design or when. Only replay trusted
inputs. The model's horizon and mutation rate are additional CLI inputs and
are stored in the model report. The release version is unchanged.

## Stage 2. Capacity and ATP

The first of nine native bits selects one or two stored bits per case.
The next six encode three two-bit gate choices. The last two set a cyclic
priority among proposed gate changes. The same genome also affects native
ecology, so changes in capacity need not result from memory selection.
Asexual copying and mutation remain native. A change in the first bit is
recorded at each censused birth. Capacity itself cannot be learned.

One native tick contains one prepaid batch per living actor. Eight cases
each write the early inputs, hold for D internal cycles in ideal latches,
then read the late inputs. These cycles impose a price without advancing
ecological time or adding noise. Each billing unit is 1/256 runtime ATP.
For width W, use B=W under metered pricing and B=1 under flat pricing.
The latter preserves actual storage while subsidizing the second bit.

| Component | Units |
|---|---:|
| Write | 8 B bit_rate |
| Hold | 8 B D bit_rate |
| Three decisions per case | 24 |
| Search, learn and sham only | 6 × 8 × 3 × learning_rate_units |

The last coefficient is a fee per simulated gate evaluation, not a gradient
step size. Paid actors incur one indivisible debit. The breakdown is in the
trace. Insufficient ATP blocks work, learning and rewards that tick without
erasing prior learning. The donor is an external source. Every debit and
prize is reconciled with exact ledger deltas before the population step.
Coefficients are experimental choices, without a conversion to joules or
estimates of actual processor, sensor or biological energy.

## Stage 3. Sequential logic

For input (A,B,C,D), the first stage stores (A,B) or (A,0). The second
computes G3(G1(stored_A,C),G2(stored_B,D)). Opcodes 00,01,10,11 mean AND,
OR, XOR, NAND. Targets combine the two XORs by AND or OR. The switch
schedule changes from AND to OR at floor(ticks/2) without resetting learned
states. This is a fixed three-node topology, not unrestricted program synthesis.

Split the complete 16-case domain using the world seed. Each of four XOR
subexpression strata contributes two cases to training and two to test,
unchanged across goals and arms. Both sets contain both target classes.
Use the mean of sensitivity and specificity. All 64 programs are enumerated
per capacity. Maximum balanced accuracy under this decoder is 5/6 for one
bit and 1 for two, distinct from the earlier recall benchmark. The held-out
cases are scored offline after simulation. They never enter prizes, gate
updates or parent choice. This tests unseen rows of a fixed truth table.
It does not demonstrate transfer to an unseen family of functions.

## Stage 4. Learning and selection

Each seed has 12 arms crossing two tariffs, three update modes and two
payoff rules. Best uses the pre-update training score. Lottery chooses a
uniform completing actor with shared random priorities, including ties.
A single eligible actor can receive the prize regardless of accuracy.
No completers means no payout. Winner and amount are recorded.

Learn evaluates all six one-bit changes to the current gate program on
training rows and retains the first strict optimum for the next tick.
Sham performs and pays for the same scan but discards it. Fixed omits the
scan. All are supervised experimental mechanisms. The lifetime program
is local to a surviving ID and never written back to inherited symbols.
Every newborn starts from its own decoded program. Learn and sham under
lottery must have identical ledger paths and native census trajectories.
The online scorer uses weighted correct counts. The offline audit recomputes
balanced accuracy using class recalls and checks training decisions, fees,
births and phenotype resets.

Mixed founders include one native eater and three sampled genomes, two
narrow and one wide. The two exact wide solutions are excluded by design.
Native keeps the profile. Positive plants both solutions. Do not combine
panels. Do not pool the same seed across tariff or switch studies.

Y = sum over paid actor-ticks of (held-out balanced accuracy minus 0.5)
divided by scheduled ticks. This productivity measure is not a percentage.
It depends on ability, payment and survival. Extinct populations contribute
zero further net hits. Inspect extinction, births, fees and coverage.
Within world seed, report learn minus sham under best, the difference
between that contrast and lottery, sham minus fixed, and metered minus flat.
These are descriptive paired differences. They do not automatically
grant a research claim. The learning-minus-reset measure compares the
pre-update phenotype with its innate program on the same actor and tick.

The common garden resets learning and evaluates all 16 cases at the final
goal for every census, including the initial census. Price decomposition
counts surviving adults as their own ancestor and each newborn against its
recorded parent. The innate shift difference is unavailable unless both
arms have births and at least one descendant at the end. Even when defined
it includes selection among surviving founders. Missing observations must
be disclosed and never interpreted as zero. Neither learning gain nor a
positive Price term establishes genetic assimilation or the Baldwin effect.

## Separate deterministic comparator

Use only a mixed, constant-goal plan. This infinite-population comparator
starts uniformly across all 504 codes excluding the two perfect wide gate
programs with all four priority suffixes. It is not initialized with four
native actors. There are no births, resource patches, prize or lottery
accounts in this backend. The seed determines only the training partition.
There is no finite population drift. Every generation starts with innate
programs, evaluates an entire lifetime, then assigns each genotype weight
(1 + mean pre-update training score)/(1 + per-batch model ATP). This is
a chosen fitness function. The native prize field has no role here.
Selection normalizes weighted frequencies. Mutation transfers a fraction
mu to the nine one-bit neighbors equally. The remaining mass stays.
All 512 states are retained and mass is checked at every step. An acquired
program never becomes the parent genome. Report reset full-domain and
held-out performance, wide frequency and perfect mass, including generation 0.
The model is a sensitivity analysis, not a replication of Genesis.
Under flat pricing a constant cost multiplier cancels in frequency
normalization. A null-mutation control cannot create an absent optimum.

## Scientific context

- [Hinton and Nowlan, How Learning Can Guide Evolution](https://www.cs.toronto.edu/~hinton/absps/evolution.htm)
- [Lenski et al., digital logic](https://doi.org/10.1038/nature01568)
- [Plasticity, genetic assimilation and evolutionary rescue](https://pmc.ncbi.nlm.nih.gov/articles/PMC5677470/)
- [What the Baldwin effect affects depends on the nature of plasticity](https://pubmed.ncbi.nlm.nih.gov/31958668/)
- [The evolutionary consequences of behavioural plasticity, 2026](https://pubmed.ncbi.nlm.nih.gov/41820362/)
- [A fresh look at the Baldwin effect, 2026 preprint](https://arxiv.org/abs/2605.28703)
- [Energetic costs and cognition](https://doi.org/10.1016/j.neubiorev.2025.106450)

## Reading evidence without changing v1

The decoder runs outside the organism. It interprets bits also used by native
behavior. Its output determines assay scores and the experiment credits external
ATP. The native action set does not include execution of this circuit. A change
in inherited bits may also alter feeding or copying. The within-actor learned
program is discarded on death and never transferred to a newborn.

```bash
python -m codontrace.experiments.logic_lifetime check plan.json result.json --evidence evidence.json
```

This optional companion requires successful replay and references the original
plan and report digests. It counts seeds with births, surviving nonfounders,
only founders, and extinction separately. End presence includes births at the
last census and is not a fixed-duration survival probability. Learn minus sham
under best reward is a difference of net held-out scores per scheduled tick,
not a probability. A missing paired innate shift remains null. Neither a favorable
seed count nor a positive mean proves heritable improvement or native reasoning.
