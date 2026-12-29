# CodonTrace Genesis

<p align="center">
  <img alt="CodonTrace Genesis — a laboratory for digital evolution" src="docs/assets/codontrace-genesis-banner.png" width="1200">
</p>

<p align="center">
  <a href="https://pypi.org/project/codontrace/"><img alt="PyPI" src="https://img.shields.io/pypi/v/codontrace?label=PyPI"></a>
  <a href="https://pypi.org/project/codontrace/"><img alt="Python versions (PyPI classifiers)" src="https://img.shields.io/pypi/pyversions/codontrace?label=Python"></a>
  <a href="https://github.com/Parvaz-Jamei/codontrace-genesis/actions/workflows/ci.yml?query=branch%3Amain"><img alt="CI on main" src="https://github.com/Parvaz-Jamei/codontrace-genesis/actions/workflows/ci.yml/badge.svg?branch=main"></a>
  <a href="https://doi.org/10.5281/zenodo.20336664"><img alt="DOI" src="https://zenodo.org/badge/DOI/10.5281/zenodo.20336664.svg"></a>
  <a href="https://github.com/Parvaz-Jamei/codontrace-genesis/blob/main/LICENSE"><img alt="License AGPL v3+" src="https://img.shields.io/badge/License-AGPL%20v3%2B-blue.svg"></a>
</p>

<p align="center">
  <strong>A world small enough to replay, and a claim strict enough to refuse itself.</strong><br>
  Research software. Not a proof of intelligence, and not a biological result.
</p>

CodonTrace Genesis is a laboratory you can run twice and get the same world back.

You set down a small place. Simple agents eat, survive, and reproduce. The energy of each birth comes out of the parent. The questions are evolutionary: does an antagonist push a lineage somewhere new, does a costly behavior hold its ground, does a line recover after its path is cut. The library exists so those questions can be asked without the answer being talked into shape afterwards. A birth names its parent. A checkpoint is the moment it was taken, not whatever the run became later. A number is stored beside the only scope it is allowed to have.

The aim is not to announce a Red Queen, an open-ended mind, or a medical device. The aim is a digital-evolution engine whose ledgers, forks, and verdicts stay weaker than the temptation to overclaim them. Four words are allowed at the end of a test, and only one of them is support, and only inside the model that was actually run: `SUPPORTED_IN_MODEL`, `FALSIFIED_IN_MODEL`, `INCONCLUSIVE`, `BLOCKED_MEASUREMENT`. On the 29 September 2026 ledger, the Red Queen is not proved. That ledger is the record of that program. It is not a permanent verdict for every later experiment.

Domain modules sit beside that life-loop. They do not replace it. The installable package is `codontrace`. Product naming for contributors lives in [`CONTRIBUTING.md`](CONTRIBUTING.md) and [`STYLE.md`](STYLE.md).

---

## Local scientific tools

The local console has read-only scientific tools for recorded trajectories, seed comparisons, time-shift matrices, Price terms, mathematical output and reproduction code. Analysis is available for paused, stopped, failed and completed runs as well as live runs. A compatible local LLM can call these tools; charts and calculations run on the host. Inspecting other projects or board processes requires an explicit request.

T01–T05 are standalone **REFERENCE pilots**, not Genesis VM experiments. T11 has an **ENGINE calibration** route. Unimplemented adapters remain disabled. Recorded scientific support is accepted within its validated protocol and model; historic ledger flags are not universal conclusions about later runs.

Every run has its own card, counters, metrics, controls and chat thread. Pause/resume wait for worker acknowledgement. Restart (or play after stop/failure) creates a fresh run with the original parameters and preserves prior data; removing a run requires stopping it first. Default charts use that run alone; seed comparisons are explicit.

See [implementation, scientific scope and local acceptance checks](docs/LOCAL_SCIENTIFIC_CONSOLE.md).

## How to read a result

A number in this repository is not a conclusion. A standing verdict is one of four words, and only one of them may be attached to a test:

`SUPPORTED_IN_MODEL` · `FALSIFIED_IN_MODEL` · `INCONCLUSIVE` · `BLOCKED_MEASUREMENT`

The record of the 29 September 2026 program is [`docs/experiments/2026-09-29/VERDICT_LEDGER_V1.json`](docs/experiments/2026-09-29/VERDICT_LEDGER_V1.json). On that ledger `hypothesis_supported` is false and `red_queen_proved` is false. Those two flags belong to that ledger. A later experiment reports its own verdict. The confirmatory campaign of that ledger is not open. A green workflow is not a scientific result. The CI badge reports the `CI` workflow on `main`: full pytest on Python 3.11–3.14, with line and branch coverage collected on 3.14 (the total is printed in that run's summary and coverage.xml is uploaded; no coverage service is configured), and gating `ruff` and `mypy --strict` on `src`. `mypy --strict` covers every package under `src`, including `codontrace.swarm`, with no per-package relaxation.

| Record | Standing verdict | What the scope actually is |
|---|---|---|
| RQ-1 time shift | `INCONCLUSIVE` | Seeds 5706–5708 were rerun at the locked commit `6187ff4`, which is in this repository (an earlier note said it was not; that was wrong). The runner was unchanged, and a control rerun of 5701 matches the archived raw exactly. The raw and an eight-seed rebuild are in `confirmatory/restored_2026-10-21/`. On all eight seeds, 3 of 8 receive the support label and the locked pattern is not met. The current-engine files under `closure_2026-10-03/` remain separate summaries with `INCOMPLETE_PROVENANCE`. |
| RQ-3 adaptation route | `INCONCLUSIVE` | Seeds 21001 and 21011 remain energy-confounded pilots. Seeds 21061–21063 now have current-engine summaries under `closure_2026-10-03/`. On those three seeds the coevolving common-window share ends at 0 and does not beat the frozen arm. The files are `INCOMPLETE_PROVENANCE`: they do not replace the older quotation, and they do not support the hypothesis. |
| D-2 recovery window | `BLOCKED_MEASUREMENT` | The locked 1.25× endpoint for three consecutive boundaries was not reached by the positive control. Zeros on the arms do not falsify an intervention. An earlier `FALSIFIED_IN_MODEL` is retained history, not the standing verdict. |
| Sex-cost bracket | `INCONCLUSIVE` | The measured bracket c* in (1.1, 1.2] belongs only to `infection_cost=0.4`, 400 generations, host cap 400, parasite cap 16, turnovers {1, 6, 12}, seeds 8000–8099. It is not the classical two-fold cost of sex, and it is not a result for other regimes. |
| Causal tape | `INCONCLUSIVE` | A 63–65% share is an estimator label on a synthetic fitness map. It is not an organism-level result. The tested difference is a noise-free mutation-draw intervention: an instrument check, not a do-calculus demonstration on a living population. |

The Red Queen is the biological hypothesis these records are *about*. None of them establishes it, in the model or outside it. Open-ended intelligence and a Tokyo Type 1 *pass* stay blocked. Measurement of a trajectory is not a pass.

---

## Figure style

Figures in this file use one palette. A later diagram should reuse these parameters rather than invent a second visual language.

| Token | Value | Role |
|---|---|---|
| `ink` | `#142033` | Text on a node |
| `rule` | `#1f4e79` | Borders and arrows |
| `wash` | `#e7eef8` | Primary node fill |
| `paper` | `#f3efe6` | Secondary node fill |
| `caution` | `#8a4b2f` | A blocked or non-claim node |
| `face` | `ui-sans-serif, system-ui, sans-serif` | Figure type |
| `size` | `15px` | Figure type size |

```mermaid
%%{init: {'theme':'base','themeVariables': {'primaryColor':'#e7eef8','primaryTextColor':'#142033','primaryBorderColor':'#1f4e79','lineColor':'#1f4e79','secondaryColor':'#f3efe6','tertiaryColor':'#f7f5f0','fontFamily':'ui-sans-serif, system-ui, sans-serif','fontSize':'15px'}}}%%
flowchart LR
  world["World tick<br/>eat, survive, reproduce"] --> ledger["Ledgers<br/>energy, contact, birth, death"]
  ledger --> freeze["Checkpoint<br/>frozen at capture"]
  freeze --> digest["Digest<br/>recomputed on read"]
  digest --> gate["Claim gate<br/>scope written beside the number"]
  gate --> verdict["One standing verdict"]
```

The path above is an engineering path. Reaching the last box does not promote the run.

```mermaid
%%{init: {'theme':'base','themeVariables': {'primaryColor':'#e7eef8','primaryTextColor':'#142033','primaryBorderColor':'#1f4e79','lineColor':'#1f4e79','secondaryColor':'#f3efe6','tertiaryColor':'#f4e4dc','fontFamily':'ui-sans-serif, system-ui, sans-serif','fontSize':'15px'}}}%%
flowchart TB
  unit["One unit<br/>history, seed, run, intervention"] --> interval["Student-t interval<br/>defined, and not covering zero"]
  interval --> floor["At least 16 independent units<br/>the ClaimGate seed floor"]
  floor --> isolated["Isolation verified<br/>settings differ only on the target factor"]
  isolated --> allowed["Eligible to be discussed as in-model support"]
  allowed --> blocked["Still blocked<br/>AGI, consciousness, Tokyo Type 1 pass,<br/>biological Red Queen proved"]
  classBlocked["A checkpoint of the same unit"] -.-> unit
  slopeBlocked["A non-zero slope, with no own-lag baseline"] -.-> blocked
```

A checkpoint is not a second replicate (that would be pseudoreplication). A slope is not a predictive gain in the Granger sense: the comparison is a restricted regression on the target’s own lag against an unrestricted regression that also includes the source. This library reports the fractional drop in residual sum of squares. It does not report an F test, and an empty control list leaves the result a `confounded_candidate`.

---

## What the current model refuses to mix up

These are contracts of the software. They are not findings about organisms.

| Contract | What is computed | What it is not |
|---|---|---|
| Energy | A child’s energy is debited from the parent. Maintenance, death, and seat-cap removal are recorded as losses. Without a source, total energy does not rise. | An implicit gift of ATP at birth. |
| Within-class lag | Association after removing the class mean, and after removing a shared trend. The time count is the number of paired times, not classes times times. | The historical pooled Pearson. That score is kept under its own name. A constant mirror can still give correlation −1 and `pass_prelim`. That pass is not temporal evidence. |
| Association | Support requires a real contrast: both sides present, a finite test, and no invented zero for a missing group. | A label of support on an empty cell. |
| Interval | A Student-t critical value from the tail probability. One observation, or a sample with no residual variance, has a point and no interval. A bootstrap percentile may exclude zero for a claim only at the auditor floor of 16 runs, the same floor as ClaimGate level 4. | The old cliff that used 1.96 once the degrees of freedom passed 30, or a one-run interval treated as evidence. |
| Experimental unit | `(history_id, seed)` identifies the independent history block for one estimand. Run aliases and later checkpoints do not add replicates. Different interventions require separate reports or an explicitly designed dependent analysis. | Renaming runs or interventions to turn one history into sixteen independent replicates. |
| Prediction | Fractional SSE reduction against the target’s own lag. `tested_lags` lists only lags that were fit. | The absolute slope of the source, or a causal claim. |
| Time-shift archive | The feature map is a proxy over a private copy. Reads recompute the digest. Replacing a tick requires `revise(reason=...)` and keeps the superseded snapshot. | A frozen dataclass whose dict can still be edited, or a silent overwrite of history. |
| Checkpoint | State is frozen at capture. Restore checks seed, spec digest, and payload version. `exact` is true only when the frozen continuation matches. | A live reference to the parent, or a digest that ignores a field the resume can still change. |

The historical estimators stay in the tree so an old number can be reproduced and then not reused as the corrected estimand. A locked WAVE classifier that still reads `pass_prelim` does not set `red_queen_proved`.

---

## What it is

- A Python research library for controlled digital-evolution and artificial-life experiments.
- A replay and audit layer: specs, runtime digests, manifests.
- Mechanism instrumentation: ablations, treatment and control, delayed outcomes.
- A claim-gated workflow. A software capability and a runtime observation are allowed. A strong scientific conclusion is not auto-promoted.
- One biomedical port and one hardware arm on that same auditor. Further modules attach without a second engine.

## What it is not

CodonTrace Genesis is **not** currently presented as:

- proof of artificial general intelligence, consciousness, or collective intelligence
- proof of open-ended intelligence, or a Tokyo Type 1 *pass*
- a biological evolution simulator or a wet-lab chemistry engine
- a replacement for Avida, MABE, DEAP, QDax, or pyribs
- a physical-robot platform (`SimEsp32Bridge` is an engineering stub)
- a medical device, SaMD, IVD, FDA or CE clearance, or an ASME V&V 40 certification
- an Avida or MABE campaign runner (those ClaimGate adapters stay skeletons until audited published tables exist)

Claims have to pass evidence gates. See [`CLAIMS.md`](CLAIMS.md) and [`docs/WHY_NOT_INTELLIGENCE_YET.md`](docs/WHY_NOT_INTELLIGENCE_YET.md).

---

## Status

| Field | Current status |
|---|---|
| Package | `codontrace` |
| Git identity | `0.3.0b37`, the `[project].version` in `pyproject.toml`. |
| Published GitHub releases | [Release history](https://github.com/Parvaz-Jamei/codontrace-genesis/releases). Latest GitHub release: [`v0.3.0b36`](https://github.com/Parvaz-Jamei/codontrace-genesis/releases/tag/v0.3.0b36). |
| PyPI distribution | [Published package and version history](https://pypi.org/project/codontrace/). Local source changes require installation from this checkout to use the patched console. |
| Python | 3.11–3.14 |
| DOI | Concept DOI [`10.5281/zenodo.20336664`](https://doi.org/10.5281/zenodo.20336664); latest software archive is [`10.5281/zenodo.25490517`](https://doi.org/10.5281/zenodo.25490517) (`v0.3.0b36`), not a campaign archive. Earlier archives stay put: [`10.5281/zenodo.25433064`](https://doi.org/10.5281/zenodo.25433064) (`v0.3.0b35`), [`10.5281/zenodo.25432890`](https://doi.org/10.5281/zenodo.25432890) (`v0.3.0b34`), and [`10.5281/zenodo.20337435`](https://doi.org/10.5281/zenodo.20337435) (`v0.3.0a2`). |
| License | AGPL-3.0-or-later |
| HE01 | SCHEMA v7 locked. Ceiling at most `intervention_supported` when the full rule holds. |
| HE02 | Research null after analysis v1b. Ceiling stays `runtime_observation`. |
| HE03 | Code and preregistration are present. `results_v1` is absent on purpose. |
| Claim ceiling | Research software and evidence infrastructure. |

### Phases A–L

Phases A–G are the earlier `0.3.0b3` substrate. Phases H–L, HE01 SCHEMA v7, and the discovery ClaimGate pipeline shipped in public `0.3.0b4`.

| Phase | What landed | Ceiling |
|---|---|---|
| **A** | Darwinian life-loop (`life_loop_world`: eat, survive, asexual reproduction) | `runtime_observation` |
| **B** | Sexual recombination, opt-in; defaults stay asexual | `runtime_observation` |
| **C** | Fluctuating environment: chemostat, regimes, patches | `runtime_observation` |
| **D** | Multi-generation evidence; Tokyo Type 1 *measurement* only | `oee_measurement_only` |
| **E** | Capsule, memory, role, and deme substrate, opt-in | `runtime_observation` |
| **F** | Multi-seed deme payoff; division-of-labor *metrics* | `runtime_observation` |
| **G** | Named-materials overlay, opt-in | `runtime_observation` |
| **H** | Literature retrieval; communication-ablation and group-versus-individual harnesses | `runtime_observation` |
| **I** | Held-out partners; evolved division of labor; multilevel outcome; export-of-fitness scaffold | `runtime_observation`; smoke never earns a flag |
| **J** | Independent digest replay; Price-equation scaffold | `collective_intelligence_candidate` only with the full honest flags, including replay |
| **K** | Coordination-instruction analog; CPU-delay harness; conflict-suppression hooks | `runtime_observation`; smoke never earns |
| **L** | Analogs of Avida messaging and deme groups | `runtime_observation`; an analog, not an Avida port |

Still blocked: bare `collective_intelligence`, `intelligence`, AGI, `tokyo_type1_passed`, and Avida replacement. Smoke never sets ClaimGate flags. Digests are never invented.

---

## Installation

Python 3.11–3.14. CI smokes Ubuntu, Windows, and macOS on that range. The PyPI wheel is `codontrace==0.3.0b36`, built from the `v0.3.0b36` release. An editable install of `main` prints the git identity from `pyproject.toml`.

```bash
pip install codontrace==0.3.0b36
```

```bash
pip install "codontrace[research]==0.3.0b36"
pip install "codontrace[causal]==0.3.0b36"
pip install "codontrace[qd]==0.3.0b36"
pip install "codontrace[swarm]==0.3.0b36"   # MQTT 5 bridge (paho-mqtt)
```

From source, which may be ahead of PyPI:

```bash
git clone https://github.com/Parvaz-Jamei/codontrace-genesis.git
cd codontrace-genesis
python -m pip install -e ".[dev,research,causal,qd]"
python -c "import codontrace; print(codontrace.__version__)"
```

A PyPI install contains the library only. The pre-registered experiments
(HARD_EXPERIMENT_01 to 03), their committed result files, the print-only
scripts in `examples/`, and the test suite read files from `docs/`,
`examples/` and `tests/`, so they need a clone of this repository, and
commands that use them should be run from the repository root. For example,
`python examples/genesis_hard_experiment_01.py` fails with "missing
preregistration file" in a wheel-only environment.

Do not treat the version tuple as a phase fence, and do not tag or publish from a red or queued CI.

---

## Quick start

The beginner API returns the agent, the world, the trace, and an optional explanation.

```python
from codontrace import WhiteBoxAgent, World2D

world = World2D.from_ascii("""
....
.A*.
....
""")

agent = WhiteBoxAgent.from_world(world, genome="101111000", initial_atp=5.0)
result = agent.run_trial(world, steps=3, explain=True)

print(result.agent.position)
print(result.explanation.summary if result.explanation else "no explanation")
```

A research run uses an explicit spec. Empty research defaults are not a life-loop: `ResourceConfig.density=0` and a same-cell reproduction rule do not make a Darwinian substrate. Use the preset.

```python
from codontrace.genesis import GenesisEngine, GenesisRuntimeProfile

spec = GenesisRuntimeProfile.life_loop_world(seed=7, tick_count=12, population=6)
result = GenesisEngine.from_spec(spec).run_ticks()
print(result.digest()[:24])
```

Opt-in presets (sexual recombination, fluctuating environments, multi-generation measurement, materials, and the H–L harnesses) stay off unless requested, so earlier digest pins remain stable. Print-only smokes live under [`examples/`](examples/).

---

## Console

[Experiment Studio](docs/experiment-studio.md) lets users design their own comparisons in Persian at /studio.html. Start with Open-Studio.cmd or Open-Studio.command after installing Python and the project. Python callers can use codontrace.lab.observe with their own configured engine and measurements.


The console process does not import the evolution engine and does not set `red_queen_proved`. A launch without a script name starts `scripts/rq_full_engine_parallel.py` as a child. Explicit T01–T05 launches use standalone REFERENCE runners; T11 uses the ENGINE calibration adapter. Backend labels are recorded in the manifest and never inferred into proof from a script name. A gate row is the catalog plus the latest preview in the browser, not a pytest pass. On startup, and again every 24 hours, it asks GitHub whether a newer release exists. That query does not push. A clean checkout of this repository can fast-forward; a wheel install is left as it is.

The same command works on Linux, Windows, and macOS after a normal install. No extra package and no Node process are required to open the page.

```bash
python -m codontrace.console
```

The bind defaults to `0.0.0.0` and port `8765`. If 8765 is taken, the next ports are tried. `--host`, `--port`, and `--open` change the bind and can open a browser. Workers are an integer of at least 1. The default in a launch request is 2. The recommended count is the number of CPUs the process is allowed to use, not a fixed cap of 4. A requested core list is rejected unless every id is in that allowed set. A pause request stays `PAUSING` until the worker ack arrives; the request file alone is not a pause. A temperature is reported only when the machine exposes a sensor file. Windows does not have a load average, so that field stays unmeasured there.

The page source lives in [`console/`](console/). Rebuild it with Node only when the interface itself changes; the result is stored under `src/codontrace/console/static` and shipped inside the wheel. The server is `codontrace.console` and does not import `engine.py`.

---

## Claim policy

| Level | Meaning |
|---|---|
| Software capability | The mechanism, API, or record exists and is tested. |
| Runtime observation | It was observed in a valid run. |
| Candidate evidence | A treatment and a control exist. |
| Mechanism support | Ablation, intervention, or a counterfactual comparison supports a mechanism *in the model*. |
| Replicated effect | The effect is stable across enough independent units. |
| Publication-grade claim | Archived artifacts, a pre-registered analysis, controls, and limitations are all present. |

`ScientificClaimGate` can allow `collective_intelligence_candidate` only when the full honest flag set is present, including replay. It does not allow bare `collective_intelligence`, `intelligence`, AGI, `tokyo_type1_passed`, or Avida replacement. Policy: [`CLAIMS.md`](CLAIMS.md). Ladder: [`docs/protocol/CLAIM_LADDER_PROTOCOL_v0.1.md`](docs/protocol/CLAIM_LADDER_PROTOCOL_v0.1.md).

---

## Architecture

The product is the engine. It does not know medicine or hardware. A new module is a `DomainProfile` or an adapter. It is not a copy of the engine.

```mermaid
%%{init: {'theme':'base','themeVariables': {'primaryColor':'#e7eef8','primaryTextColor':'#142033','primaryBorderColor':'#1f4e79','lineColor':'#1f4e79','secondaryColor':'#f3efe6','tertiaryColor':'#f7f5f0','fontFamily':'ui-sans-serif, system-ui, sans-serif','fontSize':'15px'}}}%%
flowchart TB
  engine["GenesisEngine<br/>ticks, digest, replay"] --> bundle["claimgate_bundle_v1"]
  bundle --> audit["audit_bundle"]
  audit --> ladder["Ladder 0–5<br/>no forbidden alias"]
  bio["Biomedical DomainProfile<br/>declared evidence table"] --> audit
  hw["Hardware arm<br/>SimEsp32Bridge"] --> audit
  foreign["Avida .dat or MABE CSV<br/>read-only adapter"] --> audit
```

| Port | What it ingests | Does it run the engine? |
|---|---|---|
| Native campaign | A live spec, or HE01 / HE02 / HE03 JSON | Yes, when a spec runs. A JSON adapter only reads the artifact. |
| Avida `.dat`, MABE2 CSV | Foreign run tables | No |
| Biomedical `DomainProfile` | Question of interest, context of use, risk, and a PIRT worksheet | No |
| Hardware | `SimEsp32Bridge` today | Optional |

`ALIFE` is the default profile. `BIOMEDICAL` and `HARDWARE` are the two extra profiles that ship now. The biomedical port stores ASME V&V 40, FDA 2023, IEC 62304, and IMDRF wording as **labels**. It ranks a phenomena table and caps a coupled model at its weakest submodel. A study file closes a phenomenon only when that arm was executed. A typed rank does not. Declared model risk has its own bar. The bar does not move the claim ladder. Strings such as `asme_vv40_passed`, `fda_cleared`, and `samd_certified` raise `ConfigurationError`. This is not SaMD.

```python
from codontrace.claimgate import audit_bundle
from codontrace.claimgate.adapters.codontrace import bundle_from_hard_experiment_01

report = audit_bundle(bundle_from_hard_experiment_01())
print(report.achieved_level, report.public_name, report.missing_for_next)
```

This first example reads the committed result files under
`docs/hard_experiment_01/`, so it runs from a clone of this repository (or a
source distribution), not from a wheel installed from PyPI. The same audit
can be run on any bundle file from the command line (from the repository
root, for this fixture):

```bash
python -m codontrace.claimgate audit tests/fixtures/claimgate/level2_difference.json
```

```python
from codontrace.claimgate import audit_bundle
from codontrace.claimgate.adapters.biomedical import bundle_from_device_model_cou

bundle = bundle_from_device_model_cou(
    question_of_interest="Would this score table support the claim?",
    context_of_use="Declared table only; no implant.",
    model_influence=2,
    decision_consequence=3,
    treatment_scores=(0.12, 0.11, 0.13),
    control_scores=(0.20, 0.19, 0.21),
    device_software_kind="simd_declared",
    iec_62304_class="B",
    imdrf_n12_category="II",
    fda_2023_evidence=(1, 3, 8),
    physics_based=True,
)
print(audit_bundle(bundle).achieved_level, bundle.extra["domain"], bundle.extra["model_risk"])
```

The second call stays on the biomedical port. It does not start the engine. Map: [`docs/ARCHITECTURE_PORTS.md`](docs/ARCHITECTURE_PORTS.md). Biomedical scope: [`docs/BIOMEDICAL_ENGINEERING.md`](docs/BIOMEDICAL_ENGINEERING.md). Replay contract: [`docs/ENGINE_REPLAY_CONTRACT.md`](docs/ENGINE_REPLAY_CONTRACT.md).

---

## Documentation

| Document | Use it for |
|---|---|
| [`docs/API_REFERENCE.md`](docs/API_REFERENCE.md) | Public API reference: main classes, functions, and CLI commands |
| [`CLAIMS.md`](CLAIMS.md) | Allowed, candidate, and blocked claims |
| [`docs/WHY_NOT_INTELLIGENCE_YET.md`](docs/WHY_NOT_INTELLIGENCE_YET.md) | Why the literature gap is not a near miss |
| [`docs/PHASE_INDEX.md`](docs/PHASE_INDEX.md) | Pointers for phases H–L |
| [`docs/CLAIMGATE_STANDALONE.md`](docs/CLAIMGATE_STANDALONE.md) | Simulator-agnostic auditor, public levels 0–5 |
| [`docs/SCIENTIFIC_AUTHORITIES_2026.md`](docs/SCIENTIFIC_AUTHORITIES_2026.md) | Feature against authority: landed, partial, deferred |
| [`REPRODUCIBILITY.md`](REPRODUCIBILITY.md) | Install, validation tiers, artifact preservation |
| [`BENCHMARKS.md`](BENCHMARKS.md) | Benchmark protocols and the claim boundary |
| [`RELEASE_EVIDENCE.md`](RELEASE_EVIDENCE.md) | Which public wheel an evidence pack covers |
| [`docs/campaigns/orange_pi_zero3_long_program.md`](docs/campaigns/orange_pi_zero3_long_program.md) | The T01–T12 program. A design, not a verdict. |
| [`docs/campaigns/T01_T12_READINESS.md`](docs/campaigns/T01_T12_READINESS.md) | What is connected, what is not, implemented REFERENCE pilot routes, the ENGINE calibration command, and remaining gaps. |

The benchmark smoke is a functionality check. It is not evidence of collective intelligence.

```bash
python -m pytest tests/examples/test_collective_joss_evidence_benchmark_smoke.py -q
```

---

## Orange Pi Zero 3 long program

The program is [`docs/campaigns/orange_pi_zero3_long_program.md`](docs/campaigns/orange_pi_zero3_long_program.md). It is a design and an acceptance spec. It has not been executed as a campaign, and no board rate has been measured. Implemented T01–T05 REFERENCE pilots, T11 ENGINE calibration, and remaining adapter gaps are documented in [`docs/campaigns/T01_T12_READINESS.md`](docs/campaigns/T01_T12_READINESS.md).

## Testing

```bash
python -m compileall -q src tests examples tools
python -m pytest tests/genesis_gates -q
python -m pytest tests/science_gates -q
python -m pytest tests -q
```

These are broader suites; passing a focused patch suite does not imply that every repository test was run. The current CI workflow defines its required gates. Tiers: [`REPRODUCIBILITY.md`](REPRODUCIBILITY.md).

---

## Community and support

- Questions, bug reports and feature requests: the
  [issue tracker](https://github.com/Parvaz-Jamei/codontrace-genesis/issues)
  (templates are provided).
- Contributing: [`CONTRIBUTING.md`](CONTRIBUTING.md). Conduct:
  [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md).
- Security reports: [`SECURITY.md`](SECURITY.md).
- Release notes: [`CHANGELOG.md`](CHANGELOG.md).

---

## Citation

Cite the versioned software release. The DOI is the software archive, not a campaign archive.

```bibtex
@software{codontrace_genesis_2026,
  title = {CodonTrace Genesis},
  author = {Jamei, Parvaz},
  version = {0.3.0b37},
  url = {https://github.com/Parvaz-Jamei/codontrace-genesis},
  note = {0.3.0b37 is the current git identity (latest published GitHub release and PyPI wheel: v0.3.0b36). Concept DOI: 10.5281/zenodo.20336664; latest archived cut v0.3.0b36 is 10.5281/zenodo.25490517. Already published tags are not recut.}
}
```

[`CITATION.cff`](CITATION.cff) is included for citation tools. Use of the software does not imply co-authorship.

### Works named above

These are the sources the contracts are answerable to. Naming them is not a claim that this repository has reproduced them.

- Granger, C. W. J. 1969. Investigating causal relations by econometric models and cross-spectral methods. *Econometrica* 37:424–438.
- Hurlbert, S. H. 1984. Pseudoreplication and the design of ecological field experiments. *Ecological Monographs* 54:187–211.
- Ofria, C., and C. O. Wilke. 2004. Avida: a software platform for research in computational evolutionary biology. *Artificial Life* 10:191–229.
- Student. 1908. The probable error of a mean. *Biometrika* 6:1–25.
- Van Valen, L. 1973. A new evolutionary law. *Evolutionary Theory* 1:1–30.

---

## License

CodonTrace Genesis is licensed under the **GNU Affero General Public License v3.0 or later** (`AGPL-3.0-or-later`), so that modified, redistributed, and network-deployed versions stay inspectable.

Commercial or proprietary use that cannot comply with that license may contact the author for a separate license.

See [`LICENSE`](LICENSE) and [`NOTICE`](NOTICE).

---

## Author

**Parvaz Jamei**

GitHub: [@Parvaz-Jamei](https://github.com/Parvaz-Jamei)

---

**CodonTrace Genesis** — replayable evidence for digital evolution. A run is not a verdict.

### Scientific charts: two modes

**As recorded** displays the selected run with no user filters, smoothing or statistical transform. Bounded source reads and display downsampling are disclosed in provenance; this is not a full-file raw-data export. **Configurable / LLM** uses the same read-only `scientific_plot` tool and typed options for metric, seed range, generation range, exact arm, palette and axes. Available geometries: line, step, area, scatter, bubble, bar, histogram, ECDF, Tukey box, Gaussian KDE density, violin, pairwise Pearson correlation heatmap and recorded error bars. Existing measured time-shift and confusion-matrix tools remain available.

Charts have SVG/PNG export, displayed-data tables, JSON with provenance, labels and line dash patterns. No arbitrary model code runs. Invalid log coordinates, absent paired measurements and fabricated intervals are rejected. KDE bandwidth and pair counts are recorded; repeated generations are not independent replicates.

### OpenAI / GPT and DeepSeek

Settings → Cloud models supports official OpenAI and DeepSeek APIs alongside the existing local analyst, local server and GGUF choices. Save a key or set `OPENAI_API_KEY` / `DEEPSEEK_API_KEY` on the server, then discover/refresh account model IDs. Namespaced model choices route authenticated requests to the matching provider, including scientific tools. API errors remain explicit; they are not silently presented as local-model answers.

Keys never enter model messages, browser storage or returned catalogs. Saved keys live in the server configuration file with mode 0600 on POSIX; environment keys take precedence. For remote configuration use `CODONTRACE_SETTINGS_TOKEN` or a local SSH tunnel. Remote chat/scientific tools also require `CODONTRACE_API_TOKEN`, entered separately in Settings; without it these operations accept only direct loopback clients. Use HTTPS or SSH for credential transport. Local model timeout remains 1800 seconds by default. Selecting a cloud model sends message/selected-run context to that provider and uses account API credits. Actual paid-account compatibility must be verified locally; model listing does not prove endpoint/tool support.

## Optional Wi-Fi sensor swarm

Board-neutral telemetry, host-side processing policies, bounded cooperative sensing and a standalone dashboard.
See [setup and API](docs/swarm/README_FA.md), [research plan](docs/swarm/RESEARCH_PLAN_FA.md) and [sources](docs/swarm/SOURCES.md).
Firmware remains outside Genesis. Synthetic probes are engineering checks, not physical discoveries.

## Simulation Atlas

A React isometric generation viewer with seed selection, layer playback, explicit lifecycle records and SVG image-sequence export. [Recording and panel guide](docs/simulation/README_FA.md).

### Swarm decision support (V4)

Bounded split-residual calibration, freshness-aware advisory scheduling over actual node snapshots, and paired capsule shadow comparison are available through the authenticated Swarm API. The LLM can read saved per-seed decision reports without device commands. See [research assumptions, examples and five-phase evaluation](docs/swarm/DECISION_SUPPORT_V4_FA.md). These components do not assert conformal coverage under arbitrary time dependence, optimal scheduling, SPIBB safety, or physical rollback without an acknowledgement.

Swarm V5 adds backward-compatible typed sensor observations, explicit host normalization, an FDCxCapSense reading adapter, hash-chained journal segments and explicit recovery. Receipt/visualization support is distinct from scalar processing support. See [the V5 audit](docs/swarm/AUDIT_V5_FA.md) for tested behavior and remaining hardware/performance limits.

Swarm journals write a hashed state checkpoint at every segment rotation. Startup restores the newest checkpoint verified against the current journal (its segment must be live and its chain must match that segment's final record), hash-checks the covered live segments without re-applying them, and replays only later records. Without a usable checkpoint it replays the whole chain automatically, including `events.jsonl.archive/`, which also verifies the archive-to-live link; `journal_recover` (optionally `full_replay: true`) works even when normal opening fails. `journal_retention_bytes` moves covered segments to the archive (data is kept; `archive_max_bytes` is the only setting that deletes archived segments); checkpoint and retention problems are reported as `checkpoint_health` and `retention_health` and never block journal writes. Integrity scope: the SHA-256 chain is unkeyed, so it detects corruption and accidental edits, not a deliberate rewrite by someone with write access. Startup checks every live record; archived segments are checked only by full replay. Removing trailing records or the whole active file leaves a consistent shorter history and is not detected without an external anchor (for example, copying `journal_digest` elsewhere). Writers in other processes are serialized by a lock file with a bounded wait (`lock_timeout_s`, default 2 s); a coordinator instance that is behind another writer refuses to write ("journal changed externally") until `journal_recover` reloads it. The service keeps at most 32 coordinators in memory and evicts idle ones least-recently-used first; `service.coordinator()` pins the instance it returns (the MQTT bridge uses it, so bridge and console share one instance) until `service.release()`. A swarm whose recorded history cannot be loaded answers every request except `journal_recover` with HTTP 409 `{"ok": false, "error": "recovery_required"}` and is never served from placeholder state. The MQTT bridge always acknowledges telemetry, because MQTT 5 brokers resend an unacknowledged message only after a reconnect to a persistent session, never on the same connection, and unacknowledged messages would fill the broker's in-flight window. Journaled readings count as `journaled`; duplicate or reordered sequence numbers are acknowledged, counted as `duplicates` and not journaled; invalid messages count as `rejected`. On a journal error the bridge retries briefly; if that fails the reading is acknowledged and recorded as lost (`lost` counter and a bounded `recent_losses` list with node, boot and sequence, no values) and `bridge.health()` reports `degraded` until the next successful write. `connect(session_expiry_s=..., client_id=...)` optionally requests a persistent broker session so readings published while the bridge is offline are queued by the broker. This only bridges outages shorter than the coordinator's sample TTL (`ttl_ms`, default 10 s): a queued reading whose `sample_ms` is older than `ttl_ms` when it arrives is rejected as stale (`rejected`), not journaled. The bridge waits at most `lock_timeout_s` (default 0.25 s, no retries) when another process's writer holds the journal file lock, so paho's network thread is never blocked for the coordinator's full lock wait; such readings are recorded as lost (reason `JournalBusyError`). Waiting for another thread of the same process (a console write, a slow fsync, a checkpoint, `journal_recover`) has its own bound, `coordinator_wait_s` (default 5 s), so ordinary in-process contention loses nothing; past it the reading is recorded as lost (reason `CoordinatorBusy`). `health()['loss_reasons']` counts losses per reason. An unexpected error before a reading is journaled is also recorded as lost (reason `unexpected:<type>`) and counted as `unexpected_errors`; command dispatch failures after journaling only set `last_error` to `command_dispatch_failed` and count as `dispatch_failures`, and a dispatch that finds the coordinator busy is deferred to the next message (`drains_deferred`). Loss logging is rate limited (first loss, then a summary at most every 30 s, and a summary when writes resume), unexpected-error logs likewise (first with traceback, then a periodic count), and nothing raised in the message callback stops paho's loop thread. Every outcome is counted before the message is acknowledged; a failing acknowledgement is logged and counted as `ack_failures` only. The callback and its counters assume paho's single network thread. A persistent session needs an explicit, stable `client_id` (any identifier, including one starting with `genesis-`). Read-only Swarm actions on an unknown swarm id answer from empty state without creating folders or lock files.
