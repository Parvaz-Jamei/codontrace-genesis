# Two-bit recall and differential payoffs

This opt-in experiment depends on the Genesis population runner. The engine
does not import it. The pure state machine is in task.py, the plan and
assignment rules in design.py, and the ATP and generation boundary in
world.py. Analysis, export, study orchestration and CLI are separate.
No existing study runs this assay automatically.

## Running

Use a fresh directory for outputs. A plan digest detects edits relative to
the saved configuration. It supplies neither a timestamp nor evidence of
prospective registration. Archive the plan and code revision independently
before a confirmatory experiment. Replay only trusted reports.

```bash
app=codontrace.experiments.working_memory
python -m "$app" plan --panel stratified --delay 1 --episodes 3 --seeds 8 9 10 11 12 13 14 15 --out plan.json
python -m "$app" run plan.json --out result.json
python -m "$app" check result.json --plan plan.json --csv paired.csv
```

Check reruns all arms and compares the complete canonical report before
writing CSV. Files are created exclusively. Empty CSV fields indicate an
undefined endpoint or no observed event. Tick indices start at zero.
Census 0 is the founder census. The plan supports 1–64 unique world seeds,
1–12 blank updates, 1–20 episodes, 1–8 ATP per prize and 0–1000 noise
permille. Report size and runtime grow with ticks and actors.

## Capacity calibration

Write both binary symbols before learning which will be queried. For each
of the four messages use a separate state. After the blank updates the
decoder gets only its fixed program, that state, an index and an independent
mask. Score the indexed bit XOR mask. Both indices and both masks are
counterfactual readouts from the same state. The 16 items form a balanced
truth table per actor. They are dependent. Capacity means bits per message,
not total simulator storage.

The exhaustive classical one-bit benchmark enumerates 16 deterministic
encoders and 256 decoders. Its maximum is 12/16. Randomness independent of
the query cannot improve the expected optimum. The mask is known to the
decoder so it leaves the recall bound unchanged. A score above 12 requires
checking this information boundary, particularly in any future backend.
It is not a general intelligence test.

The first two native loci are a shared write table, the next two a shared
hold table, and the next four map (selected state, mask) to output. The
last bit flips output polarity for the right query. Width one clamps right
storage to zero. Noise flips each retained bit independently after each HOLD.
Both arms draw both noise bits, and clamp the absent bit in width one. The
RNG namespace includes seed, tick and actor. The pure interpreter never sees
the target while deciding. Offline probes drop left, drop right, erase both
or copy unchanged. Only intact scores can earn a prize.

A preliminary routing design preserved the clean ranking under both widths.
It was discarded before the distributed polarity runs. The final protocol
counts strict rank reversals over 130816 unordered genome pairs. The
rank_control panel was constructed after inspecting the stratified pilot.
It probes the payment mechanism only.

## Founder panels and arms

- native uses three life-loop eaters and one waiter.
- stratified shuffles one eater with one other genome sampled uniformly
  from each clean two-bit score stratum 4, 8 and 12. The eater is excluded
  from the draws. This conditions the initial population on performance.
- calibration plants a perfect and an inverse decoder with two eaters.
- rank_control uses two eaters and the genomes 010101101 and 010101000.
  Their clean one-bit scores are 12 and 10. Their two-bit scores are 8 and
  12. This is a deliberately constructed positive control for a change in rank.

Run six worlds for each seed. The two capacities cross with best, lottery
and none. Lottery chooses a completing actor uniformly. Best uses the
highest intact score and the same random ordering to break ties. If nobody
finishes there is no payout. A sole finisher can receive a prize even for
zero hits. None gives no subsidy. Every paid WRITE, HOLD and READ costs
2/16, 1/16 and 2/16 runtime ATP respectively per actor for the entire table.
These are fixed engineering values. Width is imposed, not heritable.
The assay does not test evolution of a larger memory budget.

All debits precede state transitions. The external prize is posted before
the corresponding generation step. Newborns wait for the next WRITE. Death
or insufficient funds ends participation for that episode. Each control
pair must have identical ledger paths across widths under none or lottery.
The best and lottery worlds may eventually distribute different total
amounts owing to extinction. The CSV separates realized first differences
between capacities from local winner changes under hypothetical reassignment
within one world.

## Analysis

The descriptive endpoint Y equals (intact hits minus 8 times completed
actor-episodes) divided by scheduled episodes. An extinct world contributes
no additional hits. This productivity measure combines survival, abundance
and ability. Read it alongside conditional accuracy, coverage, raw counts,
subsidies and extinction. The within-seed interaction is
(Y2,best − Y2,lottery) − (Y1,best − Y1,lottery). The report averages
paired differences across world seeds. Do not pool panels or count reused
seeds across noise levels as independent. There is no p-value or automatic
claim promotion.

The Price identity uses the same clean two-bit trait in every census,
including one-bit and noisy worlds. Survivors count as their own ancestor.
Each new census member contributes its recorded asexual parent. Selection
is the change from the original mean to the parent mean weighted by these
contributions. Transmission is the difference from that weighted mean to
the new mean. Extinction gives null. Overlap between the decoder and native
ecological loci precludes attributing selection solely to memory. This
uses an external interpreter and does not change the native instruction set.

## Reading

- [Classical random access benchmarks](https://www.rintonpress.com/xxqic23/qic-23-56/0379-0401.pdf)
- [Evolution of working memory](https://doi.org/10.1073/pnas.1301195110)
- [Selection versus transmission](https://doi.org/10.1111/j.1420-9101.2011.02431.x)
- [Experimental design and replication](https://doi.org/10.1038/s41467-025-62616-x)

The task, fees, founder sampling and allocation rules are project-specific.
