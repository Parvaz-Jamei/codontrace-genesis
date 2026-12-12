# JR5 v2 code round: scientific basis and post-run analysis of the new tests

Phase: review of the v2 draft at 4c310fd (findings F1-F5, P1-P4, Lows L1-L8) and the provisional decisions
OD-V2-1 to OD-V2-3. Written 2026-12-05 (Asia/Amman, UTC+3). This note is hashed by the v2 record (review N8)
since the N1-N9 round. Each test docstring states its own basis
and derived expected value; this note adds the background (prior practice and published work, in plain words) and
what the result shows. Engine steps in these tests run only on seed 31411, outside every registered, sealed, v2,
probe and engine-test range; no census series, asexual count or w is read.

## Background, per test group

**Reserved v2 seed block (F1; `test_every_jr5_boot_path_refuses_every_v2_block_seed`,
`test_seeds_just_outside_the_v2_block_are_not_v2_seeds`,
`test_reserved_range_constant_matches_the_prereg_v2_table_and_constants`).** Preregistration guidance for
simulation studies asks that the random seeds of the confirmatory runs be fixed in advance and kept apart from any
exploratory or pilot seed, so that no confirmatory seed can be looked at before the plan is locked. Recent work on
preregistering computational studies treats a reservation that lives only in prose as weak, because nothing stops a
helper script from using the seed; the v1 log records one such case. The tests therefore check the reservation at
every boot path, at both ends of the range and at the first and last seed of every block (boundary testing), and pin
the code constant to the table and the constants file so the three cannot drift apart.

**Homozygous founder and its boot check (P1; `test_v2_boot_check_accepts_the_v2_founder_and_refuses_each_broken_condition`,
`test_v1_designs_and_the_boot_default_are_unchanged`, `test_v2_design_boots_homozygous_founders_that_meet_ec3`).**
Under Mendelian segregation a founder heterozygous at a locus whose recessive allele is sterile makes a quarter of
its selfed zygotes sterile, and the sterile share then decays with the inbreeding coefficient of the line; that is
the load that moved the v1 realised-w ratio away from the cost of males. Experimental evolution normally starts
from one genetically uniform ancestor so that the treatment is the only difference between lines. The check refuses
each way a founder could reintroduce the load (a heterozygous pair 0 or pair (2, 3), founders that differ, a prefix
whose executed tokens hold no reproduction instruction), and the default-off test shows the v1 designs and digests
are unchanged (no regression).

**Record checked on the run path (P2; `test_v2_record_is_verified_on_the_run_path`, `test_v2_record_pin_in_code_equals_the_test_pin`).**
Reproducible pipelines check the checksums of their inputs before they run, not only in a test suite; a frozen
protocol is only binding if the code that runs refuses a changed protocol. The test changes one hashed file, removes
the record, and changes the pin, and expects a refusal before any engine boot each time.

**Brood of exactly six per mother (P3; `test_v2_founder_executes_copy_self_twice_and_every_mother_bears_exactly_six`).**
The classic two-fold cost of males: when every female or hermaphrodite bears the same brood and males bear none, an
all-female line grows faster by 1/(1 - m), where m is the male share. The cost is exact only if fecundity per mother
is equal and every non-male pairs. The test checks those two premises on a real engine step.

**Run-time auxiliary checks A1-A3 (P4; `test_auxiliary_check_counts_count_each_violation`,
`test_v2_run_records_and_checks_a1_a3_every_generation`).** In the philosophy of testing, a failed prediction can be
blamed on an auxiliary assumption rather than on the hypothesis; preregistration practice answers this with
manipulation checks and outcome-neutral checks fixed in advance with exact thresholds. A1 (no sterile recruit), A2
(equal fecundity) and A3 (pairing success 1) are those checks for E1; each threshold is exactly zero violations,
derived from the design (global mate search, no mate cap), not set by judgement.

**Host migration (OD-V2-1; `test_migration_is_off_by_default_and_needs_a_v2_design`,
`test_migration_off_keeps_the_v1_step_record_keys`, `test_one_host_immigrant_per_generation_from_the_frozen_founder_pool`,
`test_an_extinct_population_receives_no_immigrant`,
`test_check_row_refuses_a_census_or_journal_that_does_not_match_the_immigrants`,
`test_migration_constants_match_the_code_and_the_record_check`).** In the island model the genetic effect of
migration depends on the number of migrants per generation (N m), so a fixed count keeps the effect equal across
population sizes. Coevolution experiments with migration add immigrants from a frozen ancestral stock at the start of
a selection round, and current forward simulation software adds migrants at a defined point of the life cycle with
their own random stream. The tests check the count, the timing (after the census), the frozen source, the derived
random draw, energy booked from a named source with a closed ledger, replay (same journal digest twice), no rescue
of an extinct population (extinction stays absorbing for E5), and that the default is off.

**E2 exclusion path (OD-V2-2; `test_exclusion_cap_is_the_v1_fraction_exactly`,
`test_extinct_seeds_are_excluded_counted_and_capped`, `test_contrast_pairs_survivors_and_reports_the_0_1_sensitivity_pair`,
`test_v2_e2_run_validation_and_the_v1_verdict_is_untouched`).** Replicate lines that go extinct have no terminal
frequency; experimental-evolution reports exclude them and report how many, and preregistration guidance asks for a
fixed exclusion cap and an instrument-failure action decided in advance. Best-case and worst-case imputation (score
every missing value 0, then 1) is the standard bound for a missing outcome. The tests check the cap arithmetic at the
boundary (12 of 60 allowed, 13 not), the paired contrast on survivors, the two sensitivity vectors and that the v1
verdict does not use the v2 path.

**Draft wording (F2, F4, F5; `test_v2_is_a_draft_with_owner_approved_decisions`,
`test_v2_states_who_chose_the_extinction_rule_and_what_prompted_the_founder_change`).** Transparency guidance for
preregistration asks that a revision state what was known when each rule was written and who chose it; a rule chosen
after the outcome was readable can only be adopted prospectively for new data. The tests pin those statements and,
when the cited commit is present, check that the cited log lines carry the cited entries.

**Build-time v2 check, path inventory and probe seed (review N5;
`test_build_population_runs_the_v2_boot_check_for_a_v2_design`,
`test_every_path_named_in_the_diagnosis_script_docstring_exists`, `test_probe_seed_is_unregistered`).** A check that
lives in a separate boot helper protects only the callers that use it; testing the public build entry point with a
deliberately wrong input (a heterozygous v2 program) is the standard way to show the check sits on the path every run
takes. Documentation that names files is checked against the tree because a renamed or deleted file silently breaks
a reviewer's ability to rerun a diagnosis (reproducibility guidance asks that every artefact a report cites can be
found). A probe seed is useful only if it cannot collide with a registered or sealed seed, so the test reads the
ranges from the constants instead of trusting a comment.

**E2 decision rule (review N1 and N4, final rule; `test_contrast_cap_applies_to_the_pairs_a_contrast_drops`,
`test_directional_result_needs_survivor_pairs_and_both_bounds_to_agree`,
`test_instrument_failure_in_the_control_cell_only_fails_the_contrast` and the eight final-rule tests from
`test_same_score_pair_is_not_a_worst_case_bound_when_both_cells_lose_seeds` to `test_v2_e2_run_last_census_validation`).**
When outcomes go missing for reasons that may depend on the outcome (a line that crashed after its asexual class
spread), an analysis of the survivors alone can be biased in either direction. Principal-strata reasoning splits the
seeds by which arms kept a value (both, treatment only, control only, neither) and keeps the comparison inside the
stratum where both are observed. For a bounded outcome the sharp worst-case bounds score the missing values at
opposite extremes in the two arms (missing treatment 0 and missing control 1, then the reverse); a conclusion held at
both bounds holds whatever the missing values were, while scoring both arms the same extreme is not a bound once both
arms lose seeds (the first final-rule test shows the counter-example). An intersection-union test rejects only when
each component rejects, so its p-value is the largest component p, and Holm orders contrasts by that p. The exact
McNemar test is the standard paired test of discordant binary outcomes, here extinction in one arm only, and a
tipping-point grid shows which scorings of the missing seeds would change the call, as regulatory guidance on
missing-data sensitivity asks. A cap fixed in advance must bound what the contrast loses, not only what each arm
loses, because the paired analysis drops the union of both arms' missing seeds; the cap is taken from the full seed
count.

**Engine-level seed reservation and default-path pin (review N2 and N7;
`test_engine_boot_refuses_a_v2_seed_with_a_non_default_founder_unless_the_lock_was_checked`,
`test_default_engine_path_digests_on_an_unsealed_seed_are_pinned`).** Defence in depth puts a reservation in the lowest
layer that can enforce it, while keeping the dependency direction (the engine holds its own constant and imports no
campaign). A regression pin hashes a deterministic history before and after a change; only float-free journals are
hashed so the pin is the same on every supported Python.

## Post-run analysis

Runs of 2026-12-05 (Asia/Amman), one worker, clean virtual environment with the package installed editable at
the version of `pyproject.toml`. Full-suite counts are in the commit report; the analysis here is per test group.

- Reserved seed block: every boot path refused all nine probe seeds (both ends of 14000-14999 and the ends of the
  four blocks) and accepted 13999 and 15000 as non-v2 seeds. Removing the range check, opening its ends, or dropping
  the smoke or pilot guard each made a test fail; dropping the extra first line of the boot guard did not, because
  the boot guard then calls the smoke or pilot guard, which refuse the same seeds (an equivalent change, kept as
  defence in depth). The reservation therefore holds on every path the runner has today.
- Homozygous founder: the v2 founder passed; each of the four broken founders was refused with its own message;
  50 booted v2 founders met the EC-3 check that all 50 v1 founders fail; the v1 design digest stayed bd493d5b...
  Dropping any one condition of the check, or running the v1 check for a v2 design, made a test fail (the last one
  only after the build-time test with a heterozygous v2 program was added; it showed that the v1 check alone lets a
  heterozygous founder through, which is the v1 defect).
- Record on the run path: the checkout verified to the pin; a changed file, a missing record and a wrong pin were
  each refused, the last before any engine boot. The pin in code equals the pin in the test.
- Brood of six: both executed tokens of every founder were COPY_SELF at 48 ATP; after one step every bearer bore
  exactly 6, every non-male bore and no male bore, so both premises of the exact cost of males held on the engine.
- A1-A3: the unit cases gave exactly the derived counts; a blinded three-generation run recorded all three checks
  as passed in each generation after the founders, and recruits made to execute no COPY_SELF stopped the run with an
  A1 error that withheld every count.
- Migration: off by default (v1 step keys and design record unchanged); with M = 1 the census was exactly N, the
  immigrant ids, genomes and asexual flags matched the derived random draws, the migration source held 2 x 48 ATP,
  the ledger closed and a repeated run gave the same journal digests. An empty population received no immigrant.
  Keeping the census at N instead of N - M, or allowing immigration into an extinct population, made a test fail.
- E2 exclusion path: caps 8 of 40, 12 of 60, 11 of 59; 12 extinct of 60 kept the cell, 13 failed it; the paired
  contrast, the dropped pairs and both sensitivity vectors equalled the hand-derived values. An off-by-one cap, a
  rounded-up cap and a path that did not exclude extinct seeds each made a test fail. The v1 verdict does not
  import the v2 path.
- Draft wording: the provisional section 9, the prospective adoption of the extinction rule, the cited v1 log
  lines (checked against the cited commit) and the post-pilot prompt sentence were all present; no owner-decision
  marker was left.

Every file a test writes is written as bytes (or copied byte for byte), so a checkout on any platform hashes
and compares the same bytes; text-mode writes would add carriage returns on some platforms and change sizes and
digests for a reason unrelated to the check.

None of these results is an experimental result: they show that the instrument does what the v2 text says, which is
the precondition for any v2 run. No seed of the v2 block, no registered seed and no sealed seed was run.

Update 2026-12-05 (Asia/Amman): the owner approved section 9 the same day. The section-9 test now checks the
approval statement and that no decision is labelled provisional; it passed on the re-recorded draft v2-d3.

Update 2026-12-05 (Asia/Amman), review of ae35fc0, N1-N7:
- Build-time check, path inventory, probe seed: the build entry point refused a heterozygous program under a v2
  design (so the v2 check is on the build path, not only in the boot helper; before that test the mutant that ran the
  v1 check for a v2 design survived); every path named in the diagnosis script docstring exists; the probe seed lies
  outside every registered, sealed and v2 range read from the constants.
- E2 decision rule: the reviewer's case (12 extinct seeds per cell, disjoint sets) kept both cells but dropped 24 of
  60 pairs against a contrast cap of 12, so the contrast is an instrument failure; with the same 12 seeds in both
  cells it stayed within the cap. The agreeing case gave +1 in all three analyses (paired 0.4, scorings 0.37 and
  0.42), the mirror gave -1, the split case (+1, 0, +1) was inconclusive and equal cells were not significant.
  A failure in the control cell alone failed the contrast. Removing the agreement check or the per-contrast cap each
  made a test fail (see the commit report for the mutant log).
- Engine reservation: a non-default founder on 14000, 14501 and 14999 was refused by the engine itself; 13999 and
  15000 and the lock-checked call reached the next step (stubbed, so no engine run happened on any seed).
- Default-path pin: on seed 31411 the host-parasite journal digest 20654ddf72903e97 and the arm ledger head
  518dfff0... equalled the values computed on main 846a9e3 before any v2 engine change, on Python 3.11 and 3.13.
- This note is now hashed by the v2 record (review N8), so its text at the lock is fixed by the lock record; a later
  post-run analysis goes into a new note that the next record hashes.
- Correction (review N9): the two full suites at ae35fc0 had 4779 passed, 16 skipped and 2 xfailed; an earlier
  report said 18 skipped. The mutant round of that report ran on the working tree just before the commit; the
  reviewer's own 24 mutants on ae35fc0 cover the committed tree.
- Review N3: the record now also hashes the engine files the v2 founder relies on (closed_loop_hp_arm01.py, birth.py,
  population.py) and tests/test_jr5_v2_code.py; tests/test_jr5_prereg_v2.py holds the record digest and cannot be
  hashed by it, so official runs bind the reviewed checkout commit in their run record.

## Run package (stages 2-7 of the 2026-12-12 brief)

Background, shared by the tests of `tests/test_jr5_v2_runs.py` and `tests/test_jr5_v2_chain.py`: pilot progression
criteria are fixed before the pilot and applied as written, and with several criteria the run proceeds only if every
one passes; a preregistered stopping rule names the sample and the decision points in advance and never stops on an
outcome; and a commitment pushed to an append-only place before the data exist lets an outside reader confirm the
order. The tests check that the code enforces those rules: no v2 seed without the lock (verified record, locked
status, add-only anchor naming that record and a commit the checkout contains), no seed of a v1 or sealed range, the
stages in the section 8 order, and nothing after a failed or missing gate.

Post-run analysis, stage 2 (v2 lock and realised-w adapter):
- The checked-in draft was refused for its status before any remote was read; with a locked status and a matching
  anchor on a local bare remote the lock was accepted and named the lock commit. A missing anchor, an anchor for
  another record digest, a draft status, a record edited after the lock commit and a lock commit on a side branch
  were each refused with their own reason, so each leg of the lock is load-bearing.
- Without a lock no v2 seed passed. Under a lock 14201-14240 passed once; 13201 and 13240 (the v1 rerun block),
  13001, 0, 149, 12001, 14200, 14241 and 14001 were refused with the reason that names their range.
- The adapter admitted 14201 only inside a lock scope and only for the v2 pilot spec; the v1 spec and the smoke path
  kept refusing every v2 seed inside the scope. run_pilot on the v2 spec without a lock refused before creating any
  output. The v2 design equals the v1 pilot design except the label and the founder program, and its digest is the
  one the DEVIATIONS_V2.md pre-pilot entry names.

Post-run analysis, stages 6 and 7 (run chain, `tests/test_jr5_v2_chain.py`, fake stages and a local bare remote):
- With a locked checkout and its anchor the four fake stages ran once each, in the section 8 order, on 40, 30, 80
  and 60 seeds (the whole v2 blocks), with a marker, a results copy and log lines for each; the log opened with the
  lock check and closed with chain completion.
- A failed horizon gate stopped the chain: E1 and main were never called, and a restart called no stage and stopped
  at the same gate, so a failed gate cannot be retried by restarting.
- A crash inside E1 kept the first two markers; the restart ran only E1 and main, so a resume repeats no finished
  stage. An output edited after its marker made the restart refuse.
- With no anchor, or with an anchor but an unlocked constants file, the chain refused before any stage and wrote no
  marker. With the E1 marker removed and E1 refusing, main was not reached; stages given out of order were refused.
- With the default stages (realised-w replaced by a passing fake) the chain stopped at the horizon stage, which has no
  reviewed v2 runner yet, and wrote no marker for horizon, E1 or main. Worker counts 0, 8 and a bool were refused.
- The command has no seed option and refused (exit 2, nothing written) from a checkout that is not a reviewed main
  commit holding a v2 lock.
- Main re-checks the lock right before it starts: when the second lock check returned another lock, main refused
  after the three earlier stages had run.
- Mutants on the gate stop, the anchor check and the seed refusals (each on a scratch copy with the record re-hashed,
  `tests/test_jr5_v2_runs.py` and `tests/test_jr5_v2_chain.py`): 16 of 18 were killed (status check, lock-commit
  ancestry, record bytes at the lock commit, anchor digest ignored, lock check skipped at start, seeds without a
  lock, v1 range refusal, block bounds, boot branch in smoke mode, pilot path without a lock, failed gate continues,
  failed marker not final, lock re-check before main, output sha check, stage order, worker cap). Two survived and are
  redundant layers, not gaps: dropping the 0-149 check leaves 0-149 refused by the v1 sealed-range table, which
  lists it; and the per-stage check that every earlier gate passed cannot be reached, because the marker loop already
  stops at a failed gate and re-runs a stage whose marker is missing before any later stage.

Post-run analysis, final E2 rule (tests in `tests/test_jr5_v2_code.py`, `_mean_call` double rejecting when
|mean| > 0.1, now with a 1e-12 tolerance for float summation):
- 60-seed counter-example (50 pairs at 0.2 and 0.4, 5 seeds extinct in each cell only): the same-score pair gave
  -0.183 twice and would have called -1; bound_low gave -0.267 and bound_high -0.100, which does not reject, so the
  outcome is inconclusive. This is the case the earlier rule got wrong.
- 11 seeds extinct in both cells and none discordant: both bounds equal the primary map over 49 seeds; the 11 count
  toward the contrast cap of floor(0.2 x 60) = 12 taken from the full seed count, so the contrast stays valid
  (a cap from the 49 bound seeds would have been 9).
- Swapping treatment and control negated every difference, swapped the bounds and flipped every outcome direction
  for three frequency pairs with all four strata and a replay exclusion.
- The strata partitioned the seed vector; a frozen-replay seed without its source sat in S01 and was listed.
- Holm followed the intersection-union order B, A, C, D (primary-p order C, A, B, D); C was inconclusive, so D was
  not significant without being tested.
- Exact McNemar: (6, 0) gave 0.03125, (3, 3) and (0, 0) gave 1.0. The tipping grid's four corners equalled the two
  bounds and the two same-score calls. Last-census fields were required exactly for extinct runs and range-checked;
  13 replay exclusions of 60 failed the cell; a source extinction after H was refused.
- The existing abf2714 tests kept their numbers with one-cell extinctions, where the bounds equal the old scorings.

**H runners, chain resume and review Lows L1-L6 (`tests/test_jr5_v2_runners.py`; in `tests/test_jr5_v2_chain.py`
`test_a_forged_done_marker_is_not_trusted_on_resume`, `test_the_real_stages_run_end_to_end_on_a_fake_engine_and_resume`,
`test_main_gate_refuses_another_lock_anchor_or_a_missing_gate` and
`test_resume_verification_needs_every_record_and_the_recorded_remote_anchor`).** Background. In host-parasite experiments the
parasite treatment is defined by the contact process and the passage rule: a shared random lottery gives every arm the
same contacts (common random numbers, so arms differ only in the manipulated factor); exact genotype matching and a
one-seat rule fix who is infected; the passage rule is the treatment (coevolving, reset to the ancestor, or a replay of
the coevolving run's contemporary pools, the logic of time-shift designs that separate contemporary from replayed
parasites). Hard selection lets the census fall, so extinction is an outcome and must be recorded and excluded by a
rule fixed before the data, never imputed. Withheld results are committed before they are read, one key per analysis
unit, and keys must never collide. A resumed staged run must re-derive each gate from committed records: a local flag
is a cache, not evidence. The registered E2 call is a paired t test together with a paired BCa interval that must
agree in direction. Each test checks one of these properties with pure functions, with a fake engine, or with short
engine runs on unreserved smoke seeds (41001 and up).

Post-run analysis (12 tests in `tests/test_jr5_v2_runners.py`, 4 new or replaced in `tests/test_jr5_v2_chain.py`):
- Contact lottery: with 20 hosts (half matching) and 20 parasites, reordering the host list gave the same seats (hosts
  are sorted first); heat-killed seated none; uniform tax seated each distinct drawn host once, and the infecting arm
  seated exactly the matching subset of those hosts; another generation gave other draws.
- Passage: 4000 draws from one infecting window gave only 0- or 1-bit changes, with a mutated share inside the
  binomial 99.9 percent band around 0.25; with no infection the source was the current pool.
- Grid: 60 cells, 3600 runs at 60 seeds, every experiment's count equal to the constants grid; every frozen replay
  ordered after its copassaged source. A tampered contact archive was refused.
- Engine runs (N = 50, H = 3, seed 41001): the copassaged run archived 3 pools; its replay contacted 150 times with
  those pools and recorded their digest; a source extinct at generation 2 gave `replay_source_extinct_at = 2` and no
  run; migration-on and self arms finished with every parent replaced each step. Before the birth-record fix the
  migration-on run stopped at generation 3 on the host-replacement check, because an immigrant never aged out.
- A v2 run outside a run scope, and a v2 seed in smoke mode, were refused before boot.
- Horizon gate: 6 extinct seeds of 30 passed and were listed with their generations; 7 failed the gate closed; delays
  of 3 and 5 gave H = 100; a delay of 250 gave no H and a failed gate (refused, not shortened).
- Keys: the four E1 plan keys, the four fits keys and the five block keys gave 13 distinct paths; names that read as
  an attempt file, climb a directory or nest one were refused.
- The E1 gate refused the v1 spec with the v2 flag and the v2 spec without it.
- Registered calls: a clear positive shift was +1 at the first Holm level and a zero-centred sample 0; the p-value
  equalled the verdict's own paired t p-value.
- L4: with 60 seeds, 7 + 6 discordant extinctions (13 > 12) made that contrast and the family an instrument failure
  while each cell stayed under its own cap; the clean contrast was still called directional.
- L6: a hand-built V2Lock whose record digest the checkout does not re-derive admitted no seed.
- L1: a forged marker pointing outside `home/stages/<stage>` stopped the chain before any stage; a marker inside whose
  re-verified gate disagreed stopped it; a stage without a verifier could not be kept.
- End to end (fake engine, local bare remote): horizon H = 100 with seeds 14901 and 14902 excluded at N = 50; four
  E1 plan anchors on the remote before the first E1 job and four fits anchors after; E1 gate passed on the v2 split;
  main wrote 3600 records on 14001-14060, anchored them and called all four E2 contrasts directional; a restart
  re-verified every kept gate and ran no job; a tampered kept E1 record stopped the restart.
- L2: the realised-w pilot now uses the chain's workers (`run_pilot(workers=...)`, spawn pool, at most one process per
  seed without a file). Each seed's files depend on its seed alone; the commitment, manifest and gate are built
  afterwards in seed order from the kept files. `test_seven_workers_write_the_same_pilot_as_one` (3-seed synthetic block,
  real engine and fit) gave the same body digest, commitment digest and byte-identical public and withheld seed files
  with 1 and 7 workers. The horizon, E1 and main stages use the same workers.
- L3: the chain command now refuses untracked files as well as uncommitted ones.
- Resume verification: with no kept record, verify mode ran nothing and refused ("missing 1 run records"); the anchor
  helper accepted the commit that added the anchor and refused the lock commit and a changed digest.
- Mutants on the new gates (scratch copy, record re-hashed, the three runner and chain test files): 14 of 14 distinct mutants killed (J1 and A1 were re-run after their test was added and are not counted twice):
  horizon cap off, cap at >=, extinct seeds kept in the delay, no H cap, lock-anchor check in main, earlier-gate check
  in main, marker-verifier disagreement, output outside the stage directory, kept marker without verifier, missing
  record in verify mode, remote anchor not checked in verify mode, hand-built lock admitted, two seats per host,
  heat-killed arm infecting.

**Lock commit (2026-12-12; `test_lock_refuses_the_current_draft`, `test_lock_passes_on_the_locked_checkout_once_anchored`).**
Background: a preregistration is locked only when its status says so and a public, append-only timestamp (the anchor)
ties the frozen record to a commit; a draft must refuse even with an anchor. Post-run analysis: the draft fixture
(locked checkout with constants rewritten to draft_not_locked, anchor present) was refused with "not locked". The
clone of this checkout refused before any anchor existed, and after the anchor was pushed to the local bare remote
returned a V2Lock with the pinned record digest and the clone's HEAD as pinned code sha. The title and status line of
PREREG_V2 now say locked, and the two text checks that listed lines containing "locked" accept those two lines.
