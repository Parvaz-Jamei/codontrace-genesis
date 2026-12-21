# Coupled foraging and inheritance

Open Studio, choose "Food, logic, and inheritance" (the on-screen studio button may still be Persian), select a habitat and run the six arms.
Use the generation slider to inspect mean living children, surviving founder lines
and moves different from the actor's current innate route. The file picker restores
settings of Studio-generated reports with consecutive seeds. It does not certify old results.
Save the JSON before the next experiment.

## Reproduce

From a checkout with the package installed or with PYTHONPATH set to src, run

```sh
python -m codontrace.lab.inheritance run examples/inheritance/stable.plan.json --out result.json
python -m codontrace.lab.inheritance check result.json
python -m pytest tests/test_coupled_inheritance.py
```

Use a fresh output path. For programmatic use, import run and verify from
codontrace.lab.inheritance. Each accepts one dictionary. Arbitrary unique seeds
are supported in the API. Trace adds records for each admitted birth. The
interactive limit is 50,000 scheduled individuals per arm, or 5,000 with trace.
Verification reconstructs the experiment and compares the whole JSON report.
It checks reproducibility, without establishing provenance or independent replication.

## Model and controls

This opt-in model extends adaptive_foraging. The default population VM,
legacy studies and evidence grades are unchanged. Brain.policy is a 4-bit
lookup table indexed by a two-bit cue. It is separate from metabolic traits.
The designed multiplexer executes the composition decoder (30440) on every
decision. A route or abstention affects actual lane intake, movement cost,
energy, tickets and funded births in WorldATPLedger. There is no external
logic reward. The same ledger is checked every generation and reconciled at
the end. Subjects have private lanes with a common food schedule. Density
competition occurs at birth. No direct competition over an individual pellet
is simulated.

Each generation has 20 trials, five per cue. Even seeds use XOR and odd seeds
use XNOR before noise. The rule is constant, inverted halfway through each
lifetime, or inverted in even generations. The panel noise setting flips food
location with the given per-thousand probability. The agent observes a cue
and, only after moving, whether it ate. With positive harvest, exactly one lane
has food so a miss reveals the other side. Zero harvest gives no feedback.
The observer knows the rule. The controller does not receive it.

* fixed pays for the same controller configuration and ignores experience.
* learn starts blank and learns during life.
* carry passes at most one majority label per cue as a prior vote. It expires
  after the child's window. Most recent cues have priority up to the child's
  slot count. This is a separate buffer in addition to the local history.
* scrambled uses the same channel but permutes cue labels each generation.
* writeback updates the corresponding policy bits on a copy of the donor
  before normal mutation. The adult and its metabolic traits are unchanged.
* shuffled_edits permutes the bit-change mask before mutation. The number
  of edits is matched for a given donor, not across diverging populations.

Only retained, unexpired observations at the generation boundary contribute.
Ties leave bits unchanged and send no message. The prior alone is never
forwarded. A random permutation may be the identity. Arms share founders,
world draws and named random streams. Capacity, retention and threshold
can evolve, so actual costs can differ later. Transfer and writing have no
additional fee in this protocol. Tests compare the default decoder with
the earlier learner and ablate its gates. The circuit was designed and
the organisms did not evolve its architecture.

## Reading the results

The observation unit is one paired seed. The outcome is total food divided
by initial capacity times scheduled generations. Empty slots contribute zero
including after extinction. This combines persistence and performance.
A contrast is the mean of within-seed differences. MCSE is the sample standard
deviation of these differences divided by the square root of the seed count,
undefined for a single pair. It describes simulation variability under the
chosen seed scheme. Seed parity also selects the task, so use balanced sets
and check both rules separately before generalizing. Results are exploratory.
No multiplicity-adjusted hypothesis test or ClaimGate promotion is performed.
The final innate scores enumerate four cues without learning, for surviving
offspring only. They are undefined after extinction. Scoring the opposite
rule is complementary by construction, not a second independent endpoint.

For a confirmatory follow-up, freeze the protocol, primary contrast,
environment interaction and a meaningful effect threshold in advance.
Use fresh seed blocks, vary writing costs and use independently generated
tasks. A learned trait being written explicitly cannot establish spontaneous
genetic assimilation. Cross-engine comparisons require equivalent tasks,
sensory access, stopping budgets, mutation constraints and scoring. Native
repeatability data alone cannot rank engines.

## DecisionProbe and energy

For an ESP32 dev board compatible with the sketch, use a calibrated test
source within the board's documented input limits and a reference instrument.
This is a non-actuating test. Build the sketch first. The serial tools require
pyserial. Substitute the actual port. Run separately.

```sh
pio run -d firmware/esp32/DecisionProbe
python scripts/decision_probe.py --port PORT --out digital.json
python -m codontrace.lab.bench probe --port PORT > adc.json
python -m codontrace.lab.bench meter samples.csv --instrument meter-ID --max-gap 0.01 > energy.json
```

S00 through S19 read GPIO35. The raw sample determines the cue by integer
division by 1024. The adjacent millivolt conversion is independent. The host
checks the compiled policy against Gate and sends synthetic XNOR feedback.
No motor, population transfer, physical food or sensor accuracy is tested.
For validation, record firmware build, board ID, attenuation, source and
instrument calibration, dwell time, repeated reference readings, transitions
in both directions, coverage of all four bins and prespecified tolerances.
The host mock exercises the actual sketch at boundaries without physical input.

The meter importer expects simultaneous time_s,voltage_V,current_A samples
with increasing seconds and finite nonnegative load values. Choose max-gap in
seconds from the sampling plan. The trapezoid rule integrates endpoint
power V times I over each interval. It does not subtract idle consumption,
infer clock alignment, correct aliasing, verify calibration or estimate uncertainty.
Keep the raw file. Log start and end markers, measure idle and active windows,
check timing and sample-rate sensitivity and report instrument uncertainty.
Never map these joules to model ATP or infer energy from an ADC code alone.

## Scientific context

* [Hinton and Nowlan, 1987](https://www.cs.toronto.edu/~hinton/absps/evolution.htm) explains how learning can affect selection without transmitting acquired characters.
* [Uller, Nakagawa and English, 2013](https://doi.org/10.1111/jeb.12212) motivates testing matched and mismatched environments, with caution about generalization.
* [Lenski et al., 2003](https://doi.org/10.1038/nature01568) provides context for digital logic tasks. Our mechanism is designed.
* [Morris, White and Crowther, 2019](https://doi.org/10.1002/sim.8086) describes simulation design and Monte Carlo uncertainty.
* [Espressif Arduino ADC](https://docs.espressif.com/projects/arduino-esp32/en/latest/api/adc.html) specifies single-conversion readings.
