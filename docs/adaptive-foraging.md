# Adaptive foraging and inherited decisions

This optional experiment implements a separate two-patch life cycle. It uses
CodonTrace's RNG, canonical reports and WorldATPLedger. It never imports
PopulationRunner, runs an ESP32 or modifies the baseline digital organism.
The experiment is a test of designed controllers under selection. It cannot
establish spontaneous reasoning, metacognition or general intelligence.

## Reproduce

From a checkout with the project installed, use new output names. For a fast
smoke test use two seeds, size 6 and three generations. The full example
retains a generation history for each world. Use smaller blocks for large jobs.

```bash
app=codontrace.experiments.adaptive_foraging
python -m "$app" plan --seeds 100 101 102 103 104 105 106 107 108 109 110 111 --generations 96 --out design.json
python -m "$app" run design.json --out result.json
python -m "$app" check design.json result.json --csv panel.csv
python -m "$app" trace design.json --world stable --arm learn --seed 100 --out trace.json
python scripts/check_foraging_trace.py result.json trace.json
python -m "$app.probes" design.json --out probes.json
python -m "$app.followup" plan --seeds 200 201 202 203 204 205 206 207 208 209 210 211 212 213 214 215 216 217 218 219 220 221 222 223 --generations 192 --out second.json
python -m "$app.followup" run second.json --out followup.json
python -m "$app.followup" check second.json followup.json
```

Repeat the first panel with --fee 0 on the plan command to remove the memory
tariff. Noise, mutation and metabolic mutation are integers per thousand.
The separate trace checker reconciles actions, parent funding and family IDs
under frozen metabolism. Full check regenerates each world including the
controller and ledger. Plans bind parameters and arm sets. Archive code and
plans independently before a confirmatory study. Digests do not timestamp them.

## Life cycle and estimands

1. **Persistence.** A generation starts with at most K adults. Each gets 20
   foraging opportunities. After the season, each whole 64 ATP buys one
   opportunity to reproduce. Draw at most K opportunities uniformly without
   replacement. One parent may found multiple children. Transfer exactly 64
   ATP directly from that parent's balance per child. Discard residual adult
   energy to the senescence sink. Generations do not overlap. No immigration,
   restocking of agents, or substitution after extinction. Birth rows are
   [child, parent, root, policy, slots, window, threshold, fast]. The number
   of surviving roots and inverse Simpson diversity track lineage loss.
   Extinction time is the first empty offspring census. Surviving populations
   are right-censored at G. Restricted lifetime counts transitions to extinction
   or G. Occupancy sums living offspring over K times G. All missing future
   censuses after extinction contribute zero mass. A final trait mean is
   undefined for extinct worlds.
2. **Inheritance.** Founders carry one of six truth tables with exactly two
   correct choices out of four on both XOR and XNOR. They start balanced for
   each memory locus. No founder has the target policy. The mutable four-bit
   policy and three memory traits use separate fields from metabolism. A
   cognitive mutation selects uniformly from four bit flips and six possible
   memory trait changes. The independent metabolic stream optionally toggles
   a high-throughput phenotype (+1 maintenance and +2 intake on food).
   Metabolism stays fixed in the two main panels. Both trait sets share a
   clonal parent, so separate encoding does not remove linkage or hitchhiking.
   Controller history is absent from the birth record and starts empty.
3. **Action and feedback.** Each world has four balanced cue values, five
   occurrences each, shuffled in time. The base rule is XOR for even seeds
   and XNOR for odd seeds. Reversal flips the rule for the last ten decisions
   of every life. An independent Bernoulli flip perturbs each location. Actors
   have separate single-use patches with identical opportunities. They compete
   for offspring slots. A decision moves left or right and consumes local food,
   or stays at the nest and receives no food or feedback. The policy sees only
   cue, time, its prior and experience. A miss reveals the opposite side by the
   two-patch assumption. With harvest zero there is no feedback. No actor is
   paid for matching a label. Basal cost is 2 ATP per opportunity and movement
   costs 1. Actors must be able to afford a move before entering the trial.
   The per-lifetime memory tariff is fee times (2 + slots + I[window >= 8]
   + I[window = 20]). Standard intake is 9 on success. These are model units.
   Within-life balances are checked sequentially. Gross flows by category are
   posted to the ledger at generation settlement, before any child transfer.
4. **Uncertainty.** Each side gets one prior vote, the innate choice gets
   one more. Retrievable observations add votes. Ties use the innate guess.
   A first encounter with no accessible record requires exploration. Otherwise
   the actor moves if the winning vote share reaches its threshold (50, 60 or
   75 percent). This score is a heuristic confidence estimate. Brier loss
   evaluates the probability assigned to correctness of the latent guess on
   all decisions, even when the actor stays. The observer alone can see these
   counterfactual labels. Coverage is the moving fraction. Risk is conditional
   error among moves, withheld risk among abstentions. Empty denominators
   are null. The five calibration bins span [0.5, 1] in tenths. ECE weights
   absolute confidence minus accuracy by bin counts. These metrics pool
   decisions within a world and can depend on survival and exploration.
5. **Forgetting.** The inherited FIFO capacity is 1, 4 or 8 observations.
   Observations older than 3, 8 or 20 decisions expire. In a clamped arm the
   expressed trait and cost are forced, while the history reports inherited
   traits. The separate probe exposes all 16 policies crossed with all 27
   memory settings to the same 12 exposures per seed. The balanced schedule
   forces observation independently of the policy. Four parallel queries
   after delays of 0, 3, 8 or 20 are scored against the original and opposite
   noiseless rule. The arm is diagnostic and feeds nothing back into evolution.
6. **Baldwin hypothesis.** In the stable world, optimal mass is the total
   number of offspring with a perfect innate table across all post-birth
   censuses divided by K times G. It mixes abundance and genetic performance.
   Report final innate accuracy, extinction and occupancy alongside it.
   Establishment means at least half the living population has the base
   table for three successive censuses, dated at the start. In reversal,
   base-table matching describes orientation only. A fixed table cannot
   represent both halves. Use energy, risk and occupancy there. The common
   garden compares fresh guesses with guesses after twelve standard noiseless
   exposures, using four read-only probes. A separate garden trains and tests
   on the opposite rule. This is a capacity assay with aligned input in all
   arms, including scrambled. The two Price terms per trait are the selected
   parent mean minus the starting mean and the child mean minus the selected
   parent mean. Parents are weighted by realized offspring. The first term
   includes demographic sampling and drift.

## Matched contrasts

| Arm | Operation |
|---|---|
| learn | Learn and abstain under the inherited threshold |
| sham | Pay the same tariff and store observations but always act on the prior |
| fixed | Prior alone without learning fees |
| forced | Learn and always move |
| scrambled | Independently permute the cue schedule, preserving counts |
| clonal, sham_clonal | Disable mutation in learn and sham respectively |
| small | Express one slot |
| short, long | Express a 3 or 20 step window |

Same tariff means identical charges at identical genotype. Evolved distributions
can differ. Fee zero does not remove movement costs. Selection can act on price
alone, and the tariff and reproduction thresholds can create discontinuities.
The follow-up separates the learn minus sham contrast into forced minus sham
and learn minus forced. This is an arithmetic decomposition of population
contrasts, not an individual causal mediation analysis. Lifetime gain compares
the latent guess to the same actor's prior on its encountered cues.

The only primary contrast is the paired stable learn minus sham optimal mass.
A sign test excludes exact ties and addresses direction, conditional on
independent fair signs under its null. A descriptive 95% percentile interval
for the mean resamples whole paired seeds 4000 times. The two summaries
answer different questions. Do not select among secondary p-values or claim
multiplicity control. The follow-up was designed after observing the main
panel and uses fresh seeds in the same model. A positive or negative estimate
alone does not demonstrate genetic assimilation, evolutionary rescue or a
general Baldwin effect. Consider replication under alternative resource scales,
founder priors and reproductive schedules before interpreting a mechanism.

## Scientific rationale

- [Dolson et al., ancestry-based analysis](https://pubmed.ncbi.nlm.nih.gov/32027535/) motivates recording family concentration alongside census size.
- [Price's equation made clear](https://pmc.ncbi.nlm.nih.gov/articles/PMC7133504/) motivates splitting selection and transmission.
- [Donaldson-Matasci et al., fitness value of information](https://pmc.ncbi.nlm.nih.gov/articles/PMC4384894/) motivates realizing informational value via resource acquisition.
- [Calibrated selective classification](https://arxiv.org/abs/2208.12084) and [NeurIPS 2024 evaluation cautions](https://papers.neurips.cc/paper_files/paper/2024/hash/047c84ec50bd8ea29349b996fc64af4b-Abstract-Conference.html) motivate reporting calibration, abstention and error jointly.
- [Outsourcing memory through niche construction](https://arxiv.org/abs/2209.00476) motivates explicit memory timescales. FIFO and expiration are engineering choices.
- [Hinton and Nowlan](https://www.cs.toronto.edu/~hinton/absps/evolution.htm), [dependence on the nature of plasticity](https://pubmed.ncbi.nlm.nih.gov/31958668/), [behavioural plasticity in 2026](https://doi.org/10.1038/s41467-026-70632-8) and a [2026 algorithmic preprint](https://arxiv.org/abs/2605.28703) motivate testing both acceleration and inhibition with explicit costs. None validates this simulator's parameter values.
