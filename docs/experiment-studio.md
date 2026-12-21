# Experiment Studio

The Python library is the primary interface. The local browser editor is a bounded client of the same engine. It does not use a T-code, pytest, a language model, a hardware device, or a predefined success verdict.

## Without writing code

After installing the project on Python 3.11–3.14, open Open-Studio.cmd on Windows or Open-Studio.command on macOS with Python on PATH. The console also links to /studio.html. The standalone launcher opens a temporary loopback port and does not start the release monitor. On Linux the command file runs with sh. Close the console process when done. A browser tab does not stop the job. A configured CODONTRACE_API_TOKEN is entered under connection settings, never stored in the experiment.

1. Choose a blank question or a sample. Specify population, generations, first seed and repeats. Each repeat gets the same seed across arms.
2. Keep the first group as a reference. Copy, rename and edit a group, or create a linear sweep covering both endpoints. A single group is valid. Change one parameter at a time for a simple contrast. Combined changes compare bundles. Repeated levels are allowed as controls.
3. Optionally replace a resource at a coordinate before a selected generation. Coordinates start at zero. Zero removes the resource. Replacing food is an external model intervention with a journal entry. The intervention is not an ATP transfer between organisms.
4. Choose a measure and window. Save the design before running. Only the currently running job and its last result are held by this local console. A new job replaces the previous report. Download JSON for exact replay and CSV for inspection. Opening a report loads its design for a fresh run. The report text can also be copied.
5. The form supports up to 8 groups, 24 events per group, 2–32 founders, 1–100 generations and 1–30 repeats, with a combined 60-run / 24,000 initial-population × generations × runs admission budget. This is a local interactive limit, not a power recommendation. The worker has a 15-minute timeout. Failed and cancelled jobs do not generate complete reports.

## Python, including independent user experiments

Use any compatible GenesisExperimentSpec, e.g. a user-designed environment, a different reproduction policy or a custom GenerationInputProvider. The observer imposes no Studio group, outcome, budget or preset requirements. Use trusted Python locally. Never accept arbitrary measurement code over HTTP.

```python
from codontrace.engine import GenesisEngine
from codontrace.genesis.runtime_profiles import GenesisRuntimeProfile
from codontrace.lab import observe

spec = GenesisRuntimeProfile.life_loop_world(seed=71, population=5, tick_count=6)
engine = GenesisEngine.from_spec(spec)

def my_measure(e):
    members = e.runner.population.organisms
    balances = [o.atp_state.runtime.current_atp for o in members]
    return {"generation": e.runner.population.generation,
            "below_five": sum(x < 5 for x in balances)}

result = observe(engine, 6, my_measure)
```

The callback runs before stepping and after each completed generation. It must not mutate the engine. A raised exception detaches the observer but cannot undo a generation already committed. On an existing engine, run hashes and input logs include prior history. The sampled series covers only this observation call. For a fresh declarative run use codontrace.lab.execute(plan). CLI equivalents follow.

```bash
python -m codontrace.lab preview design.json
python -m codontrace.lab run design.json --out report.json
python -m codontrace.lab check report.json
```

Output paths must be new. A strict replay checks both the report digest and all recomputed fields, including engine provenance. Keep the same source, documentation, package layout and runtime. A digest is not a signature, independent timestamp or independent replication.

## Measurement contract

The form uses the native life_loop_world profile. Initial runtime ATP, basal debit, per-bit flip probability, respawn rate, parental cost and child fraction map to actual engine settings. The profile fixes other settings including reproduction mode, initial genomes and food. Population size changes capacity, founder mix and sometimes width, so it is held fixed across arms. Respawn is probabilistic. A change in probability need not change an observed trajectory.

Population is the count of current members. Runtime and learning ATP are sums, with no learning account contributing zero. Resource totals are model food units. Genotype counts use distinct compact bit strings. Entries and exits compare member ID sets on adjacent boundaries. They miss within-step churn and do not identify cause of death. At generation zero these turnover counts are zero by definition. Every run contributes a single score, using values from start through the final generation inclusive. Threshold scores are fractions of observations, not survival probabilities. The chart plots raw group means, not reduced scores.

The seed stride is ticks + 1 to avoid overlapping contiguous step-seed ranges. Different seeds are intended as independent replicates. Pairing aligns starting seeds, not every realized random draw after paths diverge. For each nonreference group use d_i = score_i − reference_i. The reported Monte Carlo standard error is sample SD(d)/sqrt(n), undefined for one replicate. With few seeds, zero estimated variability can be misleading. Scores across generations, group contrasts sharing a reference and threshold crossings are not additional independent replicates. These summaries are exploratory, without multiplicity-adjusted inference, causal certification or ClaimGate promotion. The user must design adequate replication, controls and confirmatory holdouts.

## Design influences

- [NetLogo BehaviorSpace](https://docs.netlogo.org/behaviorspace.html) motivates parameter sweeps, repetitions and raw output.
- [Morris, White & Crowther (2019)](https://pubmed.ncbi.nlm.nih.gov/30652356/) motivates explicit aims, data-generating mechanisms, target summaries and Monte Carlo uncertainty. This is an adaptation of ADEMP, not a validation study.
- [Grimm et al. (2020), ODD](https://pubs.usgs.gov/publication/70209554) motivates explicit model boundaries, scheduling and state variables.
- [W3C form instructions](https://www.w3.org/WAI/tutorials/forms/instructions/) inform field labels and guidance. Accessibility conformance has not been independently audited.
