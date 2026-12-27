# CodonTrace Genesis Claim Policy

Version source: `pyproject.toml` `[project].version` (currently `0.3.0b37`)
Release DOI: concept DOI `10.5281/zenodo.20336664` (latest archived cut `v0.3.0b36`: `10.5281/zenodo.25490517`; versioned DOI minted on release/acceptance)
License: `AGPL-3.0-or-later`
Status: Public beta research software
Repository: `https://github.com/Parvaz-Jamei/codontrace-genesis`
Package: `codontrace` (git identity `0.3.0b37`; latest published GitHub release and PyPI wheel `0.3.0b36`; already published tags are not recut)

This document defines the strongest claims that CodonTrace Genesis can make today, the claims that require stronger benchmark evidence, and the claims that are explicitly blocked for the current release. Always name the project **CodonTrace Genesis** (the PyPI package remains `codontrace`).

CodonTrace Genesis should be described confidently as a **deterministic, replay/audit-first Python research library for digital evolution and ALife experiments**. Its strongest current contribution is not merely running evolutionary simulations; it is exposing **mechanism-level evidence surfaces** so that claims about mutation, birth, death, reproduction, lineage, memory, capsule-mediated signaling, skill compression, roles, collective tasks, quality-diversity, open-endedness, and causal mechanisms can be tested through replayable records rather than asserted from raw outcomes.

This policy is intentionally:

- **Strong about implemented software capability**
- **Ambitious about the research direction**
- **Strict about final scientific conclusions**
- **Non-hardcoded about success, intelligence, or emergence**

---

## 1. Canonical public claim

The following claim is approved for README, PyPI, JOSS preparation, academic outreach, and technical discussion:

> **CodonTrace Genesis is deterministic research software for building, replaying, auditing, and evaluating digital-evolution and ALife experiments with digest-backed artifacts, explicit evidence surfaces, ablation/counterfactual-style mechanisms, and claim-gated scientific workflows.**

Shorter version:

> **CodonTrace Genesis is a Python research library for replayable, evidence-gated digital-evolution experiments and causal mechanism auditing.**

Stronger but still defensible version:

> **CodonTrace Genesis provides a modern evidence layer for digital-evolution research: deterministic replay records, runtime digests, mechanism audits, controlled ablation surfaces, and claim gates for testing ALife and evolutionary-AI hypotheses.**

Most practical one-line positioning:

> **CodonTrace Genesis helps researchers test digital-evolution and ALife claims with replayable evidence, mechanism-level records, controlled ablations, and explicit claim gates.**

---

## 2. Core positioning

CodonTrace Genesis should be positioned as an **evidence infrastructure library** for experimental digital evolution and ALife research.

It is not currently positioned as:

- a final proof of artificial general intelligence,
- a final proof of collective intelligence,
- a biological evolution simulator,
- a general-purpose genetic algorithm framework,
- a replacement for established platforms such as Avida or MABE.
- a medical device, SaMD, IVD, FDA/CE clearance, or ASME V&V 40 certification.
  Biomedical labels are a ClaimGate `DomainProfile` port, not a second engine.

It is currently positioned as:

- a deterministic and replay-aware experimental substrate,
- a mechanism-auditing layer for digital evolution,
- a claim-gated research workflow system,
- a Python library for building controlled ALife/evolution experiments,
- a platform for investigating capsule-mediated information transfer, memory links, inheritance/compression, roles, collective-behavior hypotheses, quality-diversity, and open-endedness-oriented evidence.

Approved comparative positioning:

> **CodonTrace Genesis complements classical digital-evolution platforms and general evolutionary-computation frameworks by focusing on deterministic replay, mechanism-level audit records, counterfactual-style evidence surfaces, and explicit claim gates for ALife/evolution experiments.**

Avoid:

> CodonTrace Genesis is better than Avida, MABE, DEAP, QDax, pyribs, or similar tools.

Use instead:

> CodonTrace Genesis targets a different layer: evidence integrity, replayability, and claim discipline around experimental digital evolution.

---

## 3. Stable software claims allowed now

These claims are allowed for the current public beta release because they describe implemented software scope, packaging, metadata, and instrumentation intent rather than final scientific discoveries.

| Area | Allowed claim | Required wording discipline |
|---|---|---|
| Research software | CodonTrace Genesis is public beta research software for digital evolution, causal mechanism auditing, replayable ALife experiments, and evidence-gated AI/evolution studies. | Say “research software” or “research library,” not “proven intelligence system.” |
| Packaging | CodonTrace Genesis is published as a Python package and can be installed from PyPI as `codontrace==0.3.0b36`. | Tie install claims to the exact version. |
| Citation | The release has a Zenodo DOI and citation metadata. | Cite the exact DOI/version used. |
| License | The public release uses `AGPL-3.0-or-later`. | Keep commercial/proprietary exceptions separate from the open license. |
| Determinism | The library is designed around deterministic experiment specifications, digests, replay records, and artifact manifests. | Do not claim every user experiment is automatically deterministic unless seeds/configs/artifacts are preserved. |
| Evidence integrity | The project includes evidence-oriented records, blocked reasons, claim manifests, output completeness records, export status records, and digest-backed audit surfaces. | Do not treat generated output as positive evidence without checking status, completeness, and claim gates. |
| Evolution primitives | The library exposes and records mechanisms around genomes, mutation, birth, death, reproduction gates, lineage, selection, survival, and diagnostics. | “Exposes/records mechanisms” is allowed; “proves evolution of intelligence” is not. |
| Life-loop ecology preset | `GenesisRuntimeProfile.life_loop_world()` can run a short eat → survive → asexual reproduce loop with basal ATP cost, starvation death records, limited depletable food plus partial respawn, adjacent placement, and ATP/AliveGate reproduction gates. Eat-capable lineages can out-reproduce WAIT controls under this preset. Grounded in Avida limited-resource ecology and energy-budget ALife practice. | Allowed as software capability / runtime observation. Do not claim proof of life, intelligence, cooperation, instinct evolution, Avida-replacement status, or benchmark superiority. |
| Sexual recombination substrate | Explicit `ReproductionMode.SEXUAL_CROSSOVER` / `life_loop_world(reproduction_mode=...)` runs a CodonTrace Genesis birth chamber (pairing queue, wait/capacity policy) plus positional continuous corresponding crossover (`CONT_REC_REGS` / `CORESPOND_REC_REGS` semantics), then mutation. Dual-parent lineage and recombination records are digest-backed and replayable. Knobs mirror `avida.cfg` `RECOMBINATION_GROUP` (`RECOMBINATION_PROB`, `SAME_LENGTH_SEX`, `TWO_FOLD_COST_SEX`, `MAX_BIRTH_WAIT_TIME`). Opt-in `diploid_meiosis` replaces the chamber swap with meiosis (segregation plus optional crossover) and fusion of one gamete from each parent, keeping genome length (default off). Research defaults remain asexual. Grounded in Misevic, Ofria, Lenski 2006 Proc B. | Allowed as software capability / runtime observation. Do not claim sexual selection, evolved instinct, intelligence, Aevol-grade meiosis, biological diploidy, or Avida-replacement status. |
| Dynamic / fluctuating environment substrate | Explicit `GenesisRuntimeProfile.dynamic_environment_world()` / `life_loop_world(environment=...)` runs CodonTrace Genesis chemostat pools (optional knobs peer-compatible with Avida `RESOURCE` initial/inflow/outflow), plus periodic or seeded regime switches (peer design context: Avida-ED resource modes) (high-food vs low-food or two niche maps), global and/or local patches with optional diffusion/decay hooks, WorldEvent/env records, and replayable environment trajectory digests. Default life-loop and sexual presets stay static. Grounded in Ofria & Wilke 2004, Cooper/Ofria limited-resource ecosystems, and Avida-ED resource modes. | Allowed as software capability / runtime observation. Do not claim evolved phenotypic plasticity, instinct, intelligence, or Avida-replacement / benchmark-superiority status. |
| Multi-generation evidence metrics | `build_multi_generation_evidence_pack` / `MultiGenerationEvidencePack` measures per-generation fitness, survival, births, ATP, and resource intake; genome→action phenotype summaries; persistence-filtered MODES-style change/novelty/complexity/ecological potential (Dolson et al. 2019) with explicit `persistence_window_t` coalescence-window semantics; Bedau novelty/diversity/activity surfaces; same-seed ancestor vs descendant cohort deltas with optional ablation/control hooks; an opt-in Channon 2024 `TokyoType1MeasurementProtocol` at `tokyo_type1_measurement_only`; an opt-in Python Empirical-style `EmpiricalSystematicsShadowRun` (`shadow_digest` for Tokyo step_4, default off); and `TokyoType1MeasurementCampaign` / `run_channon_avida_modes_shadow_suite` for ≥2-seed / window-sweep measurement. Export is a first-class JSON+digest library object. Default A/B/C presets are unchanged. Garbage inputs raise `TypeError`. | Allowed as software capability / runtime observation of metric deltas. `instinct_improved` is ClaimGate-gated and never publication-grade without multi-seed protocol objects. Do not claim OEE, Tokyo Type 1 passed, open-ended intelligence, instinct evolution proved, AGI, Empirical C++ parity, or Avida-replacement status. |
| Capsule/memory/role/deme substrate (Phase E) | Explicit `GenesisRuntimeProfile.phase_e_substrate_world()` / `PhaseESubstrateConfig` runs organism-local or lineage capsule slots that change subsequent action choice, ATP, or task eligibility; optional germline/propagule role gates; deme containers with Goldsby-style send/retrieve/broadcast/block_propagation messaging; a plasticity protocol object over Phase C cues; OntoAvida-style phenotype/transcriptome export; `AvidaParityProtocolSpec`; opt-in `LearningCausalPayoffPack` (cue→action→ATP with ablation + multi-seed); opt-in `CollectiveDemePayoffPack` (GermlineReplication-style replicate-on-mean-fitness + contribution ledger); and Phase F `run_collective_deme_payoff_campaign` (multi-seed ranking, division-of-labor *metrics*, paired group-vs-individual contrast). Heldout-partner and communication-ablation statuses stay `not_run`; multilevel selection stays `scaffold_only`. Defaults off so A–D digests stay stable. | Allowed as software capability / runtime observation. Do not claim associative learning proved, evolved phenotypic plasticity, collective intelligence, Avida-replacement, or benchmark superiority. Group fitness ≠ collective intelligence. `instinct_improved` stays gated. |
| Logic-9 reaction coupling | Opt-in `Logic9ReactionConfig` treats Logic-9 / NAND-style tasks as reactions that consume named `res{TASK}` resources and award runtime ATP/merit (Ofria & Wilke 2004; avida.cfg 2.14.0 RESOURCE/LOGIC; BMC Evol Biol 2021 resource×population×mutation *axes*). Semantic analog on instruction genomes; default off so A–E pins stay stable. | Allowed as `runtime_observation`. Do not claim Avida replacement, NAND-CPU parity, or metabolic intelligence. |
| Named materials / chemistry-effect substrate (Phase G) | Explicit `GenesisRuntimeProfile.materials_world()` / `life_loop_world(materials=...)` runs named `MaterialSpec` pools and optional spatial grids with energy-yield, toxicity, viscosity/diffusion, permeability, signaling, and scarcity coefficients; eat/absorb → ATP/merit; toxins → ATP drain; catalysts enable a stoichiometric CRN subset; membrane permeability gates uptake; named-material chemostat (Phase C inflow/outflow); digest-backed trajectory replay; `external_ontology_id` / units / effect_coefficients schema hooks for a later ChEBI/KEGG/BiGG table. Optional autocatalytic cycle is a measurement demo. Defaults off so A–E digests stay stable. | Allowed as software capability / runtime observation. Do not claim realistic chemistry, wet-lab equivalence, KEGG/BiGG GEM solving, molecular dynamics, evolved chemotons, spatial ACE, intelligence, or Avida-replacement. |
| Capsule signaling | The library supports capsule/packet-style information-transfer policies, adoption records, utility scoring, source-fitness controls, and ablation settings. | “Supports testing capsule-mediated transfer” is allowed; “proves communication intelligence” is not. |
| Memory and learning | The library includes memory-use records, learning/inheritance records, skill-compression records, and delayed-outcome surfaces. | “Can instrument memory/learning paths” is allowed; “proves learning” requires benchmarks. |
| Role/social instrumentation | The library includes role records, role contribution records, partner interaction records, and social interaction records. | “Can study role/social behavior” is allowed; “proves collective intelligence” is blocked unless higher evidence levels pass. |
| QD/OEE instrumentation | The library includes quality-diversity and open-endedness-oriented metrics/records, including Phase D `OEEMetricsReport` wiring at `oee_measurement_only`, Channon 2024 Tokyo Type 1 *measurement* steps (`TokyoType1MeasurementProtocol`) at `tokyo_type1_measurement_only`, optional Empirical-style `shadow_digest` adapters, and multi-seed campaigns. Pack-level `tokyo_type1_measurement_only` without recorded Channon steps aliases to `oee_measurement_only`. CLIP/ASAL foundation-model OE is not implemented. | “Supports descriptive OEE measurement hooks” is allowed; “Tokyo Type 1 passed”, “proves open-ended intelligence”, and CLIP-OE claims are blocked. |
| Claim gating | CodonTrace Genesis does not treat placeholder, fake, `not_run:*`, NaN, Infinity, empty digest, failed, incomplete, or skipped artifacts as positive scientific evidence. | This is a strong positive feature and should be emphasized. |

---

## 4. Inspected development-evidence snapshot

This section records the strongest evidence observed in the currently inspected runner output package. It is useful as development evidence and as a guide for the next public benchmark.

It should **not** be used as a publication-grade claim until the run is repeated on the current public release (`0.3.0b3` or newer), archived with its configuration/artifacts, and reported with enough seeds and controls.

Inspected artifact: `collective_heavy_outputs.zip`
Runner: `codontrace_collective_intelligence_heavy_runner`
Runner schema: `collective_heavy_runner_v1.2.0_incremental_checkpointing`
Observed engine/package version: `0.2.0a25`
Profile: `quick`
Seed count: `2`
Ticks/generations: `8`
Population: `6`
Workers: `1`
Runs planned/completed/failed: `40 / 40 / 0`
Unique result digests: `40`

Important provenance warning:

- The inspected output was generated from an older `0.2.0a25` development/release artifact, not the current public `0.3.0b3` PyPI release.
- The inspected summary includes a release-identity/provenance warning around the tested zip name.
- Therefore this snapshot is valid as **development evidence** and **instrumentation evidence**, but not as a final public benchmark for `0.3.0b3`.

### 4.1 Evidence categories observed

| Evidence family | Observed? | Notes |
|---|---:|---|
| Evolution primitives | yes | Energy/action/fitness/reproduction, birth, mutation, child genome/admission, lineage, and survival-related records were present. |
| Memory primitives | yes | Memory-use and delayed-reward surfaces were observed. |
| Capsule primitives | yes | Capsule adoption, cost, utility, and source-fitness records were observed. |
| QD primitives | yes | QD selection and parent-feedback audit records were observed. |
| Social/partner interaction | yes | Capsule-learning and resource-competition interaction records were observed. |
| Behavior diversity | yes | Behavior descriptors and unique behavior descriptor summaries were produced. |
| Claim readiness gates | yes | Claim-readiness output existed and blocked collective-intelligence readiness. |
| Collective intelligence | no | The runner explicitly marked collective-intelligence claim readiness as false. |

### 4.2 Aggregate output records observed

The inspected quick output produced broad instrumentation coverage:

| Record family | Count |
|---|---:|
| energy accounting records | `1604` |
| death reason records | `1604` |
| death classification records | `1604` |
| action cost records | `1604` |
| action reward records | `1604` |
| fitness breakdown records | `1604` |
| selection fitness records | `1604` |
| reproduction attempt records | `1604` |
| reproduction gate records | `1604` |
| birth event records | `442` |
| child genome records | `74` |
| child admission records | `442` |
| mutation plan records | `74` |
| mutation result records | `74` |
| learning inheritance records | `74` |
| skill compression records | `74` |
| ADF inheritance records | `74` |
| lineage growth records | `316` |
| behavior descriptors | `1604` |
| memory use records | `1138` |
| delayed reward records | `6` |
| capsule adoption records | `62` |
| capsule cost records | `62` |
| capsule utility records | `62` |
| capsule source-fitness records | `62` |
| social interaction records | `77` |
| partner interaction records | `77` |
| role records | `1604` |
| role timeline records | `1604` |
| role contribution records | `1604` |
| QD selection audit records | `220` |
| QD parent-feedback audit records | `192` |
| generalization records | `40` |
| engine digest audit records | `200` |
| strong claim ladder records | `40` |
| output completeness records | `2600` |
| export status records | `2600` |

This supports a strong software claim:

> **CodonTrace Genesis can produce multi-family, digest-backed, tabular and JSON/HTML evidence artifacts spanning evolution, memory, capsule signaling, social/partner interactions, role records, QD audits, behavior diversity, claim-readiness, and output completeness.**

It does **not** by itself support a strong scientific claim of collective intelligence.

### 4.3 Counterfactual-style observations from inspected output

The following observations were present in the inspected quick run. They should be treated as **candidate instrumentation evidence**, not final scientific results.

| Pair | Observed delta pattern | Interpretation |
|---|---|---|
| `high_communication` vs `no_capsules` | `+27` capsule adoption, `+27` capsule utility, `+15` social interaction per inspected seed | Strong instrumentation evidence for capsule-path activation under the quick scenario. Requires larger benchmark for outcome/effect claims. |
| `baseline` vs `no_memory` | `+9` memory-use records and `+1` delayed-reward record per inspected seed | Candidate evidence that the memory pathway is toggled and recorded. Requires outcome-level validation. |
| `birth_friendly` vs `no_reproduction` | `+10` to `+12` birth-event records and `+36` reproduction-gate records across inspected seeds | Strong evidence that birth/reproduction controls are observable in the runner. |
| `collective_mixed` vs `no_capsules` | `0` delta for social interaction, partner interaction, and capsule adoption in inspected seeds | Negative evidence for collective-intelligence readiness under this quick profile. |
| `high_mutation` vs `no_mutation` | mixed birth-event deltas and no mutation-result delta in inspected pair summary | Not sufficient for a mutation-effect claim. Needs protocol refinement. |

### 4.4 HARD_EXPERIMENT_01 Wave 1 / 1b / 1c / 1d′ / 1e research snapshot (`0.3.0b4.dev0`)

Inspected artifacts:
[`docs/hard_experiment_01/results_v1.json`](docs/hard_experiment_01/results_v1.json)
(Wave 1, invalid null) and
[`docs/hard_experiment_01/results_v2.json`](docs/hard_experiment_01/results_v2.json)
(Wave 1b, calibrated confirmatory re-run).
v2 campaign digest:
`2ba450ef1f2eb80f6860b865d91a15c52f506cad6e80811b6be1307ff2e158ae`.
Prereg digest (unchanged): `cb4643a305a48a17250b4e38af3f423afc0c040b4ffac039c8b0ec1413b4fc40`
Seeds: 30 (`11`…`40`). Ticks: 40. Population: 16.
v1 and v2 ClaimGate ceiling granted: **`runtime_observation`** (level 1).
The Wave 2 standalone auditor (`codontrace.claimgate`) must reproduce
that same public level from the committed v2 artifact.
v1 extinctions were 1.0 with adoptions 0 (assay failure). v2 treatment
adoptions mean 169.0 and extinction 0.0 (`assay_failed=false`); all four
arms produced bitwise-identical `terminal_mean_fitness` `0.164375` and
adoptions `169 / 169 / 0 / 169`. That is **`assay_invalid`**
(manipulation not realized): the intervention did not change the
fitness estimand. It is **not** a scientific null finding.
`intervention_supported` was not requested. This is not mechanism
support and not collective intelligence. Public level stays **1**.

Wave 1c (v3, amendment 01, PR after #24):
[`docs/hard_experiment_01/results_v3.json`](docs/hard_experiment_01/results_v3.json),
campaign digest `e71321fa60f4ed3a97e07d12e23a9e86275a102ffeadbea94124099fa3446aef`,
amendment digest `6d156e824b9b9c4d06be4eb6f4d35f265592eab7c41d35a6b8c0ca951dfc7de8`.
The manipulation **was realized** (gate rejects 91/seed only in the
treatment arm; positive control 78.4 vs 28.0 ATP; dose pattern matched),
but all arms have **sd = 0 across seeds**: the overlay is deterministic
given the role layout, so dz is undefined and no inference is available.
Granted ceiling stays **`runtime_observation`** (level 1). Not mechanism
support, not collective intelligence.

Approved interpretation:

> **The inspected quick runner demonstrates that CodonTrace Genesis can generate controlled evidence surfaces and counterfactual-style pair summaries. It provides candidate evidence for capsule, memory, and reproduction instrumentation, but it does not establish collective intelligence or publication-grade causal effects.**
>
> **HARD_EXPERIMENT_01 Wave 1 is a runtime observation of an invalid-null crash (gate never exercised). Wave 1b v2 is a runtime observation labeled `assay_invalid`: all four arms produced bitwise-identical mean fitness `0.164375` (adoptions `169 / 169 / 0 / 169`). The intervention was not realized on the estimand. This is not a scientific null finding. ClaimGate did not grant `intervention_supported`.**

Wave E6 (2026-09-12) adds overlay ODD documentation and an exploratory
Morris screen on held-out seeds 2000–2009. ClaimGate ceiling stays
`runtime_observation`. E6 does not rewrite Amd 01/02/03 and does not
reanalyse seeds 11–40.

Wave 1d′ research snapshot (SCHEMA v5, Amd 03):
[`docs/hard_experiment_01/results_v5.json`](docs/hard_experiment_01/results_v5.json).
Assay PASS; decision-rule FAIL on `shuffled_better_than_capsules_off`
(peer-rotation preserves payload marginal — design caveat, not silent
mechanism proof). Ceiling **`runtime_observation`**. Pilot:
`docs/hard_experiment_01/pilot_v5.json`. Amd 03 code deviations:
`docs/hard_experiment_01/AMD03_CODE_DEVIATIONS.md` (does not rewrite Amd 03
bytes).

Wave 1d″ (evidence honesty only, 2026-09-12): documents that the
`capsules_shuffled` peer-rotation control preserves the payload marginal
(so `shuffled > capsules_off` is by construction), splits adoption
attempts vs accepts (`capsule_adoption_attempts` alias +
`capsule_adoptions_accepted`), surfaces shuffle content/source-changed
rates on new runs, and corrects the dose pattern *display* label to
`peak_at_intermediate_dose_then_channel_closure` with `independent: false`
(descriptive only; out of `metric_count`) without rewriting Amd 01.
Ceiling stays `runtime_observation`. No `intervention_supported`. No
re-campaign; `results_v5.json` unchanged.

Wave 1e (SCHEMA v6, Amd 04/05): confirmatory `capsules_content_null`;
shuffled demoted to sensitivity; activity_matched auxiliary. Pilot:
`docs/hard_experiment_01/pilot_v6.json`. Committed research artifact
`docs/hard_experiment_01/results_v6.json` exists on disk (historical SCHEMA v6
trail); CLAIMS previously lagged that commit. Ceiling for v6 was earned only
if the full decision rule + ClaimGate flags held — never auto-granted by Amd
04/05 alone.

SCHEMA v7 / LOCK (`docs/HARD_EXPERIMENT_01_PREREG_AMENDMENT_LOCK.md`): keeps
every-cell coverage + role Fisher–Yates; adds seed-contingent initial food
amounts (discrete multipliers mean 1.0) so analysis seeds are distinct
environment realizations. Confirmatory null remains `capsules_content_null`
(shuffled sensitivity-only). Pilot `docs/hard_experiment_01/pilot_v7.json`
(cleared); research
[`docs/hard_experiment_01/results_v7.json`](docs/hard_experiment_01/results_v7.json)
(campaign digest `28f812c5…`). Assay PASS; decision rule PASS; confirmatory
null mean = capsules_off = 28; treatment sd ≈ 13.25. ClaimGate ceiling
**earned: `intervention_supported`** (full rule + healthy control). Lock alone
never auto-grants; not collective intelligence / AGI / Avida replacement.

HE02 research `results_v1` **landed** (Holm null; ClaimGate stays
`runtime_observation`). HE03: **deferred** for research `results_v1` until
honest campaigns are run. Do not invent results artifacts.

---

## 5. Claim ladder

CodonTrace Genesis claims should move through evidence levels. Stronger language is allowed only when the required evidence exists.

| Level | Name | What it means | Minimum evidence |
|---:|---|---|---|
| 0 | Software capability | The library exposes the mechanism/API/record type. | Source code, API docs, tests, examples. |
| 1 | Runtime observation | The mechanism occurred or was recorded in at least one valid run. | Successful run, version, config, seed, artifact manifest, non-empty records. |
| 2 | Candidate evidence | A controlled comparison shows a consistent measured difference. | Treatment/control, seed list, paired summary, no failed/placeholder evidence. |
| 3 | Mechanism support | Ablation/intervention/counterfactual-style evidence supports a mechanism-outcome link. | Ablation protocol, negative controls, replay audit, effect direction, artifact completeness. |
| 4 | Replicated effect | The effect is stable across enough seeds/configurations and survives sanity checks. | Multi-seed campaign, effect sizes, uncertainty intervals or statistical tests, robustness checks. |
| 5 | Publication-grade scientific claim | The claim is suitable for a paper/preprint or benchmark-backed scientific result. | Archived artifact, exact version, DOI, complete configs, analysis scripts, documented limitations, statistical and ablation evidence. |

---

## 6. Claims approved by level

### Level 0–1 claims allowed now

These can be used immediately, provided exact version/release context is shown:

- CodonTrace Genesis provides a deterministic experiment substrate for digital evolution and ALife-style research workflows.
- CodonTrace Genesis exposes mechanism-level records for mutation, birth, death, reproduction gates, lineage, memory, capsule signaling, skill compression, roles, social/partner interactions, QD audit surfaces, and open-endedness-oriented metrics.
- CodonTrace Genesis produces digest-backed artifacts, runtime records, output completeness records, and export status records intended for replayable analysis.
- CodonTrace Genesis includes claim-gating discipline that prevents placeholder/fake/failed/invalid artifacts from being counted as positive evidence.
- CodonTrace Genesis can be used to construct controlled treatment/control and ablation-style experiments around information transfer, memory, reproduction, roles, and behavior diversity.
- CodonTrace Genesis is suitable for building controlled ALife/digital-evolution experiments and reviewing scientific evidence schemas.
- HARD_EXPERIMENT_01 Wave 1 / 1b recorded 30-seed research campaigns whose ClaimGate ceiling is `runtime_observation` only. v1 was an invalid null (crash, adoptions 0). v2 is `assay_invalid`: all four arms produced bitwise-identical mean fitness `0.164375` (adoptions `169 / 169 / 0 / 169`); the intervention was not realized on the estimand. That is not a scientific null. Wave 1b does not loosen ClaimGate. Wave 2 adds a simulator-agnostic auditor that grades the same public 0–5 ladder and labels v2 `assay_invalid`; it does not raise this ceiling. Wave 1d″ adds evidence-honesty documentation and additive metrics only; it does not raise this ceiling or grant `intervention_supported`. SCHEMA v7 / LOCK may grant at most `intervention_supported` when the locked research artifact and healthy confirmatory null support it — never by amendment text alone.
- Avida / MABE2 ClaimGate adapters (`claimgate/adapters/avida.py`, `mabe2.py`) are **skeletons only** until a real published `.dat` / DataFile CSV campaign is audited. Do **not** claim literature compatibility or external-platform parity from the skeleton parsers.
- HE02 research `results_v1` landed with honest Holm null (ceiling remains
  `runtime_observation`; not `intervention_supported`).
- HE03 research `results_v1` remains **deferred** (docs/prereg honesty only).

### Level 2 candidate claims allowed with inspected-output wording

These are allowed only with careful wording such as “observed in an inspected quick run,” “candidate instrumentation evidence,” or “development evidence.”

- In the inspected quick output, capsule-enabled variants produced capsule adoption, utility, source-fitness, and social interaction records, while the no-capsule control produced zero capsule records in the paired comparison.
- In the inspected quick output, memory-enabled variants produced memory-use and delayed-reward records relative to a no-memory control.
- In the inspected quick output, birth-friendly variants produced more birth-event and reproduction-gate records than no-reproduction controls.
- The inspected quick output demonstrates a working multi-family evidence-export path across CSV, JSON, JSONL, HTML, logs, and manifest files.
- The inspected quick output demonstrates that claim-readiness logic can refuse collective-intelligence claims even when social/capsule/memory/QD building blocks are present.

### Level 3–5 claims not yet approved

These require a stronger public benchmark:

- Capsule-mediated transfer improves fitness, survival, reproduction, adaptation, or group performance.
- Memory mechanisms causally improve later behavior or delayed reward.
- Skill compression improves offspring survival, memory reuse, fitness, or reproduction.
- Roles are functionally specialized rather than labels.
- Group behavior outperforms individual baselines.
- Collective intelligence emerges under controlled conditions.
- Open-endedness is demonstrated beyond descriptive novelty accumulation.
- CodonTrace Genesis outperforms established tools or baselines.

---

## 7. Explicitly blocked claims for the current release

The following claims must not be made for `0.3.0b3` unless a future paper/benchmark explicitly satisfies the required evidence level.

- CodonTrace Genesis has proven collective intelligence.
- CodonTrace Genesis has proven consciousness or subjective experience.
- CodonTrace Genesis has proven artificial general intelligence.
- CodonTrace Genesis has proven evolved phenotypic plasticity.
- CodonTrace Genesis is an Avida replacement.
- CodonTrace Genesis has proven open-ended intelligence as a settled scientific result.
- CodonTrace Genesis has passed Tokyo Type 1 open-ended evolution (Channon 2024). Measurement steps, multi-seed campaigns, Empirical-style shadow digests, and the `tokyo_type1_measurement_only` hook (including the pack-level alias to `oee_measurement_only`) are not a pass.
- CodonTrace Genesis has proven that instincts or behavior improved across generations as a publication-grade scientific result.
- CodonTrace Genesis is superior to Avida, MABE, DEAP, QDax, pyribs, or other established tools by benchmark evidence.
- CodonTrace Genesis reproduces biological evolution in a biologically faithful sense.
- CodonTrace Genesis proves that capsule communication is causal without ablation/outcome evidence.
- CodonTrace Genesis proves learning merely because memory records exist.
- CodonTrace Genesis proves social intelligence merely because partner or social interaction records exist.
- CodonTrace Genesis proves role specialization merely because role records exist.
- CodonTrace Genesis proves QD/open-endedness merely because behavior diversity or novelty metrics exist.
- CodonTrace Genesis proves intelligence merely because behavior appears complex.

See [`docs/WHY_NOT_INTELLIGENCE_YET.md`](docs/WHY_NOT_INTELLIGENCE_YET.md) for the
literature-vs-reality barrier map (Nature MI 2021; Chromaria; Stanley;
Channon 2024; arXiv 2607.09560; JaxLife; Goldsby / demes / major transitions).
That note does **not** claim CodonTrace Genesis is close to AGI. Deme mean
fitness, contribution ledgers, division-of-labor *metrics*, and
group-vs-individual deltas remain `runtime_observation`; they are not
`collective_intelligence` or `proved_collective_intelligence`. Phase I
heldout / evolved-DoL / MLS-outcome harnesses are the same ceiling: smoke
never auto-sets ClaimGate candidate flags. Phase J can earn
`replay_verification` from independent digest re-execution at research
scale; `collective_intelligence_candidate` may then be allowed, while
`collective_intelligence` stays forbidden. See
[`docs/PHASE_I_CI_EVIDENCE.md`](docs/PHASE_I_CI_EVIDENCE.md),
[`docs/PHASE_J_REPLAY_CI.md`](docs/PHASE_J_REPLAY_CI.md), and
[`docs/PHASE_K_CI_DEPTH.md`](docs/PHASE_K_CI_DEPTH.md).

---

## 8. Evidence rules

Positive evidence must satisfy all relevant checks:

1. The exact package version must be recorded.
2. The code source or release artifact must be recorded.
3. The seed list must be recorded.
4. The run configuration must be preserved.
5. Generated artifacts must include a manifest or artifact index.
6. Failed, skipped, incomplete, placeholder, fake, `not_run:*`, NaN, Infinity, and empty-digest outputs must not be treated as positive evidence.
7. Treatment/control comparisons should use paired seeds where possible.
8. Causal claims require ablation, intervention, or counterfactual-style evidence.
9. Collective claims require group-over-individual improvement, communication/control ablation, role complementarity, heldout/unfamiliar partner checks, and robustness across seeds.
10. Publication claims require archived artifacts and enough documentation for independent rerun.
11. Results generated on older development artifacts must be labeled as development evidence unless repeated on the current public release.
12. Descriptive event counts are not equivalent to outcome improvement.

---

## 9. Publication-grade benchmark gates

For a future strong benchmark, the following minimum gates are recommended.

| Claim target | Minimum gates |
|---|---|
| Capsule-mediated transfer effect | `>= 12` seeds, paired `high_communication` vs `no_capsules`, utility/outcome metrics, source-fitness controls, no-signal-memory-link ablation. |
| Memory effect | `>= 12` seeds, `baseline` vs `no_memory`, delayed outcome window, memory-read/write/action trace, negative control. |
| Skill compression effect | `>= 12` seeds, `full_compression` vs `disabled/capacity_only/shuffle/null`, child outcome audit, sibling or matched controls. |
| Reproduction/birth mechanism | `>= 12` seeds, `birth_friendly` vs `no_reproduction`, birth gates, child admission, lineage growth, nonfatal gate diagnostics. |
| Role specialization | Role persistence, role switch cost, role contribution, role ablation, heldout partner evaluation. |
| Collective behavior | Group-over-individual improvement, non-capsule cooperation control, communication ablation, role complementarity, heldout partner tests, multi-seed effect size. |
| Open-endedness | Novelty accumulation plus persistence, complexity growth, adaptive success, lineage persistence, behavior-space expansion, learnability, and controls. |

Recommended next public benchmark baseline:

```bash
python examples/collective_joss_evidence_benchmark.py   --seed-count 12   --ticks 40   --population 16   --workers 1   --variants high_communication,no_capsules,no_packet_utility,no_packet_source_fitness,no_signal_memory_link,baseline,no_memory,no_skill_compression,no_adf_inheritance   --output-dir outputs/joss_collective_evidence_v1
```

Stress/publication candidate:

```bash
python examples/collective_joss_evidence_benchmark.py   --seed-count 20   --ticks 60   --population 24   --workers 2   --output-dir outputs/joss_collective_evidence_v1_stress
```

---

## 10. JOSS-safe wording

For JOSS, the focus should be the software, not a new scientific discovery.

Approved JOSS-style wording:

> **CodonTrace Genesis provides a research-software framework for deterministic digital-evolution experiments with replayable evidence records, mechanism-level audit surfaces, and claim-gated workflows for testing ALife hypotheses.**

Avoid in JOSS paper unless supported by separate publication-grade evidence:

> CodonTrace Genesis proves collective intelligence.

Better wording:

> **CodonTrace Genesis includes example workflows for investigating collective-behavior hypotheses under explicit ablation and claim-gating protocols.**

JOSS-oriented statement:

> **The examples in this repository demonstrate reproducible instrumentation and evidence generation. They are not presented as final proof of intelligence or collective intelligence.**

---

## 11. Approved wording by context

### README / GitHub About

> CodonTrace Genesis is deterministic research software for digital evolution, causal mechanism auditing, replayable ALife experiments, and evidence-gated AI/evolution studies.

### PyPI

> A Python research library for replayable digital-evolution experiments, causal mechanism auditing, and claim-gated ALife workflows.

### Academic outreach

> CodonTrace Genesis provides a replayable evidence layer for digital-evolution experiments, including mechanism records, ablation surfaces, runtime digests, and claim gates for testing ALife hypotheses.

### LinkedIn / public technical post

> I built CodonTrace Genesis to make digital-evolution experiments more auditable: instead of only showing final outcomes, it records mechanisms, digests, ablations, and claim gates so claims can be tested with replayable evidence.

### JOSS paper

> CodonTrace Genesis is research software for constructing and auditing controlled digital-evolution experiments. It focuses on deterministic replay, artifact completeness, mechanism-level records, and claim-gated workflows.

### Future scientific paper

Use only if benchmark gates pass:

> We report controlled evidence for [specific effect] under [specific protocol], with paired seeds, ablations, replay manifests, archived artifacts, and documented limitations.

---

## 12. Citation and research-use statement

If you use CodonTrace Genesis in research, please cite the exact software release DOI and repository.

Use of the software does not automatically imply co-authorship. Co-authorship may be appropriate when there is substantial collaboration in experimental design, analysis, interpretation, validation, or manuscript writing.

Commercial or proprietary use cases that cannot comply with `AGPL-3.0-or-later` may contact the author to discuss a separate license.

Suggested citation target:

- Software concept DOI: `10.5281/zenodo.20336664` (latest archived cut `v0.3.0b36`: `10.5281/zenodo.25490517`; earlier `v0.3.0b35`: `10.5281/zenodo.25433064`, `v0.3.0a2`: `10.5281/zenodo.20337435`)
- Repository: `https://github.com/Parvaz-Jamei/codontrace-genesis`
- Package: `codontrace==0.3.0b36` (latest published PyPI wheel; git identity `0.3.0b37`)

---

## 13. Reference context

This claim policy is written with the following research-software context in mind:

- JOSS publishes research software and expects clear research application, open-source licensing, documentation, tests, and software-focused papers rather than papers focused on new results produced by the software.
- Avida is a classic digital-evolution platform for experiments with self-replicating/evolving digital organisms.
- MODES (Dolson et al. 2019) and Channon 2024 Tokyo Type 1 procedures are **measurement design** references. CodonTrace Genesis exposes `oee_measurement_only` / `tokyo_type1_measurement_only` hooks; it does not claim Type 1 OEE passed.
- JaxLife, Aevol_4b, OntoAvida/avidaR, and ASAL are comparators or future measurement options, not superiority claims.
- MABE is a modular framework for constructing and comparing digital-evolution experiments.
- DEAP is a general Python evolutionary-computation framework designed around explicit algorithms and transparent data structures.

Reference URLs:

- https://joss.readthedocs.io/en/latest/submitting.html
- https://joss.theoj.org/about
- https://alife.org/encyclopedia/digital-evolution/avida/
- https://alife.org/encyclopedia/software-platforms/mabe/
- https://deap.readthedocs.io/

---

## 14. Maintainer note

This file should be updated whenever a new public benchmark, JOSS paper, arXiv preprint, Zenodo artifact, or independent external use changes the evidence status of the project.

Recommended update triggers:

- a benchmark is rerun on `0.3.0b3` or newer,
- a new Zenodo artifact is created,
- an external user cites or uses the library,
- a JOSS/arXiv/paper artifact is prepared,
- collective, memory, capsule, role, or open-endedness evidence moves to a higher claim level,
- a previously blocked claim becomes supported by replicated evidence.

## HARD_EXPERIMENT_02 (food-patch + deme/kin; E1+E2+E5)

Prereg: [`docs/HARD_EXPERIMENT_02_PREREG.md`](docs/HARD_EXPERIMENT_02_PREREG.md).
Science brief: [`docs/hard_experiment_02/HE02_SCIENCE_BRIEF.md`](docs/hard_experiment_02/HE02_SCIENCE_BRIEF.md).

ClaimGate ceiling granted: **`runtime_observation`** (level 1 / start).
`intervention_supported` is not granted by this entry. Forbidden aliases
(`intelligence`, `collective_intelligence`, `AGI`, Tokyo Type 1, Avida
replacement) remain blocked. Phase A–E digest pins are untouched.

Pilot gates cleared; research `results_v1.json` is committed. Holm primary
contrasts did **not** survive — ClaimGate ceiling remains
**`runtime_observation`**. `intervention_supported` is not granted.


## HARD_EXPERIMENT_03 (task-switch DoL; E3)

Prereg: [`docs/HARD_EXPERIMENT_03_PREREG.md`](docs/HARD_EXPERIMENT_03_PREREG.md).
Science brief: [`docs/hard_experiment_03/HE03_SCIENCE_BRIEF.md`](docs/hard_experiment_03/HE03_SCIENCE_BRIEF.md).

ClaimGate ceiling granted: **`runtime_observation`** (level 1 / start).
`intervention_supported` is not granted by this entry. Forbidden aliases
(`intelligence`, `collective_intelligence`, `AGI`, Tokyo Type 1, Avida
replacement) remain blocked. Phase A–E digest pins are untouched.

IsolationAssay is a **secondary** readout of lost lower-level autonomy under
task-switch costs (Goldsby-style). It is not a collective-intelligence claim.
Pilot / research JSON under `docs/hard_experiment_03/` remain observational
until ClaimGate explicitly grants a higher rung after manipulation checks and
Holm-surviving contrasts clear. No fabricated `results_v1.json` in the
implementation PR.


## Open-ended discovery ClaimGate pipeline (waves A–D)

Design: [`docs/design/OPEN_ENDED_DISCOVERY_CLAIMGATE_PIPELINE_v2.md`](docs/design/OPEN_ENDED_DISCOVERY_CLAIMGATE_PIPELINE_v2.md).

Literature cited (no overclaim): ASAL — Kumar et al., arXiv:2412.17799 /
Artificial Life 2025; Flageat, Janmohamed, Lim & Cully, IEEE TEVC 30(1):286–295
(Feb 2026), arXiv:2409.13315; MAP-Elites (Mouret & Clune 2015); QD
Chatzilygeroudis et al. 2021; OMNI-EPIC 2024; HE01 three-discovery-negatives lesson.

ClaimGate ceiling granted: **`runtime_observation`** (level 1 / start) unless a
candidate is meaningfully better than all three discovery negatives, in which
case the audit may record `discovery_witness_candidate` for that candidate only.
Campaign-level ceiling stays observational when no proposal clears the three
negatives. 100% reject rates are valid data.

Forbidden: AGI, collective intelligence, open-ended intelligence, Tokyo Type 1
passed, Avida replacement. Phase A–E digest pins untouched. Zero ESP32 code in
this wave set.

## Discovery-wire + ESP32 Moj-e (engineering stub only — not a research surface)

Design: [`docs/design/ESP32_BRIDGE_v0.1.md`](docs/design/ESP32_BRIDGE_v0.1.md);
wire hook in `qd_search.DiscoveryWireConfig` (default off).

**Demotion (honesty):** ESP32 / Moj-e is an **engineering stub**
(`SimEsp32Bridge` + fail-closed Serial/MQTT transports). It is **not** a
scientific research surface and does not support ClaimGate mechanism claims.
Literature cited only as engineering context (Koos/Mouret/Doncieux 2013
transferability; OMNI-EPIC arXiv:2405.15568; ARE 2024 STR-disparity) — not as
evidence that physical campaigns ran.

ClaimGate for discovery-wire stays **`runtime_observation`** unless a wired
proposal clears all three discovery negatives (`discovery_witness_candidate`
for that candidate only). Digests omit `discovery_wire` when disabled so A–E
pins hold.

ESP32 status: **software stub only**. **No claim that physical robots ran.**
No fabricated hardware results. Not listed among HE01/HE02/HE03 scientific
surfaces.

Forbidden: AGI, collective intelligence, open-ended intelligence, Tokyo Type 1
passed, Avida replacement, completed physical robot campaign claims,
ESP32-as-evidence overclaims.

## Campaign status schema (version 1)

The non-hardcoded rule above still holds. Nothing in this schema may be replaced by a constant true or a constant false.

- `engineering_status` and `scientific_status` are different fields. A run that finishes is not support for a hypothesis.
- A historical `false`, including `red_queen_proved` on the 29 September 2026 ledger, is the record of that ledger. It does not hide a later experiment that earns support, and it does not grant support either.
- Words for a new campaign: `SUPPORTED_IN_THIS_MODEL`, `NOT_SUPPORTED`, `INCONCLUSIVE`, `INVALID_MEASUREMENT`, `UNASSESSED`.
- `NOT_SUPPORTED` is not an alias of `FALSIFIED_IN_MODEL`. Lack of support, an uncertain result, and rejection of one stated prediction are different.
- `red_queen_proved` keeps its old meaning: the flag on that ledger. An experiment shows the verdict of that experiment.
- A positive control may demonstrate that the evaluator can emit `SUPPORTED_IN_THIS_MODEL`. That fixture is `SYNTHETIC_CONTROL`. It does not enter the scientific result. A broken fixture is `INVALID_MEASUREMENT`.
- Readiness of T01–T12 is [`docs/campaigns/T01_T12_READINESS.md`](docs/campaigns/T01_T12_READINESS.md). `run_enabled` stays false until that experiment's own preconditions pass.


