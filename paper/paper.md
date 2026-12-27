---
title: 'CodonTrace Genesis: Auditing the evidence behind digital evolution experiments'
tags:
  - Python
  - artificial life
  - digital evolution
  - evolutionary computation
  - reproducibility
  - simulation studies
authors:
  - given-names: Parvaz
    surname: Jamei
    orcid: 0009-0002-9980-270X
    corresponding: true
    affiliation: "1"
affiliations:
  - name: Independent researcher
    index: 1
date: 27 December 2026
bibliography: paper.bib
---

# Summary

When digital organisms exchange messages about food and finish with more energy
than when the channel is switched off, does the benefit come from message
content or merely from keeping the channel active? Shuffling the messages while
leaving the channel open tests that distinction directly: if performance holds
up under shuffled messages, the experiment has not isolated an informational
advantage.

CodonTrace Genesis is a Python package for running digital evolution
experiments and auditing the evidence behind their conclusions. Researchers can
simulate populations of digital organisms, manipulate how they exchange
information, and record per-seed trajectories and energy ledgers. A decoupled
component, ClaimGate, evaluates structured experiment bundles against an
explicit six-level evidence policy, reporting which conclusions are supported
and which requirements remain unmet for a stronger claim. Reviewers can inspect
and replay that audit without executing the simulated world.

# Statement of need

Conclusions in digital evolution and agent-based modeling often depend on a
hierarchy of negative controls. Disabling a communication channel tests channel
access, whereas replacing or shuffling message payloads while keeping the
channel active isolates message content. Aggregate tables frequently obscure
which contrast was pre-designated as decisive, especially when several controls
produce similar means.

The unit of replication is equally critical. One simulated world can emit
thousands of organism-level measurements that share a common lineage and
environment; treating them as independent observations introduces
pseudoreplication [@hurlbert1984pseudoreplication] and inflates apparent
precision. Comparing interventions reliably requires pairing runs started from
the same random seed, tracking multiplicity across contrasts, and preserving
failed controls alongside positive ones. CodonTrace Genesis binds experimental
arm roles, per-seed outcomes, replay digests, and decision rules into one
auditable record that authors and reviewers can re-evaluate whenever an
analysis is corrected or challenged.

# State of the field

Mature platforms support constructing and analyzing digital evolution and
agent-based systems. Avida [@ofria2004avida] and MABE [@bohm2017mabe] enable
controlled studies of self-replicating programs and modular evolving agents,
while Empirical [@vostinar2024empirical] provides a C++ library for research
and educational artificial-life software. Downstream analysis tools such as
hstrat [@moreno2022hstrat] and the MODES toolbox [@dolson2019modes] quantify
phylogenetic history and open-ended dynamics, Mesa 3 [@terhoeven2025mesa3]
anchors Python agent-based modeling, and quality-diversity research highlights
why performance and reproducibility require separate evaluation under
uncertainty [@flageat2026reproducibility].

Complementary ecosystems address documentation, provenance, and statistical
checking. The ODD protocol standardizes model descriptions [@grimm2020odd],
`statcheck` flags arithmetic inconsistencies between reported test statistics
and $p$-values [@nuijten2020statcheck], and `simChef` structures reproducible
simulation workflows in R [@duncan2024simchef]. Provenance systems such as
BioProv [@salazar2021bioprov], DataLad [@halchenko2021datalad], Consist
[@needell2026consist], and RO-Crate [@soilandreyes2022rocrate] track execution
lineage, caching, and archival packaging. Yet even a well-documented workflow
with intact provenance and consistent arithmetic can still lack the negative
control or paired replication required to justify a causal claim.

Rather than embedding policy rules inside one simulator or duplicating general
workflow engines, CodonTrace Genesis introduces a simulator-agnostic evidence
auditor (ClaimGate) paired with a reference digital-evolution simulator. This
separation lets external adapters map exported logs into the same evidence
schema while keeping the simulator self-contained as an end-to-end verifiable
benchmark.

# Software design

The simulator models organisms with heritable genomes, an internal energy
ledger (called ATP in the software, with no physical calibration), and
exchangeable messages called capsules. Experiments can alter sender
eligibility, substitute fixed payloads, shuffle messages, or disable exchange.
Adapters serialize outputs into a canonical JSON evidence bundle
(`claimgate_bundle_v1`) containing the software version, configuration SHA-256
digest, random seeds, arm roles, paired outcomes, replay digests, and declared
limitations (\autoref{fig:architecture}). A matching digest verifies recorded
inputs but does not prove prospective preregistration.

![ClaimGate architecture and evidence flow from simulator adapters to the six-level audit ladder.\label{fig:architecture}](figures/claimgate_architecture.png){ width=100% }

For paired contrasts, the statistical engine operates on within-seed
differences, computing Cohen's $d_z$, bias-corrected and accelerated (BCa)
bootstrap confidence intervals [@efron1987bootstrap], Holm-adjusted $p$-values,
and paired sign-flip tests. By default, sign flips are enumerated exactly up to
20 pairs and sampled via Monte Carlo above that threshold; an
opt-in exact meet-in-the-middle routine covers up to 40 pairs to eliminate
Monte Carlo variability when desired. Following discrete permutation bounds
[@phipson2010permutation], ClaimGate enforces the exact two-sided paired
sign-flip floor ($2 / 2^k$ over $k$ nonzero paired deltas, evaluated without
overflow via `math.frexp`), caps approximate test labels (and unrecognized
labels when $2 / 2^n \ge 0.05$) at level 1, and rejects all-zero, placeholder-prefixed,
or malformed evidence digests.

ClaimGate assigns one of six ordered policy levels (0--5) and lists
`missing_for_next` requirements and warnings. Levels represent checklist
compliance rather than hypothesis probabilities: a failed decision rule caps a
completed run at level 1 even if secondary contrasts favor treatment. Bundles
export to RO-Crate 1.1 JSON-LD via `--export-jsonld`
[@soilandreyes2022rocrate], and a Zenodo client stages multi-file archival
deposits. A reviewer can replay a bundled experiment or audit a standalone
bundle from the command line:

```bash
# Replay paired contrasts and audit HE02 from committed artifacts
python -m codontrace.claimgate verify-he \
  docs/hard_experiment_02/results_v1.json --experiment he02

# Audit any claimgate_bundle_v1 JSON and export RO-Crate 1.1 metadata
python -m codontrace.claimgate audit bundle.json \
  --export-jsonld ro-crate-metadata.json
```

Decoupling carries an explicit boundary: the auditor trusts each adapter to map
external columns faithfully. The preliminary Avida and MABE2 readers parse
exported tabular logs for a limited set of formats (distinguishing fitness from
clock columns or reducing trajectories to terminal per-seed values). Likewise,
a biomedical `DomainProfile` records declared context of use and restricts
claim labels—it is not a device certification. The hardware-in-the-loop bundle
adapter (`bundle_from_hil_study`, currently housed alongside `DomainProfile`
in the biomedical adapter module) and `McuProvenance` (in the ESP32 device
module) pair with `SimEsp32Bridge`, which simulates a serial link and supplies
no physical-hardware evidence; an optional serial-sensor path records external
readings as replayable world events, while companion firmware lives in a
separate repository and no physical-board experiment is bundled here.

# Research impact statement

Two bundled 30-seed experiments demonstrate how ClaimGate distinguishes
supported interventions from plausible-looking nulls (\autoref{tbl:audit_summary}).
In HE01 (schema v7), preferring higher-fitness senders increases receiver
terminal ATP by $+16.49$ units over unbiased sending ($d_z = 2.37$,
$p_{\text{Holm}} = 1.5 \times 10^{-4}$) and $+30.67$ over channel-off and
content-null controls ($d_z = 2.31$). Because all required controls, replay
verification, and sample-size thresholds ($n \ge 16$) pass, ClaimGate assigns
level 4 (`replicated_effect`, ceiling `intervention_supported`, representing
within-study multi-seed replication).

In HE02 (food-patch messaging), treatment exceeds channel-off and content-null
controls by $+0.53$ units ($d_z = 1.13$, $p_{\text{Holm}} = 1.5 \times 10^{-4}$),
but differs from shuffled messages by only $+0.12$ units ($d_z = 0.195$,
$p_{\text{Holm}} = 0.366$). Because the decisive informational control fails,
ClaimGate holds HE02 at level 1 (`runtime_observation`). Mean receiver
adoptions were 22.4 (treatment), 20.3 (content-null), and 19.47 (shuffled),
indicating that an adoption-matched shuffle control is needed to separate
content from message frequency. Crucially, the repository preserves the
original HE02 measurements alongside the v1b correction after a swallowed
`TypeError` initially left effect sizes and $p$-values null, making the
correction fully traceable to raw seed records.

| Artifact / Pack | $n$ | Key Contrast ($\Delta$, $d_z$, $p_{\text{Holm}}$) | Level | Blocking Rule / Validation Status |
|---|---:|---|---:|---|
| HE01 v7 (source bias) | 30 | $+16.49$, $d_z=2.37$, $1.5{\times}10^{-4}$ | 4 | Passes all rules; needs campaign DOI for L5 |
| HE02 v1b (food patch) | 30 | $+0.12$, $d_z=0.20$, $0.366$ (vs. shuffled) | 1 | `decision_rule_passed` (null vs. shuffled) |
| Ladder: `reference` | 30 | Level-4 baseline pack | 4 | Reference (`archived_artifact_or_doi`) |
| Ladder: 3 contrast defects | 30 | `identical_arms`, `zero_width_ci`, `no_paired_comparison` | 1 | Expected drop (`consistent_measured_difference`) |
| Ladder: 2 integrity defects | 30 | `no_replay`, `empty_limitations` | 2 | Expected drop (`replay_audit` / `artifact_completeness`) |
| Ladder: `three_seeds` | 3 | Reduced seed count ($n < 16$) | 3 | `needs_definition` (`seed_count_ge_16`) |
| Ladder: 2 boundary packs | 30 | `placeholder_digest`, `drop_confirmatory_keep_sensitivity_role` | 4 | Known `mismatch` (semantic limits; see text) |

: Summary of bundled experiments (HE01 v7, HE02 v1b) and the nine-pack ClaimGate ladder validation suite (`docs/claimgate/ladder_validation.json`).\label{tbl:audit_summary}

The committed validation suite (`docs/claimgate/ladder_validation.json`,
$n_{\text{packs}} = 9$) scores eight perturbed packs against a level-4
reference. Five defects drop as expected to level 1 or 2, and `three_seeds`
drops to level 3 (`needs_definition`). Two further packs are explicitly
recorded as `mismatch` cases that remain at level 4: `placeholder_digest`
stores `sha256("placeholder")`, which satisfies 64-character hex syntax even
though its semantic origin is synthetic, and
`drop_confirmatory_keep_sensitivity_role` relabels a confirmatory arm as a
sensitivity arm so a paired contrast still exists. Keeping both boundary cases
visible in the validation artifact documents what syntactic policy checks can
and cannot catch without estimating a population error rate.

The examples document use by the author, including a separate companion
hardware-in-the-loop benchmark archive exercising ClaimGate and RO-Crate 1.1
([10.5281/zenodo.25585554](https://doi.org/10.5281/zenodo.25585554)). Their
immediate value to external researchers is a reproducible reference for
auditing paired simulation claims and testing new adapters against known pass,
fail, and boundary cases. The release prepared for review is version 0.3.0b37,
tracked under the Zenodo concept DOI
([10.5281/zenodo.20336664](https://doi.org/10.5281/zenodo.20336664); prior
archived cut 0.3.0b35 is
[10.5281/zenodo.25433064](https://doi.org/10.5281/zenodo.25433064)).

# AI usage disclosure

The author used generative AI assistants across four tool families during
development: Grok and the Grok Bot environment (xAI), Claude (Anthropic),
ChatGPT (OpenAI), and Google Antigravity. Specific minor model versions were
not logged per session across earlier development phases. AI assistance covered
code generation, refactoring, test scaffolding, documentation edits, companion
Arduino/web tooling, and manuscript drafting and revision (ChatGPT and Grok
Bot). The author originated the core architecture and scientific invariants—
including decoupling ClaimGate from the simulator, specifying the 0--5 evidence
ladder and blocking rules, designing the paired control hierarchy in HE01 and
HE02, and preserving negative and boundary results—and independently reviewed,
edited, and verified all code, automated tests, citations, and manuscript
numbers against repository artifacts. The author did not use conversational AI
to interact with JOSS editors or reviewers.

# Acknowledgements

The author received no external funding for this work.

# References
