---
title: 'CodonTrace Genesis: A Deterministic Evidence-Auditing Framework for Digital Evolution Experiments'
tags:
  - Python
  - artificial life
  - digital evolution
  - evolutionary computation
  - reproducibility
  - quality-diversity
authors:
  - given-names: Parvaz
    surname: Jamei
    orcid: 0009-0002-9980-270X
    corresponding: true
    affiliation: 1
affiliations:
  - name: Independent researcher
    index: 1
date: 20 December 2026
bibliography: paper.bib
---

# Summary

Digital-evolution platforms let researchers study evolutionary and ecological
processes by running populations of self-replicating digital organisms inside
a virtual world. CodonTrace Genesis is a Python library in this tradition.
It combines a lightweight organism, genome, and world engine; a
capsule-mediated information-transfer mechanism for studying social and
signaling behaviour; and an independent evidence-auditing layer, ClaimGate,
that grades experiment output on a six-level scale (0-5) before a scientific
claim is allowed to be stated. ClaimGate reads a simulator-neutral evidence
bundle. Besides adapters for the package's own campaigns, it ships early Avida
and MABE2 adapters that translate run directories into that bundle. The Avida adapter reads named
`.dat` columns (preferring `ave_fitness` over the `update` clock) and
aggregates folders that share a user-supplied ClaimGate role. It remains a
skeleton: it is not an `avida.cfg` interpreter and does not claim Avida
replacement. The package also includes a statistical protocol written in plain Python
without third-party dependencies: paired effect sizes, bootstrap confidence
intervals (bias-corrected and accelerated by default, with an optional
studentized percentile-t variant), sign-flip permutation tests (exhaustive for
n at most 20 and Monte Carlo otherwise, with an
opt-in exact meet-in-the-middle count for n at most 40), and Holm correction. A deterministic
digest and replay system lets a recorded claim be traced to the configuration,
seed set, and code version that produced it.

# Statement of need

Digital-evolution and artificial-life research has a well-documented
reproducibility problem: informal or missing negative controls, undocumented
seed sensitivity, and claims that outrun the statistical evidence behind them
are common failure modes. Recent work has shown that even established
quality-diversity algorithms in the MAP-Elites family
[@mouretclune2015mapelites] exhibit a measurable
performance-reproducibility trade-off [@flageat2026reproducibility].
Established platforms such as Avida [@ofria2004avida], MABE
[@bohm2017mabe], DEAP [@fortin2012deap], QDax [@chalumeau2024qdax], and
pyribs [@tjanaka2023pyribs] provide strong simulation and search
capability, but none of them ships a built-in, simulator-independent
mechanism for grading how much evidence a given result actually has, or for
enforcing pre-registration and negative controls before a claim is recorded.
CodonTrace Genesis is aimed at researchers, students, and open-source
contributors in ALife and evolutionary computation who want an experiment's
evidentiary status to be explicit and machine-checkable, and at reviewers who
need a tool-agnostic way to audit a digital-evolution result without
re-deriving the statistics by hand.

# State of the field

CodonTrace Genesis does not aim to replace Avida, MABE, DEAP, QDax, or
pyribs as a simulation or search engine. Each of those tools is more mature
and, in Avida's case, has decades of published use [@ofria2004avida]. Nor
does it duplicate open-endedness search frameworks such as ASAL
[@kumar2024asal] or OMNI-EPIC [@faldor2024omniepic], which use foundation
models to discover interesting simulations but do not apply a formal
evidence-grading step to what they discover. The gap this package fills is
orthogonal: a claim ladder and audit layer that can sit on native, Avida, or
MABE2 output and refuse to let a claim exceed what its pre-registration,
controls, and replay evidence support.

# Software design

The package is organised around three layers. The simulation core (genome,
organism, world, capsule-mediated signalling, and an optional multi-stage
toolchain task) is written in dependency-free Python and produces a
deterministic, content-addressed digest for every run. Every organism's
energy is recorded in an explicit ledger: reproduction either completes
atomically, deducting and recording the offspring's energy share from the
parent, or rolls back completely when the parent has insufficient energy, so
that a partial birth never corrupts the ledger. The statistical and
audit layer (`claimgate/`) is a separate subpackage. An automated AST check
(`tests/release/test_core_boundary_ast_guard.py`) fails if it imports the
engine or population modules. It does share modules with the rest of the
package, including canonical hashing, claim-gate rules, the statistical
protocol, and host-parasite analysis modules used by its adapters. It defines the six-level claim ladder, a schema for evidence
bundles, and adapters that translate native, Avida, and MABE2 artifacts into
that schema. Domains attach
as `DomainProfile` ports (`alife`, `biomedical`, `hardware`, and
`host_parasite`); the engine does not know medicine. The biomedical port records a user-declared context of use
and blocks claim labels such as `medical_device`, `samd_certified`,
`fda_cleared`, and `asme_vv40_passed`. It is not a second engine and
not a device certification. The same port can record declared SiMD/SaMD
labels and FDA 2023 evidence-category integers; those labels do not raise
the ladder. Keeping the
auditor off the engine is a deliberate trade-off: it prevents a passing
simulation from silently promoting a scientific claim, at the cost of
requiring an explicit adapter for each external format. The repository
includes a pre-registered experiment configuration (HARD_EXPERIMENT_03) for
task-switching costs, modelled on division-of-labor studies in digital
evolution [@goldsby2012division]; only its pilot run has been performed, and
no confirmatory result is claimed. The discovery layer adds a
quality-diversity search loop (`qd_search`) and a gate that accepts a candidate
only if its score exceeds that of three negative controls (a random proposer,
a proposer given a shuffled archive summary, and a no-op archive) by a
margin that depends on the run scale. The proposer shipped with the package is
a deterministic stub, and no foundation model is called. An optional ESP32
bridge is an engineering stub (`SimEsp32Bridge`): it does not claim that
physical robots ran and is not a hardware research platform. Alongside that
stub, an optional serial sensor path (`codontrace.swarm.serial_sensor`) records
external sensor readings as replayable exogenous world events, with companion
firmware maintained in a separate repository, though no physical on-board
campaign has been conducted. Koos et al. [@koos2013transferability] is the intended
transferability analog, not a completed robot campaign. The project uses
`pytest` for testing, `ruff` and `mypy` for static checks, and a
ports-and-adapters architecture for evidence adapters.

# Research impact statement

CodonTrace Genesis is infrastructure for evidence handling, not a vehicle for
a single scientific finding, and this paper reports no new research result.
The evidence of use so far is the author's own. The repository holds three
pre-registered experiments run with the software: a capsule source-bias
experiment (HARD_EXPERIMENT_01), a food-patch signalling experiment
(HARD_EXPERIMENT_02), and the task-switching pilot described above. In
HARD_EXPERIMENT_02 the recorded analysis did not separate the treatment from
the shuffled control, so ClaimGate keeps that experiment at the
`runtime_observation` level (1 of 5). A separate, unfinished host-parasite programme, which asks
whether a Red Queen dynamic appears in the model, is documented in the
repository with its negative and inconclusive records; the paper makes no
claim about its outcome. No external users, citing publications, or non-author
contributions are documented yet. Readiness signals are limited to what the
repository can show: tagged releases on PyPI and GitHub (`0.3.0b34`), a Zenodo
archive (DOI `10.5281/zenodo.20337435`), a test suite run in continuous
integration on Python 3.11 to 3.14 (with smoke tests on Windows and macOS),
and a written claim-ladder protocol in the spirit of reporting standards such
as ODD [@grimm2020odd] and the reproducibility checklist of Pineau et al.
[@pineau2021reproducibility]. The shipped examples under `examples/` are
print-only demonstrations of the audit workflow, not research findings.

# AI usage disclosure

Generative AI tools were used during development: Grok (xAI), including the Grok Bot agent environment, Claude (Anthropic), ChatGPT (OpenAI), and the Google Antigravity agentic development environment. Exact model versions varied across sessions. Assistance covered code generation, refactoring, test scaffolding, documentation edits, drafting of this paper, and the implementation of the companion CodonTraceSwarm Arduino/ESP32 library and web control panel. The research ideas, hypotheses, and experimental design are the author's. Human author Parvaz Jamei supervised all development, reviewed, edited, debugged, and validated all AI-assisted code and text, and made the core design decisions: the claim-ladder architecture, the engine/auditor boundary, the choice of negative controls, and the scope of each experiment. Conversational AI was not used to interact with JOSS editors or reviewers.

# Acknowledgements

No external funding was received for this work.

# References
