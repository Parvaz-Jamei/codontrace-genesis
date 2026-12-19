# JR5 preregistration v2: deviations and design log

Append-only. Each entry starts with a `## YYYY-MM-DD:` heading. The v2 record
(`PREREG_V2.record.json`) hashes this file, so any change needs a new record and
both pins.

## 2026-12-12: pre-pilot design entry for the v2 realised-w pilot

- Scope: the v2 realised-w pilot (PREREG_V2 section 8 item 5, first stage), seeds 14201-14240, N = 200, m = 0.5.
- Design: the v1 pilot design of the 2026-11-28 DEVIATIONS.md entry with one change, the v2 homozygous founder
  program `111111000000000` (PREREG_V2 section 2 and gap 1). Every other field and every analysis number is the v1 one.
- Realised-w pilot population design: `jr5_e1_population_design:f66b4a0fb6d576afe9c6302c7b08d705c295baa59646d14ecd3019bbd23c18a6`
- Pilot seeds run before this entry: none.
- No v2 seed runs before the v2 lock (constants status `locked`, merged to main) and its anchor on `jr5/commitments`.

## 2026-12-12: E2 rule for whole-host extinction made final (before any v2 seed)

- Scope: PREREG_V2 section 4, gap 8, the decision-rule bullet of the review of ae35fc0 (N1). It was marked as awaiting
  the owner; the owner passed the choice to an interdisciplinary review, whose recommendation is now the final text.
- Change: the primary analysis stays the survivor pairs (S11). The decision now needs the primary analysis and both
  arm-differential worst-case bounds (`bound_low`: extinct treatment seeds 0, extinct control seeds 1; `bound_high`:
  the reverse) to reject in the same direction. These bounds replace the same-score pair (every extinct seed 0, then
  1) in the decision; that pair is now reported only, because it is not a worst-case bound when both cells lose seeds.
  Seeds extinct in both cells enter no bound but count toward the per-contrast cap. Holm uses each contrast's largest
  p of the three. A frozen-replay seed whose copassaged source died out before H is an exclusion of that cell
  (`replay_source_extinct_at`), counted toward its cap; the last pool is never held fixed.
- Reported, not decisional: stratum sizes with the exact McNemar test of S01 against S10, the same-score pair, a
  tipping-point grid, the last census of each extinct run, and E5.
- Unchanged: seeds, N, H, alpha, the Holm family, the registered E2 test and the 20% caps per cell and per contrast.
- Pilot seeds run before this entry: none. No v2 seed has run.

## 2026-12-12: H runners, horizon-pilot extinction rule and run records (before the horizon pilot)

- Scope: the horizon pilot (14901-14930), E1 (14101-14180) and the confirmatory runs (14001-14060), PREREG_V2
  sections 6 and 7. Recorded before any horizon-pilot, E1 or confirmatory seed.
- Horizon pilot, no imputation: a seed whose probe population (pressured or absent) dies out is recorded with its
  extinction generation, left out of the fitness delay and counted toward floor(0.2 x 30) = 6 seeds per N; above that
  the horizon gate fails closed and the chain stops. Extinctions are reported only and tune neither H, the cap nor any
  rule. The fitness delay of N is the median of the measurable per-seed delays (first generation whose pressured
  birth-rank sign differs from the absent one); H takes the larger N value. H is anchored on `jr5/commitments`
  (block 14901-14930) and the main stage reads it only from that verified anchor.
- E1: one commitment key per (m, N) cell (block plus cell suffix); all four plan anchors before the first seed, one
  withheld-fits anchor per cell before the gate; the gate runs on the v2 seed split (m = 0.5 on 14101-14140, m = 0.25 on
  14141-14180), every other number the v1 one.
- Confirmatory: one seed vector for every cell; copassaged before frozen replay; recombination-off and migration-on
  cells carry the copassaged arm at their virulence; run records carry extinction, last-census and replay-source
  fields; the mutation-load endpoint is the log offspring per adult in generation H; A1-A3 are reported, not stops;
  the E2 family uses the final rule with the registered paired t test and BCa interval after the records are anchored.
- Parasite schedule applied by the campaign layer (the engine contact is round-robin), passage stream `jr5-passage`.
- Fix found while wiring migration: immigrants had no birth record, so the max-age death never removed them and a
  parent survived a step. Each immigrant now gets a birth record at the tick it joins. No run used migration before.
- The chain re-derives every kept gate from its records and remote anchors on resume; a marker alone is not trusted.
- Pilot seeds run before this entry: none. No v2 seed has run.

## 2026-12-12: horizon-pilot delay edges written as the runner computes them (before the horizon pilot)

- Scope: PREREG_V2 section 6, review L-D of the runner round. Documentation only; no behaviour and no parameter
  changes.
- The median of N is taken over the kept seeds whose delay is measurable, with no minimum number of such seeds (one
  is enough). If no kept seed at either N has a measurable delay, H takes the floor of 100 and the horizon gate
  passes unless the extinction cap failed.
- The record now also hashes `src/codontrace/campaigns/jr5_commitments.py` (the cell-keyed anchors).
- Pilot seeds run before this entry: none. No v2 seed has run.

## 2026-12-12: lock commit of PREREG v2

- Scope: the lock commit (PREREG_V2 section 8). The v2 constants status changes from `draft_not_locked` to `locked`
  and the PREREG_V2 status line says locked; the record and both pins are regenerated.
- No parameter, design or analysis changes. The lock holds only once this commit is merged to main and the lock
  anchor for block 14000-14999 is on `jr5/commitments`.
- No v2 seed has run.

## 2026-12-13: realised-w pilot stopped on A3; engine defect in the birth chamber fixed; one re-run on the same seeds

- Scope: the v2 realised-w pilot (14201-14240) and every later v2 stage. PREREG_V2 section 3 (A1-A3) and the
  realised-w pilot rule of `PREREG.md:132` that PREREG_V2 keeps unchanged.
- What happened: the chain started the realised-w pilot at ecbc688 on 2026-12-13 00:51 (UTC+3) and stopped 23 s
  later: A3 (`a3_unpaired_eligible`) was non-zero at generation 3 of seed 14204. 14 of 40 seeds had finished. The
  run was blind: the error withheld its details. The attempt's unblinded values (log_w, census, births and the
  loss fields) were written only to the run's withheld/ directory (mode 0700, same owner as every process on the
  machine) and were not read by the diagnosis, which used only unregistered seeds; seed 14204 was not run again.
  The sha256 of each withheld file, taken without reading its contents:
  - `withheld/seed-14201.jsonl` `1612a8ba97817d53848f8527e72e7422dbd05ffca275286ee980a9ec48ca71a7`
  - `withheld/seed-14202.jsonl` `c18ad1f1872a9323320ec171c85e394bf321256553d5d06c3682c9e20af3cb54`
  - `withheld/seed-14203.jsonl` `9962c2d69365abe24d62371b4d5645c9fbff1742b4bf7e6128ab0654ac88a4de`
  - `withheld/seed-14204.jsonl.partial` `b8a06ff962983f39500dc4f5eae729048e85b1bde49aa5ddf8da254b4b222798`
  - `withheld/seed-14205.jsonl` `590f7272cace1fcc62addde841a316eeed02c0f96f645f162b1225ee4ab60419`
  - `withheld/seed-14206.jsonl` `2ec104aa715aeb1c1af5461b13ff3f7b5d73be71004fd48c3b164e130d4283a5`
  - `withheld/seed-14207.jsonl` `124637771cda8884bdaef20331b19e0f7c33b93fe6e7fa24e9a102b4dec17363`
  - `withheld/seed-14208.jsonl` `4b61920d7e2bc31592518777cfbcc15f2e1a9ed15a02a171b2480393a1b173b6`
  - `withheld/seed-14209.jsonl` `3237dc5352b01c62c30f6ea375a7e08de397701ecf04bb12b3f06d28c94ce9b7`
  - `withheld/seed-14210.jsonl` `45a23552f6f5da02f922daa1196eed5c1938b8eb1a7b2f7e1182f81c3be00f24`
  - `withheld/seed-14211.jsonl` `b0a953b68396f9b2cb05dd35feae0d287e85d1c9af55efa7125c33dc4a524d1e`
  - `withheld/seed-14212.jsonl` `59627934dc2257abd7fea01e33dcaa215e66e381a0b67d2bfa23bc34ed537f5a`
  - `withheld/seed-14213.jsonl` `70375731854bd0567927d07c167e1eb87740e501c5b4e39ad76907b8a21258bf`
  - `withheld/seed-14214.jsonl` `f2aecc1b436cf03dc352d8f1e02f9e52b49245977e9a2c2347f58c56991c1e15`
  - `withheld/seed-14215.jsonl` `442300a605ad44c221fc63ea63c91fbb5d3a9c1c80893d08f40c87ea860534b5`
  The attempt-1 chain home was moved from `/home/box/jr5-v2-chain` to
  `/home/box/jr5-v2-chain.attempt1-archived`, so it is never resumed. A copy is kept at
  `/workspace/coder-logs/jr5-v2-attempt1-archive/attempt1.tar.gz` (sha256
  `2c24649e02a6e883746e5973676fbabc71a42b430820bca153e9d5c25542a560`).
- Environment ruled out: the traceback names `/workspace/jr5-v2-main/src` (a checkout of ecbc688 with no source
  difference), not the older tree the virtual environment installs.
- Cause (engine defect): the birth chamber pairs slots first come, first served, and each organism enters it once per
  reproduction event (one per lifetime in the design). When the last sexual arrival of a step is a mother and every
  male has already paired, she finds no partner in her own generation, although no mate cap applies. At the end of
  the step her slot either timed out under policy `fail` (A3 = 1) or stayed in the chamber and paired with the next
  generation's first arrival, so a parent that had died at its max age bore in a later generation (the next step's
  A2 = 1). A male slot kept the same way let a dead male sire in a later generation, which no check counted. Both
  break the design's non-overlapping generations. On unregistered seeds at N = 200 the pilot design stopped on A3 in
  22 of 120 seeds (95001-95120) over T = 5. At N = 50, the v1 pilot design with the v2 founder and world side
  19, seeds 31412-31469 with the close off: A3 or A2 failed in 16 of 58; on seeds 95001-95058 at N = 50 (the v2
  design from jr5_v2_hp.v2_design(50), world side 19) with the close off, 21 of 58 seeds failed.
- Fix: engine option `close_chamber_at_step_end` (default off; written to the config only when on). At the end of
  each step, before the wait timeout, each waiting mother draws a sire uniformly, from one RNGManager fork per mother
  slot, among the compatible males that entered the chamber in that step, within the mate search radius and only when
  no mate cap applies; that male sires again and bears nothing. Every slot left is then removed, so the chamber is
  empty at each generation boundary. The runner turns it on for every v2 discrete design and nowhere else, so v1
  runs and every other engine payload are unchanged. The population design digest is unchanged; no parameter
  changes. The close adds no births beyond the b offspring per mother that A2 and A3 already assume, and runs the
  same way in every arm.
- Engine defect test: tests/test_jr5_v2_chamber_close.py::test_every_eligible_mother_bears_within_its_generation
- Pre-fix: fails at ecbc688260ff239df54312aeb856c74b207d9d7f (step 2 of seed 31412 at N = 50 has A3 = 1). Post-fix:
  passes at the commit that adds this entry. After the fix, 120 of 120 unregistered seeds at N = 200 and 58 of 58 at
  N = 50 pass every invariant with an empty chamber after every step.
- Restart path: the record and both pins are regenerated (this entry and the engine, runner and lock files are
  hashed). The lock anchor of attempt 1 names the old record digest, so the fixed record is locked as block
  14000-14999 attempt 2 (`jr5_v2_lock.V2_LOCK_ATTEMPT`); attempt 1 stays on the commitments branch. The
  realised-w pilot is then re-run once on the same 40 seeds, 14201-14240, under `PREREG.md:132` (one logged
  engine-defect fix, one re-run on the same seeds); the block is not replaced. The 14 seeds that finished under the
  defect do not count and are not read: they ran on the old engine and the re-run covers the whole block. No
  realised-w anchor was pushed for the failed attempt. If the re-run fails, E1 is an instrument failure with no
  further fix-and-rerun.
- v1: the v1 discrete design used the same chamber handling; v1 E1 is already recorded as an instrument failure for
  another cause, and v1 code paths are not changed.
- Pilot seeds run before this entry: in the failed attempt of 2026-12-13, 14201-14203 and 14205-14215 finished and
  14204 stopped at generation 3; none is used.

## 2026-12-13: v2 attempt binding at the realised-w gate fixed (tooling); lock re-anchored as attempt 3; gate from the committed run

- Type: instrument (tooling) fix. No engine, design, parameter, bound, estimator or analysis change.
- What happened: under lock anchor 14000-14999 attempt 2 (commitments commit 6460ae5, record digest
  `6293ec5eae65948035ce18a5049ba96c14511faae1c74f6fb884ca9f2990b79d`, pinned e5f1d7e), the chain started at
  2026-12-13T00:57:08Z on main 28f8568. All 40 pilot seeds 14201-14240 ran, and the run pushed its withheld
  commitment `anchors/14201-14240/attempt-1.json` to the commitments branch at c73978399148ad534be6b94d7d5bb790ba82dc1c
  (digest `jr5_realised_w_pilot_withheld:165be8cdc7447d24c2a4b0d58b7292f3f37865672fa7d12a21d5530cb3b424dd`,
  pinned code 28f85689996d8bbea2b8212c19dc6f40b19ee28a). The gate step then refused at
  `check_official_attempt_binding` with "E1 is recorded as an instrument failure; no official 13201-13240 attempt is
  accepted (no same-seed rerun)".
- Cause: inside a v2 lock the official block is the v2 pilot block, so the gate called the attempt binding, which held
  only v1 logic: the v1 E1 decision of 2026-12-05 and the v1 run count, both about 13201-13240. The launch-side check
  (`require_official_pilot_attempt`) already had the v2 branch; the gate-side binding did not.
- No pilot result was computed or read: result.json was never written and the withheld files were not opened.
- Fix: in a v2 lock scope the binding accepts only the v2 pilot block, seeds all within 14201-14240, commitment attempt 1
  and no rerun fields, and does not consult the v1 E1 decision or the v1 run count. The v1 guard on 13201-13240 is
  unchanged: no v1 official attempt is accepted. The chain's realised-w stage skips the seed run when the stage already
  holds a run whose commitment was pushed (sidecar tip, run.json listing exactly the block, pinned code contained in the
  launched checkout); the gate step then re-verifies every manifest file, the commitment and the remote anchor before it
  computes the decision.
- Restart path: this entry, the pilot module, the chain module and script and the lock module are hashed, so the
  record and both pins are regenerated and the record is locked as 14000-14999 attempt 3
  (`jr5_v2_lock.V2_LOCK_ATTEMPT`); attempts 1 and 2 stay on the commitments branch. The realised-w gate is then
  computed from the committed 40-seed run of attempt 2, with no re-run of 14201-14240. This is not the one re-run of
  `PREREG.md:132`: no seed runs again and no engine changes. If the gate fails, E1 is handled by that rule as before.

## 2026-12-19: engine-core birth settlement and crash-safe seed runner (non-estimand); lock re-anchored as attempt 4

- Type: engine and tooling change outside the JR5 v2 estimand. No design, parameter, seed block, bound,
  estimator, decision rule or analysis change.
- Change: births are applied as one atomic `BirthTransaction` that rolls back every transfer of a failed birth,
  so the parent keeps its initial ATP. Generation settlement posts births through the internal `world:clearing`
  account of the ATP ledger, each ledger reason is classified explicitly, and a per-parent conservation check
  runs. Duplicate deterministic organism ids under diploid meiosis are kept apart in the settlement keying by
  runtime account identity. The campaign runner writes each finished seed at once and atomically
  (`fsync` of the temporary file, `os.replace`, `fsync` of the directory), writes `status.json` atomically and
  stops the remaining workers at the first exception (`FIRST_COMPLETED`).
- Estimand: the JR5 v2 design runs with `selfing_birth_atp_endowment == 0.0`, and the locked selfing path adds
  no ATP endowment and no RNG draw through these changes. Organism counts, ids, genomes, positions and runtime
  ATP are bit-for-bit identical to the record of attempt 3 on the default arm (seeds 31411 and 900001) and on
  the v2 scratch seeds 900001-900004. Only the passive ATP ledger head differs, because births now settle
  through clearing; the pinned ledger head in `tests/test_jr5_v2_code.py` is updated to the new value with that
  note.
- Restart path: this entry, `src/codontrace/campaigns/jr5_v2_runners.py`, `src/codontrace/genesis/population.py`,
  `tests/test_jr5_v2_code.py` and the lock module are hashed, so the record and both pins are regenerated and
  the record is locked as 14000-14999 attempt 4 (`jr5_v2_lock.V2_LOCK_ATTEMPT`); attempts 1 to 3 stay on the
  commitments branch. No v2 seed is run again and no result is read by this entry.
