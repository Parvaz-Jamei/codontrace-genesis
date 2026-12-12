# JR5 preregistration v2 (locked): corrected E1 founder design on fresh seeds

Status: LOCKED, the lock commit of v2-d3 after the tester's approval, frozen by sha256 in `PREREG_V2.record.json`
(written by `python -m codontrace.preregistration hash`) and pinned by `tests/test_jr5_prereg_v2.py` and
`src/codontrace/campaigns/jr5_v2_pin.py`. Section 9
holds the decisions OD-V2-1 to OD-V2-3 (proposed by the coordinating reviewer under the owner's delegation; approved by
the owner on 2026-12-05). The tester reviewed and approved the final text, and this reviewed lock commit writes the
new record. Nothing has been run for
v2. No seed of the v2 block (section 5) runs before that lock, and the code refuses every seed of the block on every
JR5 boot path (`src/codontrace/campaigns/jr5_v2.py`, `refuse_v2_reserved_seed`).

Written 2026-12-05 (Asia/Amman) after the owner decision of 2026-12-05 14:50: the v1 E1 realised-w pilot gate is an
instrument failure under `PREREG.md` lines 125 and 132, there is no re-run on the v1 pilot seeds, and the corrected
design goes into a new preregistration on fresh seeds. This file does not change v1. `PREREG.md`,
`jr5_prereg_constants.json`, `DEVIATIONS.md`, `record.json`, the plan digest `577bd4ac...` and the constants sha256
`e27d3d9e...` are unchanged, and so is every founder genome in code.

Reading rule: v2 is v1 (`PREREG.md` and `jr5_prereg_constants.json` at the hashes in the v2 record) with the
replacements and additions below. Where this file says nothing, the v1 text holds unchanged (question, typed outcomes,
E1 estimator, margins, TOST, horizons T, E2 tests, Holm family, bootstrap, power figures, validity checks, analysis
plan). Where this file and v1 disagree, this file wins for v2. Line references `PREREG.md:n` are to v1 on this branch.

## 1. Why v2: the v1 E1 instrument failure

| Field | Entry |
|---|---|
| Type | Design: founder genome of every JR5 host arm (v1 `PREREG.md:129`, founders from `FOUNDER_PROGRAM`), plus new seeds. |
| Original wording | `PREREG.md:125`: "the effect is expected to be small next to the ±10% margin, and the realised-w pilot measures it first. A genuine load effect that puts the pilot outside the bounds is not an engine defect ... E1 is an instrument failure." `PREREG.md:132`: pass only when the 90% interval lies inside [1.8, 2.2]. |
| What happened | The v1 realised-w pilot ran once, on its registered block at d5c1a3a on 2026-11-28, and its 90% interval lay outside [1.8, 2.2] (above the upper bound). |
| Mechanism | Mendelian segregation load at the executed codon pair. The v1 founder program `101 111 000 100 000` is read by the diploid model as two homologs (even and odd codons). At codon pair 0, the only pair a 2-token life executes, every founder is heterozygous: allele A = `101` (EAT_LUMEN) on the even homolog, allele B = `111` (COPY_SELF) on the odd homolog. An A/A zygote has no COPY_SELF codon and never reproduces, so A is a recessive sterile allele at q0 = 1/2. Under random union q_g = q0 / (1 + g q0), so the A/A share of sexual census g >= 1 is F_g = 1/(g + 1)^2; the founders (g = 0) are all A/B, so F_0 = 0 (the formula would give 1). The asexual odds grow by w_1 = 1/(1 - m) and w_g = (1/(1 - m)) / (1 - F_{g-1}) for g >= 2: 2, 8/3, 9/4, 32/15, 25/12 at m = 0.5. The registered bias-reduced fit to the noise-free expected counts (N = 200, p0 = 0.2, T = 5) gives 2.2685, above the 2.2 bound, so the excess is in the expectation, not in sampling noise. The individual-based model in `scripts/jr5_pilot_expected_w.py` gives a median 90% interval over 40 populations of [2.239, 2.352] and a pass probability of 0.000; its constant w = 2 control passes with probability 1.000. |
| Evidence on this branch | `tests/test_jr5_pilot_diagnosis.py` (A/A zygote has no COPY_SELF codon; a heterozygous founder transmits A with probability 1/2; A/A hermaphrodites never bear and every mother bears a full brood; expected per-step odds ratios and the 2.2685 gate ratio). `tests/test_jr5_ec3_homozygous_founder.py` (the EC-3 text of the pre-pilot review note, `notes/NOTE.md:325`, which is outside the v1 lock and pinned by the v2 record, fails for 50 of 50 v1 founders; strict xfail; the same check passes for the v2 founder). `scripts/jr5_pilot_expected_w.py` (numpy model). `proposals/EC3_HOMOZYGOUS_FOUNDER.md` sections 1-4 and 7. |
| Reason | Falsified auxiliary assumption: v1 assumed that the genome model adds at most a small load to the cost of males (`PREREG.md:125`). It adds a sterile segregant class at the executed pair, so E1 could not measure the cost of males. Under v1 this is an instrument failure, not an engine defect: the engine follows its diploid model as written. |
| Timing (what was known when) | The diagnosis, the proposal and this v2 draft were all written after the v1 pilot gate values had been computed and were readable (from 2026-11-28 22:38:05 UTC+3). The v1 log records this in three places, cited at commit `55ba551fbe6258c7d4839cb20b41bb51a40fb661` of branch `jr5/pilot-gate-package` (not yet in this branch's tree): `docs/prereg/jr5/DEVIATIONS.md:96-112`, the two entries of 2026-11-28 (extinction rule; gate recomputed from code and who has seen it); `:113-137`, the 2026-11-29 correction (the extinction rule was chosen by the coordinating reviewer under the owner's general instruction, not by the owner, and the gate values and the extinction status were readable before the rule text was committed at 22:45:29); and `:139-171`, the 2026-12-05 instrument-failure entry and its addendum. The change of founder was prompted by this post-pilot diagnosis. The particular v2 genome follows from the EC-3 text of the pre-pilot review note (`notes/NOTE.md:325`, written 2026-11-21 before the pilot, outside the v1 lock and never enforced in code; the v2 record pins it), the executed tokens and the single manipulated factor (section 2), not from the expected w; the expected w under the v1 founder is kept separate and is not used to choose the v2 founder. No seed of the v2 block has run. |
| Effect on interpretation | v1 E1 is reported as `instrument_fail`, with this mechanism. No v1 pilot or E1 value enters v2, any v2 gate or any claim. The same-seed re-run that `PREREG.md:132` allows for an engine defect is not used: a change chosen after the pilot data were seen and then tested on the same seeds would not be a severe test. v2 fixes its design before any v2 data exist and tests it on seeds that no JR5 run has touched, so the v2 E1 test keeps its severity. |

## 2. Founder genome (closes gap 10)

- v2 founder program, every JR5 host arm (E1, realised-w pilot, E2, E5, alternative arms, horizon pilot), asexual and
  sexual founders alike: `111 111 000 000 000` (15 bits). Tape: program, then the mating locus (bits 15-17; `001`
  outcross, `000` self, `PREREG.md:75`), then the founder window (bits 18-23), as now.
- Executed tokens: COPY_SELF, COPY_SELF. The first makes the one reproduction event (brood b = 6); the second is refused
  by the lifetime cap (`semelparous_event_cap`), which is the M1 safeguard (`notes/NOTE.md:290`).
- Basis (derivation, not tuning): EC-3 (`notes/NOTE.md:325`) requires one allele twice at each codon pair of the
  coding prefix; a discrete-census life executes exactly tokens 0 and 1, which are codon pair 0; COPY_SELF is the only
  reproduction action; so pair 0 is forced to `111/111`. Pair (2, 3) is never executed and keeps the WAIT allele `000`
  the v1 founder already carries at codon 2; codon 4 keeps `000`. Interleaving the v1 program into itself is ruled out
  because it moves COPY_SELF to tokens 2-3, which are never executed. Full derivation:
  `proposals/EC3_HOMOZYGOUS_FOUNDER.md` sections 2-4.
- Reading of "coding prefix": the codon pairs that lie wholly inside the 15-bit program, (0, 1) and (2, 3). Pair (4, 5)
  pairs program codon 4 with the mating locus. The strict reading (codon 4 equal to the locus) would make codon 4
  `001` in outcross arms and `000` in self arms, a third difference between the arms, which breaks the registered
  single manipulated factor (`PREREG.md:75`; constants `arm_differences` = outcross locus and mating-type set,
  `other_settings_shared` true). So the pair reading is the one consistent with the lock, and codon 4 is `000` in
  every arm.
- Symmetry with respect to the Red Queen claim: the v1 founder put its segregation load on sexual lines only (asexual
  101/111 clones never make an A/A genotype), an artefactual extra cost of sex in E1 and in E2. The v2 founder removes
  that load from every arm. The E2 estimand is a paired difference between parasite arms (copassaged minus fixed) with
  the same founders in both arms, so removing a load shared by both arms is neutral for it, and the change opens no
  path that forces or blocks `red_queen_proved`: every verdict rule, bound and test of v1 is unchanged.
- Consequences, stated before any v2 run: EAT_LUMEN is no longer executed, so food and the bolus are inert in every
  arm; no food, bolus, ATP or design value is changed. The census re-endowment to `birth_atp` 48 (EC-2) gives every
  recruit the same start as now.
- Boot check, v2: every founder is homozygous over the coding prefix (pairs (0, 1) and (2, 3)), all founders carry the
  same prefix, and COPY_SELF is among the executed tokens; a run refuses at boot otherwise. This replaces, for v2
  designs, the weaker v1 check, whose docstring allows the two homologs to differ
  (`src/codontrace/campaigns/jr5_realised_w_pilot.py`, `check_founder_coding_prefixes`). Code:
  `src/codontrace/campaigns/jr5_v2.py`, `check_founder_homozygous_prefixes`, called by `build_population` whenever the
  design sets a founder program.
- Genome in code: the v2 founder is opt-in. `PopulationDesign.founder_program` (default unset, left out of the design
  record, so every v1 design digest and sealed replay is byte-identical) passes the program to the harness boot
  (`LifeLoopEcologyArm.boot(founder_program=...)`, default the v1 `FOUNDER_PROGRAM`). A design that sets it is a v2
  design: it boots only after `PREREG_V2.record.json` re-hashes from disk to the pinned digest
  (`jr5_v2.verify_v2_record`), uses the v2 boot check and the run-time checks A1 to A3 of section 3.
- The pre-pilot line rule: v2 keeps its own deviations log, `DEVIATIONS_V2.md`, created with the v2 lock and in the
  same format as v1. The v2 pilot design entry carries "Pilot seeds run before this entry: none." with respect to the
  v2 pilot block, which is true when it is written. The v1 log and its v1 pilot entries are not edited.

## 3. E1 under v2 (closes gaps 1 and 2)

Expected value under the v2 founder (consequence, not the reason for the choice): there is no sterile class at the
executed pair (every zygote of two v2 founders has pair 0 = `111/111`), host mutation is 0 in the E1 arm
(`MutationConfig(bit_flip_rate=0.0)` in the ecology arm), mate search is global, and every mother bears b = 6. So
F_g = 0 for every g and the expected per-step odds ratio is exactly w = 1/(1 - m): 2 at m = 0.5 and 4/3 at m = 0.25.
The founder windows are heterozygous for some founders but inert without a parasite.

Replacement for `PREREG.md:125`: with the v2 founder the genome model has no segregating variation at the executed
pair and no new variation in E1 (host mutation 0), so E1 measures the cost of males alone. v2 removes the segregation
load by design. The inherited constant `gate_e1.segregation_load`
(`enters_realised_w_either_direction_no_direction_assumed_not_corrected_pilot_measures_genuine_load_failure_is_instrument_failure`)
is unchanged and reads under v2 as follows: no correction is applied to w in either direction, a load that still
appeared would be measured by the v2 realised-w pilot and would be an instrument failure, and the expected load under
the v2 founder is zero. Auxiliary assumptions of E1, each with an exact run-time check per generation
(`jr5_v2.auxiliary_check_counts`, counted on every discrete step of a v2 design; each count must be 0):
- (A1) no sterile segregant at the executed pair: every non-male recruit kept by the census executes COPY_SELF in its
  two tokens (the boot check of section 2 covers the founders);
- (A2) equal fecundity per mother: every organism that bore in the step bore exactly b = 6, and no male and no
  organism born in the step bore;
- (A3) pairing success exactly 1: if at least one male was alive at the start of the step, every hermaphrodite and
  every asexual organism alive at the start bore; with no male alive, every asexual organism bore. Basis: mate search
  is global with no per-generation mate cap and a chamber wait of 2 (`DISCRETE_CENSUS_MATE_SEARCH`, OD-B3), so any
  hermaphrodite can pair with any male; the threshold is exact, not a judgement.
A non-zero count stops the run at that generation and is an instrument failure. The checks are about the instrument
only; none of them reads a census, an asexual count or w. The realised-w pilot rule of
`PREREG.md:132` is unchanged (bounds, estimator, one logged engine-defect fix with one re-run on the same v2 pilot
seeds, otherwise instrument failure).

**Gap 1, E1 population design at N = 50 and at m = 0.25.**
- Value: the pinned v1 discrete census design (v1 `DEVIATIONS.md` entry of 2026-11-28, design digest
  `jr5_e1_population_design:bd493d5bf37018c08613cfa843c1cc76f2755327266c4c869e558acb87059ae0`) with two changes only: the v2 founder program (section 2), and, at N = 50,
  `world_size` = ceil(sqrt((1 + b) x 50)) = ceil(18.71) = 19. Every other field is the same at both N and both m:
  generation model `discrete_uniform_census`, max-age death after 2 ticks, brood 6, one reproduction event per
  lifetime, census re-endowment to `birth_atp` 48.0, basal cost 0.05, refill `generation_boundary_resource_bolus`,
  bolus 20.0, the 8 food patches, founder layout `food_patch_interleaved`, mating-locus lock on, global mate search,
  no outcross mate cap, chamber wait 2, timeout `fail`, `soft_k_multiple` 7, founder windows the JR5 cycle by global
  index. The sex ratio and T come from the v1 gate (m = 0.25: T = 11, bounds [1.2, 1.4667]).
- Basis: the pinned design entry defines `world_size` by the rule ceil(sqrt((1 + b) N)) (one cell for every organism
  alive in a step; the runner's room check is max(3, 1 + b) N) and `soft_k_multiple` = 1 + b, neither of which depends
  on N or m. At N = 50 the rule gives 19 (361 cells >= 350). b = 6 was set a priori for both m (`notes/NOTE.md:327`).
- Digests: one design record per (N, m) cell is written and pinned by digest in the v2 pre-pilot entry before any v2
  seed runs; the v2 realised-w pilot runs the N = 200, m = 0.5 record.

**Gap 2, whole-population extinction and census below N in E1.**
- Extinction: a population with no organism left before generation T is an exclusion, not a fit input, and counts
  toward the existing exclusion cap (20% of the cell, 8 of 40) together with early fixation; above the cap the cell is
  an instrument failure. Origin: the rule written for the v1 pilot (v1 `DEVIATIONS.md` entry of 2026-11-28, at
  `55ba551` of `jr5/pilot-gate-package`, `docs/prereg/jr5/DEVIATIONS.md:96-104`). As the 2026-11-29 correction
  (`:113-137`) records, it was chosen by the coordinating reviewer under the owner's general instruction, not by the
  owner, and the v1 gate values and extinction status were readable from 22:38:05, before the rule. v2 adopts the rule
  prospectively, before any v2 data exist, for every E1 cell (both N, both m) and for the v2 realised-w pilot; that is
  what makes it independent of the data it applies to.
- Census below N: the census keeps every offspring when fewer than N are born (no resampling up). The population stays
  in the fit, because the estimator already uses the asexual count out of the realised census (`PREREG.md:32`, a
  binomial GLM with per-generation totals). Each such generation is reported with the census, next to the estimate,
  like fixed and lost populations (`PREREG.md:39`). Expected under the v2 design: none. Every non-male recruit bears
  b = 6, so fewer than N births needs fewer than N/6 non-males, that is males above 5/6 of the census, against an
  expected male share of at most m (1 - p) <= 0.4 at m = 0.5.

## 4. Arms, virulence and endpoints (gaps 3, 4, 6, 7 and 8; closed with the owner-approved decisions of section 9)

The parasite schedule below was written before any pilot seed, in the pre-pilot review note `notes/NOTE.md` (RM-4
schedule, RM-5 and RM-6 rules, Task B decisions OD-B1 to OD-B3; one commit, 2026-11-21 16:38 +0300), and is carried
into v2 unchanged. The note is outside the v1 lock and was never enforced in code; v2 pins it by hash. OD-V2-3
(section 9, approved by the owner) confirms these recorded decisions as the v2 values, with four caveats.

**Gap 3, virulence values.**
- High: explicit lethal contact, kill probability s = 1 per matched host (`notes/NOTE.md:358`, OD-B2; engine opt-in
  `LifeLoopEcologyArm.kill_probability`). Low: kill probability q = 0.25 per matched host (`notes/NOTE.md:166-167`
  option (b), used as s = 0.25 in `notes/NOTE.md:229` and `:232`). A kill debits all remaining runtime ATP (reason
  `jr5_kill`); a matched host that survives the draw pays nothing. Kill draw u from
  `RNGManager(seed, "jr5-kill").fork("g<generation>/h<host id>")`, killed iff u < s.
- Basis: lethal damage is the only damage whose fitness cost is known without running the engine (s = 1), and a
  probabilistic kill gives a known s = q; a sublethal ATP debit has no a priori cost because newborn ATP varies
  (`notes/NOTE.md:139`). Tenability, derived, not tuned: with b = 6 and contact rate c = 1, a fully matched
  outcrossing line keeps b (1 - m) e^-1 = 1.10 >= 1 offspring per adult at m = 0.5 (1.66 at m = 0.25), and the
  worst-case survival at low virulence is 1 - 0.25 (1 - e^-1) = 0.842 (`notes/NOTE.md:327`, `:346`).

**Gap 4, parasite arms.** Shared schedule (`notes/NOTE.md:148-154`): k = 1 contact round per generation, P = N
parasites, c = kP/N = 1, exact window matching (OD1), contact lottery `RNGManager(seed, "jr5-contact").fork("g<g>/r0")`
with no arm in the name, P draws with replacement over hosts sorted by id, the engine's one-seat rule, order per
generation: host step, thin to N with the E1 fork, contact, remove ATP <= 0, passage, census. Founder parasite pool:
P copies of the modal founder window (`000000` at both N, `notes/NOTE.md:214`). Parasite mutation 0.25 per new
parasite per passage, one bit flip.
- `none`: no parasite pool and no contact (engine passage `absent`).
- `heat_killed`: the pool and the contact lottery are present, with the same draws as every other arm, but a contact
  never infects, kills or debits, and there is no passage (the pool stays the founder pool). Basis: a heat-killed
  parasite is exposure to parasite material that can neither infect nor reproduce; it controls for contact itself. In
  this engine contact without infection has no host effect, so `heat_killed` is expected to equal `none` up to random
  stream use; the contrast is reported, not tested.
- `fixed_low`, `fixed_high`: infection and kill on, no parasite evolution; the pool is reset to the founder pool after
  every passage (engine passage `frozen`: update off, debit on).
- `copassaged_low`, `copassaged_high`: infection and kill on; passage draws P new windows from the windows of the
  parasites that infected in this generation (from the current pool if none infected), each mutated with probability
  0.25 (engine passage `coevolve`: update on, debit on).
- `frozen_replay_low`, `frozen_replay_high`: in generation g the contact pool is `Pc(g)`, the ordered pool that
  contacted generation g in the copassaged run with the same seed, N and virulence, read from that run's contact
  snapshot `contact/g{g}`; no passage; the same lottery fork (`notes/NOTE.md:264`). The copassaged run of the same
  cell runs first; a replay whose archive digest does not match refuses.
- Basis: the engine's passage taxonomy (`absent`, `frozen`, `coevolve`; `closed_loop_hp_arm01.py` `ARM_TO_PASSAGE`)
  and the recorded RM-4 to RM-6 rules. E4 uses the analytic exact-match score and the window (H - 1, H)
  (`notes/NOTE.md:260-265`).

**Gap 6, E2 mutant.**
- Value: the uniparental mutant is the all-female asexual line, the same type as the E1 founder line (constants
  `gate_e1.founder` = `all_female_asexual`). It carries the v2 founder program and the outcross locus, and is marked by
  index at generation 0: organism i is asexual iff i % 5 == 0, so 0.2 N founders (40 at N = 200, 10 at N = 50). Windows
  follow the within-class rank rule OD-A (`notes/NOTE.md:250-256`). The introduction is at generation 0, the founding
  of the population; there is no later introduction.
- Basis: (i) the registered engine mode of the invasion arm, constants `host_mating_arm_modes.mixed_invasion`, has
  `self_mode` null, so no organism of that arm can self, which rules out a selfing mutant; (ii) the asexual mode is the
  only registered uniparental mode with `self_mode` null; (iii) v1 requires the realised E1 cost next to every
  maintenance statement (`PREREG.md:175`), which is meaningful only if the mutant's advantage is the one E1
  calibrates, and v1 states that a selfer's advantage is not 1/(1 - m) (`PREREG.md:31`); (iv) the intro frequency
  0.2 (constants `e2.intro_frequency`) equals the E1 founder frequency and uses the same marker rule.

**Gap 7, E5 extinction.**
- Value: a host population is extinct when its census is 0 at any generation g <= H. Per seed and cell: `extinct`
  (true or false) and `extinction_generation` (the first g with census 0, or none, censored at H). The E5 contrast is
  obligate self minus obligate outcross in the share extinct by H, per (parasite arm, virulence, N), paired by seed,
  with the paired BCa bootstrap of E2 at 95% (10,000 resamples, seed 12345). E5 is secondary and exploratory
  (`PREREG.md:64-67`); it enters no typed outcome, Holm family or claim.
- Basis: with discrete non-overlapping generations every parent dies in the step that makes its offspring, so a
  population that makes no offspring has census 0 at the next census; census 0 is therefore the absorbing state and
  needs no separate quasi-extinction threshold. Scoring at H with the generation recorded follows the registered
  horizon (`PREREG.md:110`).

**Gap 8, population design for the H = 100 runs.**
- Value: the v2 E1 design of the same N (gap 1), run for H generations, with the parasite schedule of gap 4 inserted
  into the generation as stated there. Census: thin uniformly without replacement to N when more than N recruits
  survive; keep every survivor when fewer survive (no resampling up), so contact kills are hard selection and E5
  extinction is possible. Census re-endowment to `birth_atp` applies to every kept recruit. Self arms use the same
  design with locus `000` and `mating_type_set` [hermaphrodite] (`PREREG.md:75`). Host mutation is 0 in every arm
  except the mutation-load arms, which use their registered grid {0, 0.01, 0.05} as the bit-flip rate.
- Basis: one generation clock for every JR5 host arm, so the E1 cost is in the same units as every maintenance
  statement (`notes/NOTE.md:66-68`); b = 6 was chosen for this schedule (`notes/NOTE.md:327`, OD-B1).
- Census rule for E2 values when the whole host population dies before H (OD-V2-2, section 9): the seed
  is an exclusion from E2 and counts toward the cap of the E1 rule (20% of the cell, `gate_e1.exclusion_cap_fraction`;
  12 of 60); above the cap the cell is an instrument failure (`gate_e1.on_exceed_exclusion_cap`). The paired E2
  contrast uses the seeds that survived to H in both arms; the dropped pairs are listed. Every cell reports its
  extinction count, the E5 contrast is reported next to E2, and the bounds and reports of the decision rule below
  apply. Effect on the estimand: E2 becomes the paired difference conditional on survival in both arms, and
  extinction need not be independent of the outcome (a population whose asexual class spread and then crashed drops
  out of one arm), so survivor pairing alone can move the difference in either direction.
- Decision rule (review of ae35fc0, N1, final 2026-12-12; estimand framework for intercurrent events, the
  intercurrent event being whole-host extinction at g <= H). Each E2 contrast is treatment minus control on the
  confirmatory vector, paired by seed. Both cells of a contrast run on the same seed, so survival to H is observed for
  every seed in both cells, and each seed belongs to one of four observed strata: S11 (survived in both), S01 (extinct
  in the treatment cell only), S10 (extinct in the control cell only), S00 (extinct in both).
  - Primary estimand (principal-stratum strategy): the mean paired difference in terminal uniparental frequency over
    S11, the survivor average causal effect of the seeds that survive under both conditions. Analysis: the registered
    E2 test of `PREREG.md`, unchanged, on the S11 differences.
  - Bounds (hypothetical strategy, assumption-free bounds for an outcome in [0, 1]): over S11, S01 and S10, every
    missing terminal frequency is set to an end of [0, 1]. `bound_low` scores extinct treatment seeds 0 and extinct
    control seeds 1; `bound_high` scores extinct treatment seeds 1 and extinct control seeds 0. S00 seeds have no
    outcome in either cell and enter neither bound. With S01 and S10 empty, both bounds are the primary analysis.
  - Decision (intersection-union): a directional E2 result, in either direction, counts only when the primary
    analysis, `bound_low` and `bound_high` all reject in that direction with the registered test; when none rejects
    the contrast is not significant; any other combination is inconclusive and supports no claim. In the Holm
    step-down of `PREREG.md` each contrast enters with p equal to the largest of the three two-sided t-test p-values,
    and at each step all three analyses use that step's alpha and BCa level.
  - Cap (OD-V2-2, unchanged): at most floor(0.2 x 60) = 12 extinct seeds in each cell and at most 12 seeds in S01,
    S10 and S00 together for each contrast; above either cap the contrast is an instrument failure.
  - Frozen replay: a `frozen_replay_*` seed whose copassaged source run went extinct at g < H has no contact pool
    after g. It is a structural exclusion of the frozen-replay cell (record field `replay_source_extinct_at`), counted
    toward that cell's cap and placed in S01, S10 or S00 by the same logic in every contrast that uses the frozen arm.
    The last pool is never held fixed, since that would invent a parasite schedule the copassaged run never had.
  - Run records: every E2 and E5 run record carries `extinct`, `extinction_generation` and, for an extinct run, its
    last census with a positive count (generation, census size, uniparental frequency). All cells of a contrast use
    the identical seed vector.
  - Reported, not decisional: per contrast the sizes of S11, S01, S10 and S00, with the exact two-sided McNemar test
    of S01 against S10 (does the treatment change survival); the same-score pair (every extinct seed 0 in both cells,
    then 1; the analysis of the 2026-12-05 draft); a tipping-point grid that scores extinct treatment seeds v_T and
    extinct control seeds v_C over {0, 0.25, 0.5, 0.75, 1}^2 and marks where the registered test rejects in each
    direction; the last census of every extinct run; the E5 contrast.
  - Horizon pilot: it records `extinct` and `extinction_generation` and reports the count; that count never sets or
    adjusts a cap, a bound or this rule.
  - Basis: the paired seed design makes the principal strata observed, so the survivor effect is identified without
    monotonicity or other untestable assumptions; extinction is an intercurrent event that may depend on the
    treatment, so a conclusion about the full vector is kept only if it holds at the sharp worst-case bounds of the
    missing outcomes (best-worst and worst-best case completions); a claim that needs several tests to reject
    together is an intersection-union test whose p-value is the largest of its parts. A same-score pair is not a
    worst-case bound when both cells lose seeds, and is reported only. Effect on the estimand: E2 is the survivor
    average causal effect, and a directional E2 result is in addition robust to any value the extinct seeds could
    have had. The rule is antisymmetric in treatment and control, so it favours neither direction; its cost is power,
    and it turns a result that depends on the extinct seeds into `inconclusive` in either direction. No seed, N, H,
    alpha or cap changes. Code (v2 only; the v1 verdict is unchanged): `src/codontrace/claimgate/jr5_v2_e2.py`.

## 5. Seeds

v2 uses one fresh block, 14000 to 14999, with the same layout as v1. No v1 seed is reused, including the v1 blocks
that never ran. The whole block is reserved in code (`jr5_v2.V2_RESERVED_SEED_RANGE`, pinned to the table below by a
test): smoke mode, pilot mode and the boot guard of every JR5 engine boot path (`check_smoke_seeds`,
`check_pilot_seeds`, `_guard_boot`, hence `build_population` and every seed run) refuse it until the v2 lock and a
reviewed v2 runner exist.

| Block | Range | Use |
|---|---|---|
| Confirmatory | `14001–14060` | the same 60-seed vector in every v2 E2, E5 and alternative cell |
| E1 calibration | `14101–14180` | m = 0.5 uses the first 40, m = 0.25 the last 40, at both host N |
| Realised-w pilot | `14201–14240` | v2 E1 instrument check before any confirmatory seed; never confirmatory |
| Horizon pilot | `14901–14930` | horizon and timing only; never confirmatory |

Disjointness, checked by `tests/test_jr5_prereg_v2.py`:
- from every v1 JR5 block (13001 to 13060, 13101 to 13180, 13201 to 13240, 13901 to 13930) and from the whole
  13000 to 13999 range that v1 kept for registered JR5 runs;
- from every sealed range in the v1 constants (0 to 149 and the others listed at `PREREG.md:104`, up to 90001 to 90003);
- from the unregistered seeds already used for the v1 diagnosis and probes (20001 to 20020, 20101, 20501, 20502) and
  from 40000 and above, used by engine tests;
- from every range or single seed written in any other `docs/**/*PREREG*.md` file.
- A repository scan of `docs`, `src`, `tests`, `scripts` and every remote branch on 2026-12-05 found no seed use in
  14000 to 14999.

Seed rules of `PREREG.md:103-106` hold for the v2 blocks: no confirmatory arm uses a subset of the vector, a killed
run is re-run on the same seed and never replaced.

## 6. Horizon H (closes gap 5)

- Rule unchanged (`PREREG.md:110`): H = max(100, ceil(max(host replacement, parasite replacement, fitness delay))),
  cap 200, refused above the cap and never shortened.
- Measurement, fixed now: on the v2 horizon pilot block, after the v2 realised-w pilot passes. Host replacement is
  the census over the recruits kept after thinning (1 by construction under the discrete census; recorded as an
  invariant). Parasite replacement is the parasite census over parasite births per host generation (1 with k = 1).
  Fitness delay is the RQ-v2 phase 6 rule on copassaged-high probes of 200 host generations at both N. The lag is 1
  and the E4 window is (H - 1, H) (`notes/NOTE.md:70-76`).
- Probes, per seed and N: the E2 `copassaged_high` arm (pressured) and the E2 `none` arm (absent), 200 generations
  each, same seed. The birth-rank sign of a generation is the sign of (offspring per uniparental mother - offspring per
  other mother) over the mothers alive when the step began, missing when either class has no member; the per-seed
  delay is the first generation whose pressured sign differs from the absent sign, missing values skipped
  (`rq_mechanism_v2_phase6.fitness_response_delay`). The fitness delay of N is the median of the measurable per-seed
  delays at that N; H takes the larger N value.
- Edges of the delay, as the runner computes them: the median of N is taken over the kept seeds whose delay is
  measurable, with no minimum number of such seeds (one measurable seed is enough, and an even count takes the mean of
  the two middle values). If no kept seed at either N has a measurable delay, that N contributes no delay, and if no
  N does, H takes the floor of 100 and the horizon gate passes (unless the extinction cap failed).
- Extinction in the horizon pilot, fixed before the pilot and with no imputation: a seed whose probe population (either
  probe) reaches census 0 is recorded with its extinction generation, left out of the delay and counted toward a cap of
  floor(0.2 x 30) = 6 seeds per N. Above the cap the horizon gate fails closed and the chain stops. Extinctions are
  reported only; they never tune H, the cap or any rule.
- The horizon stage anchors its run records and decision on the commitments branch (block 14901-14930, attempt 1)
  before any confirmatory seed; the main stage reads H only from that verified anchor and refuses without it. The value
  and the horizon-pilot outputs are copied into `DEVIATIONS_V2.md` in the report. It is a measured value under a
  registered rule, not a choice; the horizon pilot never enters E2, E5 or a claim.

## 7. Full grid and verdict (gap 9; closed with the owner-approved decision OD-V2-1 of section 9)

- Unchanged: the verdict needs the full grid of 3,760 runs (`PREREG.md:85-92`); there is no partial verdict.
- Added: before phase 5 starts, a reviewed runner exists for every grid cell: E1, E2 (8 parasite arms), E5, mutation
  load, uniform tax, recombination off, migration on and sex ratio 0.25. Each runner reads its design record and
  founder program from the v2 pins and checks their digests; none hard-codes a seed range or genome.
- Run records: E5 records carry `extinct` and `extinction_generation` (gap 7). The verdict checks that every E5 run is
  present and well formed, and does not use E5 in any typed outcome. Every H run record (`jr5_v2_hp`) carries
  `extinct`, `extinction_generation`, the last census with a positive count (generation, size, uniparental frequency;
  extinct runs only), `replay_source_extinct_at` (frozen replay only), the contact, infection, kill and immigrant
  totals, the largest ledger residual and a journal digest, and is content-addressed. All cells use the one
  confirmatory seed vector 14001-14060. The copassaged runs finish before the frozen replays that read their pools.
- Mutation-load endpoint: `log_terminal_fitness` is the log of the offspring per adult in generation H (births of the
  last step over the census before it), the realised per-capita output; missing for an extinct run.
- Run-time checks in the H runs: every parent is replaced each step, a killed host keeps no ATP and leaves the census,
  the census never exceeds N, and the world ledger closes within the registered residual; any break stops the run.
  The E1 auxiliary checks A1-A3 are counted and reported in the H runs, not used as stops (kills and parasites change
  who bears).
- Parasite passage stream: `RNGManager(seed, "jr5-passage").fork("g<g>")`, shared by both virulence levels, so low and
  high differ only in s. The engine's own contact pairs parasites round-robin, so the schedule of gap 4 is applied by
  the campaign layer on a host population booted with no engine parasite.
- E1 commitments: each (m, N) cell has its own key (block 14101-14180 plus the cell suffix); all four plan anchors
  (design digest, seeds, T) are pushed before the first E1 seed, and each cell's withheld fits get their own anchor
  before the gate reads them.
- E2 family: after the confirmatory records are anchored, the four E2 contrasts (copassaged minus fixed at each N and
  virulence) are computed on the decision rule of section 4 with the registered paired t test and paired BCa interval
  of `PREREG.md`, unchanged.
- Alternative arms:
  - Uniform tax: the RM-5 rule (`notes/NOTE.md:225-232`): the shared contact lottery selects hosts, each selected host is
    killed with probability s (1 high, 0.25 low) with the shared kill draw, genotype-blind, no passage; matched per
    infection, with its larger total burden recorded (`notes/NOTE.md:267-268`, OD-C).
  - Recombination off: `recombination_prob` = 0.0 in `SexualRecombinationConfig` with `diploid_meiosis` on, so each
    gamete is one whole homolog: segregation stays, crossover is off. Every other setting is the mixed-invasion arm's.
    Basis: the engine's existing crossover switch (`birth.py`, `recombination_prob` gates the meiotic crossover).
    Parasite arm of the recombination-off and migration-on cells: `copassaged` at the cell's virulence, the treatment
    arm of E2; the constants give these cells only a virulence level.
  - Migration on (OD-V2-1, section 9): host-side immigration only. Every generation, after the census
    and before contact, the census keeps N - M recruits and M = 1 immigrant joins, at both N (constant Nm; 0.5% of
    N = 200, 2% of N = 50). Immigrant k of generation g is drawn uniformly, with replacement, from the frozen founder
    pool (the founders as booted: the v2 founder genome, their windows and the registered founder class mix, 0.2 N
    asexual) by `RNGManager(seed, "jr5-migration").fork("g<g>/i<k>")`; it gets a new id `m<g>-<k>`, its sex by the
    registered founding rule, runtime ATP `birth_atp` 48 credited from `source:jr5_migration` in the world ledger, and
    one journal row; the step record carries the immigrant count and the journal digest, so replay covers it. An extinct
    population receives no immigrant (census 0 stays absorbing for E5). Every other setting is the mixed-invasion arm's.
    Each immigrant gets a birth record at the tick it joins, as a recruit has, so the max-age rule of the discrete model
    removes it at the next step like every other member (without one its birth tick was unknown and it never aged out).
    Code: `jr5_v2.apply_host_migration`, `PopulationDesign.migrants_per_generation` (default 0, off, left out of the
    design record); values: `jr5_prereg_v2_constants.json`, `migration_on`; record check:
    `jr5_v2_e2.check_migration_record`.
    - Power at N = 200 is a design property: one immigrant in 200 is weak gene flow, and the arm may not differ
      detectably from the no-migration arm; that is reported as such and not compensated by any change of M.
    - Direction of bias: immigrants come from the founder mix, so they re-seed both classes at the founder frequency
      0.2 every generation. This pulls the terminal uniparental frequency toward 0.2 in every arm, keeps either class
      from staying fixed or lost, and so shrinks the copassaged-minus-fixed difference toward 0 in either direction
      (toward the null, against a positive and against a negative result alike).
  - Sex ratio 0.25: the fixed-high and copassaged-high arms with m = 0.25, design of gap 8.

## 8. Freeze and order of work

1. This draft is frozen now by its record (`PREREG_V2.record.json`), which hashes this file, the v2 constants
   (`jr5_prereg_v2_constants.json`), v1 `PREREG.md`, the v1 constants and their packaged runtime copy,
   `RED_QUEEN_CLAIM_PATH.md`, `REFERENCES.md`, `notes/NOTE.md`, the two proposal files, the v1 power script,
   `scripts/jr5_pilot_expected_w.py`, the two diagnosis test files and the registered fit (`tests/_jr5_e1_fit.py`),
   and the JR5 code the v2 runs use: `jr5_v2.py`, `jr5_realised_w_pilot.py`, `jr5_e1_gate.py`,
   `claimgate/jr5_verdict.py` and `claimgate/jr5_v2_e2.py`, the engine files the v2 founder and its checks rely on
   (`genesis/closed_loop_hp_arm01.py`, `genesis/birth.py`, `genesis/population.py`), the v2 code tests
   (`tests/test_jr5_v2_code.py`) and their basis and analysis note (`notes/V2_CODE_TESTS.md`). The record digest is pinned in two files the record does
   not hash (so no file hashes its own digest): `tests/test_jr5_prereg_v2.py` and
   `src/codontrace/campaigns/jr5_v2_pin.py`. The test also pins the sha256 of this file; any edit fails until a
   reviewed commit writes a new record. A v2 design boots only after the record re-hashes from disk to the pinned
   digest (`jr5_v2.verify_v2_record`), so the check is on the run path, not in the tests only. At the lock the record
   may also carry an external time-stamp (`python -m codontrace.preregistration stamp`) or a commitment anchor.
2. Tester review and a new record (section 9 was approved by the owner on 2026-12-05): that commit is the v2 lock.
3. Engine and runner work for the v2 founder, the v2 boot check, the run-time checks A1 to A3, host migration and the
   v2 design records, default off, with no regression of any v1 digest or sealed replay. Done in code for the
   founder, the boot check, the record check on the run path, A1 to A3, migration and the E2 exclusion path; the v2
   design records and the v2 runners for every grid cell are still to be written.
4. `DEVIATIONS_V2.md` pre-pilot entry naming the v2 design digests ("Pilot seeds run before this entry: none.").
5. v2 realised-w pilot, then the horizon pilot, then E1, then phase 5. Nothing runs on a v2 seed before step 4.

## 9. Owner decisions

Made by the coordinating reviewer under the owner's delegation on 2026-12-05, from the evidence note of the same day
(options, basis and recommendation for each). Approved by the owner on 2026-12-05. Each one defaults to the v1 or
review-note value wherever one exists, so none was chosen with the failed pilot in view.

- OD-V2-1, migration-on arm: option A of the evidence note. Host side only; M = 1 host immigrant per
  generation at both N (constant Nm); source the frozen founder pool (registered founder genome and founder class
  mix); timing after the census and before contact. Full rule in section 7. v1 registers no rate, source or timing,
  so no v1 value exists here; the basis is experimental and simulation practice (a count of migrants per generation
  when N differs; migrants enter at the start of a selection round from a frozen source) and the engine. Default off
  in code.
- OD-V2-2, E2 when the whole host population dies before H: exclusion counted toward the v1 cap (20% of
  the cell); above the cap the cell is an instrument failure; report the extinction counts, the E5 contrast and the
  0/1 sensitivity pair. Full rule in section 4, gap 8. The cap and the failure action are the v1 values.
- OD-V2-3, review-note decisions: all thirteen are confirmed unchanged as the v2 values: OD1 exact
  matching (`notes/NOTE.md:158-160`), OD2 founder windows 1 bit apart (`:161-165`), OD3 low-virulence kill q = 0.25
  (`:166-167`), OD-A within-class rank (`:250`), OD-B analytic E4 score (`:260`), OD-C per-infection matching
  (`:267`), OD-B1 EC-1 to EC-3 with b = 6 (`:357`), OD-B2 high virulence an explicit kill (`:358`), OD-B3 global mate
  search (`:359`), k = 1 (`:148`), P = N (`:149`), c = 1.0 (`:150`), parasite mutation 0.25 (`:154`). All were in the
  repository in one commit of 2026-11-21 16:38 +0300, seven days before the v1 pilot (2026-11-28 22:34). Caveats,
  disclosed here:
  1. several sections of the note are restored from the work record and are not byte-identical copies of the lost
     file (`notes/NOTE.md:3`, `:5`, `:13`, `:118`, `:182`);
  2. "locked" in the note means relayed as decided through the coordinating reviewer; the file carries no direct
     owner confirmation, and the note is outside the v1 lock;
  3. c = 1.0 was provisional until Task B (`notes/NOTE.md:271`; tenable under EC-1 to EC-3 with b = 6, `:346`);
  4. q = 0.25 was introduced as an example (`:166-167`) and later used as the value.
  The commit date is the commit's own metadata; the remote push time is the stronger timing evidence.
