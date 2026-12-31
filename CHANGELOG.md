# Changelog

## Unreleased

## [0.3.0b37] — 2026-12-31

### ClaimGate, provenance, and JOSS paper preparation
- **ClaimGate statistical hardening:** enforce the exact discrete two-sided paired sign-flip floor (`2 / 2**k` over nonzero paired deltas via `math.frexp`), cap approximate test labels (and unrecognized non-empty labels at small `n` where `2 / 2**n >= 0.05`) at level 1, reject all-zero or malformed evidence digests, and refresh `docs/claimgate/ladder_validation.json` and `docs/claimgate/test_snapshot.json`.
- **Hardware provenance & archival staging:** tighten `McuProvenance` validation, general hardware-in-the-loop bundle adapter bounds, and multi-file Zenodo deposit staging.
- **JOSS manuscript update:** update `paper/paper.md`, `paper/paper.bib`, and `paper/SUBMITTING.md` for `0.3.0b37` (date `27 December 2026`, RO-Crate 1.1 `--export-jsonld` citation, ClaimGate hardening summary, `McuProvenance`/HIL wording, and Zenodo concept DOI `10.5281/zenodo.20336664`).

### Generic diagnostics and line framing
- Add `codontrace.claimgate.zero_failure`: standard-library zero-failure upper bounds (exact, effective-sample, rule-of-three, anytime-valid, and tolerance-limit forms), AR(1) and cluster effective sample sizes, lag-1 autocorrelation with bias correction, a two-sided tabular CUSUM with mask, reset, and episode options, an exact McNemar test, and a Gaussian detectability frontier. The module has no engine imports and draws no random numbers.
- Refine the CUSUM: optional reset when a masked interval ends, optional freezing of the accumulator while masked, and lag-1 autocorrelation over contiguous clean pairs only, clamped to +/-(1 - 1e-9) on gappy series.
- Add `codontrace.swarm.transport.line_frame`: CRC-16/CCITT-FALSE line framing and strict parsing for serial and stream transports.

### Provenance, documentation, and repository hygiene
- Write RO-Crate `additionalProperty` values as top-level `PropertyValue` entities.
- Add `docs/API_REFERENCE.md` and link it from `README.md` and `docs/api.md`.
- Add `.mailmap` to unify author identities.
- Show `0.3.0b37` as the console release identity.

## [0.3.0b36] — 2026-12-21

Development after v0.3.0b35. Archived on Zenodo as `10.5281/zenodo.25490517` (concept DOI `10.5281/zenodo.20336664`); the JOSS review target was subsequently advanced to `0.3.0b37`.

- Engine integrity stays fail-closed. Staged exogenous inputs are checked before they touch the live world. Resource amounts reject booleans and non-finite values. An interrupted step does not keep the previous generation result.
- The source-digest walk skips a cache directory that disappears mid-walk. Hypothesis caches were never part of the digest.
- A studio panel can run six foraging arms. Learned policy write-back is at most four bits and is not written into the general genome. No claim is promoted.
- Persian documentation is now English. The paper was not part of that translation. Document hashes were refreshed to the translated prose. The ILW design digest is unchanged.
- No physical ESP32 experiment ran. This release does not prove the Red Queen or collective intelligence.

## [0.3.0b35] — 2026-12-20

Paper-only cut. Does not recut `0.3.0b4` through `0.3.0b34`.

- JOSS paper: state both ESP32 limits in one sentence. `SimEsp32Bridge` remains a test double and does not operate a physical robot. `codontrace.swarm.serial_sensor` can record an external reading as a replayable world event, with companion firmware in a separate repository. Neither path is a completed on-board experiment.
- Version identity raised from `0.3.0b34` to `0.3.0b35`. After Zenodo minted the archive, its DOI `10.5281/zenodo.25433064` was recorded in the paper and citation files. That line is not a new release.

## [0.3.0b34] — 2026-12-20

Research-beta cut. Does not recut `0.3.0b4` through `0.3.0b33`.

- Phase 1 (JOSS preparation): ClaimGate keeps claim levels monotone and adds
  multiplicity guards (family size, a single correction method, valid
  p-values, adjusted significance) and negative-control guards. The console
  worker count is configurable with a default of 7, and campaign records can
  be exported as RO-Crate / PROV-DM provenance registered with the replay
  digest policy. The Avida adapter checks metric consistency, the MABE2
  adapter identifies replicates by (seed, update), and a local-process runner
  drives external adapters. The swarm replay contract records mapped inputs
  through the engine input boundary. Metamorphic and property tests cover the
  new guards.

- Phase 2 (core): reproduction runs inside an atomic `BirthTransaction`, so a
  birth either commits with the offspring's energy share debited and recorded
  from the parent or rolls back to the exact pre-birth ledger state. ATP
  ledger reasons are classified fail-closed, settlement checks conservation,
  and settlement accounts are keyed by runtime account identity so duplicate
  organism ids settle independently of list order. The JR5 v2 runner persists
  each seed atomically and stops workers on the first failure. ClaimGate
  bundle schema v2 requires `raw_p_values` and full negative-control arm
  coverage at level 4 and above, with v1 bundles graded as before.

- Phase 3 (external adapters and pilots): local external-process adapters for
  Avida and MABE2, an ESP32 serial sensor bridge with host fixtures, and
  reference pilot implementations for T06-T12 that are labelled as reference
  pilots and not as full engine runs. Power, minimum detectable effect and
  sample size accept `alternative="less"`. A bundle is capped at level 4 when
  a contrasted arm records fewer outcome rows than declared seeds, and a
  schema v2 bundle is capped at level 1 when `decision_rule_passed` is
  omitted; legacy v1 grading is unchanged. The serial sensor resource mapping
  is supplied as an exogenous world event through the engine generation input
  seam, so it is recorded in `exogenous_inputs` and replays exactly.

- JOSS paper: version `0.3.0b34`, date 20 December 2026, and a note in
  Software design on the atomic energy ledger for reproduction.

- Version identity raised from `0.3.0b33` to `0.3.0b34`.

## [0.3.0b33] — 2026-12-13

Research-beta cut. Does not recut `0.3.0b4` through `0.3.0b32`.

- JR5 PREREG v2 lock: the v2 constants status is `locked`, and the v2 record
  and pins are re-derived for that status. The one-command v2 chain runner
  (`scripts/jr5_v2_chain.py`) runs the realised-w stage, then the horizon
  pilot, then E1, then the confirmatory stage, checks the lock anchor before
  each stage, and stops when a gate fails. The final E2 extinction rule scores
  survivor pairs with the registered t-test, BCa interval and Holm correction,
  and requires both worst-case bounds to reject in the same direction; Holm
  uses the largest of the three p-values. Seeds extinct in both cells are left
  out of the bounds and still count toward the 20% cap. No v2 seed is run by
  this cut.

- JOSS submission docs: paper metadata (version, date 13 December 2026, ORCID
  and affiliation), the code of conduct contact, SECURITY private
  vulnerability reporting with the email fallback, and the reproducibility
  guide's note on the current version. In `paper/paper.md` the sign-flip
  limits `n <= 20` and `n <= 40` are written as "at most", because the PDF
  build drops the inequality sign.

- Version identity raised from `0.3.0b32` to `0.3.0b33`.

- JR5 PREREG v2 draft (not locked; no v2 seed run): the v2 seed block 14000-14999 is refused on every JR5
  boot path; opt-in `PopulationDesign.founder_program` (homozygous founder 111 111 000 000 000) with a v2
  boot check, the v2 record verified from disk before a v2 design boots, run-time checks A1-A3, opt-in host
  migration (`migrants_per_generation`, frozen founder pool, own RNG fork and ATP source) and a v2-only E2
  exclusion path (`claimgate/jr5_v2_e2.py`). All default off; v1 designs, digests and verdict unchanged.

- JR5 pilot-gate package, 55ba551 review follow-up: the commitments remote
  check recognises only `https://host/owner/repo`, `ssh://[user@]host/owner/repo`
  and `user@host:owner/repo`; a scheme-less `github.com/...` string (a
  relative local path to git), `./` or absolute paths, `file://` and
  `http://` are refused. The launcher pin tool's `verify-reviewed` also
  requires the queue clone's origin (fetch and push URLs) to be REPO_URL.
  New tests cover the relative-path lookalike (attack4 T5f-h), the origin
  check, `check_checkout` with another HEAD or a dirty tree, and the resume
  script's worktree HEAD == pin guard. The research note documents why the
  P1c, P1e and X9 mutants are equivalent.

- JR5 pilot-gate package, second review follow-up (on b9055d2): the
  `jr5/commitments` anchor history is add-only (no merges, no later
  modify/delete/rename, the adding commit touches only that file) and is
  read at the adding commit; `recorded_tip` is mandatory and must equal
  that adding commit, and it comes only from the external sidecar the
  record step writes. The commitments remote must resolve (fetch and push
  URLs) to github.com/Parvaz-Jamei/codontrace-genesis in its https, ssh or
  scp form. The official attempt must be the official count plus the
  pending run, at most 2, with contiguous anchors; attempt 2 needs the
  engine-defect entry and a tester approval that is a reviewed commit (a
  strict ancestor of HEAD) adding a `docs/reviews/jr5/` record naming the
  test and the entry digest, with pre/post commits checked. No 13201-13240
  attempt runs after the E1 instrument-failure entry. The queue gate and
  the main launcher pass the commitments repo and remote. An official run
  binds `pinned_code_sha` to the checkout HEAD, and the resume script
  checks that the pinned sha is reachable from `origin/main`. CI no longer
  depends on a full clone for the pin test. A DEVIATIONS addendum records
  the alternative reading of E1 (NOTE.md M1 and EC-3), the cited blob ids
  and the deterministic/stochastic value labels. origin/main (with the
  science-gates cache fix, PR #146) is merged in. Three more cache-stamp
  tests pin the missing-directory guard, a rename of unchanged bytes and
  a last-byte change in a file over 8 KB; the stamp notes state the
  CRLF and kernel-version limits.

- JR5 realised-w pilot: E1 is recorded as an instrument failure (PREREG
  section 7). There is no same-seed rerun on 13201-13240. A new
  preregistration on fresh seeds follows. The one-rerun code path remains
  as a guard but is unused for this official block.

- JR5 pilot-gate package review follow-up: the runner pushes one
  `jr5/commitments` anchor per (block, attempt) at commit time; the gate
  compares against the remote (a second anchor or a rewritten history
  fails). The commitment is bound to the attempt number and the pinned
  code sha. Design and fit identifiers are compared to the module
  constants, not to `run.json` itself. Withheld files are mode 0600. The
  official one-rerun rule requires the exact pytest node id in a
  post-pilot DEVIATIONS entry with pre-fail and post-pass shas, and a
  tester approval that is a 40-hex commit or a reviewable file; the guard
  applies to any seed in 13201-13240. The launcher pin is a reviewed
  40-hex sha that the resume script checks out. In pilot mode a failure
  prints only the error class and "see private.log". `--adopt-recorded`
  uses an equality check and is refused on a run that has a commitment.
  A non-int seed is refused.

- JR5 pilot-gate package (`jr5/pilot-gate-package`): this branch is the
  merge of `jr5/pilot-extinction-rule` (868ec96) and `jr5/run-launchers`
  (bc5769d), plus the withheld-fit commitment work and the review fixes
  below. It is not a squash of the launcher history onto main.

- JR5 realised-w pilot blinding: in pilot mode the public files
  (`progress.log`, `seed_end`, `populations.csv`, public seed files) and
  live failures hold no per-seed `log_w` and no births/census/asexual
  series. Those values go only to `withheld/`. `run.json` records
  `blinded=true`. The runner writes a SHA-256 commitment of the withheld
  records, the run record, the generation series and the pinned analysis
  specification. The digest is also written to an external anchor. Officially it is
  recorded on the append-only `jr5/commitments` branch by
  `scripts/jr5_record_commitment.py` (fast-forward only). `write_pilot_gate`
  is the only path that writes a readable decision; it loads the
  specification from the pinned checkout, requires the manifest, and
  compares the digest to the anchor. A missing manifest or a re-commitment
  that does not match the anchor is a failure. The already-finished official
  pilot at d5c1a3a has no commitment; its recorded gate (868ec96
  DEVIATIONS, digest `b4c4b16a…`) is adopted and is not recomputed. The
  one-step `run_pilot_then_gate` shim is removed.

- Official 13201-13240 attempt count is taken from DEVIATIONS and committed
  run records, not only from a local launches file, and is enforced in the
  runner as well as the wrapper: a second run needs a defect entry, a test
  id and tester approval; a third is refused. Seeds 0-149 are refused in
  JR5 and queue code, not only by stage name. The JOSS evidence benchmark
  and REPRODUCIBILITY.md warn when a seed range intersects 0-149 and
  document `--seed-start 40001`. Tiers 3 and 4 stay out of the queue.

- `resume-genesis-runs.sh` reads `scripts/jr5_launchers.pin` (the
  `jr5/pilot-gate-package` ref) instead of a placeholder sha. SIGHUP is left
  ignored when the wrapper started under nohup. The main-run launcher
  requires a gate record from `jr5_pilot_gate.py` (commitment or the
  adopted precommitment record) and the hashed analysis script before any
  confirmatory seed. `scripts/` is included in the CI mypy step.

- DEVIATIONS.md (both copies, with a new checkpoint) records that the
  extinction status (none) was readable before the rule was decided and
  committed, and that Genesis's decision time cannot be proven from the
  artefacts. Notes on the commitment method and on extinction as exclusion
  are in `docs/notes/`.

- The science-gates replay digest sweep walks and imports the whole
  `codontrace` package before comparing the AST scan with the policy
  registry, so consumer registrations (including Jr5Evidence and
  Jr5Verdict) run in an isolated test process. The registry audit
  reports AST-found classes that have no policy. The scan is rooted at
  the repository, not the process cwd, and fails if it finds no files.
  The AST scan and the package walk are cached per process, keyed on
  a content hash of each Python file, so a rewrite in the same
  process is not served from a stale entry. A missing
  third-party import is recorded once; any other import error is raised.
  CI runs `tests/science_gates/test_replay_digest_policy_sweep.py` in a
  separate step, alone.

## [0.3.0b32] — 2026-11-28

Research-beta cut. Does not recut `0.3.0b4` through `0.3.0b31`.

- JR5 discrete census (`discrete_uniform_census`, PR #141): mate search is locked
  (`DISCRETE_CENSUS_MATE_SEARCH`: global search, no per-generation outcross
  mate cap, chamber wait 2 ticks, timeout `fail`); any discrete design with
  another value is refused. Recorded in a pre-pilot `DEVIATIONS.md` entry;
  plan digest and constants unchanged.

- JR5 realised-w pilot population design pinned (PR #142, `PILOT_POPULATION_DESIGN`,
  digest `jr5_e1_population_design:bd493d5b...`, named in a pre-pilot
  `DEVIATIONS.md` entry): discrete census, max-age death after 2 ticks,
  brood 6, one reproduction event per lifetime, census re-endowment to
  birth ATP 48; the other fields are the selfing-hold constants, the locked
  mate search, soft K multiple 1 + b = 7 and world side 38 =
  ceil(sqrt(7 x 200)). Chosen by mechanical, outcome-blind criteria written
  before the run (census exactly N, no loss, no capacity refusal, ledger
  closed, births within [N, 6N]) on unregistered seeds 21001-21010; no w was
  computed. The discrete room check is now max(3, 1 + b) N (unchanged for
  b = 1). No pilot seed has been run. Both `record.json` copies refreshed;
  plan digest and constants unchanged. A deviations entry also discloses
  that an early default-off digest helper ran reserved seeds 0 and 7
  (digests only, never used).

- Red Queen claim flag aligned with the JR5 claim path (PR #141): `red_queen_proved` is
  a default claim flag, not a permanent invariant. Records that never decide
  the claim (host-parasite analytics, calibration and metrics results, the
  T01-T12 experiment manifests) still record False and refuse True, now
  naming the JR5 verdict (`claimgate.jr5_verdict`) as the only decider; the
  auditor refuses the flag by default and lets it through only when it
  recomputes a positive JR5 verdict, conditions (a) to (e) of
  `RED_QUEEN_CLAIM_PATH.md`, bound to the bundle.

- Engine and runner options for the JR5 discrete census model (PR #141), all off by
  default (with them off, engine outputs and sealed replays equal main
  3ca25fc, pinned by default-off digest tests on seeds 20011 and 20013):
  `brood_size` (b children per reproduction event, each its own meiosis,
  fusion and sex draw, the endowment shared as E/b);
  `max_reproduction_events_per_lifetime` (a further event is refused with
  `semelparous_event_cap`); census re-endowment (`census_reendowment`: each
  recruit kept by the census starts the next generation with `birth_atp`,
  booked from `source:jr5_census_endowment`, the remainder to
  `sink:jr5_census_thinning`); and an explicit kill on the ecology arm
  (`kill_probability`: a killed host's runtime ATP goes in full to
  `sink:jr5_kill`, so it is absent from the census). A discrete design with
  brood needs a soft carrying capacity of at least (1 + b) N. The mate
  search lock (OD-B3) above applies to every discrete design.

- JR5 realised-w pilot runner (PR #140, `codontrace.campaigns.jr5_realised_w_pilot`,
  PREREG section 7): reads every pilot setting from the locked constants and
  refuses any that disagrees with E1; seed guards (pilot block only in pilot
  mode; smoke seeds outside every registered and sealed block) and an output
  guard (never under `docs/prereg` or the packaged constants); per-generation
  invariants with a stop at the first broken one or a non-finite number;
  append-only JSON-lines progress log with ETA and traceback; raw per-seed
  rows, a manifest of sha256 digests and resume that keeps killed runs. The
  E1 fit file is loaded by path and pinned by sha256. The decision is the E1
  cell rule on the pilot block (`evaluate_e1_pilot_cell`, which refuses any
  overlap with an E1 block). Pilot mode refuses to run until the population
  design (`PILOT_POPULATION_DESIGN`, generation model included) is decided
  and its digest is named in a verified pre-pilot `DEVIATIONS.md` entry.
  Smoke mode is blind: invariants and the fit run in memory, but no smoke
  file, log line or error text holds a census, asexual, per-type, births or
  mothers count, a fixation or loss generation, a fit convergence flag or a
  realised-w estimate (births are withheld because only mothers bear
  offspring, so with m known a births series gives the asexual share; the
  births checks still run in memory). Kept pilot seed
  files are re-verified on resume (a kept smoke seed is run again and must
  give the same bytes); killed or failed attempt copies are kept but are
  not part of the body digest; outputs are replaced atomically, and
  `build_population` and each engine boot re-check the seed. New generation
  model `discrete_uniform_census`: one `run_generations(1)` step with the
  engine's max-age death removing every parent (`enable_max_age_death`,
  `max_age_ticks`, now design fields), offspring thinned to N uniformly
  without replacement by the RNGManager fork `jr5/e1/census/<g>` (all kept
  when N or fewer; no offspring ends the population, which is not a fit
  input), any birth refused at the soft carrying capacity stops the run,
  world side >= ceil(sqrt(max(3, 1 + b) N)) (3N for b = 1; the room check
  counts the brood since PR #142), and the chamber timeout policy derived from
  the registered unmated-outcrosser rule (`fail`). A malformed design line in the
  deviations log (not exactly one 64-hex digest) is refused rather than
  skipped. No pilot seed has been run.
- Tests: `test_r10_panel_execution_form_mismatch_with_actual_command` starts
  the launched engine run in its own session and kills that process group
  on teardown, so no detached `rq_full_engine_parallel.py` outlives the
  suite.
- Ratio-scale report ends of the E1 gate and the live adapter go through
  `statistical_protocol.ratio_scale_end`: a log end whose exp overflows is
  refused with `ConfigurationError` in both instead of a raw `OverflowError`.
  Decisions are unchanged.
- Bug fix, sexes on (`mating_types_enabled`): a male entered the birth
  chamber as a mother. Each chamber entrant enqueued a slot with an offspring
  endowment, and a compatible pair placed both slots as children, so a
  hermaphrodite x male or female x male pair made two births, one with the
  male as parent. The phase 2b rule of the mating-types design note is now
  enforced: a male's slot is sire-only. It pays the parent cost but no
  offspring endowment, and a pair places one child per mother (one for
  hermaphrodite x male or female x male, with the male as second parent; two
  for hermaphrodite x hermaphrodite). Sex is still drawn at birth, so sons are
  placed and their endowment is paid by the mother (the `son_allocation`
  term). `two_fold_cost_sex` is unchanged and still refused with sexes on.
  With sexes off every digest is unchanged; sexes-on outputs change.
- JR5 deviations log: two entries appended, one recording that the pilot
  runner is committed without a population design together with the
  realised-w exposures so far, one for the male-never-mother fix. Both
  `record.json` copies are refreshed; the plan digest and constants are
  unchanged. The preregistration and claimgate log checks pin a checkpoint
  through the new entries, and the sexes-on toy E1 regression pins that pair
  a male were re-pinned by script without quoting the new values.
- JR5 pilot runner, smoke blinding tightened (PR #140): smoke seed rows and smoke
  progress events no longer carry each generation's births, and the smoke
  fit row, `populations.csv` and per-seed progress event no longer carry the
  fit's convergence flag (both could give back the asexual share or early
  fixation). Pilot-mode outputs and engine behaviour are unchanged. Any
  deviations-log line naming a design digest, or opening like a design line
  (indented, without the colon, in another case), is refused unless it is a
  strict design line. A broken lost-population marker in smoke mode is
  tested to fail without its counts. A deviations-log entry records the change; both `record.json`
  copies are refreshed and a checkpoint is pinned through it; the plan
  digest and constants are unchanged.

## [0.3.0b31] — 2026-11-15

Research-beta cut. Does not recut `0.3.0b4` through `0.3.0b30`.

- Bug fix, `diploid_meiosis`: the chamber crossed two haploid gametes instead
  of fusing them, so a child had half its parent's length (18 to 9 bits) and
  P5 arms died out; meiosis also always led with the even homolog, so a
  heterozygote did not segregate 1:1. Meiosis now picks the leading homolog
  with probability 1/2 and applies a crossover; fertilisation fuses the two
  gametes as the child's homologs, so length is conserved. A pair from one
  parent (selfing) also goes through meiosis and fusion. With the flag off
  every digest is unchanged; no earlier results used it.
- Bug fix, hermaphrodite selfing with `diploid_meiosis`: a selfed child was
  the parent's even homolog alone, so the genome halved each selfed
  generation. Selfing is now two meioses of the parent and a fusion of the
  two gametes, so length is kept and heterozygosity halves per selfed
  generation. Each of the two meioses draws its own crossover gate from its
  own RNG stream when `recombination_prob` is between 0 and 1. Default-path
  digests are unchanged.
- JR5 phase 2b, selfing (PR #136): opt-in hermaphrodite selfing with sexes
  on, decided by the locus alone and made through the gamete path; each
  organism's sex is fixed for life; a per-generation sex and mating census
  reports the registered m (outcrossed births only); the cost of sons and
  the outcross mating fee are booked as separate terms; mating types can
  only be enabled at generation 0, and reset, reseeded or edited sexes-on
  snapshots are refused. The E1 regression fit was re-pinned after gamete
  fusion, with the reason in the JR5 deviations log. Default-path digests
  are unchanged.
- JR5 phase 3, E1 equivalence gate (PR #137): the registered TOST gate for
  E1 (`one_sample_tost`, `one_sample_t_interval`). An exactly constant
  sample has zero spread; a sample only a few ulps wide uses exact mean and
  variance, so its t is not an artefact of rounding; the gate takes its
  ratio bounds from the registered constants file and reads the deviations
  log as its bytes, append-only. The accuracy of the p-rule near alpha is
  documented in `student_t_sf`.
- JR5 phase 2c, verdict adapter (PR #138): `evaluate_jr5_verdict`
  recomputes the JR5 verdict from raw per-seed records under the pinned
  preregistration, and ClaimGate allows `red_queen_proved` only for a
  verified JR5 verdict. The E1 decision and its reported 90% and 95%
  intervals are the gate's own (TOST record and `one_sample_t_interval`),
  and a gate record cell whose `equivalent` or `passed` does not follow its
  own TOST is refused. Exact square roots past the float range give inf
  (IEEE 754 overflow) instead of raising. A non-finite or overflowing
  sample in the adapter's moments is refused with ConfigurationError, as
  in the gate.
- Engine integration P0–P5 (PR #115): wire validators live in `codontrace.contracts.wire_validation` (old names re-exported); read-only engine accessors `tick_results`, `latest_snapshot` and `world_digest()`; a `GenerationInputProvider` seam with `RecordedInputProvider` replay of recorded exogenous inputs; channel descriptors in `codontrace.contracts.channels` and FDC sampling in `swarm.adapters.fdc`; the hash-chained journal moves to `codontrace.genesis.journal`. Characterization goldens pin the swarm journal bytes, policy archive, recorder frames and engine digests. Engine digests are unchanged.
- Engine integration P6–P11 (PR #116): swarm coordination (coordinator, membership, commands, readings, trust, fusion, active sampling, diagnosis) moves into `genesis.swarm`; parameter-space QD search and minimax coevolution in `genesis`; decision support in engine sections with a stable `apply_disturbance` signature; shared run roots, module run references and journal anchors; the STR record in `genesis.transferability` and ESP32 device code in `swarm.devices.esp32`; architecture ports, the replay contract and provisional public API rows. Those rows are labelled `0.3.0b30-engine-integration` but first ship in this cut. The old `STRDisparityResult` registry key stays as an alias. Engine outputs are unchanged.
- Console and swarm authorization (PR #117): **only a loopback caller counts as this machine.** A private-network address is another machine and needs `CODONTRACE_API_TOKEN`, unless its network is listed in `CODONTRACE_CONSOLE_TRUSTED_NETWORKS` (fail-closed; no broader than IPv4 /16 or IPv6 /48). This replaces the private-address check pushed to main on 2026-10-13, which never shipped in a release. JSON nesting on network inputs is bounded (`MAX_JSON_DEPTH` = 64). The console probes a lab-board LLM endpoint only when `CODONTRACE_BOARD_IP` is set (off by default; see docs/LOCAL_SCIENTIFIC_CONSOLE.md), and the LLM status probe now waits up to 0.8 s per endpoint (was 0.35 s) and 1.5 s overall (was 0.5 s). CI runs the full test suite on Python 3.11–3.14. Engine digests are unchanged.
- Swarm MQTT follow-ups (PRs #118, #119): acknowledgement counting, journal conflict resolution, typed transaction timeouts for ingest and anchor pruning. Malformed or non-finite values in swarm messages are rejected instead of coerced. Digests are unchanged.
- Ledger and verdict checks (PR #120): the pruned head hash and swarm id are anchored, reads of pruned records raise, verdict files whose header does not match are refused, and a missing index is handled.
- Causal identification (PR #121): `codontrace.causal_inference` gains ID/IDC identification with d-separation and backdoor and frontdoor adjustment, an identification oracle job in CI, power analysis used by the claim auditor, and preregistration evidence (hash before run, RFC 3161 timestamps, OSF).
- Console run status (PR #122): status.json writes go through one lock so progress and revision stay monotonic; the pause handshake commits progress before acknowledging; busy Windows file replaces are retried.
- JR4 exact ATP ledger (PRs #123, #128, #131): `ScalarATPBook` with per-account balance checks against the energy field and closed-loop conservation tests. A book copied or loaded without its population refuses its first settle instead of rebooking every individual as a death and a birth, and the check stays armed until a settle succeeds. Engine digests are unchanged.
- JR3 core and plugin separation (PRs #124, #125): the engine core is separated from plugins, randomness has a single source in `rng.py`, and import-linter contracts enforce the layering. Engine digests are unchanged.
- JR5 preregistration (PRs #130, #133, #135): preregistration documents and tests for the cost-of-sex and Red Queen analysis; follow-ups for a like-for-like fecundity and ATP rule in self mode, male-free self arms, the mating fee and its ledger term, and a realised-w pilot on its own seed block with one logged rerun rule; the dependency on the diploid fertilisation fix is pinned to merge commit 4400e07, and post-lock changes are logged in DEVIATIONS.md. Docs and tests only; engine outputs are unchanged.
- JR5 phase 2a (PR #132): separate mating types behind `mating_types_enabled`, off by default. Each organism's mating type comes from its own RNG stream, so existing streams are not shifted. With the switch off, engine outputs are unchanged.
- Test-only fixes (PRs #126, #127, #129): deadline-based waits in the run pipeline tests, clean skips when networkx is missing, and a paused-restore teardown that works under pytest 9.2.
- Direct changes on main on 2026-10-13: strict mypy and import cleanup across the console, experiments and swarm (a provider-settings request without a provider name is now refused). A set of engine challenges and a paper draft added the same day were removed again, with no net change.

## [0.3.0b30] — 2026-10-11

Research-beta cut. Does not recut `0.3.0b4` through `0.3.0b29`.

- Wi-Fi sensor swarm (PR #113): new `codontrace.swarm` package with a versioned node protocol, a hash-chained write-ahead journal, fusion and diagnosis policies, an optional MQTT 5 bridge (`pip install "codontrace[swarm]"`, TLS required), descriptive research probes, decision support (residual intervals on separate calibration data, freshness planning, capsule shadow with rollback), an engine link and a CLI. `/api/swarm` and the swarm console page need `CODONTRACE_API_TOKEN` remotely; node tokens (`CODONTRACE_SWARM_NODE_TOKENS`) only allow ingesting for their own node. All swarm outputs are marked as engineering probes without physical validation.
- Typed sensors: scalar, vector, short waveform, boolean and category channels with affine or table normalization and type-aware rejection. FDC adapter for TI FDC1004 and FDC2x1x capacitance readings (reserved FIN_SEL value rejected); decoding is a preview, no device commands are sent.
- Simulation atlas: `codontrace.visualization` recorder writes per-frame agent positions, lineage events and metrics under the run folder; a simulation observatory page and `/api/runs/<id>/simulation` read them. The recorder follows lineage with an incremental cursor and produces frames identical to a full scan.
- Journal checkpoints and retention: a hashed state checkpoint at every segment rotation lets startup replay only newer records while still hash-checking every live record. Without a usable checkpoint startup replays the full chain including the archive. `journal_retention_bytes` moves covered segments to an archive (data kept; only `archive_max_bytes` deletes); `checkpoint_health` and `retention_health` report problems without blocking writes. `journal_recover` (optionally `full_replay`) works even when normal opening fails. Directory fsync after create/rename/archive moves and a bounded wait on cross-process lock contention. The README documents the integrity scope (unkeyed SHA-256; tail truncation is not detected).
- Storage-free reads: read-only swarm actions on an unknown swarm id answer from empty state without creating folders or lock files.
- Service cache: idle swarms are evicted least-recently-used first; `service.coordinator()` pins the instance shared with the MQTT bridge; coordinators open outside the global lock. A swarm whose history cannot be loaded answers HTTP 409 `{"error": "recovery_required"}` until `journal_recover` succeeds, and is never served from placeholder state.
- MQTT bridge delivery: every message is acknowledged (MQTT 5 brokers do not resend on the same connection). Journal errors are retried briefly, then recorded as lost with node, boot and sequence (no values) and `health()` reports `degraded`. Duplicate or reordered packets are not journaled and are counted separately. Optional persistent broker session via `connect(session_expiry_s=..., client_id=...)`.
- No worker ceiling is imposed on console runs. `red_queen_proved` stays false.

## [0.3.0b29] — 2026-10-11

Research-beta cut. Does not recut `0.3.0b4` through `0.3.0b28`.

- Local Patch V4 (PR #111): T01–T05 reference experiments compute their assessments instead of hardcoding them and report `INCONCLUSIVE` where the measurement cannot decide; T03 partner removal no longer carries the cooperation cost, so the mutualism verdict can fail; T05 fills the time-shift matrix; the orchestrator gains heartbeat, cooperative stop/pause/resume and explicit completion summaries; console run lifecycle hardening (process identity across reboots, idempotent restart, finalizer event for restart); server-side provider key settings; chart and science tools (bootstrap through `RNGManager`); chat and science-tool endpoints require `CODONTRACE_API_TOKEN` or a direct loopback connection; local inference timeout restored to 1800 s.
- Life-loop digest drift explained (V5): bisect places the change of the `life_loop_world(seed=7, 12 ticks, population 6)` snapshot from `76a5e62c…` to `e9d404a0…` at `aadc970`, where the R09 capsule reconciliation started honouring the requested capsule/stigmergy wiring and each organism pays the configured 0.1 runtime-ATP capsule read cost (18.0 → 17.9 ATP at tick 0). The fix is kept. The Phase-A test now runs an explicit historical counterfactual, both full trajectories are pinned against archived payloads in `docs/validation/life_loop_digest_history/`, and `config_reconciliation["requested_capsules_enabled"]` reports the resolved request. Default engine snapshots and tick digests are unchanged.
- Run watcher: an unexpected exception during finalization now records a terminal `FAILED` status naming the exception and always releases the run and its finalizer, so a card can no longer stay `RUNNING` forever.
- Run-control authorization: launch, run actions (pause, resume, stop, restart, delete), `/api/runs/<id>/pause|resume`, script upload/run and gate runs require `CODONTRACE_API_TOKEN` or a direct loopback connection. Read-only endpoints are unchanged. The console sends the access token for these calls. **Remote console use now needs `CODONTRACE_API_TOKEN`.**
- Run delete moves the run folder to `<runs root>/_trash/<run_id>-<UTC timestamp>` with a `.trashinfo.json` instead of deleting it; the trash folder is not listed or addressable as a run. Running runs still cannot be deleted.
- Import order cleaned up (ruff I001); ruff passes on `src` and `tests`.
- No worker ceiling is imposed on console runs. `red_queen_proved` stays false.

## [0.3.0b25] — 2026-10-07

Research-beta cut. Does not recut `0.3.0b4` through `0.3.0b24`.

- Mounted `HomeView` in console app routing as the default landing view with live dynamic telemetry and host status.
- Connected chat model selection to resolve `board-model` dynamically to the active backend model ID (`qwen`).
- Replaced mock generation and temperature numbers in chat and UI with live measurements from host and simulation runs.
- Generated high-resolution 192x192 and 512x512 PWA icons and enhanced service worker with offline shell caching and network-only API routing.
- Fixed population lineage zipping in `create_population_with_unique_ids` and enforced strict codon decoding for discovery candidate validation.
- Upgraded Grand Frontier 8-challenge test suite from static STOP stubs to live multi-epoch runs with scientific calibrations and Price equation analytical benchmarks.
- Invariant `red_queen_proved = False` strictly preserved across all modules, tests, and telemetry.

## [0.3.0b24] — 2026-10-07

Research-beta cut. Does not recut `0.3.0b4` through `0.3.0b23`.

- Modern AI Assistant Home view (`HomeView`) added as the default landing view with hero overview, live simulation telemetry badge, and quick prompt cards.
- Full Progressive Web App (PWA) support with web manifest (`manifest.webmanifest`), service worker (`sw.js`), modern app icons, and in-browser install button.
- Upgraded console chat backend (`chat.py`) with concurrent endpoint probing, 5-second TTL cache, and rich simulation-aware domain analyst responses for runs, Price equation, Eigen error catastrophe, Hazen functional information, Bedau OEE activity, and Fisher geometric model.
- Epistemic invariants strictly preserved: `red_queen_proved = False` across all views, telemetry, and analyst responses.

## [0.3.0b23] — 2026-10-07

Research-beta cut. Does not recut `0.3.0b4` through `0.3.0b22`.

- Comprehensive 8-challenge integration test suite (`tests/test_grand_frontier_challenges_suite.py`) verifies all campaign and extension experiments.
- Campaign workers synchronize telemetry headers, seed forwarding, and status records with persistent `red_queen_proved = False` flags.
- Full engine CI and boundary gates green. ClaimGate, evolution rules, and epistemic boundaries remain invariant.

## [0.3.0b22] — 2026-10-07

Research-beta cut. Does not recut `0.3.0b4` through `0.3.0b21`.

- Mutable state dataclasses compute fresh canonical digests dynamically without stale cached hashes.
- Suffix generation in population initialization avoids duplicate and colliding identifiers, maintaining synchronized lineage and fitness mappings.
- Discovery candidate evaluation requires valid codon-decodable genomes and structured assay evidence with cryptographic raw data verification for assay mechanism tags.
- Campaign and extension runners implement explicit lifecycle semantics with STOPPED status, stop reasons, and complete flag gating on early exit.
- `red_queen_proved` stays false. Evolution rules, ClaimGate, and epistemic boundaries remain invariant.

## [0.3.0b21] — 2026-10-05

Research-beta cut. Does not recut `0.3.0b4` through `0.3.0b20`.

- A long log line wraps inside the run card instead of widening the page. The seed matrix scrolls inside the card, so the run buttons stay next to the header. Core lists wrap inside their cell.
- The preview clock, the claim ceiling, and the engine are unchanged. `red_queen_proved` stays false.

## [0.3.0b20] — 2026-10-05

Research-beta cut. Does not recut `0.3.0b4` through `0.3.0b19`.

- A preset now fills seeds, the requested horizon, workers, and pinned cores, and those fields stay visible. The preview clock is still two generations.
- An expanded run shows the seed matrix and the latest log lines, and the log can be downloaded. A stopped preview can continue from the remaining steps, or restart from scratch.
- Expand all follows the rows on screen. The header shows cores, temperature, memory, and load when the host reports them.
- A stored script can start a preview clock. The file is still not executed. `red_queen_proved` stays false. Evolution rules, the RNG, and `engine.py` are unchanged.

## [0.3.0b19] — 2026-10-05

Research-beta cut. Does not recut `0.3.0b4` through `0.3.0b18`.

- A run id no longer depends on `crypto.randomUUID`, so opening the page over a plain LAN address does not blank the browser.
- On Linux, temperature prefers a thermal zone whose type names the CPU. Zone 0 stays the fallback. On some ARM boards that zone is the GPU.
- A path with no file suffix returns the page instead of a 404. Paths that leave the package tree still do not.
- The preview server sends `Access-Control-Allow-Origin: *` so a local page build can call it. An update is still accepted only from this machine.
- The page still does not run the evolution engine and does not set `red_queen_proved`. Evolution rules, the RNG, and `engine.py` are unchanged.

## [0.3.0b18] — 2026-10-05

Research-beta cut. Does not recut `0.3.0b4` through `0.3.0b17`.

- The console stays a library module. `[project.scripts]` is absent, so the package does not grow an application entry point. Open it with `python -m codontrace.console`.
- The page still does not run the evolution engine, does not execute uploaded scripts, and does not set `red_queen_proved`.
- Evolution rules, the RNG, and `engine.py` are unchanged. `red_queen_proved` stays false. HE03 `results_v1` stays absent.

## [0.3.0b17] — 2026-10-05

Research-beta cut. Does not recut `0.3.0b4` through `0.3.0b16`.

- The preview console checks the public GitHub release when it starts and again every 24 hours. A newer tag, or a checkout behind `origin/main`, is shown on the page. The check does not push.
- A clean git checkout can fast-forward with `git pull --ff-only`. Local edits are left untouched. A wheel install is not rewritten.
- The page still does not run the evolution engine, does not execute uploaded scripts, and does not set `red_queen_proved`.
- Evolution rules, the RNG, and `engine.py` are unchanged. `red_queen_proved` stays false. HE03 `results_v1` stays absent.

## [0.3.0b16] — 2026-10-05

Research-beta cut. Does not recut `0.3.0b4` through `0.3.0b15`.

- The preview console is a package module. `python -m codontrace.console` and `genesis-console` serve a local page and a host profile on Linux, Windows, and macOS. Node is not required to open it.
- The page does not run the evolution engine, does not execute uploaded `.py` text, and does not set `red_queen_proved`. A gate row is a catalog entry plus a preview, not a pytest pass. Workers stay in 1–4. Temperature is read only when a sensor file is present. Windows does not report a load average.
- Evolution rules, the RNG, and `engine.py` are unchanged. `red_queen_proved` stays false. HE03 `results_v1` stays absent.

## [0.3.0b15] — 2026-10-05

Research-beta cut. Does not recut `0.3.0b4` through `0.3.0b14`.

- An empty phase-5 archive is not marked `COMPLETE`. A birth with no primary parent keeps the second parent and does not look up the window `"None"`. A false recombination flag stays in the witness.
- A two-fold sexual birth trace records the recombination backbone as `parent_id`, not the organism that closed the chamber twice.
- Offspring that never took a seat stay in `eviction_loss` and are not recorded as deaths.
- A zero-width or inverted interval does not count as a confidence interval. A supported diversity campaign with empty arm evidence is not attached. `intelligence` and `red_queen_proved` demote a bundle the same way other blocked flags do.
- A confirmatory whose prereg locks a revised design does not start or score. A `COMPLETE` file whose arm is marked failed is not support.
- HE02 primary contrasts use Cohen's dz on the paired differences (Lakens, 2013). The two-vector call was the wrong shape, raised, and was stored as a missing effect. Claim ceiling stays `runtime_observation`.
- Rescoring those contrasts no longer drops the prereg block that content_null must not beat channel_off. A stale missing-effect failure is not kept after the contrasts are recomputed.
- Evolution rules, the RNG, and `engine.py` are unchanged. `red_queen_proved` stays false. HE03 `results_v1` stays absent.

## [0.3.0b14] — 2026-10-05

Research-beta cut. Does not recut `0.3.0b4` through `0.3.0b13`.

- Phase-5 birth rows keep both parents, the window source, and recombination metadata (`genesis-birth-witness/2`). The legacy `parent_window` field stays. A missing window stays unmeasured.
- A persisted generation set that is short or duplicated is not marked `COMPLETE`. A stale `COMPLETE` marker is removed.
- Evolution rules, the RNG, and `engine.py` are unchanged. `red_queen_proved` stays false. HE03 `results_v1` stays absent.

## [0.3.0b10] — 2026-09-25

Research-beta cut. Does not recut `0.3.0b4`, `0.3.0b5`, `0.3.0b6`, `0.3.0b7`, `0.3.0b8`, or `0.3.0b9`. The PyPI wheel stays `0.3.0b9`.

- Closed-loop matching-allele contact stays on `GenesisOrganism.atp_state`. `red_queen_proved` is false and is not copied from the survival predicate. A name-set that returns with no match debit inside the repeat is not the cycle clause. Virulence 32 is a witness (match debits `2, 0, 0, 0`), not an onset. `debit_threshold` is unset.
- The same census does not score intelligence. `intelligence`, `collective_intelligence`, and `agi` stay blocked. A mixed mating codon was not measured: one session still stamps one codon.
- Numbers and citations: `docs/handoff/CLOSED_LOOP_MEASUREMENTS_20260925.md`.
- `engine.py` is unchanged. HE03 `results_v1` stays absent.

## Earlier notes

- Causal-evidence intervals and claim-gate comparisons fail closed. The
  paired-delta report no longer fabricates a zero-width interval at the mean: it
  returns a 95 per cent t interval over the paired deltas when at least two pairs
  exist and a zero-width interval at the origin otherwise, which cannot be read
  as excluding zero. A comparison with a non-zero effect size and neither an
  interval nor a p-value is no longer treated as evidence of a difference, and a
  zero-width interval no longer counts as excluding zero. Regression tests:
  `tests/science_gates/test_causal_interval_guard.py`.

- Replay digest policy registry covers the closed-loop arm reports that landed
  with the wave 7–8 work, so the digest sweep in
  `tests/science_gates/test_replay_digest_policy_sweep.py` is green again.

- New campaign record: `docs/campaigns/causal_tape_20260927/` holds the design
  consensus, the pre-registered brief, the adversarial review log, the
  acceptance-test record and the reference list for three counterfactual
  experiments on the deterministic life loop. Headlines: the exact
  interventional effect of a single substitution is computable and the
  regression estimator recovers it to machine precision on an additive
  landscape, while naive conditioning is biased by tens of per cent before any
  epistasis is present; the two-fold cost of sex is not recovered by coevolution
  in this model, with the critical cost bracketed in (1.0, 1.5]; and a coevolving
  antagonist accounts for a larger share of genotype turnover than an aperiodic
  resource pulse at every window length tested, with a genotype-blind tax
  control showing the factor is frequency-dependent selection. No existing
  ClaimGate refusal is relaxed.

- Host–parasite ClaimGate hard regressions close several honesty/wiring holes
  that soft Wave-6 smoke did not stress: OEE/MODES / complexity / gene-identity
  / intelligence aliases and `intervention_supported` are fail-closed on
  `claimed=`; `candidate_evidence` requires a content-null arm (Floreano /
  Knoester); HE_HP locked packs validate schema and
  `engine_infection_physics='not_in_engine_core'`; sequential Cornish and
  contingency supporting-seed edges stay non-proving. Suite:
  `tests/test_host_parasite_hard_regressions.py`. Results:
  `docs/claimgate/host_parasite_port_20260924/HARD_REGRESSION_RESULTS_20260924.md`.
  BAIC pins and `engine.py` unchanged.

- The BAIC 2026 manuscript pack is no longer distributed in the public tree.
  `paper/baic/` is held outside the repository and listed in `.gitignore`, so
  the submitted Word and PDF files and the Persian source are not published
  while the congress reviews them. Nothing that the manuscripts claim becomes
  unverifiable: the three committed audit files and the HE01 campaign file
  stay under `docs/claimgate/` and `docs/hard_experiment_01/`, and every
  fingerprint printed in the paper is unchanged. `README.md` and
  `paper/SUBMITTING.md` no longer link to the removed path. The two
  manuscript-string checks in `tests/test_claimgate_biomedical.py` skip when
  the pack is absent, and both files can be restored after review.

- A declared model risk now has its own bar and still does not move the
  claim level. Risk is `max(influence, consequence)`. This port asks for
  public level 2, 3, or 4 at risk 1, 2, or 3. From risk 2 up, an open
  high-importance PIRT gap also blocks. The numbers are not an FDA score.
  `docs/claimgate/risk_bar.json` (prefix `b053e7f1`): the device table is
  risk 3 at level 0 and does not meet the bar; HE01 at level 4 meets risk 3
  when only the executed phenomenon is listed, and stays at 4 without
  meeting the bar when contact stress is declared and has no arm.
- README links to repository files are absolute GitHub URLs, so the PyPI
  rendering of the same file does not 404 them.
- `0.3.0b9` is tagged `v0.3.0b9` and published on PyPI. Do not recut it.
  Prior immutable tips: `0.3.0b4` / `0.3.0b5` / `0.3.0b6` / `0.3.0b7` / `0.3.0b8`.
- The English BAIC file is rebuilt in the congress template, not an IEEE
  template, and the package no longer contains a duplicate core-properties
  part. Word can open `paper/baic/BAIC2026_Jamei_en.docx`. The English
  manuscript is four pages and includes the ranking table and the arm roles
  from the Persian text. Reference [10] is IMDRF N12 only. DOIs were added
  for the journal papers, MIRROR, and NovaFabric. Grade 5 lists the three
  conditions required to leave grade 4. The English manuscript also records
  the strings the biomedical profile refuses, the three checkable files, and
  that the ESP32 adapter is an engineering stub with no robot result. Figure 1
  in the English manuscript is the path from a domain profile to the grade,
  with the risk bar drawn apart from that grade. The English reference list
  now cites Avida, MABE 2.0, the ODD protocol, Holm's correction, and the
  two software archives that the text names: 0.3.0b6 and 0.3.0a2.
- BAIC manuscript is a measurement of the bundle, not a tool tour and not a
  literature percentage. `paper/baic/paper.md` states that the file label
  `intervention_supported` stays and does not grant public level 4, that
  HE01 (`results_v7.json`, prefix `28f812c5`) reaches 4 from replay and the
  BCa interval on 30 seeds, and that the device-score table stays at 0.
  Phenomenon closure, the six requirement knockouts, and the Hurlbert
  unit-of-analysis rule are in the camera-ready Word file. No Wilson rate.
  ESP32 remains implemented and unevaluated. Campaign numbers are not recut.
- The HE01 primary contrast changes two knobs together
  (`min_source_fitness` 1.5 to 0 and `FITNESS_WEIGHTED` to `THRESHOLD`).
  The manuscript attributes 16.49 to that package. Related work cites
  MIRROR (10.5281/zenodo.20463358) and NovaFabric (arXiv:2609.12582).
- Biomedical port: an executable PIRT (importance × knowledge, from nuclear
  safety) and a weakest-submodel cap (building-block VVUQ). Non-identifiable
  or calibration-only submodels are capped. The worksheet does not raise
  the claim ladder and does not start the engine.
- `audit_biomedical_study_file` binds that worksheet to a campaign. A
  phenomenon closes only when its treatment arm has an interval, the
  auditor is at least 4, and replay is verified. One arm closes one
  phenomenon. A typed rank does not. A weak or non-treatment arm is
  `not_closed`. `coupled_ceiling` is set only when every submodel cleared
  that bar. See `examples/studies/he01_phenomena.json` and
  `docs/claimgate/biomedical_study.json`.
- A phenomenon can name `max_interval_width`. The treatment contrast must
  be no wider, or the row stays `not_closed`. Two submodels with the same
  config digest are `not_independent` and do not form a measured ceiling.
- `defect_grid.json` records six deterministic requirement knockouts.
  All six fall below reference level 4. The role-relabel builder still
  contains a confirmatory negative-control arm and its flags are unread,
  so that row is not an escape trial and no binomial rate is reported.
  Declared regulatory labels do not raise the level. This is not a
  literature percentage.
- Extra outcome rows beyond the seed list do not count as replicates
  and do not carry a confidence interval (unit of analysis; Hurlbert
  1984). One value per seed, as in HE01, is unchanged.

## [0.3.0b9] — 2026-09-24

Research-beta cut. Tag `v0.3.0b9`. Does not recut `0.3.0b4`, `0.3.0b5`, `0.3.0b6`, `0.3.0b7`, or `0.3.0b8`.

### De-toy host–parasite structural deepening (D0–D4)

Committed on `main` via PR #56 (docs brainstorm) and PR #57 (three build phases).

- **D0 CiteGate:** SF4 primary DOI retargeted to Rabajante et al. 2015 *Sci Rep*
  `10.1038/srep10004` (PMC4405699); BMC Ecol ghost DOI rejected; SciAdv
  `10.1126/sciadv.1501548` related comparator only.
- **D1:** Port-local type-II FR + diagonally dominant specificity stepper
  (`host_parasite_type2_rq.py`). SF4 structurally testable; 5/5 seeds cycle under
  capable defaults; legacy weak NFD still 0/5; `red_queen_proved` stays False.
- **D2:** mortality d × carrying capacity K region map; mid-d/high-K capable;
  tiny-K empty; honest note that epoch metric is wider than Sci Rep visual RQ on edges.
- **D3+D4:** Aevol-inspired abstract phenotype from SemanticGenome + steal ×
  metabolic-error dual-null coupling (not Aevol identity; not engine infection).

Architecture locks unchanged. BAIC pins A–C byte-identical. Runtime `__version__`
reads `[project].version` (`0.3.0b9`).

## [0.3.0b8] — 2026-09-24

Research-beta cut. Tag `v0.3.0b8`. Does not recut `0.3.0b4`, `0.3.0b5`, `0.3.0b6`, or `0.3.0b7`.

### Host–parasite SF fidelity + DX differentiation campaigns

Committed on `main` via PR #55 (`sim-fidelity-campaigns-20260924`). Runners:
`host_parasite_sim_fidelity_campaigns.py`, `host_parasite_diff_campaigns.py`.
Suite: `tests/test_host_parasite_sim_fidelity.py`. Results + prose:
`docs/claimgate/host_parasite_port_20260924/` (`SIM_FIDELITY_CAMPAIGNS_20260924.md`,
`sim_fidelity_campaigns_results.json`).

- **SF tally:** 7 SUCCESS / 0 PARTIAL / **1 FAIL**. Intentional hard failure on
  **SF4** (Rabajante multi-host Red Queen / rare-type NFD cycling,
  DOI 10.1186/s12898-015-0055-7): `cycling_detected=False` on all seeds;
  `red_queen_proved` stays False. Documented model limitation, not a fake win.
- **DX tally:** 8 SUCCESS. Fail-closed highlights: DX1 (17/17 overclaims blocked
  despite biotic Δentropy≈0.444); DX7 (obs 0.2 vs forced interventions 1.0/1.0/1.0
  still `intervention_supported=False`); DX5 (content-null required for
  `candidate_evidence`); DX3 (measurement-only ALLOWED, `*_passed` REFUSED);
  DX2 (Price covariance diagnostic; `major_transition_proved` stays False).
- Architecture locks unchanged: infection physics stays on the `host_parasite`
  DomainProfile port — **not** baked into `engine.py`. BAIC pins A–C
  byte-identical. ClaimGate refuse list not loosened.

Also rides this cut from earlier main: cell↔microbe hard campaigns (#54) and
host–parasite hard honesty regressions (#53). Runtime `__version__` reads
`[project].version` (`0.3.0b8`).

## [0.3.0b7] — 2026-09-24

Tagged `v0.3.0b7` and published on PyPI (target commit includes Waves 3–6 host–parasite DomainProfile port + replay digest registration). Does not recut `0.3.0b4`, `0.3.0b5`, or `0.3.0b6`.

### DomainProfile — ports, not a second engine

ClaimGate domain labels live on `DomainProfile` (`alife` / `biomedical` /
`hardware`). The Genesis engine stays domain-agnostic. Biomedical is one
port, not a medical engine: `samd_certified`, `fda_cleared`,
`clinical_validated`, and `asme_vv40_passed` raise `ConfigurationError`.
Runtime `__version__` reads `[project].version` from pyproject (no hardcoded
identity). README / CLAIMS / CITATION now name the published PyPI tip
`0.3.0b7` (tag `v0.3.0b7`). Do not recut prior wheels.
`sign_flip_permutation_detail` reports exhaustive / Monte Carlo /
meet-in-the-middle and will not hide a censored p-floor; default
`exact_sign_flip_permutation_p` is unchanged so published campaign pins stay
stable. `bootstrap_ci_paired(..., method="studentized")` is opt-in
percentile-t; default BCa is unchanged. Meet-in-the-middle sign-flip
uses a relative float match so all-positive n=30 deltas count as 2/2^n;
the default p path and HE01 `results_v7.json` are unchanged. BAIC
manuscript in `paper/baic/` combines the honest revision (claim audit,
composite intervention, missing calibration artifact) with the fuller
tables, without recutting campaign numbers or claiming SaMD. JOSS no longer calls the default sign-flip “exact” for all n, and
the ESP32 line is an engineering stub. BAIC 2026 source lives in
`paper/baic/` (evidence-audit analog; not SaMD). Biomedical port now
records declared SiMD/SaMD kind, IEC 62304 class, IMDRF N12 category,
and FDA 2023 evidence cats 1–8 (`bundle_from_device_model_cou`). Labels
do not raise the ladder; new blocked aliases include `simd_certified`,
`iec_62304_certified`, `in_silico_trial_validated`. Live nine-pack
ClaimGate grades are committed at `docs/claimgate/ladder_validation.json`
(not a population error rate). HE01 v7 role aliases are translated in
`he01_arm_roles` and applied by the ClaimGate adapter; `sha256_text_file`
normalizes CRLF for adapters **and** campaign prereg pins (HE01–HE03, ILW).
Shared `adapters.roles.canonical_role` is the role port used by HE01/HE02/HE03.
HE03 adapter no longer uses invalid schema roles and will not invent a missing
research JSON. Duplicate HE01 `dose_ladder` is omitted when `oracle_capsule`
already maps to `dose`. BAIC Word file is rebuilt from `paper.md`. `engine.py`
untouched. No version bump. Phase A–E pins unchanged. ClaimGate not loosened.

### HARD_EXPERIMENT_02 — honest pilot clear + research null

CodonTrace Genesis. Identity `0.3.0b4.dev0`. ClaimGate not loosened beyond
earned evidence. Phase A–E pins unchanged.

- Wiring: harvest-at-nav-target for E1 selective value; shuffled-arm MI
  records gated to `shuffle_mode=off` (adoption path matches emit).
- Pilot seeds 1000–1009 clear assay / oracle / MI gates
  (`cleared_for_research=true`).
- Research 30 seeds (2000–2029) committed to
  `docs/hard_experiment_02/results_v1.json` with Holm null — ceiling stays
  `runtime_observation` (not `intervention_supported`).
- Research ticks/pop locked to smoke-calibrated 8/8 after host OOM at 24/12
  (prereg TBD-after-smoke).
- HE03 research remains deferred.

## [0.3.0b4] — 2026-09-17

PyPI research-beta cut. Tag `v0.3.0b4`. Includes HE01 SCHEMA v7 (PR #35),
discovery ClaimGate waves A–D, ESP32 engineering stub, and prior H–L work.
Install: `pip install codontrace==0.3.0b4`.

### HARD_EXPERIMENT_01 SCHEMA v7 — seed-contingent food amounts + lock digest

CodonTrace Genesis. Identity `0.3.0b4`. Estimand unchanged. ClaimGate not
loosened by the lock text alone. Phase A–E pins unchanged (HE01 overlay only).

- Single prereg lock: `docs/HARD_EXPERIMENT_01_PREREG_AMENDMENT_LOCK.md` (no
  sixth soft numbered amendment pile-on).
- Every-cell food coverage retained (Amd 03 lesson); initial resource amounts
  drawn per seed from discrete multipliers `{0.75, 1.0, 1.25}` × base
  (`hard_experiment_01/food_amounts`) so analysis seeds are distinct environment
  realizations (Avida spatial-heterogeneity / Taylor-style seed contingency).
- Confirmatory negative control remains `capsules_content_null`; legacy
  `capsules_shuffled` sensitivity-only (peer-rotation may beat off).
- Assay gate: `assay_failed_treatment_seed_variance_zero` if treatment outcomes
  are seed-invariant.
- Artifacts: `docs/hard_experiment_01/pilot_v7.json`,
  `docs/hard_experiment_01/results_v7.json`. Ceiling at most
  `intervention_supported` when the full rule + healthy control hold; else
  honest `assay_invalid` / zero / `runtime_observation`.
- ESP32 Moj-e demoted in CLAIMS/CHANGELOG/README to **engineering stub only**
  (`SimEsp32Bridge`), not a scientific research surface.
- Avida/MABE ClaimGate adapters remain **skeletons** until audited published
  `.dat` / DataFile CSV campaigns exist (no literature-compatibility overclaim).
- HE03 research results remain deferred (docs only); HE02 research landed with Holm null.

### Discovery-wire + ESP32 Moj-e thin bridge (engineering stub — not research surface)

CodonTrace Genesis. Identity `0.3.0b4.dev0`. ClaimGate not loosened.
Phase A–E pins unchanged when `discovery_wire` is default-off.
ESP32 is an **engineering stub** (`SimEsp32Bridge`); not a scientific research surface.
**Zero claim that physical robots ran.**

- Optional `DiscoveryWireConfig` on `QDSearchConfig` (default OFF): every N
  generations, `NoveltyProposer.propose` → cheap S1 `run_discovery_pipeline` →
  admit to QD archive / innovation_protection only when ClaimGate ceiling is
  `discovery_witness_candidate`. Omitted from digests when disabled.
- ESP32 Moj-e thin adapter `claimgate/adapters/esp32_bridge.py`:
  `move` / `read_sensor`, Pydantic untrusted boundary, `SimEsp32Bridge`,
  Serial/MQTT stubs fail closed (no secrets), STR-disparity helper + §11 stop
  criterion. Firmware sketches under `firmware/esp32/` with safety comments.
- Docs: `docs/design/ESP32_BRIDGE_v0.1.md` (Koos/Mouret/Doncieux 2013;
  OMNI-EPIC arXiv:2405.15568; ARE 2024 STR-disparity honesty).
- Replay digest policy registration for `DiscoveryWireEvent` + `STRDisparityResult`.
- No AGI / collective-intelligence / fabricated hardware-campaign claims.

### Open-ended discovery ClaimGate pipeline (waves A–D)

CodonTrace Genesis. Identity `0.3.0b4.dev0`. ClaimGate not loosened.
Phase A–E pins unchanged. Zero ESP32 / Moj-e code.

- Goal doc: `docs/design/OPEN_ENDED_DISCOVERY_CLAIMGATE_PIPELINE_v2.md`
  (ASAL Kumar et al. arXiv:2412.17799; Flageat et al. IEEE TEVC 2026 /
  arXiv:2409.13315; MAP-Elites; QD; OMNI-EPIC; HE01 three-negative lesson).
- Wave A: `run_discovery_pipeline(candidate, *, scale=...) -> DiscoveryAuditReport`
  with digest-bearing accept/reject and unit tests on ≥3 hand-crafted candidates.
- Wave B: `NoveltyProposer` Protocol + `RandomProposer` + `ExternalModelStubProposer`
  (callable without paid API) + Pydantic boundary `parse_external_proposal`.
- Wave C: `CandidateSpec` / `DiscoveryAuditReport` / `NegativeControlResult` as
  `@dataclass(frozen=True, slots=True)`; witness sha256 matches content.
- Wave D: campaign 3–5 proposals with all three negatives
  (`proposer_random`, `proposer_shuffled_archive`, `archive_no_op`); ceiling
  above `runtime_observation` only if meaningfully better than all three;
  honest accept/reject rates (100% reject is valid data).
- Hypothesis: `paired_effect_size` never returns NaN when variance is 0.
- Replay digest policy registration for new public digest dataclasses.
- No AGI / collective-intelligence claims.

### HARD_EXPERIMENT_03 — E3 TaskSwitchCost + gorelick_nmi + IsolationAssay

CodonTrace Genesis. Identity `0.3.0b4.dev0`. ClaimGate not loosened.
Phase A–E pins unchanged.

- Default-off `TaskSwitchCostConfig` (Goldsby 0 / ~25 / ~50 cycle → ATP
  analogues 0 / 0.25 / 0.50) with conditional `to_dict`, digests,
  ConfigurationError validation, and pin+runtime tests.
- Confirmatory `gorelick_nmi` at `codontrace.genesis.metrics.division_of_labor`
  (Gorelick NMI/NME); non-NMI DoL proxies stay **legacy**.
- `IsolationAssay` secondary solo-vs-group drop (not collective intelligence).
- Campaign module `hard_experiment_03` with prereg arms, honest
  `runtime_observation` ceiling, pilot seeds 1000–1009.
- ClaimGate adapter `bundle_from_hard_experiment_03`; replay digest policy
  registration for HE02/HE03 public digest dataclasses.
- Docs: `HARD_EXPERIMENT_03.md`; CLAIMS ceiling starts at
  `runtime_observation`. No fabricated research `results_v1.json`.

### HARD_EXPERIMENT_02 — E1+E2+E5 after prereg

CodonTrace Genesis. Identity `0.3.0b4.dev0`. ClaimGate not loosened.
Phase A–E pins unchanged.

- Default-off knobs: `FoodPatchSignalConfig`, `DemeSelectionConfig`,
  `SteppingStoneRewardConfig` with conditional `to_dict`, digests,
  ConfigurationError validation, and pin+runtime tests.
- `MOVE_TOWARD_CAPSULE_TARGET` on HE02 action registries only.
- Campaign module `hard_experiment_02` with prereg arms, manipulation
  checks (`assay_invalid` when not realized), pilot seeds 1000–1009,
  research 30-seed path, ClaimGate adapter.
- Docs: `HARD_EXPERIMENT_02.md`; CLAIMS ceiling starts at
  `runtime_observation`.


### Wave 2 — simulator-agnostic ClaimGate auditor

CodonTrace Genesis standalone evidence auditor. **Does not** claim
intelligence, collective intelligence, Tokyo Type 1 passed, or Avida
replacement. Identity stays `0.3.0b4.dev0`. Phase A–E pins stay
stable. ClaimGate is not loosened.

- New package `codontrace.claimgate`: `claimgate_bundle_v1` +
  `audit_bundle` → public 0–5 (`CLAIMS.md` §5 + §8). CLI
  `python -m codontrace.claimgate audit bundle.json`.
- `StrongClaimLadderResult.public_level` maps the nine internal rungs
  through `docs/CLAIM_LADDER_MAP.md`. Digest payload unchanged.
- Adapters: complete CodonTrace Genesis HARD_EXPERIMENT_01 v2;
  Avida `.dat` and MABE2 DataFile CSV **skeletons** only.
- HARD_EXPERIMENT_01 v2 still grades `runtime_observation` / public
  level 1, labeled `assay_invalid` (bitwise-identical fitness across
  arms; manipulation not realized), not a scientific null. MODES /
  Tokyo Type 1 remain measurement neighbors, not a pass. ASME V&V 40
  is context-of-use, not a numeric score.
- Docs: `docs/CLAIMGATE_STANDALONE.md`, collapsed
  `docs/CLAIM_LADDER.md`, `docs/design/*` literature notes.

### HARD_EXPERIMENT_01 Wave 1b — survival calibration + assay gate

CodonTrace Genesis harden of the same Wave 1 question. **Does not**
claim intelligence, collective intelligence, Tokyo Type 1 passed, or
Avida replacement. Identity stays `0.3.0b4.dev0`. Phase A–E pins stay
stable. ClaimGate is not loosened.

- Root-cause: research v1 (`30 / 40 / 16`) was an invalid null — every
  arm extinct by tick 10, zero `EMIT_NEXUS`, zero adoptions. Energy
  budget vs `COPY_SELF`, two food cells vs pop 16, no emit codon.
- Overlay-only calibration (food inflow, ATP, basal cost, death
  patience, initial genomes) so the existing capsule channel can fire.
  Estimand / arms / seeds / analysis unchanged.
- Assay gate: `assay_failed` when treatment mean adoptions ≈ 0 or
  extinction ≈ 1; ceiling stays `runtime_observation`.
- Research v2 (`docs/hard_experiment_01/results_v2.json`): treatment
  adoptions 169, extinction 0, assay passed; primary dz = 0,
  CI `[0,0]`, Holm p = 1.0; ceiling `runtime_observation`. Interpretable
  null after the channel fired.

### HARD_EXPERIMENT_01 Wave 1 — preregistered causal design

CodonTrace Genesis confirmatory measurement on the Wave 0 helpers.
**Does not** claim intelligence, collective intelligence, Tokyo Type 1
passed, or Avida replacement. Identity stays `0.3.0b4.dev0`. Phase A–E
pins stay stable. ClaimGate is not loosened.

- Preregistration `docs/HARD_EXPERIMENT_01_PREREG.md` is committed
  *before* campaign numbers. Campaigns record `prereg_digest`.
- Four arms: `source_bias_on`, `source_bias_off`, `capsules_off`,
  `capsules_shuffled` (`CapsuleShuffleMode.CONTENT`). Explicit DAG
  (Okasha & Otsuka 2020) states which edge each arm cuts.
- Dose-response `min_source_fitness ∈ {0,1,2,4}` with `FITNESS_WEIGHTED`
  and a seed-fixed Spearman permutation trend (Goldsby 2012 pattern).
- Paired dz + BCa 95% CI (10000) + sign-flip p; Holm across three
  primary contrasts; `PairedComparisonResult.claim_downgraded` when CI
  includes 0; missing outcomes dropped, never zero-filled.
- Smoke (12 / 6 / 4) stays in CI at `runtime_observation`. Research
  (30 / 40 / 16) may request existing `intervention_supported` only if
  the preregistered decision rule holds and ClaimGate allows it.
- Research v1 (`docs/hard_experiment_01/results_v1.json`) is a null
  finding: dz = 0, CI `[0, 0]`, Holm p = 1.0, ceiling
  `runtime_observation`. Replay matched. Capsule adoptions were 0.

### Advisor hygiene + hard experiment 01

CodonTrace Genesis hygiene and one measurement paper. **Does not** claim
intelligence, collective intelligence, Tokyo Type 1 passed, or Avida
replacement. Development identity `0.3.0b4.dev0`. Phase A–E default digest
pins stay stable.

- Deleted probe leftovers from the published tree:
  `.grok_write_probe2.txt`, `.grok_write_probe3.txt`, `.size_test_10k.txt`.
  Added `.gitignore` and `MANIFEST.in` excludes so they are never packaged.
- Default PR CI now runs full `pytest tests` on Ubuntu × Python 3.11–3.14.
  Cross-OS jobs keep the release-critical smoke subset (timeout split).
- Started `engine.py` decomposition: `codontrace.engine_digest` (replay
  hashes) and `codontrace.engine_results` (tick/snapshot/run identity).
  Historical imports unchanged. Contract:
  `docs/ENGINE_REPLAY_CONTRACT.md`.
- Hard experiment 01 (`codontrace.genesis.hard_experiment_01`): 12-seed
  paired source-bias on vs source-bias off vs capsules off; effect size;
  independent replay digests; ClaimGate ceiling `runtime_observation`.
  Example `examples/genesis_hard_experiment_01.py`. Write-up
  `docs/HARD_EXPERIMENT_01.md`.
- Phase H–L “not intelligence” pointers folded into
  `docs/PHASE_INDEX.md`. Canonical honesty doc remains
  `docs/WHY_NOT_INTELLIGENCE_YET.md`.
- Full-suite honesty: register Phase H–L / RAG / hard-experiment digest
  dataclasses in the replay policy sweep (measurement/reference, not
  claim-granting). Remove the core `print()` from
  `print_collective_intelligence_candidate_checklist` (examples may
  print the rendered checklist). These tests were never in the old CI
  subset.
- Working-tree identity is `0.3.0b4.dev0` (`pyproject.toml`,
  `codontrace.__version__`, `CITATION.cff`, release-label aliases). The
  public PyPI tip remains `0.3.0b3`.
- Contributor naming lives in `CONTRIBUTING.md` / `STYLE.md`. README opens
  with a plain 30-second intro instead of an internal naming-order note.
- Hard experiment 01 maps each arm to an explicit
  `CapsuleTransferConfig` intervention (`hard_experiment_01_interventions`).

### Phase L — Avida ORGANISM_MESSAGING / DEME_GROUP fidelity

CodonTrace Genesis measurement-first follow-on after Phase K (`2614ec4`).
**Does not** claim intelligence, collective intelligence, Tokyo Type 1
passed, or Avida replacement. ClaimGate unchanged in the strict
direction. No version bump. Phase A–E default digest pins stay stable.

- ORGANISM_MESSAGING analog
  (`evaluate_organism_messaging_group` /
  `run_organism_messaging_fidelity_experiment`): per-organism FIFO
  retrieve, faced-neighbor send, `rotate_cw`, `block_propagation`, Phase E
  `DemeState` audit. Analog ISA, not Avida C++.
- `DEME_GROUP` analog: optional `maybe_replicate_demes` with extra target
  deme / germline copy recorded. Not avida.cfg hardware.
- Goldsby 2012-aligned specialist measurement
  (`run_goldsby_aligned_specialist_campaign`): behavioral vs genotypic
  specialists, clonal-group DoL, colony-quota analog, ancestral vs evolved
  isolation, delay dose-response. `is_goldsby_2012_pnas_experiment=False`.
- Optional Phase K coordination-ablation evidence feed
  (`feed_phase_k_coordination_ablation_evidence`): never auto-sets
  ClaimGate flags; smoke never earns.
- RAG corpus: `avida_cfg_organism_messaging`, `avida_cfg_deme_group`;
  Goldsby messaging / 2012 digests updated.
- Docs: `docs/PHASE_L_AVIDA_FIDELITY.md`.
- Example: `examples/genesis_phase_l_avida_fidelity.py`.

### Phase K — literature-grade CI depth

CodonTrace Genesis measurement-first follow-on after Phase J (`899addc`).
**Does not** claim intelligence, collective intelligence, Tokyo Type 1
passed, or Avida replacement. ClaimGate unchanged in the strict
direction. No version bump. Phase A–E default digest pins stay stable.

- Evolved coordination instructions
  (`run_evolved_coordination_instruction_experiment`): discrete
  send/retrieve/broadcast/work genomes on the Phase E buffer; messaging
  ablation can drop coordination payoff. Analog ISA, not Avida C++.
- Goldsby-scale CPU-delay specialist harness
  (`run_goldsby_cpu_delay_specialist_campaign`): 0/25/50-cycle analog
  treatments; research default **50** replicates; isolation vs group
  dual-task hooks. `is_goldsby_2012_pnas_experiment=False`.
- Multi-generation Price analysis
  (`run_multi_generation_price_analysis`): transmission term from
  realized parent–offspring Δz; `price_equation_complete=False`.
- Michod/Conlin conflict-suppression hooks
  (`build_conflict_suppression_observation`): within-group variance,
  cheater invasion, revertant isolation. Endogenous / transition flags
  stay False.
- RAG corpus: Price 1972 transmission digest; Goldsby / Michod / Conlin
  / Okasha / Price 1970 updated.
- Docs: `docs/PHASE_K_CI_DEPTH.md`.
- Example: `examples/genesis_phase_k_ci_depth.py`.

### Phase J — replay-verified CI candidate packs

CodonTrace Genesis measurement-first follow-on after Phase I (PR #14 @
`6a0fe1a`). **Does not** claim intelligence, collective intelligence, Tokyo
Type 1 passed, or Avida replacement. ClaimGate unchanged in the strict
direction. No version bump. Phase A–E default digest pins stay stable.

- Replay-verified CI candidate pack
  (`build_replay_verified_ci_candidate_pack`): runs Phase I research-scale
  earnable campaigns, independently re-executes them, and earns
  `replay_verification` only when campaign digests match. Same-object
  “replay” is rejected. Smoke never earns flags.
- When every candidate flag is honestly earned at research scale,
  ClaimGate **allows** `collective_intelligence_candidate`. Bare
  `collective_intelligence` / proved CI stay forbidden.
- Price-equation / Okasha covariance scaffold
  (`run_price_equation_covariance_scaffold`): last-generation MLS1
  between/within partition on the two-task analog; transmission term not
  estimated; `major_transition_in_individuality=False`.
- RAG corpus: Price 1970 Nature; Okasha 2006 digest updated.
- Docs: `docs/PHASE_J_REPLAY_CI.md`.
- Example: `examples/genesis_phase_j_replay_ci.py`.

### Phase I — collective-intelligence evidence harnesses

CodonTrace Genesis measurement-first follow-on after Phase H (PR #13).
**Does not** claim intelligence, collective intelligence, Tokyo Type 1
passed, or Avida replacement. ClaimGate unchanged in the strict direction.
No version bump. Phase A–E default digest pins stay stable.

- Heldout unfamiliar-partner generalization
  (`run_heldout_unfamiliar_partner_experiment`): familiar vs heldout lineage,
  distinct partner digests, leakage status. Smoke does **not** earn
  ClaimGate `heldout_protocol`.
- Evolved (not assigned) division of labor
  (`run_evolved_division_of_labor_experiment`): heritable two-task preference,
  Gorelick-style NMI, all-A ablation. Does **not** auto-set `ablation_result`.
- MLS evolutionary *outcome* vs organism-only
  (`run_mls_evolutionary_outcome_experiment`): majority strategy contrast
  (Okasha MLS2 analog), not a rank table.
- Export-of-fitness scaffold (`build_export_of_fitness_observation`): isolation
  vs group competence; isolation collapse marked as payoff construction;
  `major_transition_in_individuality=False`.
- `earn_collective_intelligence_candidate_flags`: research-scale evidence
  objects may earn candidate flags; smoke never earns;
  `replay_verification` is not earnable from Phase I.
- RAG corpus: Gorelick 2004; Okasha 2006; Michod 2007 PNAS.
- Docs: `docs/PHASE_I_CI_EVIDENCE.md`; WHY_NOT / PHASE_H cross-links.
- Example: `examples/genesis_phase_i_ci_evidence.py`.

### Phase H — literature RAG + collective-intelligence pathway scaffolding

CodonTrace Genesis measurement-first kickoff toward CI then broader AI/OEE.
**Does not** claim intelligence, collective intelligence, Tokyo Type 1 passed,
or Avida replacement. ClaimGate unchanged in the strict direction. No version
bump. Phase A–E default digest pins stay stable.

- Literature RAG substrate (`codontrace.genesis.rag`): JSONL+markdown corpus
  of citable digests (Nature MI 2021; Goldsby PNAS 2012; Goldsby/Ofria
  messaging/germline; Channon 2024; Chromaria; Stanley open-endedness;
  Szathmáry/Michod; JaxLife; arXiv 2607.09560; arXiv 2604.00810; bioRxiv
  2023.03.15.532780) with has/lacks/next-experiment maps. Retriever:
  `ingest_document`, `search_corpus(query, k)`, `cite_sources`. Deterministic
  TF-IDF + feature-hash; replay digest. Example:
  `examples/genesis_rag_query.py`.
- Communication ablation harness (`run_communication_ablation_experiment`):
  messaging on vs off, multi-seed, Cohen's *d*. Status
  `measured_runtime_observation`. Does **not** set ClaimGate `ablation_result`.
- Group-vs-individual effect-size campaign (research default `seed_count=12`,
  smoke 2) with explicit `mean_delta` / `cohens_d` fields.
- Goldsby 2012 task-switching cost hook on DoL metrics
  (`TaskSwitchingCostConfig`, `apply_task_switching_cost_to_dol`).
- `collective_intelligence_candidate` checklist printer lists missing flags
  and never auto-sets them.
- Docs: `docs/PHASE_H_CI_AI_PATH.md`, `docs/rag/`, honesty updates to
  `docs/WHY_NOT_INTELLIGENCE_YET.md`.

## 0.3.0b3 — Phase F scientific gaps, Phase G materials, ClaimGate honesty (2026-09-11)

Public beta bump from `0.3.0b2`. Includes Phase F+#9 scientific-gap measurement, Phase G+#10 named-materials substrate, and post-F/G suite ClaimGate honesty hygiene (#11 @ `0a5ce17`). Product name **CodonTrace Genesis**. Package/import remains `codontrace`. License `AGPL-3.0-or-later`. This is not an Avida replacement and does not prove intelligence, collective intelligence, AGI, OEE, Tokyo Type 1, realistic chemistry, or wet-lab equivalence.

### Release identity

- Package version `0.3.0b3` (`pyproject.toml`, `codontrace.__version__`, `CITATION.cff`).
- Aligned `RELEASE_LABEL` / `RELEASE_ARTIFACT_NAME` (and aliases), README / CLAIMS / RELEASE_EVIDENCE / BibTeX pins with that identity.

### Notes (claim policy)

- ClaimGate is unchanged in the strict direction. Bare `intelligence` is unknown/not whitelisted; `collective_intelligence` remains a forbidden overclaim alias.
- Phase F/G are opt-in measurement/substrate layers. Research defaults stay unchanged unless a caller selects those presets.
- No intelligence, collective-intelligence, or chemistry-proved claims.

### Docs / tests — honest claim ceilings after Phase F+#9 and Phase G+#10

CodonTrace Genesis full-suite drift after those merges: tests expected strong
pilot claims that runtime correctly denies. ClaimGate is unchanged.

- Official default memory delayed-reward and capsule-usefulness pilots still
  emit records, but tests now expect `pilot_fixture_not_strong_memory_claim`
  / `no_positive_behavioral_utility` instead of fabricated strong claims.
- `RELEASE_EVIDENCE.md` lists example-generated official pilot JSON names
  without committing fake pilot payloads.
- Restored the legacy `World2D.resources` amount-only semantics note. License
  metadata tests match `AGPL-3.0-or-later`.

### Scientific gaps 2026 (opt-in measurement/engineering completeness)

Honest completeness pass for remaining scientific/engineering gaps after
PR #7+#8 (`1f408d9`). This does **not** claim intelligence, AGI, proved OEE,
Tokyo Type 1 passed, associative learning, collective intelligence, or
Avida replacement. Phase A–E default spec digest pins stay stable.
ClaimGate is unchanged in the strict direction.

#### Added

- Opt-in Empirical-style shadow/null phylogeny adapter
  (`build_empirical_systematics_shadow`) producing a real `shadow_digest` for
  Channon 2024 Tokyo Type 1 step_4. Default off. Python shuffled-parentage
  analog, not Empirical C++.
- `TokyoType1MeasurementCampaign` / `run_multi_seed_tokyo_measurement_campaign`
  (≥2 seeds, Bedau/MODES aggregation). Still forbids `tokyo_type1_passed`.
- Opt-in Logic-9 / NAND-style reaction→resource→merit/ATP coupling
  (`Logic9ReactionConfig`, `build_logic9_reaction_pack`). Semantic analog of
  Ofria & Wilke 2004 / avida.cfg 2.14.0 RESOURCE/LOGIC; BMC Evol Biol 2021
  resource×population×mutation axes recorded, not that paper replicated.
  Claim ceiling `runtime_observation`.
- Opt-in learning causal payoff protocol (`build_learning_causal_payoff_pack`):
  cue→action→ATP/task reward with ablation and multi-seed. `instinct_improved`
  stays ClaimGate-gated. Am Nat 2020 / PLOS One odometry / Clune–Lalejini–
  Frontiers 2021 instrumentation only.
- Opt-in collective deme payoff (`build_collective_deme_payoff_pack`):
  GermlineReplication-style replicate-on-mean-fitness plus contribution
  ledger (Goldsby messaging; GECCO 2008 germlines). `collective_intelligence`
  blocked.
- `run_channon_avida_modes_shadow_suite` pins `persistence_window_t` sweeps +
  MODES digest + Tokyo JSON. Type 1 remains unpassed.
- Opt-in `SexualRecombinationConfig.diploid_meiosis` (Avida `TWO_FOLD_COST_SEX`
  already placed one recombinant product). The first version halved genome
  length each generation; see the Unreleased bug fix.
- `docs/WHY_NOT_INTELLIGENCE_YET.md`: literature-vs-reality barrier map
  (Nature MI 2021 Miikkulainen & Forrest / Banzhaf computational-evolution
  agenda; Soros & Stanley Chromaria; Stanley open-endedness as a creative-
  intelligence component; Channon 2024 measurement ≠ pass; arXiv 2607.09560
  vocabulary+verifier gaps; JaxLife complementary ecology vs NN culture;
  Goldsby / GECCO 2008 / demes / Michod–Szathmáry major transitions). Does
  **not** claim CodonTrace Genesis is close to AGI.
- Phase F `run_collective_deme_payoff_campaign`: ≥2-seed deme ranking +
  division-of-labor *metrics* + contribution ledger + paired
  group-vs-individual contrast. Gap flags stay explicit
  (`heldout_partner_status=not_run`, `communication_ablation_status=not_run`,
  `multilevel_selection_experiment=scaffold_only`). Group fitness remains
  `runtime_observation`; `collective_intelligence` /
  `proved_collective_intelligence` blocked. Docs name the project
  **CodonTrace Genesis** (PyPI package remains `codontrace`).
- `examples/genesis_scientific_gaps_2026.py` prints blocked pass/intelligence
  claims.

#### Fixed

- `build_multi_generation_evidence_pack` raises `TypeError` on `None` / objects
  without `ticks` or `digest` instead of silent empty packs.
- `reproduction_mode=None` is documented and consistently coerced to asexual
  (never stored as `None`).

#### Claim policy

- Allowed: `runtime_observation`, `oee_measurement_only`,
  `tokyo_type1_measurement_only` (measurement steps / campaigns recorded).
- Blocked: `tokyo_type1_passed`, AGI, `avida_replacement`,
  `associative_learning_proved`, `collective_intelligence`,
  `open_ended_intelligence`, `realistic_chemistry_proved`,
  `wet_lab_equivalent` (unchanged / Phase G).
- JaxLife NN agents and ASAL CLIP remain docs-only comparators, not ports.

### Phase G — named materials / chemistry-effect substrate

CodonTrace Genesis adds an opt-in `MaterialsWorld` overlay so later experiments can bind real substance
tables. This is **not** an Earth chemistry simulator, KEGG/BiGG GEM solver,
molecular-dynamics engine, or wet-lab equivalent. Phase A–E default spec
digest pins stay stable.

#### Added

- `MaterialSpec` / `MaterialState` / `MaterialsConfig`: named materials with
  energy yield, toxicity, viscosity/diffusion, permeability, signaling potency,
  scarcity; optional `external_ontology_id` (ChEBI/KEGG/BiGG schema hook),
  `units`, and `effect_coefficients`. `biological_accuracy_claimed` is always
  false.
- World pools and optional spatial grids: consume / transform / excrete;
  simple stoichiometric CRN subset; chemostat inflow/outflow on named materials
  (Novick & Szilard 1950; Phase C `apply_chemostat_step`); diffusion/decay
  hooks (viscosity reduces diffusion).
- Organism–material coupling: eat/absorb → ATP + recorded merit coefficient;
  toxins → ATP drain / lethal threshold; catalysts enable reactions; membrane
  permeability (cellularity knob) gates uptake.
- `GenesisRuntimeProfile.materials_world()` and
  `life_loop_world(materials=...)`; digest-backed trajectory replay.
- Optional 2–3 material autocatalytic cycle demo (`A + B → 2A`) with spatial
  coexistence *measurement* (npj Complexity 2025 ACE cited as design note only).
- `MaterialBindingSchema` export for a future real-substance table bind. GEM
  and MD flags are hardcoded false.
- ClaimGate blocked aliases: `realistic_chemistry_proved`, `wet_lab_equivalent`,
  `kegg_solver_equivalent`, `bigg_gem_equivalent`,
  `molecular_dynamics_equivalent`, `earth_chemistry_simulator`,
  `biological_accuracy_proved`. Ceiling remains `runtime_observation`.
- `examples/genesis_materials_world.py`, `tests/test_genesis_phase_g_materials.py`,
  and `docs/PHASE_G_MATERIALS_LITERATURE.md`.
- ClaimGate keeps chemistry aliases blocked **and** `collective_intelligence`
  blocked.

### Fixed

- Sexual life-loop placement counters (`adjacent_or_displaced_births` / `same_cell_births`) now update from birth-time chamber placement records. Chamber offspring that selection later drops still count. This is a runtime observation fix, not an intelligence claim.
- `reproduction_mode` rejects unknown strings (`ValueError`) and non-string types (`TypeError`) instead of storing a raw `str`. Valid names such as `"sexual_crossover"` still coerce to `ReproductionMode`.
- `phase_e_substrate_world` capsule observation now aggregates last-seen write/read/substitution counters across the run (not only final survivors). Seed priors are unconstrained so matching cues produce measurable substitution under fixed seeds; capsules-off ablation still differs. Not associative-learning proof.
- `life_loop_world` capacity stays `max(pop, 8)` for the historical pop<8 presets (pinned Phase A–E spec/snapshot/tick digests unchanged). For `population >= 8`, capacity is `max(pop*2, 16)` and the world is widened so COPY_SELF is not immediately blocked at capacity or by packed adjacent cells.
- Summarize helpers (`summarize_life_loop_observation`, `summarize_phase_e_observation`, `summarize_dynamic_environment_observation`) raise `TypeError` on `None` / objects without `ticks` instead of returning silent zeros.

### Scientific authorities 2026 (measurement/docs completeness)

Honest completeness pass against world-authority digital-evolution and OEE
*measurement* literature after Phase A–E (`0.3.0b2`). This does **not** claim
intelligence, AGI, proved OEE, Tokyo Type 1 passed, or Avida replacement.
Phase A–E default spec digest pins stay stable.

#### Added

- `docs/SCIENTIFIC_AUTHORITIES_2026.md`: feature × Avida / MODES / Channon 2024 /
  JaxLife / Aevol matrix (landed / partial / deferred), live `avida.cfg` 2.14.0
  group map, eval-bugfix → authority mapping, and a PR honesty checklist.
- `TokyoType1MeasurementProtocol` (Channon 2024 measurement-step vocabulary:
  activity, novelty, shadow/normalization hooks). Claim ceiling
  `tokyo_type1_measurement_only` when Channon steps are recorded.
  `tokyo_type1_passed` is blocked by construction and ClaimGate. Multi-seed is
  required for any status above measurement_only and still does not pass Type 1.
- Pack-level cheap hook: `evaluate_tokyo_type1_measurement_claim(pack)` requests
  `tokyo_type1_measurement_only` and ClaimGate aliases it to `oee_measurement_only`
  unless `channon_2024_steps_recorded` is set. CLIP / ASAL OE (arXiv 2412.17799)
  is **not** implemented.
- Explicit `persistence_window_t` on the Phase D MODES persistence filter, plus
  coalescence-window semantics and recorded limitations
  (`no_empirical_systematics_shadow_run`).
- OntoAvida-style phenotype/transcriptome export fields: fitness, genome length,
  instruction-execution counts as a transcriptome *proxy* (not biology).
- `examples/genesis_tokyo_type1_measurement.py` prints blocked pass claims.

#### Claim policy

- Allowed: `tokyo_type1_measurement_only` (measurement steps recorded); pack-level
  Channon vocabulary without those steps aliases to `oee_measurement_only`.
- Blocked: `tokyo_type1_passed`, `tokyo_type1_proved`, `channon_2024_passed`,
  `tokyo_type1_oee_proved`, `avida_replacement`, AGI, open-ended intelligence
  (unchanged / stronger).
- JaxLife culture/tech accumulation, Aevol bioinformatics encoding parity, and
  ASAL / CLIP foundation-model OE search remain documented gaps, not ports.
- Capacity for `population >= 8` exceeds initial *N* in the Avida spirit of
  `BIRTH_METHOD` / `PREFER_EMPTY` (do not set `POPULATION_CAP` == current
  population). Capsule wiring requires a subsequent-action effect under a sensory
  cue, with ablation. Chamber offspring update placement counters like the
  asexual path.

## 0.3.0b2 — Science-gate hardening and Phase A–E substrates (2026-09-11)

Public beta identity for science-gate hardening plus the Phase A–E library surfaces that landed on `main` after `0.3.0b1`. Package version remains `0.3.0b2` (not bumped to b3). This is not an Avida replacement and does not prove OEE, instinct evolution, AGI, collective intelligence, evolved plasticity, or phenotypic plasticity.

### Release identity

- Kept package version `0.3.0b2` (`pyproject.toml`, `codontrace.__version__`, `CITATION.cff`).
- Aligned `RELEASE_LABEL` / `RELEASE_ARTIFACT_NAME` (and aliases), README / CLAIMS / RELEASE_EVIDENCE / BibTeX pins, and citation `date-released` with that same identity.

### Notes (claim policy)

- Phase A–C and Phase E are **opt-in substrates** (life-loop ecology; sexual recombination; dynamic/fluctuating environment; capsule/memory/role/deme). Research defaults stay unchanged unless a caller selects those presets.
- Phase D is an **opt-in measurement** layer (`MultiGenerationEvidencePack`). Metric deltas are runtime observations. `instinct_improved` is ClaimGate-gated; OEE stays `oee_measurement_only` unless existing research-grade thresholds are met.
- ClaimGate keeps `collective_intelligence`, `evolved_plasticity`, and `avida_replacement` blocked. Do not claim OEE proof, instinct/intelligence proof, or AGI.
- No loosening of scientific claims from the science-gate hardening below. GENESIS remains research-beta software.

### Phase E — capsule/memory/role/collective substrate

#### Added

- Opt-in `PhaseESubstrateConfig` (omitted from default serialization so Phase A–D presets and pinned digests stay stable).
- Organism-local / lineage capsule memory with **real** subsequent effects: action substitution, ATP bonus, and COPY_SELF task gating under a matching sensory cue (Am Nat 2020 / odometry mapping). Ablation with capsules disabled yields a different replay digest.
- Role / differentiation tags (`soma` / `germline` / `messenger`) that can gate reproduction or messaging (Avida GermlineReplication / GECCO 2008 analog).
- Deme/group containers, Goldsby-style messaging buffer (`send_message`, `retrieve_message`, `broadcast_message`, `block_propagation`), and a minimal mean-fitness deme-replication trigger with recorded events (`DEMES_*` analog).
- `PlasticityProtocolSpec` plus `read_environment_cue()` over Phase C regimes/local patches, including the Ghalambor/Clune four-condition experimental-design checklist (not evolved-plasticity proof).
- OntoAvida-inspired `PhenotypeTranscriptomeEvidence` export and `AvidaParityProtocolSpec` head-to-head recipe (software capability only).
- `GenesisRuntimeProfile.phase_e_substrate_world()`, `build_phase_e_evidence_pack`, `examples/genesis_phase_e_substrate.py`, `tests/test_genesis_phase_e_substrate.py`, and `docs/PHASE_E_LITERATURE.md`.
- ClaimGate blocked aliases for `proved_collective_intelligence`, `evolved_plasticity`, `avida_replacement`, and `associative_learning_proved`. Ceiling remains `runtime_observation`.

#### Notes

Phase E is an opt-in **substrate**. Default life-loop, sexual, dynamic-environment, and Phase D measurement APIs keep their pinned digests. Phase D MODES/Bedau packs can observe Phase E when it is enabled because action/ATP/birth records actually change. This is not proof of learning, collective intelligence, evolved plasticity, OEE, or Avida-replacement status.

### Phase D — multi-generation instinct/behavior evidence

#### Added

- First-class `MultiGenerationEvidencePack` (JSON + digest) measuring multi-generation fitness, survival, births, ATP, and resource intake from existing life-loop records.
- Descriptive instinct/behavior trajectories (genome→action phenotype summaries) plus same-seed ancestor vs descendant cohort comparison and optional mutation-off ablation/control hooks.
- Persistence-filtered MODES-inspired axes (change, novelty, complexity, ecological potential; Dolson et al. 2019) and Bedau-style novelty/diversity/activity surfaces as library objects.
- ClaimGate labels `runtime_observation` / `instinct_improved` (downgrades without multi-seed + ablation) and blocked `open_ended_intelligence` / instinct-evolution-proved aliases. OEE remains `oee_measurement_only` unless existing research-grade thresholds are met.
- `examples/genesis_multi_generation_evidence.py`, `tests/test_genesis_phase_d_multigen_evidence.py`, and `docs/PHASE_D_LITERATURE.md`.

#### Notes

Phase D is an opt-in **measurement** layer. Phase A/B/C default presets, research defaults, and pinned spec/run digests stay stable (`phase_d_instinct_claim_metrics` metadata remains `hooks_only_not_implemented` on those specs). Metric deltas are runtime observations. This is not proof of OEE, AGI, collective intelligence, or instinct evolution, and not an Avida replacement.

### Phase C — dynamic / fluctuating environment

#### Added

- Opt-in `EnvironmentConfig` / `EnvironmentSchedule` / `ResourceSpec` (omitted from default serialization so asexual and sexual research digests stay stable).
- Avida `RESOURCE` chemostat parity: per-resource `initial`, `inflow` per tick, `outflow` fraction of unused resource (Ofria & Wilke 2004; Cooper/Ofria ~1% outflow).
- Periodic / seasonal schedules (Avida-ED periodic; period < 1 is non-periodic) and seeded regime-switch ticks.
- Two selectable fluctuating regimes (high-food vs low-food, or two niche reward maps) as a substrate for later plasticity studies — not a claim that plasticity evolved.
- Spatial options: global pool, local patches, or both, with deterministic von Neumann diffusion/decay hooks aligned with ElementGrid neighbor geometry.
- Digest-backed `EnvironmentState`, per-tick `EnvironmentSnapshot`, `EnvironmentEvent` log, and `WorldEvent` records (`environment_inflow` / `outflow` / `regime_switch` / `periodic_toggle` / `hazard_changed`).
- `EnvironmentSchedule` object API plus `verify_environment_trajectory_replay()` for env trajectory digests.
- `GenesisRuntimeProfile.dynamic_environment_world()` and `life_loop_world(environment=...)`; organisms still eat/starve/reproduce while food availability follows the schedule.
- `tests/test_genesis_phase_c_dynamic_environment.py` and `examples/genesis_dynamic_environment.py`.

#### Deferred

- Evolved phenotypic plasticity measurement (environment substrate only).
- Avida reaction/task-resource coupling (logic tasks as metabolic reactions).

#### Notes

Phase C is a time-varying environment *substrate*, not an Avida replacement and not a claim of evolved plasticity or intelligence. Claim language stays software capability / runtime observation only. Grounded in Ofria & Wilke 2004, Cooper/Ofria limited-resource ecosystems, Avida-ED resource modes, and Avida fluctuating-environment / plasticity literature used only as experimental design context.

### Phase B — sexual recombination substrate

#### Added

- Optional `ReproductionMode.SEXUAL_CROSSOVER` on `ReproductionConfig` (omitted from default serialization so asexual research digests stay stable).
- `SexualRecombinationConfig` mirroring Avida `avida.cfg` `RECOMBINATION_GROUP`: `recombination_prob`, `same_length_only`, `two_fold_cost_sex`, `max_birth_wait_ticks`, `chamber_capacity`, timeout policy, plus stubs for mating types / lekking.
- Birth-chamber pairing queue (`BirthChamberState` / `IncipientOffspring`) with capacity and wait-timeout (`fail` or `asexual_fallback`). Empty chambers are omitted from population snapshots so asexual digests stay stable.
- Avida-style positional continuous corresponding segment exchange (`apply_positional_segment_exchange`, `recombine_positional_segment_pair`) with a dedicated deterministic RNG fork for chamber pairing (`genesis/population/birth_chamber`) and crossover breakpoints (`recombination/<slot>/<slot>`).
- Dual recombinant products by default; `two_fold_cost_sex` places only one. Mutation still runs after recombination.
- Two-parent lineage / birth / child-genome fields (`second_parent_id`, `parent_ids`) that appear only on sexual births.
- Direct `reproduce(..., mate=...)` remains a one-child library API; population sexual mode uses the chamber.
- `GenesisRuntimeProfile.life_loop_world(reproduction_mode=...)` opt-in; default life-loop remains asexual COPY_SELF → mutate → child.
- Sexual path reuses Phase A AliveGate, ATP, capacity, and placement gates.
- `tests/test_genesis_phase_b_sexual_recombination.py` and `examples/genesis_sexual_recombination.py`.

#### Deferred

- Diploid meiosis / selfing (Aevol Eukaryote) as Phase B.1.
- Full `MATING_TYPES` / `LEKKING` (config stubs only).
- Modular random-region swap when `CONT_REC_REGS=0` (Phase B ships continuous corresponding regions).

#### Notes

Phase B is a recombination *substrate*, not an Avida replacement and not a claim of sexual selection or intelligence. Claim language stays software capability / runtime observation only. Grounded in Misevic, Ofria, Lenski 2006 Proc B and `devosoft/avida` `avida.cfg` `RECOMBINATION_GROUP`.

### Phase A — Darwinian life-loop

#### Added

- `GenesisRuntimeProfile.life_loop_world()`: explicit ecology / life-loop preset with limited depletable food, partial deterministic respawn, basal metabolism, starvation death records, adjacent offspring placement, AliveGate + ATP reproduction gates, fitness-proportional capacity selection, and asexual parent→mutate→child inheritance.
- Opt-in `MetabolicConfig` basal ATP drain (default off so existing research presets/digests stay stable).
- `DeathMonitoringConfig` starvation floor + consecutive-tick threshold with explicit `starvation` removal reason (omitted from default config serialization).
- `OffspringPlacementPolicy.REPLACE_OCCUPIED`: optional Avida-like overwrite-neighbor policy; not the research or life-loop default.
- `LifeLoopObservation` / `summarize_life_loop_observation()`: Phase D hook for runtime counts only, including eater/waiter births, starvation deaths, and remaining resource cells (not instinct/intelligence claims).
- `examples/genesis_life_loop.py` and `tests/test_genesis_phase_a_life_loop.py` for the eat → survive → reproduce loop, depletable resources, spatial capacity, differential reproductive success, and fixed-seed replay digest stability.
- Restored `codontrace.genesis.engine` as a re-export of the core engine implementation so the public Genesis import path works.

#### Notes

Phase A is literature-complete as a Darwinian life-loop *substrate* (Avida limited resources + energy-budget ALife). It is not an Avida replacement. Phase B (sexual crossover) and Phase C (fluctuating/seasonal environments) are opt-in substrates. Phase D (multi-generation evidence metrics) is an opt-in post-hoc measurement API that does not change these presets. Research defaults such as `ReproductionConfig.offspring_placement=SAME_CELL` and `ResourceConfig.density=0` are unchanged unless a caller selects the life-loop or dynamic-environment preset. Claim language remains software capability / runtime observation only.

### Scientific evidence-gate hardening (capsule / memory / generalization)

#### Added

- `codontrace.genesis.capsule_utility`: pure outcome-based capsule utility evaluator (`capsule_outcome_utility_v2`). Utility is measured selection-fitness delta only; synthetic fixed rewards (e.g. `task_delta = 1.0`) are forbidden. `claim_eligible` requires adoption + measured positive delta + trusted source status (`measured` / `last_known`).
- `codontrace.genesis.memory_evidence`: pure delayed-reward evidence classifier. Write→later reward without read is `temporal_correlation` only. Causal claim requires read-linked evidence plus ablation `control_digest`.
- Science unit tests:
  - `tests/test_capsule_utility_science.py`
  - `tests/test_memory_delayed_evidence_science.py`
  - `tests/test_generalization_protocol_science.py`

#### Changed

- `engine.capsule_utility_records` now delegates to the pure evaluator (single source of truth).
- `engine.memory_use_records` classifies delayed-reward chains via the evidence ladder (`observed_write` → `temporal_correlation` → `read_linked` → `causal_support`).
- `engine.generalization_records` no longer emits first/last-tick digest proxies. Without a real heldout protocol, status is `protocol_not_run` with digests `not_run:*` and `claim_eligible=False`.
- `SignalActionLink` / `MemoryUseEvidence` schema → v2 evidence fields (`evidence_status`, `causal_status`, `control_digest`, `claim_eligible`).
- `GeneralizationResult` schema → v2 with hard gate against `protocol_not_run` and identical train/heldout digests.

#### Claim policy

No loosening of scientific claims. Changes tighten evidence surfaces so ClaimGate cannot treat correlation or synthetic rewards as causal success. GENESIS remains research-beta software; it does not claim AGI, consciousness, proven collective intelligence, or peer-reviewed superiority.

## 0.3.0b1 — Studio-readiness beta release

### Changed

- Promoted current package identity from `0.3.0a2` alpha to `0.3.0b1` beta.
- Updated package metadata, runtime `codontrace.__version__`, citation metadata, release evidence, README install pins, and current release artifact identity.
- Kept historical `added_in`/compatibility provenance fields intact where they describe APIs introduced during the alpha line.

### Added

- Added `docs/STUDIO_PHASE1_EXECUTION_SPEC.html` as the repo-ready Phase 1 Studio execution handoff.
- Added `docs/STUDIO_BOUNDARY.md` to lock the library/UI boundary before Studio work begins.
- Added `docs/PERFORMANCE_PHASE1.md` as a safe profiling and optimization plan for live execution without changing scientific semantics.

### Notes

This beta promotion does not make CodonTrace Genesis a UI product and does not loosen the claim boundary. The core remains a dependency-free research library; Studio/API/Desktop work belongs in a separate consumer repository.

## 0.3.0a2 — AGPL metadata correction alpha release

### Changed

- Updated release identity from `0.3.0a1` to `0.3.0a2`.
- Updated package, citation, and runtime version metadata for the AGPL public alpha line.
- Removed deprecated license classifier from `pyproject.toml` to comply with modern Python packaging license-expression behavior.
- Kept `AGPL-3.0-or-later` as the package license expression.

### Notes

This release is a metadata/legal-packaging correction release. It does not change the scientific claim boundary: CodonTrace Genesis remains alpha research software and does not claim final peer-reviewed benchmark results, AGI, consciousness, or proven collective intelligence.

## 0.3.0a1 — Alpha research release

This release prepares CodonTrace Genesis for public alpha distribution as a deterministic research-software library.

### Added

- Causal mechanism surfaces for capsule ablation, capsule outcome windows, signal-memory-action links, skill-compression ablation, and child-outcome audits.
- Role, territory, collective-task, role-ablation, heldout-partner, multi-agent contribution, source-reputation, counterfactual-replay, and extended OEE schema surfaces.
- Runtime-wiring manifest digests for the new causal mechanism policies.
- Integration audit helpers for public API, replay-policy coverage, evidence consistency, package hygiene, and reference hygiene.
- CI and PyPI Trusted Publishing workflow templates.

### Changed

- Release identity is aligned to `0.3.0a1`.
- Public documentation was rewritten for release-facing clarity and claim control.

### Claim policy

This is an alpha research-software release. It exposes deterministic primitives and evidence structures; it does not claim AGI, consciousness, artificial life, benchmark superiority, causal certainty, or autonomous open-ended discovery.
