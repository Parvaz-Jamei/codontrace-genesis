# Lineage persistence and associative recall

This opt-in experiment calls the Genesis runner. It does not change the default tick,
enable a ClaimGate promotion or implement an evolved memory instruction. Run from a
checkout after installing the project in an isolated environment. Use fresh output names.

```bash
app=codontrace.experiments.lineage_recall
python -m "$app" plan --seeds 40 41 42 43 44 45 46 47 --ticks 24 --food 18 --masked 6 --flipped 1 --prize 0 --out plan.json
python -m "$app" run plan.json --out result.json
python -m "$app" check plan.json result.json --csv panel.csv
python -m "$app" diagnose plan.json --out diagnostic.json
python scripts/lineage_lures.py plan.json lures.csv
```

Record plan and source revision externally before running a new study. A digest
checks content, it cannot establish prior registration. Check recomputes the report.
Repeat with prize 2 and fresh paths for a separate feedback sensitivity analysis.

## Environment and endpoints

Each seed starts four digital founders in 18 matched worlds. Native keeps the engine's
resource policy. Controlled arms disable automatic respawn, clear leftovers before
each tick, then replace food on every open cell. Steady supplies F each tick, withdraw
supplies F only in the first half, pulse j supplies 3F at ticks congruent to j modulo
three (zero-based). The three phases probe synchronization with the memory schedule.
Equal scheduled totals for steady and pulse do not equalize encounters, uptake or
realized offers after early extinction. Compare pulses jointly, never select the best
phase post hoc. Native versus steady changes both distribution and resource policy.

An edge joins a new post-step ID to a pre-step parent. Births and deaths entirely
inside a step are invisible. Founders have depth zero. Deep occupancy counts post-step
censuses with any depth >=2 divided by the full horizon, including zeros after loss.
Persistence through the last observation is right-censored. Restricted duration ends
at the first empty census or the horizon. Three-step survival includes births with
three scheduled follow-ups even if extinction intervenes. Effective founder count
is the reciprocal sum of squared descendant shares, including living founders.
It measures ancestry concentration, not effective population size.

## Instrumented memory

Off skips the assay. Bound and permuted use the same cohort, cost schedule and
queries. Each three-step episode binds eight random bipolar keys (two per label),
retains, then probes before the ecological step. Memory belongs to an ID and expires
at the next episode. Newborns wait for the next binding. A genome bit selects 8 or
16 features. This mapping may confound width with native behavior. Per eight
features the three fees are 2, 1 and 3 units of 1/64 simulated ATP. They are
design choices, not calibrated joules. Unfunded or missing actors drop out.
The optional external prize goes to one top positive logic score, breaking ties by
seed. Without prizes the two charged arms must match in ledger heads and census.

For each label sum the two feature vectors. Retrieve by maximum dot product with
the cue, abstaining on ties or scores at most half the visible count. Missing symbols
are zero. Partial cues also flip visible symbols. Each near lure starts three flips
away from its source. Novel keys start outside the training set. All use matched
corruption positions within a triplet. A response to either negative is a false
alarm under the stipulated exact-identity task. If the task instead rewards
generalization, this definition must be changed before testing. A recalled label
selects a final logic gate over two XORs. Wrong gates can match some truth rows.
Abstention earns zero. The circuit and decoder are supplied by the experiment.

Partial accuracy includes abstentions as failures on completed episodes. Planned
recall also penalizes attrition among actors present at binding. Neither imputes
episodes never started. Missing denominators remain null. Compare paired world
seeds, not actor counts, truth rows or repeated queries. Binding gap uses planned
recall. No significance or selection claim follows from these descriptive contrasts.

## Independent decoder audit

Diagnose evaluates both widths on every scheduled deck, even after extinction.
For fixed queries and correct test labels it enumerates all 8!/(2!)^4 = 2520
balanced training assignments as 105 pairings times 24 row permutations. Unique
maxima commute with relabeling and ties abstain. Across assignments exactly one
quarter of responses are correct. Unconditional null accuracy depends on coverage.
This finite reference distribution is not an ecological p-value.

The separate lure CSV stratifies by distance between each corrupted target and
its paired corrupted lure on retained features. At distance zero, a deterministic
decoder cannot both recognize that target and reject its lure. For distance >0,
sum hit_and_reject and divide by summed pairs to estimate joint success. The
filter excludes only collisions with the paired target. Other collisions and
compression by the matrix remain possible. Report both filtered and full counts.

## Methodological background

- [Interpreting the Tape of Life](https://pubmed.ncbi.nlm.nih.gov/32027535/) motivates explicit ancestry.
- [Brook, Time to extinction (2026)](https://www.cambridge.org/core/journals/cambridge-prisms-extinction/article/explainer-time-to-extinction/739EC5654F52A2EACE137AA69C3DC9C2) motivates specifying the clock and endpoint.
- [Kohonen, Correlation Matrix Memories (1972)](https://lucidar.me/en/neural-networks/files/1972-correlation-matrix-memories.pdf) provides the association principle.
- [Retrieval interference and lures](https://doi.org/10.1002/hipo.70057) motivates a separate negative probe. Human memory results do not validate this simulator.
