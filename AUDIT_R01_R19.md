# Audit and completion order for all of Genesis, for the lead, four coders, and two testers

Review date: 7 October 2026 — repo: `Parvaz-Jamei/codontrace-genesis`

Final commit reviewed: `9cd8c46b672b4a7ffd0fbb124e3813d97f4c18b5` (`9cd8c46`). Baseline for the broad run: `51d4d756f1c8a44308fa4a11a0240dd2820de384` (`51d4d75`). The pyproject version is `0.3.0b34`.

## 1. Aim and the main decision

Genesis is a general engine for digital evolution, execution, learning, and experiment. Red Queen is one of its research protocols, not the identity of the engine and not a permanent result of every run. The public page, the Analyst, and the reports must show every capability that is actually active.

**Accept a valid positive result. Accept a valid negative result too. Do not present an unrun or invalid result as negative.** Nowhere in the code may "Red Queen is always false" or "Red Queen must be true" be locked in. Acceptance depends on the hypothesis definition, measurement quality, controls, and the analysis criterion. State the result with the exact scope of that model and that experiment.

This document is the order to carry out the fixes; the changes are not yet applied in the repo. Reproduced findings, defects visible in the code, and topics that still need a follow-up audit are separated. A test or a hash by itself does not prove a behavioral connection. The absence of a static import by itself is not permission to delete an API.

## 2. Review status and evidence

The initial checkout was `51d4d75`. On the final fetch during the review, `origin/main` had moved to `9cd8c46`; a separate worktree was created and the full diff of six files was reviewed. That commit changes only three frontend files and three console backend files; the core, the scientific scripts, the replay registry, and the tools named in R02/R03/R06/R07/R08/R09/R13/R14/R15 are unchanged. The broad-run results belong to the baseline SHA; do not present them as a full-tree run of the new version. Console defects were matched against the new diff, and the new paths were tested separately. A structural scan covered 341 Python modules and 2420 tracked files; engine paths, the panel, scripts, tools, tests, and CI were inspected. Line-by-line reading of every file, and completion of every long test, is not claimed.

| Check | Observed result | Allowed interpretation |
|---|---|---|
| mypy strict on src, fresh run on both SHAs | no errors, 341 files | the earlier claim "mypy still has 6 errors" is not valid for this version |
| Ruff on src/tests/scripts/tools, both SHAs | 51 findings: src=7, tests=12, scripts=12, tools=20 | src/tests findings are inside the current CI lint scope; lint is still not clean |
| audit_genesis_references | pass | the tool's limited patterns were not found; this is not a guarantee that no dead code remains |
| audit_examples_integration | pass | the result of that same tool; not a behavioral run of every example |
| audit_evidence_consistency | pass | coverage and rules of that same tool; it does not replace reading each claim's raw file |
| check_core_boundary | pass | core import boundaries required by the tool are respected |
| audit_runtime_wiring with no result | 13 capabilities, passed=true | behavioral wiring is not proved; see section R02 |
| package-hygiene audit on the post-test checkout | fail because of local-run caches | no tracked cache was observed; do not call this result release contamination or an engine bug |
| earlier targeted tests on the baseline SHA | 105 passed, 3 failed in 43.37 seconds | three real regression/fixture failures remain; section R07 |
| earlier real run on the baseline SHA | 2 seeds, 30 generations, three arms; execution and diagnostics complete, validation failures empty | health of that limited run; not a conclusive result of a confirmatory study |
| replay of the run above | 180 arm-generations matched | two seeds × three arms × thirty generations; the scope of this run only |
| baseline panel build at 51d4d75 | TypeScript and Vite succeeded | baseline only |
| new panel build at 9cd8c46 | 12 TS2304 errors for DropdownMenu | new blocker, R16 |
| panel pytest on 9cd8c46 | 25 passed in 8.52 seconds | existing tests do not cover the new probe bugs |
| fresh full pytest | 2637 items collected; final result is at the bottom of the document | long tests ran under a limited budget; do not assume the remainder passed |
| probe that corrupts execution.json with exit=0, both SHAs | the panel showed COMPLETED | reproduced bug R04 |
| probe of ZIP output with a symlink outside the run, both SHAs | an external sentinel file entered the ZIP | reproduced bug R05; only synthetic data was used |

Real graphical QA in a browser was not completed in this review. Design quality, responsive layout, RTL, accessibility, and every interaction state must be confirmed with the phase-4 scenarios and with before/after images.

## 3. Mandatory rule before any work: fresh code, a scientific search, and an innovation record

The lead records the reference SHA before splitting the work. Each agent, before changing a file:

1. `git fetch origin`, check branch/HEAD and the diff against the lead's reference; work on the latest designated base, with no merge that coworkers have not been told about.
2. Search the code with `rg`: the definition, every caller, the public API path, serializer/deserializer, replay policy, UI, tests, and artifact consumers. A similar name or a README does not stand in for a real caller.
3. For a scientific change: search for and read at least the relevant primary paper and the closest similar work; for an engineering change, check the official docs of the dependency version that is actually in use. The number of sources by itself is not a quality criterion.
4. Record in `research_notes/<issue_id>.md`: date, query, URL/DOI, the section used, tool version, model assumptions, the closest precedent, the proposed difference, a testable prediction, the limitation, and the decision.
5. If a direct solution is not enough, run an interdisciplinary brainstorm: evolution + causal inference + software testing + control/signal + information theory + logic/formal verification, as the problem requires. The proposed solution must have a mechanism and an experiment.
6. "Not found in search" is not the same as "never done before". A claimed innovation is recorded only after the closest work has been examined and method, data, cost, and result have been compared.

Ongoing work such as Digital Red Queen and DEI shows that the combination of an LLM, competitive evolution, and QD already has precedent. Genesis's opportunity has to be specified in its own mechanism, causal contract, replay, generalization, resource limit, or precise measure; not merely in the title "LLM + evolution".

## 4. Team ownership and the shared contract

| Member | Primary owner | Required reviewer |
|---|---|---|
| Lead | reference SHA, priority, shared contracts, work split, merge, and closing an issue with evidence | both testers |
| Coder 1 | runtime, identity and lineage, real policy consumption, replay, intervention in the mechanism | tester 1 and coder 2 |
| Coder 2 | measures, assay, scientific protocol, analysis, reference/engine backend, hypothesis status | tester 2 and coder 1 |
| Coder 3 | API, orchestration, run status, artifact/ZIP, provenance, Analyst/LLM | tester 1 and coder 4 |
| Coder 4 | public panel, forms, consumed schemas, live data, PWA, RTL, and UX | tester 1 and tester 2 |
| Tester 1 | unit/integration, fault injection, property, lifecycle, API/UI, and regression | lead |
| Tester 2 | an independent reference for the measures, synthetic control, scientific control, seed analysis, and independent replay | lead |

The lead first gets the coders to agree the schemas for `RunState`, `FeatureExecutionRecord`, `MetricRecord`, `HypothesisAssessment`, and `ArtifactManifest`; five parallel systems do not need to be built. Have one contract and a versioned migration. Coders must not change a shared file at the same time without coordination. Testers build an independent oracle; copying the implementation formula into the test does not count as independent confirmation.

## 5. Specific defects and the fix order

### R01 — permanent lock on the result and on panel identity, high priority

**Direct evidence:** `src/codontrace/console/chat.py` contains the phrases `NEVER proven`, `strictly locked to false`, and permanently negative replies. `console/src/lib/genesis/copy.ts` presents the result as permanently false in claim, releaseNote, and helpZip; the Persian copy has the same bias. Multiple scripts emit a constant boolean. The compiled asset carries the same text.

**Fix:** coders 2 and 3 connect the evidence evaluator to the result; coder 4 removes the blanket phrase from the public header/sidebar and from unrelated help. The public page shows capabilities, the selected run, and measurement health. A hypothesis report belongs only in the related protocol. The Analyst reads the verdict from a valid assessment, not from a permanent-result prompt.

### R02 — the wiring audit claims more than its evidence supports, high priority

**Evidence:** `genesis/runtime_wiring_audit.py` has only 13 features in the catalog. The conditions `not result_payload or ...` and `not manifest_map or ...` make reachable=true even when there is no result. `tools/audit_runtime_wiring.py` runs exactly this mode and returns passed=true.

### R03 — twelve settings exist at digest level, not as proof that the mechanism ran

### R04 — an execution error is turned into success, reproduced

### R05 — ZIP output crosses the run boundary, reproduced

### R06 — after the ID-collision fix, lineage may attach to the wrong history (fixed on main)

### R07 — incomplete assay validity and three broken positive tests (fixed on main)

### R08 — C5 is the wrong random reference, and the measures' meaning is ambiguous (fixed on main)

### R09 — the boundary between the reference model and the real engine is hidden

### R10 — the panel run form does not match the real command

### R11 — the Analyst does not consume real data correctly (fixed on main)

### R12 — lint, frontend version, and the release criterion

### R13 — the replay/digest contract does not match the current classes, reproduced

### R14 — the cost of producing the report/hash for a small run; needs profiling

### R15 — the release-ZIP builder walks output and local files into the archive, high priority

### R16 — the panel build is broken at the new commit; immediate blocker (fixed on main)

### R17 — pause records the parent status, but the workers keep going

### R18 — a remote update reaches the handler without a separate authorization

### R19 — the new LLM fallback is an ambiguous contract and a new default

## 7. Five execution phases, each with its own output and gate

### Phase 1 — baseline and contracts
The lead locks the SHA, the environment, and the dependency extras. R16, the build blocker, and R18, the update authorization, are reviewed and closed in the first fix batch. Coders 1/2 complete the capability matrix and R02/R03; coder 3 the run and artifact schema; coder 4 the launch schema and the hypothesis UI. Tester 1 reproduces R04/R05/R06/R10 with independent fixtures; tester 2 inventories the measures and the positive controls.

### Phase 2 — core and a real connection
### Phase 3 — measures and impartial scientific acceptance
### Phase 4 — a professional public panel and a connected Analyst
### Phase 5 — cleanup, regression, and seal
