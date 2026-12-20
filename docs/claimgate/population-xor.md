# Delayed XOR in the life-loop runtime

Run from an installed package or with PYTHONPATH=src.

```bash
python -m codontrace.experiments.population_xor --seed 1 --delay 4 --out reference.json
python -m codontrace.experiments.population_xor --check reference.json
python -m codontrace.experiments.population_xor --search-seed 1000 --design mixed --strategy mutation --budget 64 --delay 2 --out search.json
```

The second example with a search is a wiring check at a training delay.
For transfer tests predeclare disjoint delays (4, 5, 7, 12), world seeds,
search seeds and budget before inspecting results. Compare mutation with
random and include failures. The CLI reruns the previous search on the given
seed and freezes its final controller. In search mode config.controller is the
default placeholder and the top-level controller is the code actually executed.

Each initial organism owns four independent bits outside the native genome,
one for each ordered pair 00, 01, 10, 11. Before each Genesis tick the probe
charges the organism for the entire four-lane operation. WRITE sees A only,
each HOLD sees its own state only, READ sees state and B. Delay counts blank
updates, so WRITE and READ are delay + 1 tick indices apart. A read counts
before that tick's ecology runs. Missing or unfunded founders stop permanently.
Newborns do not inherit this probe. There are no task rewards.

The two worlds start from one seed. The control bypasses the debit entirely.
The cost arm uses 2/64, 1/64 and 2/64 runtime ATP per lane respectively,
multiplied by --scale. These are engineering parameters. The exact nominal
sink delta is checked at each boundary, with native rounding posted separately.
The ledger totals include ordinary ecology. The four readouts reuse one paid
state for offline comparisons, without changing ecology. No output is fed back.
Report coverage alongside accuracy. A missing trial is absent from conditional
accuracy and contributes no success to the planned denominator.

The paired unit for a fixed controller is a world seed. Lanes, organisms,
ticks and counterfactual readouts are dependent. For training comparisons
repeat over independent search seeds and account for reused worlds. The
reference truth table is a positive control. This is a runtime observation,
with no evidence here of native evolution of memory or physical energy use.
Replay checks reproducibility, not origin. Check only trusted, bounded runs.

## Background

- [Delayed XOR in optical reservoir computing](https://doi.org/10.1038/s41598-021-82720-4).
  This probe uses isolated episodes instead of continuous streams.
- [Digital evolution of logic functions](https://doi.org/10.1038/nature01568).
  The probe does not reproduce the selection protocol of that study.
