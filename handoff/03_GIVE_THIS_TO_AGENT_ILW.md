# Direct order to the agent — Integrated Living World

The architecture problem is settled: the 4×4 pilots, one genome, and 6 ticks are only
component smoke. They do not show that the toolchain, the VM, the world, resources,
the capsule, reproduction, mutation, and lineage have been built into one system.
Do not delete the pilots, but do not make a whole-world claim from them.

## Mission

Build an **Integrated Living World (ILW)** in which this chain actually runs inside
one `run_id`, one `WorldSpec`, one scheduler, and one event ledger:

```text
genome -> toolchain -> VM phenotype -> action -> resource/world consequence
-> experienced event -> capsule with provenance -> transport/accept/apply
-> receiver policy/action change -> survival/reproduction -> mutation/lineage
-> next ecological state
```

Every arrow has an `edge_id`, before/after telemetry, separate attempt/success,
an assay, and an independent knockout. Outcome injection, an oracle inside the
treatment, and a fitness shortcut outside the VM/world are forbidden.

## Smallest vertical slice

- a spatial environment with at least two limited, renewing resources and several niches;
- a mutable genome that controls exploration, harvest, move, emit/read/adopt, and reproduction;
- a real cost of computation, movement, copying, and innovation;
- a capsule that comes from the agent's real experience, not from a hand-written payload;
- a resource-regime change so that old information sometimes expires;
- organism phylogeny and capsule genealogy kept separate but joinable;
- novelty / trust / source-choice strategy is an evolvable trait, not hard-coded.

## Scale

`4×4 / 6 ticks` is S0 unit only. Then:

- S1: integrated smoke, for example 16×16 and at least one birth/death cycle;
- S2: a multi-generation pilot, for example 32×32 with separate seeds;
- S3: research, for example 64×64 or larger and tens/hundreds of turnovers;
- S4: at least three sizes × three horizons for a finite-size challenge.

Exact numbers are locked after the benchmark and before any outcome is seen. Report
the horizon with generation turnover, lineage depth, and regime changes as well, not
only with ticks.

## Connection experiment

On that same world, build these edge knockouts:

- `toolchain_to_action_off`
- `experience_to_capsule_off`
- `capsule_transport_off`
- `capsule_to_policy_off`
- `mutation_off`
- `ecological_feedback_off`
- `lineage_inheritance_off`

Each knockout cuts exactly one edge; cost and throughput stay fixed by a sham/yoked
control. One-factor-at-a-time is not enough, because it does not see interactions.
Use Morris for screening; then a fractional factorial for the toggles and a
three-level Definitive Screening Design for continuous factors. At least the
interactions `toolchain × capsule`, `capsule × ecology`, `mutation × capsule`, and
`heterogeneity × population_size` must be estimated.

## Multi-pattern gate

Under Pattern-Oriented Modeling, one ATP mean is not enough. The world must, at the same time:

1. build a valid toolchain and phenotype;
2. conserve energy/resource;
3. persist across generations and have real turnover;
4. show genetic/phenotypic diversity that is not merely nominal;
5. produce competition, niche, and eco-evolutionary feedback;
6. make capsule transfer actually change action and descendant fitness;
7. have this path cut, under null/yoked/edge-off, as predicted;
8. keep the direction of the effect across several scales, or report the failure honestly.

Do not claim cumulative cultural evolution until all four Mesoudi and Thornton criteria
pass together: innovation, social transmission, performance improvement, and repetition
of sequential improvement across generations.

## Mandatory telemetry

```text
run_id, seed, tick, generation, world_spec_digest,
event_id, causal_parent_ids, edge_id,
actor_id, lineage_id, genome_digest,
source_id, capsule_id, capsule_parent_id, payload_digest, provenance_digest,
attempted, accepted, applied, blocked_reason,
state_before_digest, state_after_digest,
energy_delta, resource_delta, fitness_proxy_delta
```

Replay must rebuild the final digest bitwise. Required-edge coverage in the
integrated run must be 100%. attempt, accepted, and applied must never be one counter.

## Commit order

1. **ILW-0:** only `INTEGRATION_DAG.json` and a fail-first test for an orphan subsystem
   and for an event with no consumer.
2. **ILW-1:** WorldSpec, scheduler, event ledger, and a shared seed namespace;
   keep the current adapters.
3. **ILW-2:** the full genome-to-lineage chain connected in a two-resource environment.
4. **ILW-3:** integrated smoke with replay, conservation, and edge coverage;
   no scientific claim.
5. **ILW-4:** preregister the patterns, interactions, scale, horizon, seeds, and stop rule;
   then the pilot.
6. **ILW-5:** a factorial/ablation campaign and a scale challenge.
7. **ILW-6:** MODES, phylogeny, and novelty+learnability, exploratory only.

## Acceptance criteria for the first milestone

- one command and one spec run the whole world;
- toolchain and capsule are on the same agents and the same run;
- experience connects to a capsule, the capsule to a different action, the action to
  resource/energy, and that effect to reproduction/ancestry;
- several generational turnovers occur without an outcome fixture;
- replay, conservation, and every assay pass;
- every required edge has both non-zero telemetry and a valid knockout;
- smoke issues no ladder promotion.

## Red lines

A new separate pilot, theatrical enlargement of the network, config cherry-picking, an
ATP-only claim, an oracle treatment, a weakened test, breaking the Phase A–E pins,
tag/PyPI, and raising ClaimGate are forbidden. The current ceiling is
`runtime_observation`. The current scientific name is
`integrated eco-evolutionary runtime`, not intelligence/AGI/collective
intelligence.

## Reply before coding

Give at most 10 lines: the current DAG, the orphans, the smallest vertical slice, the
files involved, the fail-first test, and confirmation that ClaimGate and the pins do
not change. Then land ILW-0 in one independent commit.

## Primary sources

- Pattern-Oriented Modeling: https://doi.org/10.1098/rstb.2011.0180
- Global sensitivity / weakness of OAT: https://doi.org/10.1016/j.envsoft.2010.04.012
- Definitive Screening Designs: https://doi.org/10.1080/00224065.2011.11917841
- MODES Toolbox: https://doi.org/10.1162/artl_a_00280
- Cumulative cultural evolution: https://doi.org/10.1098/rspb.2018.0712
- Social learning strategies: https://doi.org/10.1126/science.1184719
- Phylotrack: https://doi.org/10.48550/arXiv.2405.09389
- Model docking: https://doi.org/10.1007/BF01299065

Detailed version: `handoff/INTEGRATED_LIVING_WORLD_PLAN.md`
