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

Imagine a population of computer programs that can send each other messages
about where to find food. When the programs exchange messages, they finish
with more energy than when the channel is switched off. Does that mean they
used the information in the messages? One way to find out is to leave the
channel open and shuffle the messages. If performance holds up,
what benefit can we attribute to the information itself?

CodonTrace Genesis is a Python package for running digital evolution
experiments and inspecting the evidence behind their conclusions. Researchers
can simulate populations of digital organisms, change how they exchange
information, and track what happens to individual organisms and their
descendants. A separate component, ClaimGate, reads the experiment records.
It reports which conclusions meet a stated set of requirements and identifies
the evidence missing for a stronger claim. A reviewer can inspect that
decision without running the simulated world.

# Statement of need

A result in digital evolution often rests on several comparisons. Turning off
a communication channel tests whether access to the channel matters. Changing
the contents of messages while keeping the channel open asks a different
question. A table of average outcomes can obscure which comparison the
researcher designated as decisive, particularly when several controls give
similar results.

The unit of replication matters as well. A simulation may record thousands
of observations from one world. Those observations share a history. Treating
each as an independent experiment can give a misleading impression of
precision. Researchers comparing interventions need to preserve the
relationship between runs started with the same random seed. Reviewers need
to see which observations entered each comparison and what happened when
a required control failed.

CodonTrace Genesis keeps the roles of the experimental groups, the outcomes
for each seed, and the decision rule together. This gives researchers a
record they can revisit when a summary changes or a proposed explanation
comes under scrutiny.

# State of the field

Avida supports experiments with populations of self-replicating programs
[@ofria2004avida]. MABE lets researchers combine different models of agents,
environments, and evolution [@bohm2017mabe]. Work on quality diversity has
also shown why performance and reproducibility deserve separate attention
when evaluating solutions under uncertainty [@flageat2026reproducibility].

Related tools address different parts of the review process.
The ODD protocol provides a structure for describing how a model works
[@grimm2020odd]. The statistical checking tool `statcheck` can detect
inconsistencies between reported test statistics and their associated
$p$-values [@nuijten2020statcheck]. Even a well-documented model with internally consistent statistics can
lack the control needed to support a particular explanation.

That gap motivated a separate auditor. Building the decision rules into a
single simulator would tie each rule to that simulator's representation of
a population. Instead, ClaimGate accepts a common record of the experiment.
The accompanying simulator provides a working example in which the full
path from an intervention to the audit can be inspected. An adapter for
another simulator needs to establish how its output maps to the same
experimental roles and measurements.

# Software design

The simulator represents organisms with heritable genomes and records
energy transactions in a ledger. Organisms can exchange small messages
called capsules. An experiment can change which senders are eligible,
replace message contents, or disable exchange. The recorded energy balance,
called ATP in the software, is a quantity defined by the model. It has no
calibration in physical units.

An adapter assembles a structured record called an evidence bundle. It
includes the software version, a fingerprint of the configuration, random
seeds, experimental groups, measurements, comparisons, and references to
the files supporting the analysis. The audit can therefore distinguish
a missing comparison from a measured difference close to zero. A matching
fingerprint helps identify the recorded inputs but cannot establish that
a protocol was registered before data collection.

For paired experiments, the statistical routines work with differences
between outcomes for the same seed. They provide standardized effect sizes,
bootstrap confidence intervals, and sign-flip tests. By default, the test
enumerates all sign patterns for up to 20 pairs and samples patterns above
that limit. An opt-in exact meet-in-the-middle calculation supports up to
40 pairs. Keeping this choice explicit lets a researcher trade computation
time for the removal of sampling variability in the test itself.

ClaimGate assigns one of six ordered levels, from 0 to 5. Its report lists
warnings and requirements for the next level. For example, a failed decision
rule can limit a completed experiment to a runtime observation even when
some comparisons favor the treatment. The levels express the package's
evidence policy. They do not measure the probability that a hypothesis is true.
The auditor also enforces the exact discrete two-sided paired sign-flip floor
($2 / 2^k$ over $k$ nonzero paired deltas, evaluated without overflow via
`math.frexp`), caps approximate test labels (and unrecognized labels when
$2 / 2^n \ge 0.05$) at level 1, and rejects all-zero or malformed evidence
digests. Bundles can be exported as RO-Crate 1.1 provenance metadata via
`--export-jsonld` [@soilandreyes2022rocrate], and a Zenodo client supports
multi-file archival deposit staging.

The separation has a practical cost. The auditor depends on the adapter to
identify what each measurement represents. The preliminary Avida reader
distinguishes a fitness column from the simulation clock. The MABE2 reader
reduces repeated observations to a terminal value for each seed. Both read
exported files and cover a limited set of formats. Similar limits apply to
other interfaces. A biomedical `DomainProfile` records a declared context of
use and restricts claim labels. It is not a device certification.
A domain-agnostic `McuProvenance` record and parser accompany a general
hardware-in-the-loop bundle adapter alongside `SimEsp32Bridge`, which
simulates a hardware connection and supplies no evidence of performance on a
physical robot. An optional serial-sensor path can record an external reading
as a replayable world event. Its companion firmware is in a separate
repository, and no physical-board experiment is bundled in this repository.

# Research impact statement

The repository includes two experiments that illustrate how the choice of
control affects interpretation. Both use 30 paired seeds and measure the
mean energy remaining in receiving organisms at the end of a run. In the
first experiment (HE01), the treatment favors senders with higher fitness.
The recorded comparisons include removing that preference, disabling the
channel, and replacing the message with a fixed instruction. ClaimGate
assigns the version 7 record level 4. The package names that level a
replicated effect, and the stored ceiling field `intervention_supported`
occupies the same rung. The replication here is across seeds within one study.

The food-patch experiment (HE02) returns to the question in the opening
example. The treatment exceeded both the channel-off control and the
fixed-instruction control by an average of 0.53 model energy units. Against
shuffled messages, the difference was 0.12 units, with a Holm-adjusted
$p$-value of 0.366. The experiment did not establish an advantage over the
shuffled control. ClaimGate therefore retains level 1, a runtime observation.
Receivers adopted 22.4 messages per run in the treatment, 20.3 when the
payload was a fixed instruction, and 19.47 when messages were shuffled.
A shuffled control matched for adoption count would help distinguish the
effects of message content and frequency.

The repository preserves the original measurements alongside a corrected
analysis of HE02. A software error had left the effect size and $p$-value
empty. The correction used the same seed records, so the revised comparisons
can be traced to the original observations. The release also includes six
planted defects, scored against a level 4 reference. A missing paired
comparison, identical arms, or a zero-width interval each falls to level 1.
A missing replay record or an empty limitations list falls to level 2.
A sample of three seeds falls to level 3. These cases check specific rules.
They do not estimate an error rate for published studies.

The examples document use by the author. Their immediate value to other
researchers is that they can inspect two contrasting decisions, reproduce
the audits, and test changes to an adapter against known cases. The release
prepared for review with this paper is version 0.3.0b37, tracked under the
Zenodo concept DOI ([10.5281/zenodo.20336664](https://doi.org/10.5281/zenodo.20336664);
prior archived cut 0.3.0b35 is
[10.5281/zenodo.25433064](https://doi.org/10.5281/zenodo.25433064)).

# AI usage disclosure

The author used Grok and the Grok Bot environment (xAI), Claude (Anthropic),
ChatGPT (OpenAI), and Google Antigravity during development. Model versions
varied across sessions. Assistance included code generation, refactoring,
test scaffolding, documentation, and work on the companion Arduino library
and web panel. ChatGPT also assisted with drafting and revising this paper.
The author made the core design decisions, including the separation of the
auditor from the simulator and the choice of controls. The author reviewed,
edited, and validated the AI-assisted outputs. Verification included code
inspection, automated tests, and checks of the manuscript against the
recorded experiments. The author did not use conversational AI to interact
with JOSS editors or reviewers.

# Acknowledgements

The author received no external funding for this work.

# References
