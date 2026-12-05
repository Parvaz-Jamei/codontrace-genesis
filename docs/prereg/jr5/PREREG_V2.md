# JR5 preregistration v2 (draft): corrected E1 founder design on fresh seeds

Status: DRAFT v2-d1, frozen by sha256 in `PREREG_V2.record.json` (written by `python -m codontrace.preregistration hash`)
and pinned by `tests/test_jr5_prereg_v2.py`. Not yet the lock: it becomes the lock only after the tester has reviewed
it, the owner has seen it and every item marked OWNER DECISION REQUIRED (section 9) is filled in by a later reviewed
commit that writes a new record. Nothing has been run for v2. No seed of the v2 block (section 5) runs before that
lock.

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
| Mechanism | Mendelian segregation load at the executed codon pair. The v1 founder program `101 111 000 100 000` is read by the diploid model as two homologs (even and odd codons). At codon pair 0, the only pair a 2-token life executes, every founder is heterozygous: allele A = `101` (EAT_LUMEN) on the even homolog, allele B = `111` (COPY_SELF) on the odd homolog. An A/A zygote has no COPY_SELF codon and never reproduces, so A is a recessive sterile allele at q0 = 1/2. Under random union q_g = q0 / (1 + g q0), so the A/A share of sexual census g is F_g = 1/(g + 1)^2 and the asexual odds grow by w_g = (1/(1 - m)) / (1 - F_{g-1}) per step: 2, 8/3, 9/4, 32/15, 25/12 at m = 0.5. The registered bias-reduced fit to the noise-free expected counts (N = 200, p0 = 0.2, T = 5) gives 2.2685, above the 2.2 bound, so the excess is in the expectation, not in sampling noise. The individual-based model in `scripts/jr5_pilot_expected_w.py` gives a median 90% interval over 40 populations of [2.239, 2.352] and a pass probability of 0.000; its constant w = 2 control passes with probability 1.000. |
| Evidence on this branch | `tests/test_jr5_pilot_diagnosis.py` (A/A zygote has no COPY_SELF codon; a heterozygous founder transmits A with probability 1/2; A/A hermaphrodites never bear and every mother bears a full brood; expected per-step odds ratios and the 2.2685 gate ratio). `tests/test_jr5_ec3_homozygous_founder.py` (the locked EC-3 text, `notes/NOTE.md:325`, fails for 50 of 50 v1 founders; strict xfail). `scripts/jr5_pilot_expected_w.py` (numpy model). `proposals/EC3_HOMOZYGOUS_FOUNDER.md` sections 1-4 and 7. |
| Reason | Falsified auxiliary assumption: v1 assumed that the genome model adds at most a small load to the cost of males (`PREREG.md:125`). It adds a sterile segregant class at the executed pair, so E1 could not measure the cost of males. Under v1 this is an instrument failure, not an engine defect: the engine follows its diploid model as written. |
| Timing (what was known when) | The diagnosis, the proposal and this v2 draft were all written after the v1 pilot gate value had been computed and read (the readers are listed in the v1 `DEVIATIONS.md` entries of 2026-11-28 on branch `jr5/pilot-extinction-rule`). The v2 founder is derived in section 2 from the locked text and the engine alone (EC-3, executed tokens, single manipulated factor); the expected w under the v1 founder is kept separate and is not used to choose the v2 founder. No seed of the v2 block has run. |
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
- Consequences, stated before any v2 run: EAT_LUMEN is no longer executed, so food and the bolus are inert in every
  arm; no food, bolus, ATP or design value is changed. The census re-endowment to `birth_atp` 48 (EC-2) gives every
  recruit the same start as now.
- Boot check, v2: every founder is homozygous over the coding prefix (pairs (0, 1) and (2, 3)), all founders carry the
  same prefix, and COPY_SELF is among the executed tokens; a run refuses at boot otherwise. This replaces the weaker
  v1 check, whose docstring allows the two homologs to differ (`src/codontrace/campaigns/jr5_realised_w_pilot.py`,
  `check_founder_coding_prefixes`). Implementation sketch: `proposals/EC3_HOMOZYGOUS_FOUNDER.md` section 5.
- Genome in code: unchanged by this draft. The v2 founder is opt-in (`PopulationDesign.founder_program`, default
  unset so every v1 design digest and sealed replay is byte-identical) and is built and reviewed before the v2 lock.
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
pair and no new variation in E1 (host mutation 0), so E1 measures the cost of males alone. Auxiliary assumptions of
E1, each with the check that would falsify it: (A1) no sterile segregant at the executed pair (boot check, section 2,
and a per-generation run-time check that every non-male recruit executes COPY_SELF); (A2) equal fecundity per mother
(every mother bears exactly b; run-time check already in the runner); (A3) pairing success about 1 (global search,
`DISCRETE_CENSUS_MATE_SEARCH`). A failed check stops the run and is an instrument failure. The realised-w pilot rule of
`PREREG.md:132` is unchanged (bounds, estimator, one logged engine-defect fix with one re-run on the same v2 pilot
seeds, otherwise instrument failure).

**Gap 1, E1 population design at N = 50 and at m = 0.25.**
- Value: the pinned v1 discrete census design (v1 `DEVIATIONS.md` entry of 2026-11-28, design digest
  `jr5_e1_population_design:bd493d5b...`) with two changes only: the v2 founder program (section 2), and, at N = 50,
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
  an instrument failure. Basis: the owner's rule for the v1 pilot (v1 `DEVIATIONS.md` entry of 2026-11-28 on branch
  `jr5/pilot-extinction-rule`), decided before any pilot output was seen; v2 applies it to every E1 cell, both N and
  both m, and to the v2 realised-w pilot.
- Census below N: the census keeps every offspring when fewer than N are born (no resampling up). The population stays
  in the fit, because the estimator already uses the asexual count out of the realised census (`PREREG.md:32`, a
  binomial GLM with per-generation totals). Each such generation is reported with the census, next to the estimate,
  like fixed and lost populations (`PREREG.md:39`). Expected under the v2 design: none. Every non-male recruit bears
  b = 6, so fewer than N births needs fewer than N/6 non-males, that is males above 5/6 of the census, against an
  expected male share of at most m (1 - p) <= 0.4 at m = 0.5.

## 4. Arms, virulence and endpoints (closes gaps 3, 4, 6, 7, 8)

The parasite schedule below was decided before any pilot seed, in the review note `notes/NOTE.md` (RM-4 schedule,
RM-5 and RM-6 rules, Task B decisions OD-B1 to OD-B3), and is carried into v2 unchanged. The note is outside the v1
record; v2 pins it by hash. OWNER DECISION REQUIRED OD-V2-3 (section 9) asks the owner to confirm that these recorded
decisions are the v2 values.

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
- Census rule for E2 values when the whole host population dies before H: OWNER DECISION REQUIRED OD-V2-2.

## 5. Seeds

v2 uses one fresh block, 14000 to 14999, with the same layout as v1. No v1 seed is reused, including the v1 blocks
that never ran.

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
- The value is written in `DEVIATIONS_V2.md` with the horizon-pilot outputs before any confirmatory seed. It is a
  measured value under a registered rule, not a choice; the horizon pilot never enters E2, E5 or a claim.

## 7. Full grid and verdict (closes gap 9)

- Unchanged: the verdict needs the full grid of 3,760 runs (`PREREG.md:85-92`); there is no partial verdict.
- Added: before phase 5 starts, a reviewed runner exists for every grid cell: E1, E2 (8 parasite arms), E5, mutation
  load, uniform tax, recombination off, migration on and sex ratio 0.25. Each runner reads its design record and
  founder program from the v2 pins and checks their digests; none hard-codes a seed range or genome.
- Run records: E5 records carry `extinct` and `extinction_generation` (gap 7). The verdict checks that every E5 run is
  present and well formed, and does not use E5 in any typed outcome.
- Alternative arms:
  - Uniform tax: the RM-5 rule (`notes/NOTE.md:225-232`): the shared contact lottery selects hosts, each selected host is
    killed with probability s (1 high, 0.25 low) with the shared kill draw, genotype-blind, no passage; matched per
    infection, with its larger total burden recorded (`notes/NOTE.md:267-268`, OD-C).
  - Recombination off: `recombination_prob` = 0.0 in `SexualRecombinationConfig` with `diploid_meiosis` on, so each
    gamete is one whole homolog: segregation stays, crossover is off. Every other setting is the mixed-invasion arm's.
    Basis: the engine's existing crossover switch (`birth.py`, `recombination_prob` gates the meiotic crossover).
  - Migration on: OWNER DECISION REQUIRED OD-V2-1.
  - Sex ratio 0.25: the fixed-high and copassaged-high arms with m = 0.25, design of gap 8.

## 8. Freeze and order of work

1. This draft is frozen now by its record (`PREREG_V2.record.json`), which hashes this file, v1 `PREREG.md`, the v1
   constants, `RED_QUEEN_CLAIM_PATH.md`, `REFERENCES.md`, `notes/NOTE.md`, the two proposal files, the v1 power script,
   `scripts/jr5_pilot_expected_w.py`, and the two diagnosis test files. A test pins the record digest and the sha256
   of this file; any edit fails the test until a reviewed commit writes a new record.
2. Tester review, owner review, owner decisions of section 9 filled in, new record: that commit is the v2 lock.
3. Engine and runner work for the v2 founder, the v2 boot check and the v2 design records, default off, with no
   regression of any v1 digest or sealed replay.
4. `DEVIATIONS_V2.md` pre-pilot entry naming the v2 design digests ("Pilot seeds run before this entry: none.").
5. v2 realised-w pilot, then the horizon pilot, then E1, then phase 5. Nothing runs on a v2 seed before step 4.

## 9. Owner decisions required

- OWNER DECISION REQUIRED OD-V2-1: migration-on arm. No rate, source pool, timing or migrant genotype is registered in
  v1, in the constants or in the review note, and none follows from the engine. Placeholder: `migration_rate` =
  [OWNER], source = [OWNER], timing within the generation = [OWNER].
- OWNER DECISION REQUIRED OD-V2-2: E2 value of a seed whose whole host population dies before H (terminal
  uniparental frequency undefined). Placeholder: rule = [OWNER] (for example: exclude and count against a cap, or
  score as a separate outcome). No rule is derived here because each choice changes the E2 estimand.
- OWNER DECISION REQUIRED OD-V2-3: confirm that the recorded review-note decisions (OD1 exact matching, OD2 window
  cycle, OD3 q = 0.25, OD-A, OD-B, OD-C, OD-B1 to OD-B3, k = 1, P = N, c = 1.0, parasite mutation 0.25) are the v2
  values. They were recorded before any pilot seed and are used above unchanged.
