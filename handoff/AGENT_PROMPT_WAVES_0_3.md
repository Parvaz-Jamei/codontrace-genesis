# CodonTrace Genesis — agent execution order (Wave 0 fixes → Wave 1 exact method → Waves 2 and 3)

Date: 2026-09-11 · repo: https://github.com/Parvaz-Jamei/codontrace-genesis · main: `9583e08` (PR #19 merged) · identity on main: `0.3.0b4.dev0` · PyPI: `0.3.0b3`

This file is a self-contained prompt for the agent. Give the agent everything below the line.

---

## PROMPT — give the agent from here

You are working on the CodonTrace Genesis repo (package `codontrace`). The product name is always "CodonTrace Genesis". Do the work with a Cloud Agent on GitHub; use a local clone only when a test requires it. Standing rules: minimum tool calls, no Drive, no tag/PyPI publish, no Phase M+, ClaimGate is never loosened, the Phase A–E pins do not break (`life_loop_world(seed=7, tick_count=12, population=6)` spec `7d199ae5…7aac` / snapshot `76a5e62c…f43a`), and claims of intelligence / collective_intelligence / AGI / Tokyo Type 1 passed / Avida replacement are forbidden. Each wave = one separate PR, squash-merge, and a short report. Before each scientific wave, at most 2 targeted searches (not ten).

The order is locked: Wave 0 → Wave 1 → Wave 2 → Wave 3. Do not start the next wave until the previous wave's Done box is checked.

### Wave 0 — fix the defects that were found (PR: `fix(genesis): audit fixes after #19`)

The defects below were confirmed by reading main @ `9583e08`; close each one in its own commit:

#### A. Package hygiene

- `src/codontrace/genesis/engine_FULL_RESTORE_0.3.0b2.py` (162KB) is a dead backup that gets into the wheel. Delete it. First grep to be sure no import or test refers to it. In CI (`ci.yml` step "Reject probe leftovers") also reject the patterns `*_FULL_RESTORE*`, `*_backup*`, `*.orig`.
- The `CLAIMS.md` header says `Version target: 0.3.0b3` / `Package: codontrace==0.3.0b3`. Add one line: "Development identity on main: `0.3.0b4.dev0` (unreleased; contains Phases H–L + HARD_EXPERIMENT_01). Published PyPI tip: `0.3.0b3` (Phases A–G)." Do not touch the PyPI version.
- `docs/CLAIM_LADDER.md` says "…multi-agent intelligence library" and "Phase 2 candidate". That is incompatible with ClaimGate discipline. Remove the word intelligence and mark the document "superseded — see CLAIMS.md §5".
- Three incompatible ladders exist: `CLAIMS.md` §5 (levels 0–5), `claim_gate.py::_CLAIM_LADDER_LEVELS` (9 levels: `metadata_only` … `claim_ready_research_alpha`), and `docs/SCIENTIFIC_CLAIM_LADDER.md` + `docs/PHASE2_SCIENTIFIC_EVIDENCE_LADDER.md`. In Wave 0 write only a mapping table: `docs/CLAIM_LADDER_MAP.md` (9 internal levels → public 0–5). The code is unified in Wave 2.
- CI: a new `lint-type` job on Ubuntu/3.12 with `ruff check src tests` and `mypy --strict src`; start with `continue-on-error: true`. If it is green, make it blocking in the same PR; if it is red, list the errors in `BACKLOG.md` and do not make it blocking.

#### B. Statistical bugs in HARD_EXPERIMENT_01 (must be fixed before any reported number)

- `statistical_protocol.py::_pooled_std` takes the standard deviation of the concatenation of the two groups (so it also includes between-group variance). That is not Cohen's d, and it is wrong for a paired design. Fix: (a) a new function `paired_effect_size(deltas)` → \(d_z = \bar{\Delta} / s_{\Delta}\) with ddof=1; (b) turn `_pooled_std` into the real pooled SD \(\sqrt{((n_1-1)s_1^2+(n_2-1)s_2^2)/(n_1+n_2-2)}\). Update tests that depend on the old number honestly (these are not the A–E engine digests).
- `hard_experiment_01.py::_mean_last_tick_fitness` silently returns `0.0` when the tick/generation is missing → bias toward zero. It must return `None`, the (seed) pair must be dropped from the paired analysis, and `HardExperiment01ArmRecord` must record `outcome_missing: bool` and the campaign must record `missing_outcomes_per_arm`.
- `_capsule_counts` takes "emissions" as `max(sources, utilities, transfers)` — an ambiguous proxy. Record the three counters separately.
- Replay checks only seed 11 × treatment. Every 3 (later 4) arms must be replayed for `seeds[0]` and `seeds[-1]`, and all of them must match.
- n=12 is called the "research default" in the doc, but the repo's own `StatisticalTestPolicy.tier_for_n(12)` is `exploratory_only`. Fix the label: 12 = smoke/exploratory; research = 30 (`min_research_grade_n`).
- `docs/HARD_EXPERIMENT_01.md` has no numbers. Until Wave 1 results exist, add an explicit section "Results: not yet recorded".
- `StatisticalTestPolicy` claims `ci_method="bca_bootstrap"` and `test_name="paired_permutation"`, and `PairedComparisonResult` requires a CI, but no implementation exists and HARD_EXPERIMENT_01 uses `estimate_effect_size_lite`. In Wave 0 only add the dependency-free implementation (used in Wave 1): `exact_sign_flip_permutation_p(deltas)` (for n ≤ 20 a full enumeration of \(2^n\); above that, Monte Carlo with 20000 draws and a fixed seed), `bootstrap_ci_paired(deltas, method="bca"|"percentile", resamples=10000, seed=…)`, and `holm_correction(p_values)`. Unit tests with known values.

**Wave 0 Done:** dead file deleted; CI green; ruff/mypy job added; ladder map written; statistical functions correct plus tests; A–E pins untouched; version still `0.3.0b4.dev0`.

### Wave 1 — the exact HARD_EXPERIMENT_01 method (PR: `feat(genesis): HARD_EXPERIMENT_01 preregistered causal design + results`)

This is the "method that has to be exact". Basis: Okasha & Otsuka 2020 (Price/Cov without an explicit causal model is not causation → write the DAG and say which edge each arm cuts), Goldsby et al. PNAS 2012 (a cost gradient of 0/25/50 plus an isolation test; that means dose-response and a negative control, not only on/off), Pineau et al. JMLR 2021 (checklist: seeds, error bars, compute, full config). Two short searches to confirm these three references are enough.

1. **Preregistration before the run.** Commit `docs/HARD_EXPERIMENT_01_PREREG.md` in a separate commit, before any number; record its digest in the campaign payload under the key `prereg_digest`. Contents: the question; a directional H1 (`source_bias_on` > `source_bias_off` on terminal mean fitness); H0; the primary outcome (terminal mean fitness); secondary outcomes (births, extinction/missing rate, adoption count); the arms; the seed list; n; ticks/pop; the analysis plan; the decision rule; the claim ceiling for each result pattern.

2. **Experiment design (4 arms + dose-response).**

| Arm | Role | Intervention (do-operator) |
|---|---|---|
| `source_bias_on` | treatment | `min_source_fitness=2.0`, FITNESS_WEIGHTED |
| `source_bias_off` | mechanism ablation | `min_source_fitness=0.0`, THRESHOLD |
| `capsules_off` | channel off | `CapsuleTransferConfig.enabled=False` |
| `capsules_shuffled` (new) | negative control | channel on, content shuffled with a CapsuleShuffleMode other than OFF (the same thing `swarm_coordination_candidate` asks for under `shuffled_agent_control`) |

Why shuffled is required: only this control separates "the effect of information content" from "the effect of the mere existence of the channel/traffic/cost". Without it, on vs capsules_off changes two things at once.

Dose-response: `min_source_fitness ∈ {0.0, 1.0, 2.0, 4.0}` with FITNESS_WEIGHTED (the 0.0 and 2.0 arms are shared with the table above). Monotone-trend test: Spearman on the per-seed mean, or a permutation trend with a fixed seed.

An explicit DAG in the doc: `min_source_fitness` gate → which capsule is adopted → action choice → ATP → terminal fitness. For each arm, write which edge is cut or manipulated. No Price/Cov sentence without a reference to this DAG.

3. **Scale.** Two profiles: smoke = as it is now (12 seeds, 6 ticks, pop 4; it stays in CI) and research = 30 seeds (`min_research_grade_n`), 40 ticks, pop 16 (the same baseline CLAIMS.md §9 recommends). First time one arm × one seed; if the whole research campaign (30 × 6 arms) would take more than ~20 minutes on CI, do not run it in CI; run it outside CI with an example script and commit the output, with its digest, in `docs/hard_experiment_01/results_v1.json`; CI only checks that file's digest by recomputing it on smoke.

4. **Statistics (exactly these).** For every paired comparison: \(d_z\) + BCa bootstrap 95% CI (10000) + p from an exact sign-flip permutation; Holm on the three primary comparisons (on vs off, on vs capsules_off, on vs shuffled); use `PairedComparisonResult` and set `claim_downgraded` when the CI includes zero; put `MultipleComparisonAudit(metric_count=3)` in the payload. Seeds with no outcome are dropped and counted (not zeroed).

5. **Replay.** Every arm for `seeds[0]` and `seeds[-1]`; the spec+result digest must match; a campaign is not built without a match (keep the current behavior).

6. **Decision rule (preregistered, no exceptions).**
   - If the CI for on vs off and for on vs shuffled excludes zero, shuffled ≈ capsules_off (CI includes zero), and the dose trend is monotone and in the same direction → ask ClaimGate for the label `intervention_supported` with every flag it requires (`intervention_result_artifact`, `intervention_result_digest`, `baseline_digest`, `treatment_digest`, `intervention_protocol_digest`, `effect_size`, `paired_seed_protocol_digest`, `claim_gate_decision_digest`). If it is allowed, the ceiling = `intervention_supported` (= level 3 "Mechanism support" in CLAIMS.md). Do not invent a new label.
   - Otherwise the ceiling stays `runtime_observation`, and a null/small result is recorded with the same honesty. A null is a valid finding.
   - Never `collective_intelligence*`.

7. **Output.** In `docs/HARD_EXPERIMENT_01.md`, a Results section: a table (arm, n, mean, sd, \(d_z\), CI95, p_holm), a dose table, the extinction rate of each arm, replay status, the final ClaimGate ceiling, Limitations (life_loop overlay ≠ Avida ISA; terminal fitness ≠ instinct; …). Update CLAIMS.md §4/§6 only to the level ClaimGate actually granted.

**Wave 1 Done:** the prereg commit is ahead of the results; 4 arms + dose; 30-seed research with CI/permutation/Holm; replay of 2 seeds × every arm; numbers in the doc; ClaimGate ceiling documented; A–E pins untouched.

### Wave 2 — ClaimGate as an independent auditor (PR: `feat(claimgate): simulator-agnostic evidence auditor`)

This is the product's differentiator. Make the input general; do not reduce the strictness.

- A separate subpackage: `src/codontrace/claimgate/` with zero imports from `codontrace.genesis.engine/population/…` (add an AST rule in `tools/check_core_boundary.py`). It may depend only on `claim_gate.py`, `statistical_protocol.py`, and `canonical.py`; if needed, move those three into `claimgate/` and re-export them from the old location.
- One ladder: public names = CLAIMS.md §5 (0–5). The 9 internal levels of `_CLAIM_LADDER_LEVELS` are mapped according to `docs/CLAIM_LADDER_MAP.md` (Wave 0); `StrongClaimLadderResult` gains a field `public_level: int`. The three old ladder documents → one short `docs/CLAIM_LADDER.md` that points at CLAIMS.md.
- Input schema `claimgate_bundle_v1` (JSON): `software{name,version,commit}`, `seeds[]`, `config_digest`, `preregistration_digest?`, `arms[{name, role∈{treatment,mechanism_ablation,channel_off,negative_control,dose}, n}]`, `outcomes[{metric, values_by_arm{arm:[per-seed]}}]`, `comparisons[{a,b,effect_size,ci_low,ci_high,p,test,correction}]`, `replay{verified, digests[]}`, `artifacts[{path,sha256}]`, `limitations[]`.
- Auditor: `audit_bundle(bundle) -> ClaimAuditReport{achieved_level 0–5, missing_for_next[], warnings[], digest}`, deterministic, rules = CLAIMS.md §5 + the 12 rules of §8. Level 4 is not allowed without a CI and ≥16 seeds; level 5 is not allowed without an archived artifact/DOI. Forbidden aliases stay as they are.
- Adapters: `adapters/codontrace.py` complete (from HardExperiment01Campaign → bundle); `adapters/avida.py` a skeleton: Avida `.dat` files (`average.dat`, `tasks.dat`, `time.dat`) are whitespace-separated text with a comment header `#  N: column name`; each run directory = one seed; the user supplies the arm mapping; `adapters/mabe2.py` a skeleton: CSV output of DataFile.ADD_COLUMN. A small synthetic fixture for each in `tests/fixtures/`. Do not claim full Avida/MABE support.
- CLI: `python -m codontrace.claimgate audit bundle.json` → level + missing. Example: `examples/claimgate_audit_hard_experiment_01.py`. A one-page doc `docs/CLAIMGATE_STANDALONE.md`.

**Wave 2 Done:** an independent auditor + three adapters (one complete, two skeletons) + tests + CLI + doc; boundary check green; HARD_EXPERIMENT_01 receives from the auditor exactly the level Wave 1 recorded.

### Wave 3 — methodology-protocol draft (PR: `docs(protocol): claim ladder protocol v0.1`)

Only after Wave 2 is Done. One file: `docs/protocol/CLAIM_LADDER_PROTOCOL_v0.1.md` (~6 pages), working title "A Claim Ladder for Computational Evolution / ALife Experiments". Structure: (1) motivation: the reproducibility crisis (Pineau 2021), ODD for ABMs (Grimm et al.), ASME V&V 40 context-of-use; (2) levels 0–5 with the required evidence and the anti-patterns (event count ≠ outcome; Cov ≠ causation); (3) a classification of interventions: mechanism ablation, channel-off, shuffled/negative control, dose-response, heldout; (4) statistical floor: paired seeds, effect size + CI, permutation, correction, the n tier; (5) the replay/digest requirement; (6) a worked example = HARD_EXPERIMENT_01 at the same level the auditor gave; (7) relation to MODES and Channon 2024: those are measurement procedures, this is claim grading — a complement, not a replacement; (8) limitations; (9) a Yes/No/NA checklist appendix in the Pineau style. Target: an ALIFE workshop / late-breaking abstract. No claim of replacing PRISMA/CONSORT.

**Wave 3 Done:** the protocol file + checklist; a link from the README (one line); no new code.

### Reporting

After each wave: 3–5 lines covering what merged (SHA), the current ClaimGate ceiling, the key numbers, and any blocker. Do not ask "good?" between waves; ask only if there is a real blocker (merge approval, a scale decision, an environment-red CI).

---

## ADDENDUM (2026-09-12) — Wave 1c: assay validity before Wave 3

Cause: the v2 results (PR #23) are exactly the same in all 4 arms (mean fitness 0.164375, adoptions 169/169/0/169, dz 0.0, CI [0,0]). This is not an "interpretable null"; the manipulation was not realized. With 30 seeds × 40 ticks, bit-for-bit equality across arms means the intervention changed no intermediate variable in the DAG.

- **Mandatory manipulation check (before interpreting the outcome).** For every seed, record and compare: (a) the set of digests of capsules adopted in on ≠ off; (b) adopted content in shuffled ≠ on; (c) capsules_off adoptions = 0; (d) the `rejected_by_source_fitness` counter in on > 0. If (a) or (b) or (d) fails → `assay_failed: manipulation_not_realized`. If the outcome is exactly equal across arms in ≥ 90% of seeds → warning `arms_bitwise_identical`.
- **The gate is bypassed.** `accept_provisional_source_fitness=True` in practice neutralizes `min_source_fitness=2.0` (adoptions on = off = 169). Set it False in the treatment. An absolute threshold of 2.0 is meaningless against fitness ~0.16; preregister the threshold as a quantile (for example, the median source fitness in the same tick).
- **Is adoption connected to behavior at all?** In the `life_loop_world` overlay, check whether the content of an adopted capsule changes action choice/ATP or is only recorded. If it is inert, the edge content → action does not exist on this substrate and the question is not answerable on this substrate. Move to `GenesisRuntimeProfile.phase_e_substrate_world()` (per CLAIMS.md, capsule slots in Phase E "change subsequent action choice, ATP, or task eligibility"). Record this substrate change as an amendment, not in silence.
- **Reproduction was removed.** The v2 genome (EAT, EMIT, WAIT / EAT, WAIT, WAIT) has no COPY → births = 0 → "next-generation fitness" is undefined and disagrees with the prereg (which said next-generation). births > 0 is a validity condition and must be reported in the table.
- **Formal amendment.** Every change relative to `HARD_EXPERIMENT_01_PREREG.md` (v2 calibration, substrate, threshold, genome) goes in `docs/HARD_EXPERIMENT_01_PREREG_AMENDMENT_01.md` with its own digest; the campaign records both `prereg_digest` and `amendment_digest`. Do not reuse the old prereg digest with a changed design.
- **Separate calibration seeds from analysis seeds.** Survival calibration (ATP, food, basal, …) runs only on pilot seeds 1000–1009; analysis seeds (11–40) are not run until the config is locked (garden of forking paths).
- **Positive control.** An `oracle_capsule` arm whose capsule payload directly carries a fitness increase; if this arm also gives dz = 0, the assay is dead and no null is interpretable. Its result goes in the table but does not enter the three primary contrasts.
- **Auditor (claimgate) — assay-validity rule before level 2:** `manipulation_check_passed`, `positive_control_detected` (or a documented reason), outcome variance > 0 in every arm, births > 0 when the claim is about the next generation. Without these, the ceiling = level 1 with the label `assay_invalid`, not an "interpretable null". Correct the text of PR #24 and CLAIMS.md §4.4 to this.
- Wave 3 only after Wave 1c (either a real effect, or a null with a passed manipulation check and a positive positive-control). The protocol's worked example should be this story: "how the ladder caught an invalid null".

---

## ADDENDUM 2 (2026-09-12) — engine upgrade so that it "can answer" (HARD_EXPERIMENT_02)

Diagnosis: v2 came out zero because capsules have no selective value: there is no task that cannot be solved without someone else's information, there is no kinship/group structure that rewards signal honesty, and adoption is not wired to action. The literature says exactly under which conditions communication and DoL evolve; add those conditions to the engine as experimental knobs (not as defaults). Everything default-off, A–E pins untouched, no new Phase letter; all of it lives in `codontrace.genesis.hard_experiment_02` plus mechanism modules.

### Code template (mandatory for every new mechanism)

`XConfig` = `@dataclass(frozen=True, slots=True)` with `enabled: bool = False`, validation in `__post_init__` with `ConfigurationError`, `to_dict()`, `digest()` from `canonical_digest`; one digest-backed `XRecord` per event; one explicit ablation knob mapped to a do-operator in the DAG; a test "A–E pins unchanged with X disabled"; a test "X enabled changes at least one runtime record" (the unit manipulation check); `tools/check_core_boundary.py` green; no new dependency in `dependencies = []`.

### E1 — information must have selective value: a "food location" task (priority 1)

References: Floreano, Mitri, Magnenat, Keller, Curr Biol 17(6):514–519 (2007), doi:10.1016/j.cub.2007.01.058 — robots signal "food location"; communication evolves only when it has value. Knoester, McKinley, Ofria, GECCO 2008, doi:10.1145/1389095.1389130 — tasks that are unsolvable without message exchange (network construction / data distribution). Implementation: `FoodPatchSignalConfig(enabled, patch_spawn_period_ticks, patch_lifetime_ticks, visibility_radius, patch_atp)`: a food patch appears in a random cell (deterministic RNG) and is visible only out to `visibility_radius`; the capsule payload = the patch coordinates; a new action `MOVE_TOWARD_CAPSULE_TARGET` (requires MOVE in the ISA — if it is missing, add MOVE first, with an ATP cost). `FoodPatchSignalRecord(tick, emitter_id, receiver_id, payload_digest, target_true, moved, ate_at_target)`. Natural manipulation check: `payload_informativeness = I(payload; true_patch_location)` (mutual information) — in capsules_shuffled it must be ≈ 0; in treatment it must be > 0. This is the intermediate DAG variable that v2 did not have.

### E2 — kinship × level of selection, a 2×2 design with a pattern prediction (priority 1, concurrent with E1)

References: Floreano 2007 (same paper): honest communication only under (colony-level selection) or (high relatedness); under (individual selection × unrelated) a deceptive signal evolves. Knoester 2008: a digital germline increases the evolvability of cooperation. MLS1/MLS2: Damuth & Heisler 1988 Biol Philos 3:407–430; Okasha 2006 Evolution and the Levels of Selection (OUP). Pattern-prediction method: Grimm et al. 2005 Science 310:987–991 (pattern-oriented modelling). Implementation: `DemeSelectionConfig(enabled, level: INDIVIDUAL|GERMLINE_GROUP, founder_relatedness: CLONAL|MIXED, replication_trigger: MEAN_FITNESS|TASK_COUNT, deme_size, deme_count)` on the existing `collective_deme`; in GERMLINE_GROUP the whole deme replicates from the germline (the Avida GermlineReplication pattern the repo already has). `DemeReplicationRecord`. Preregistered prediction (a pattern, not a single contrast):

| Cell | payload_informativeness | group yield vs shuffled |
|---|---|---|
| GERMLINE × CLONAL | high | ↑ (main effect) |
| GERMLINE × MIXED | medium | ↑ weak |
| INDIVIDUAL × CLONAL | medium (kin) | ↑ weak |
| INDIVIDUAL × MIXED | ≈ 0 or negative (deception: payload anti-correlated with the patch) | ≈ 0 |

If the pattern appears in this order, the evidence is much stronger than a single dz (several independent predictions can fail). Analysis: interaction in a two-factor paired permutation + Holm; each of the 4 cells with the 4 HE01 arms (on/off/channel-off/shuffled) = 16 arms × 30 seeds — time it first with a pilot; if necessary drop the `source_bias_off` arm (the HE02 question is not about source-bias).

### E3 — task-switching cost + a correct DoL metric (HARD_EXPERIMENT_03, after HE02)

References: Goldsby, Dornhaus, Kerr, Ofria, PNAS 109(34):13686–13691 (2012), doi:10.1073/pnas.1202233109 — a cost gradient of 0/25/50 cycles → DoL; an isolation test (specialists cannot do it alone). Metric: Gorelick, Bertram, Killeen, Fewell, Am Nat 164:677–682 (2004), doi:10.1086/424968 — DoL = normalized mutual information: \(D_{task} = I(X;Y)/H(Y)\), \(D_{indiv} = I(X;Y)/H(X)\), \(D_{sym} = I/[H(X)H(Y)]\) on the individual×task matrix. Implementation: two resources A/B with actions EAT_A/EAT_B; `TaskSwitchCostConfig(enabled, switch_cost_atp ∈ {0, moderate, high})`; `codontrace.genesis.metrics.division_of_labor.gorelick_nmi(matrix)`; IsolationAssay: run evolved genotypes alone in a single-individual environment and report the performance drop (this is the "isolation drop" that the roadmap uses as the collective-work criterion). Keep any current DoL metric that is not NMI, labeled legacy.

### E4 — Ecological scaffolding: patch + periodic dispersal (only if HE02 shows a signal)

Reference: Black, Bourrat, Rainey, Nat Ecol Evol 4:426–436 (2020), doi:10.1038/s41559-019-1086-9 — patchy resources plus dispersal between patches with a single-cell founder spontaneously builds collective-level Darwinian properties and favors reproductive DoL. Implementation: `ScaffoldConfig(enabled, patch_count, dispersal_period_ticks, founders_per_patch=1, patch_resource_budget)`; `PatchLineageRecord`; metric: between-patch variance in yield relative to within-patch (a proxy for Michod's export-of-fitness; Michod 2007 PNAS 104(suppl 1):8613–8618). No hand-built group fitness — group-hood has to come out of the ecological structure.

### E5 — stepping-stone reward + mutation-rate calibration (a knob inside HE02/03)

References: Lenski, Ofria, Pennock, Adami, Nature 423:139–144 (2003), doi:10.1038/nature01568 — a complex trait evolves only when simpler components are also rewarded. Wilke, Wang, Ofria, Lenski, Adami, Nature 412:331–333 (2001) — survival of the flattest; a high mutation rate changes the selection regime. Implementation: `SteppingStoneRewardConfig(enabled, component_rewards: tuple[float,...])` for the components of the collective task (correct emit, move to the target, eat at the target); the per-site mutation rate (Avida default 0.0075) is explicit in MutationConfig and preregistered; sweep it on the pilot seeds.

### E6 — calibrate by sensitivity analysis, not by hand (prerequisite of HE02)

References: Thiele, Kurth, Grimm, JASSS 17(3):11 (2014) — SA/calibration methods for ABMs; Morris (1991) elementary effects for screening; Saltelli et al. 2008 Global Sensitivity Analysis: The Primer (Wiley). Documentation: the ODD protocol — Grimm et al. 2020 JASSS 23(2):7 (the repo has `docs/ODD_REPORTING.md`; fill it in). Implementation: `codontrace.genesis.sensitivity.morris_screen(knob_ranges, model_fn, trajectories=10, seed)`, dependency-free; on the 8 knobs that were changed by hand in v2 plus the mutation rate; outputs: extinction_rate, adoptions, births, payload_informativeness. Pilot seeds 1000–1009 only. Commit the output: `docs/hard_experiment_02/sensitivity_v1.json` plus a μ*/σ table in the doc. The final HE02 config is chosen from that table and only then preregistered.

### E7 — performance (no semantic change)

First cProfile one arm × one research seed; then: `RecordPolicy(level: MINIMAL|FULL)` so the 1604 record families are collected only when needed; digest only at the end of the run (the same thing done in #22, now official and tested); an optional numpy path only under the extra `[science]` and only if the test "digest equal to the pure-Python path" passes. State the ceiling explicitly in the doc: pure Python does not reach Avida scale (10^5 updates); Goldsby-scale is not claimed.

### Execution order and the "no"s

E6 → (E1 + E2 + E5 inside HE02, with a prereg and the same Wave 1 statistical discipline + manipulation check + positive control) → E3 inside HE03 → E4 only conditionally. E7 wherever the profile says. No: all of the E's at once; a new Phase letter; hand-built group fitness; a communication/DoL/CI claim before ClaimGate; changing the A–E defaults.
