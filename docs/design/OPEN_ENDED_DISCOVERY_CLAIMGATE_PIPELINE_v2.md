# Differentiating goal: open-ended discovery + a strict scientific audit

**Version:** 2.0 | **Last update:** based on a direct audit of the repo code + three rounds of literature search
**Changes relative to the previous version:** more precise citation, addition of a claim / risk / stop-criterion ladder, a precise design of the negative control for discovery, physical-safety considerations, a code draft.

---

## Contents
1. The main problem · 2. The differentiating claim · 3. Map of existing pieces · 4. Target architecture · 5. Why this architecture · 6. Build stages (with an exact completion criterion) · 7. Precise design of the negative control for discovery · 8. The ESP32 add-on · 9. 2026 coding style · 10. Risk register · 11. Stop/failure criterion for the whole program · 12. Physical-safety considerations · 13. Glossary · 14. Honest evaluation of the document

---

## 1. The main problem we are solving

Leading projects in open-ended search (ASAL, OMNI-EPIC) use a foundation model to propose/evaluate new worlds. The shared problem:

> When the model says "this discovery is interesting," there is no formal process that proves the discovery is real, rather than a chance artifact or a bias of the evaluator model itself.

**Fresh evidence (2026)**: the paper by Flageat, Janmohamed, Lim & Cully, *"Exploring the Performance-Reproducibility Trade-off in Quality-Diversity"* (IEEE Transactions on Evolutionary Computation, vol. 30(1), pp. 286–295, February 2026; arXiv:2409.13315) has formally shown that in QD algorithms there is a real trade-off between search efficiency and reproducibility. That is, this scientific community has only recently accepted that this problem is real — the timing of this project is precisely aligned with the field's new direction.

## 2. Differentiating claim (precise, not exaggerated)

- **Repeated**: foundation-model-guided search on a cheap substrate. Root: MAP-Elites (Mouret & Clune, arXiv:1504.04909, 2015) → formalized as Quality-Diversity Optimization (Chatzilygeroudis, Cully, Vassiliades & Mouret, book chapter, Springer, 2021) → the foundation-model-centered version: ASAL (Kumar et al., 2024), OMNI-EPIC (2024).
- **New**: tying every output of this search to a mandatory audit pipeline (preregistration → ablation → negative control → replay → an explicit claim ceiling) before it enters the official record.
- **Claim**: not "a better engine," not "a better search" — "the only system that treats open-ended discovery like an ordinary scientific claim, not like a demo."
- **Explicit claim boundary (what this project does not claim)**: this architecture does not prove that a discovery is "intelligent" or "truly open-ended"; it only proves that the discovery has been separated from chance/artifact. The claim ceiling is always set by the claim-gate, not by this document.

## 3. Map of existing pieces (based on a real code audit)

| Piece | Status | Role in the target architecture |
|---|---|---|
| `quality_diversity.py` | ✅ complete | archive that keeps confirmed discoveries |
| `qd_search.py` | ✅ complete — active loop (sampling, offspring, evaluation, feedback) | replace simple mutation with a proposal from an external model |
| `innovation_protection.py` | ✅ complete | prevent early deletion of promising discoveries |
| `discovery.py` / `discovery_runner.py` | ⚠️ contract only | turn into a call to the audit pipeline |
| `discovery_witness.py` | ⚠️ skeleton only | official record of the result of each audit |
| `open_endedness.py` | ✅ measurement (MODES-style) | numerical criterion of "novelty" |
| `claimgate/` | ✅ complete, tested on external data (Avida) | final adjudication of each discovery |
| `hard_experiment_01.py` | ✅ complete, level 3 proved | audit template for each new discovery |
| external-model interface for proposals | ❌ missing | the only piece that is truly lacking |
| **negative control for QD discovery** | ❌ missing (section 7 of this document designs it) | prevent acceptance of a chance discovery |

## 4. Target architecture (the full pipeline)

```
1. qd_search.py runs the search loop
2. Instead of simple mutation → call the external model: "propose a new material/behavior"
3. We test the proposal on a very small cheap run (S1)
4. If open_endedness.py gave a sufficient "novelty" score → innovation_protection.py protects it
5. Before any claim: discovery_runner.py calls the HARD_EXPERIMENT-like pipeline
   (preregistration → treatment/ablation/negative-control → replay → statistics)
6. claimgate/auditor.py sets the final claim ceiling
7. Only if it is confirmed → it enters quality_diversity.py, the official archive
```

## 5. Why this architecture, and not something else

- **The substrate stays cheap** — the lesson of ASAL: the model must not sit inside the heavy loop.
- **The archive stays bounded** — the lesson of OMNI-EPIC: intelligent retrieval, not "infinite material."
- **No discovery enters the record without an audit** — the only part that is in no competitor.

## 6. Build stages (with an exact completion criterion for each)

### Wave A — `discovery_runner.py`
```python
def run_discovery_pipeline(
    candidate: CandidateSpec,
    *,
    scale: Literal["S1", "S2", "research"] = "S1",
) -> DiscoveryAuditReport: ...
```
**Completion criterion (Definition of Done)**: the function above runs on at least 3 manual candidates (not from the model), produces an output that has a digest, and has a unit test that correctly detects reject/accept. **Without this criterion, the wave is not counted as finished.**

### Wave B — external-model interface
```python
class NoveltyProposer(Protocol):
    def propose(self, archive_summary: ArchiveSummary) -> CandidateSpec: ...
```
**Completion criterion**: at least two implementations of this Protocol exist — one real (an external model), one fake/random for tests (`RandomProposer`) — so that the pipeline's behavior can also be tested without the cost of a model call.

### Wave C — `discovery_witness.py`
`CandidateSpec` and `DiscoveryAuditReport` as `@dataclass(frozen=True, slots=True)`. External data (model/ESP32) pass through a Pydantic layer before conversion to the internal dataclass.
**Completion criterion**: every witness record has a `sha256` digest that matches the content of the record (an automatic test checks this).

### Wave D — a small experimental campaign
3 to 5 proposed discoveries, with the negative control of section 7.
**Completion criterion**: a report with the reject/accept percentage, even if 100% are rejected — being rejected is also data, not a failure.

### Statistical testing
The existing functions (`paired_effect_size`, `bootstrap_ci_paired`, `exact_sign_flip_permutation_p`) are tested with **Hypothesis** (example: `paired_effect_size` never returns NaN when the variance is zero).

## 7. Precise design of the negative control for QD discovery (the previously missing section)

The problem that occurred in HARD_EXPERIMENT_01 with `capsules_shuffled` (a weak negative control, preserving half of the usefulness) **can repeat exactly here too** if it is not designed precisely. Three levels of negative control are required, not one:

| Control | What it rejects | Precise example |
|---|---|---|
| `proposer_random` | Does the model really propose better than chance? | `RandomProposer` samples the same parameter space at random |
| `proposer_shuffled_archive` | Does the model really use the archive summary, or does it ignore it? | the same model, but `archive_summary` is scrambled/permuted before it is sent |
| `archive_no_op` | Does the act of archiving itself (without meaningful content) produce an artificial score? | a completely neutral candidate (with no real effect on the world) enters the same pipeline; we see whether it is accepted |

**Decision rule**: a discovery receives a ceiling above `runtime_observation` only when it has done meaningfully better than each of the three controls above — exactly aligned with what we learned in final HE01 (v6).

## 8. Optional add-on: connection to real cheap robots (ESP32)

### Architecture
```
Main engine (full processing of evolution) → movement command → ESP32 (execution + sensor only) → real data → main engine (real fitness)
```
The ESP32 never mutates or selects — it is only a thin execution/sensing layer.

### Precise quantitative evidence (this time with a real number)
Koos, Mouret & Doncieux, *"The Transferability Approach: Crossing the Reality Gap in Evolutionary Robotics"* (IEEE TEC, 17(1), pp. 122–145, 2013): on a quadruped robot, a controller that had been optimized only in simulation walked 1.29 meters in simulation but only 0.41 meters on the real robot (a sharp drop = reality gap). With the "transferability" method (Transferability), the result became 1.19 meters in simulation against 1.09 meters in reality — **with only 11 tests on the real robot against 200,000 evaluations in simulation.**

**Direct lesson for this project**: thousands of physical tests are not required. 10 to 20 targeted tests on a real robot, if they are chosen intelligently (not at random), are enough for an initial validation.

### Technical prerequisite
Simple firmware (Arduino/MicroPython): `move(left, right, duration)`, `read_sensor() -> {distance, light, bump}`. Python adapter: `adapters/esp32_bridge.py`, on the same pattern as `claimgate/adapters/`.

### Place in the overall map
A separate, optional wave (Moj-e), only after digital waves A through D have stabilized.

## 9. Up-to-date coding style (2026)

| Pattern | Why it fits |
|---|---|
| `typing.Protocol` instead of deep inheritance | `NoveltyProposer`, `EvidenceAdapter` must be Protocols |
| `@dataclass(frozen=True, slots=True)` | for `CandidateSpec`, `ClaimgateBundle`, `DiscoveryAuditReport` — immutability consistent with "untouched evidence" |
| Pydantic only at the boundary with the untrusted world | raw data from ESP32 / an external model — exactly where the `bundle_from_avida_runs` bug (selection of the wrong column) could have been found sooner with an explicit validation layer |
| Ports & Adapters (Hexagonal) | you already have it! The `claimgate/adapters/` folder is exactly this pattern — only generalize it |
| Ruff + Pyright/mypy, a gate in CI | aligned with the existing `BACKLOG.md` (1273 lint, 263 type) |
| Hypothesis for statistical tests | explained under wave D |

## 10. Risk register

| Risk | Likelihood | Effect | Mitigation |
|---|---|---|---|
| The external-model call becomes costly/slow, and we fall back into the previous deadlock | medium | high | limit the call rate (for example once every 50 generations), not every generation |
| The negative control (section 7) is itself incompletely designed, as in the `capsules_shuffled` experience | medium | high | run all three levels of negative control together, not only one |
| ESP32 starts before the digital waves have stabilized (the temptation of hardware appeal) | high | medium | explicit rule: zero lines of ESP32 code before Wave D is Done |
| The external model gives proposals that cannot be executed (outside the engine's physical constraints) | medium | low | the Pydantic layer rejects them before they reach the simulation |
| The external-model API cost goes outside the budget | low–medium | medium | a specified call ceiling in each campaign, recorded in the witness |

## 11. Stop/failure criterion for the whole program (not only for each wave)

This project must be stopped or redesigned if:
- After 3 complete campaigns (wave D, section 6), **zero** discoveries clear all three negative controls of section 7 — meaning the external model has no added value relative to chance.
- The cost of each model call plus the S1 test becomes so high that a 5-candidate campaign takes more than a few hours (a sign of returning to the previous deadlock).
- ESP32 (section 8), after 20 real tests, still does not make the STR-disparity (the simulation–reality gap) better than the state without the transfer method.

These criteria were written in advance so that the stop decision is not taken emotionally or too late.

## 12. Physical-safety considerations (for section 8)

- Small robots with low-voltage DC motors/servos are usually low-risk, but: keep the motor power supply separate from the ESP32 (according to the standard 2026 hardware guide — do not put it on the same 5-volt pin, or else reset/burnout).
- Put a physical emergency cut-off switch (not only a software one) on every experimental robot.
- Do the initial tests with the robot on a fixed/enclosed surface, not in the open, so that unpredicted behavior (caused by the reality gap) does not cause damage.

## 13. Glossary

- **QD (Quality-Diversity)**: searching at the same time for quality and for behavioral diversity, not only for the best solution.
- **ASAL**: Automated Search for Artificial Life — using a foundation model to discover interesting ALife simulations.
- **OMNI-EPIC**: generating a new environment/task in code, filtered by an "interestingness" criterion.
- **MODES**: a framework for measuring complexity/open-endedness in ALife.
- **Reality Gap / STR Disparity**: the gap between simulated behavior and real behavior on hardware.
- **ADF**: Automatically Defined Functions — an evolvable functional/logical unit (Koza).

## 14. Honest evaluation: how much is this document worth by itself?

**Without execution, only as a document:**
- Scientific/empirical value: nearly zero — no data have been produced.
- Orienting value: high — a specific map, a completion criterion, the risks, and a stop criterion are specified in advance; this itself blocks many of the previous traps.
- Value for a conversation with a real researcher: high — the level of detail (completion criterion, risk, safety) shows that there is serious engineering thought behind it.
- **Important point**: the real value starts only with the execution of wave A. This version is more complete, but it is still not code.

---
*Prepared from a direct audit of the CodonTrace Genesis repo code and the literature: Mouret & Clune (arXiv:1504.04909, 2015); Chatzilygeroudis et al. (Springer, 2021); ASAL — Kumar et al. (2024); OMNI-EPIC (2024); Flageat, Janmohamed, Lim & Cully (IEEE TEVC 30(1), 2026; arXiv:2409.13315); Koos, Mouret & Doncieux (IEEE TEC 17(1):122-145, 2013); the 2026 Python style guide.*
