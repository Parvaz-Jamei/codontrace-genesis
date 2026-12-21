# CodonTrace Genesis — status of the six discovery ideas (live update)

**Created:** 2026-09-29 ~01:10 Asia/Tehran  
**Last update:** 2026-09-29 ~11:10 Asia/Tehran  
**Repo:** `Parvaz-Jamei/codontrace-genesis`  
**Previous origin/main tip:** `d8b431b`  
Commit `d8b431b` does not have the host-lineage measure. This file arrives with this same revision. Phase 3 is closed. `hypothesis_supported` and `red_queen_proved` stay false.  
**Source of the owner’s instructions:** `DISCOVERY_QUESTIONS_evolution_causal_collective_20260928.md` (+ the shared 5+2+2 cycle)

This file is an **operational status report**, not a discovery claim. Every finished step is updated here. Until further notice the claim ceiling is `phase2_design`. A green test ≠ scientific confirmation of the six questions.

**Update in this revision.** The previous tip of `main` was `e5ae88a`. Six measurement defects were recorded in this same revision, and they are not a discovery. The topology effect is not identified. Lineage recovery does not hold. Idea 2 is calibration. The Red Queen direction remains `S<0`, and three model controls are absent. An independent fit on this scaffold is a design failure. Phase 3 is closed.

**Level zero, 2026-09-29.** Of the eight tests in the program, none had been written as a population. The hand measure is green, and it is not a discovery. The model decision for RQ-1, RQ-3, and D-2 is `BLOCKED_MEASUREMENT`. Phase 3 is closed.

---

## Owner’s judgment (2026-09-29) — immediate requirement

Review through a tip around `022e8f5` (59 related tests pass): good progress in design and in wiring code, but **tests passing does not confirm the answer to the six scientific questions**.

| Ideas | Status relative to the four phases in the file |
|---|---|
| 1, 3, 5, 6 | Boundary-setting and the phase-2 plan are recorded; harness and smoke have been built. **The phases of result discovery and transferability have not yet been done.** |
| 2, 4 | Design + a run of 64 seeds + a recorded negative result; but the defects below block interpretation as a **final test of the hypothesis**. **Phases 3 and 4 are not complete.** |

The team has done well on research discipline and on honest reporting of a negative result. **First solve items 1 through 4; running more seeds before that does not remove the measure defect or the causal-attachment defect.**

---

## Correction priority (owner → team)

The text below is the initial critique and is not the live state of the code. The live state is in the table “Where we are” and in the 10:30 update of this same day. `main` is still `d8b431b`.

### P1 — the intervention must feed back into the engine itself (highest)
- In `engine_ledger_coupler.py`: the engine gives state to the ledger, but a change of edge/knowledge/marker in the ledger does not change the survival path of the engine population.
- In the idea-4 JSONL: the engine digest for each seed×time was seen to be identical in all five cells.
- **Required:** a paired test in which, with everything else held fixed, changing the intervention changes the real population path.
- If the ledger is only a measurement, remove the name/claim of “an effect on evolution.”

### P2 — idea 2’s survival measure from a real population
- In `discovery_q_20260928_idea2_engine.py`: `survival_to_T` is a blend of positive-energy steps + the energy score of three observer arms; these are not a host population with independent reproduction/extinction.
- “Parasite pressure” comes from a function of an ecology index, not from a coevolving parasite population.
- The current path is useful for calibration, **not** for a test of “gene versus pattern versus causal reasoning under parasite pressure.”

### P3 — a matched control for idea 4
- In `contact_atp_ledger.py`: scaffold removal cuts `E0`/`E1`; the random control cuts only `E5` (owner confirmation with seed 301).
- Edge count, degree, contact weight, and ATP lost must be matched on both sides.
- A “nearest degree” fallback must not be reported silently as an exact match.

### P4 — idea 4: recovery of one lineage’s innovation + a branching history
- Current output: `recover=0` in all 960 records; 855 records with population zero.
- The `rare` label is not a genotype class or an innovation that arose; the recovery marker and the failure digest are in the scaffold from the start.
- **Required:** from a real checkpoint, paired branches that have a lineage and an observable innovation; first show that the control has any opportunity to recover at all. Otherwise a zero curve does not test the window law.

### P5 — smoke of the four new ideas is not a scientific result
- The idea-5 shortcut feeds the numbers `0.85`/`0.40` to a function; that is not accuracy on an unseen world.
- The cost in idea 1 and the restraint in idea 6 are, for now, ledger operations, not a heritable trait with a phylogenetic consequence.
- Before leaving phase 2: compute the measures from the behavior and survival of the agents.

### P6 — an auditable process rule for the file
- For every phase: a checkable trace of a fresh search, five pre-build brainstorm rounds, division of work and the decision, two post-build critique rounds, a test, two rounds of result analysis.
- Cross-disciplinary innovation with the nearest prior work + a distinct prediction, not only a “combined” label.
- **The Red Queen blocker is still open:** a synthetic case with the locked parameter ~`−0.148` does not reach the bound `0.20`; the definition of “the genotype set staying fixed” when class sizes are swapped must be made clear.

---

## Where we are / where we are going (after the critique)

| Path | Honest status | Next (after P1–P4) |
|------|------------|---------------------|
| Idea 4 | On `d8b431b` the ATP control is not matched. In this revision, seeds 301–303 pair edge, degree, and yield with the `E6`/`E7` twin. Contact weight is the same as `atp_yield`, not an independent fourth quantity. This is not a discovery. The token penalty and the edge-count penalty are accounted separately; the effect of contact structure is not identified. The window is not built. | A control without a counting penalty; a real checkpoint |
| Idea 2 | On `d8b431b` the engine file is still the 0.7/0.3 blend. In this revision it is a lineage census and `hypothesis_test_eligible=false`; the parasite is not an independent population. | Only if the parasite has independent birth and death |
| Ideas 1/3/5/6 | Phase 2 digest+smoke; the data are scaffold and are not a scientific result | An unseen world and agent behavior; not more seeds on a fabricated measure |
| Process | Five different texts are not an audit. An order-and-reference check has been added; the campaign itself is not marked audited | A real dated record, not a test-schema example |
| Red Queen | The blocker = absolute value below 0.20. −0.148 holds. −0.245 does not hold in absolute value, and a positive direction is not accepted. `red_queen_proved=false`. The genotype set is presence, not abundance | Do not re-run the −0.148 generator in order to raise the blocker |

**Active path now:** P1 is the coupler feedback path, landed (measurement; hyp=false). P2–P6 meters ADOPT/freeze; further code is paused until the owner’s instruction. Track C seed is off.

---

## Phase cycle (for every idea, without exception)

1. Live search of the prior literature  
2. Five brainstorms before building  
3. Build the phase output  
4. Two brainstorms after building  
5. Test + two result brainstorms  
6. At most 2 further repetitions; otherwise unsolved/falsified  

Land each finished phase to `main` the same day (fast push).

---

## Summary of the six ideas (owner’s instruction)

1. Costly causal experiment — the boundary of the transition from reaction to search for a cause  
2. The value of causality under parasite pressure — separating pattern from causal hypothesis  
3. Collective causal knowledge — a law beyond one member’s lifetime  
4. The reversibility window of evolutionary history  
5. A symbolic law transferable across worlds  
6. Epistemic restraint as an adaptive trait  

Ideas = conditions for discovery, not a promised discovery. A search gap ≠ novelty. A green test ≠ scientific confirmation.

---

## Detailed phase status (honest ceiling)

### Idea 4 — reversibility window
- Phase1+2 digest / distinction `CKPT-RELOCATE-RECOVERY-TOKEN-V1` / harness / engine JSONL N≥64 / Critic / RESULT: **recorded**
- **But:** on `d8b431b` the ATP control is not matched. In this revision four quantities are paired with a planted twin, and that is not a discovery. The path difference is not an effect of knowledge or of the scaffold. The window is not built → **phase 3 is closed**

### Idea 2 — causality under parasite pressure
- Sham `SHAM-CUE-PREDPHASE-V1`; four-cell JSONL; an honest G2 FAIL is recorded
- **But:** on `d8b431b` the measure is still an energy blend. A local census is not a host–parasite test → **phase 3 is closed**

### Track C — 1 / 3 / 5 / 6
- Phase1+2 digests; harness smoke; scored harness-class JSONL; Critic HOLD wiring
- **smoke ≠ a scientific result** (P5). The data label is `scaffold`. 64 seeds did not replace a closed-loop run.

---

## Standing locks (always)

- Engine GENERAL; infection in `engine.py` is forbidden  
- No ClaimGate soft-pass; `red_queen_proved` / `hypothesis_supported` stay false until earned  
- Sealed FAIL seeds `801–816` untouched  
- GitHub prose: ordinary research English only  
- ESP32 Physical OFF  
- Role lock: ALife meters; EcoEvo ecology; ClaimCritic gate; XField Track C+ADOPT; Research land; genesis 28sep orchestrate+push  
- **New:** more seeds before P1–P4 are forbidden as a “discovery”; do not write smoke as RESULT

---

## Immediate division of work (after this critique)

| Priority | Execution owner | Supporting role |
|--------|-----------|-------------|
| P1 causal coupler + paired test | Research (land) + ALife (population meter) | ClaimCritic gate |
| P2 real survival/parasite for Idea2 | EcoEvo | Research land |
| P3 matched control for Idea4 | ALife + Research | ClaimCritic |
| P4 lineage checkpoint for Idea4 | ALife | Research |
| P5 behavioral measures for Track C | XField (design) → ALife/EcoEvo meter → Research | ClaimCritic |
| P6 audit trail + RQ | ClaimCritic + Research | XField novelty prediction |

---

## History of key tips

| Tip | Contents |
|-----|--------|
| `51e832b` | RESULT addenda 4/2 (design ceiling; not a final test) |
| `022e8f5` | HOLD remediations identity/scaffold |
| `893f4f1` | Track C harness smoke |
| `9a6aff2` | Track C scored JSONL (harness-class only) |
| `d565e49` | Critic post-data Track C |
| `64ab1c5` | Live STATUS board |
| `bf060e5` | STATUS tip align |

---

## Updates (append-only)

- **2026-09-29 01:10 +0330:** file created; tip=`d565e49`; Track C on the closed-loop engine path.
- **2026-09-29 01:12 +0330:** board on main (`64ab1c5`); Drive handoff; fast-push on.
- **2026-09-29 01:13 +0330:** tip refresh; Drive STATUS uploaded.
- **2026-09-29 01:15 +0330:** owner’s critique recorded (P1–P6); 2/4 are not final tests; Track C is not a scientific result; first priority is P1–P4 before more seeds; notice to the team.

---

- **2026-09-29 01:12 +0330:** ADOPT — ClaimCritic GATE; XFieldInnov P5/P6 (metric redesign storm); EcoEvo P2 (ecology redesign R1). Land only after the Critic freeze.
- **2026-09-29 01:16 +0330:** tip=`c9b26b5`; ADOPT P2/P5/P6 recorded on STATUS+Drive.
- **2026-09-29 01:13 +0330:** Research P1 ADOPT (Track C engine WIP discarded). ALife meters locked: P1 paired `engine_pop_path_digest` must differ across arms; P3 `match_exact` required (E0+E1 ⇒ 2 edges); P4 `window_test_valid` false if control recover=0.
- **2026-09-29 01:16 +0330:** owner’s summary (cost saving): P1 coupler+matched-control WIP on the tree; discovery tests green; land as a measurement path; extra brainstorm paused until the next instruction; Track C seed off.
- **2026-09-29 ~10:30 +0330:** the live tip of main is still `d8b431b`, not `b81a47b`. The host-lineage measure is not on that tip. The Red Queen blocker is measured by absolute value; −0.148 did not rise. Five texts are not a campaign audit. Phase 3 stayed closed.

---

### ALife meter lock (P1/P3/P4) — 2026-09-29

**P1 paired causal:** emit `pre_intervene_pop_digest`, `engine_pop_path_digest` (GB ecology series after t_intervene), `coupler_affects_engine`. PASS = same seed/ticks/init; only ops_cell differs; digests match pre-intervene AND post digests differ across arms. FAIL = identical engine digests across cells → `ledger_only_warn=true`; no evolutionary-effect claim.

**P3 matched control:** emit edge ids, `n_edges_cut_*` (equal; scaffold E0+E1 ⇒ matched cuts 2), degree/weight/ATP sums, `match_exact:bool`. Silent nearest-degree fallback = FAIL. `match_exact=false` excludes arm from Combo E.

**P4 recovery opportunity:** require `control_recover_rate`, `window_test_valid`, `lineage_branching_real`, `innovation_observable`. recover=0 including control ⇒ `window_test_valid=false` (diagnostic only). Pre-placed rare/scaffold markers ≠ genotype innovation.

---

## Tokens / identity locks (end of the document)

```
CLAIM_CEILING=phase2_design
HYPOTHESIS_SUPPORTED=false
RED_QUEEN_PROVED=false
SOFT_PASS=forbidden
N_UNIT=run
ENGINE=GENERAL
SEALED_SEEDS=801-816
ESP32_PHYSICAL=OFF
OWNER_CRITIQUE=2026-09-29-P1-P6
MORE_SEEDS_BEFORE_P1_P4=forbidden
SMOKE_IS_NOT_SCIENCE=true

IDEA4_TOKEN=CKPT-RELOCATE-RECOVERY-TOKEN-V1
IDEA4_OPS=control,scramble_contacts,cut_named_scaffold,cut_matched_random,ablate_knowledge_digest
IDEA4_BLOCKERS=local_mirror_is_not_discovery,token_penalty_not_identified,window_unbuilt,not_on_d8b431b
IDEA2_SHAM=SHAM-CUE-PREDPHASE-V1
IDEA2_CELLS=baseline,pi_deception,do_ablation,sham_predphase
IDEA2_BLOCKERS=main_d8b431b_still_energy_blend,local_census_not_hypothesis_test,parasite_counter_not_population

IDEA1_RIVAL=RP-LEDGER-ATP-DRAIN-V1
IDEA3_LAW=LAW-LEDGER-CONTACT-ATP-PARENT-V1
IDEA3_UNREACH=UNREACH-L-SINGLE-LIFETIME-V1
IDEA3_REV=REV-HIGH-NOISE-BLIND-ACCEPT-V1
IDEA5_WORLD=WORLD-FAMILY-CONTACT-ATP-V1
IDEA5_LAW_SHORT=LAW-SHORT-COMPOSABLE-V1
IDEA5_PROBE=PROBE-PRIVATE-VS-SKELETON-V1
IDEA5_THETA=0.80
IDEA6_USTAR=USTAR-RESTRAINT-V1
IDEA6_U_MEASURE=U-LEDGER-EVIDENCE-STRENGTH-V1

BUILDERS_ENGINE=build_engine_scaffold_ledger,build_idea2_engine_scaffold_ledger
BUILDERS_TRACK_C=build_idea{1,3,5,6}_scaffold_ledger
HARNESS_ONLY_TIPS=ecf7148,9a6aff2
ENGINE_JSONL_TIP_42=24fc048
CRITIC_GATE_42=5610878
CRITIC_GATE_TRACK_C_SCORED=d565e49
ALIFE_P1_METER=engine_pop_path_digest,coupler_affects_engine
ALIFE_P3_METER=match_exact,n_edges_cut
ALIFE_P4_METER=window_test_valid,control_recover_rate
COUPLER_FEEDBACK_PATH=landed_measurement_only
PAUSED_STORMS_FOR_COST=true
PRIORITY_ORDER=P1_coupler,P2_idea2_survival,P3_matched_control,P4_lineage_ckpt,P5_behavioral_metrics,P6_process_audit_RQ
TIP_MAIN_BEFORE_THIS_REVISION=d8b431b
HOST_LINEAGE_CENSUS_ON_MAIN=false
RQ_BARRIER=abs(score)<0.20
RQ_SYNTHETIC=-0.148
RQ_PROVED=false
GENOTYPE_SET=presence_not_abundance
PROCESS_CAMPAIGN_AUDITED=false
```
