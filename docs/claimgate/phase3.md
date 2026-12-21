# Phase 3 integration and reproduction notes

Apply phase 3 on top of the phase 1–2 tree. Rebuild the static UI before building a wheel.

```sh
(cd console && npm ci && npm test && npm run build)
python -m pip install -e .
python -m pytest -q tests/test_phase3.py tests/test_local_run_pipeline.py
```

## Local external processes

Install upstream binaries separately. Use only trusted executables and input
directories. Runs have separate working folders, with the permissions of the
operator. This CLI is deliberately local. No HTTP endpoint accepts binaries.
Each run creates a new directory containing plan.json, process.log, work/,
audit.json and bundle.json on success. A failure can leave diagnostic files.
Never reuse that output path. The seed must appear in the tested console format.
A different engine version, localization or log format can require a new parser.

```sh
python scripts/verify_external_pilots.py /path/to/avida /path/to/avida-core/support/config /path/to/MABE /path/to/settings/NK.mabe smoke17
python -m codontrace.claimgate.adapters.external avida /path/to/avida av-input av-run --seed 17
python -m codontrace.claimgate.adapters.external mabe2 /path/to/MABE mb-input mb-run --seed 17 --metric "Average Fitness"
```

The first command prepares both examples. It adds an Update column using GET_UPDATE()
to the local NK configuration copy if missing. The upstream file is unchanged.
For a multi-row MABE2 run include an explicit update column. Repeated time points
must never be counted as independent seeds. For independent runs supply an
avida.cfg directory with matching dependencies, an exit event and PrintAverageData
writing data/average.dat. For MABE2 supply run.mabe with one literal random_seed
assignment and a DataFile writing fitness.csv. One process contributes one
terminal observation per requested seed. No pooled inference, replay claim,
cross-engine equivalence, or registry submission is implied.

### Smoke observations

|Backend and upstream revision|Input|Rows|Terminal observation|
|---|---|---:|---:|
|Avida 2.14.0, devosoft/avida 47f13dadb547fcf10f620ace60247f38b30b8b16|default-heads.org, updates 0 through 100 every 10|11|Fitness 0.24977|
|MABE2, mercere99/MABE2 499b725b6ac6a3debf80cb011d04f1300a551961|NK.mabe, 1000 individuals, 25 updates|25|Average Fitness 70.311|

Both used 17 and returned runtime_observation. The tasks have different scales.
The Avida release build used apto 02e18980071d237f1ea4641f3f35cae469e2ed38.
The MABE2 quick build used Empirical 79609e2ae4b658493698f5875bb0dcf03d60e8d6.
These builds were local. No binaries or third-party source trees are bundled.
The newer MABE2 checkout 1fc9eb6 did not build with that dependency in this environment.

## ESP32 input

Open firmware/esp32/SwarmSensor/SwarmSensor.ino as a separate sketch.
Install CodonTraceSwarm 2896b6941533bce84d66ef040d9920e097cf2fe4. Use a classic
ESP32 with ADC1 GPIO35 and stored WiFi settings. The codec requires a true
WiFi status. Bytes travel over serial at 115200 baud. The host requests H
then S followed by a space and 13 UTC millisecond digits, terminated by LF.
The host supplies the request time, not an independently synchronized
measurement timestamp. Raw counts have no physical calibration. The legacy
motor firmware uses a different protocol and remains separate.

```sh
CODONTRACE_SWARM_LIBRARY=/path/to/CodonTraceSwarm python -m pytest -q tests/test_phase3.py
python -m pip install pyserial
python -m codontrace.swarm.serial_sensor /dev/ttyUSB0 observations.jsonl --generations 4
python -m codontrace.swarm.serial_sensor /dev/ttyUSB0 mapped.jsonl --generations 4 --resource-cell 0 0
```

The optional C++ test compiles the sketch with the library and a host shim.
No ESP32 toolchain or physical ADC was verified. The default observer only
records. Mapping overwrites the designated model resource with 1 + ADC/4095
before each generation and records world digests. This is a chosen intervention.
It does not equate counts, joules or measured energy with digital ATP.
A missing, invalid, stale or out-of-sequence response stops the run.

## Scope of the reference pilots

Select Reference in New Run or use the following command and change the ID and arm.

```sh
python scripts/genesis_long_board_campaign.py --experiment T06 --arm TRUE_KNOWLEDGE --seed 17 --population 96 --generations 50 --base-dir runs
```

|Pilot|Design and interpretation|
|---|---|
|T06|Four-context reward ledger with a shuffled-row control. Fresh evaluation draws measure decisions under a known reward law.|
|T07|A donor infers an XOR key on inputs 0–7. Receiver search tests inputs 8–15 with and without the key. Population sets the candidate budget. Report censoring.|
|T08|Arithmetic dispatch with and without a macro. Costs are stipulated as 3 and 4 model units. This verifies accounting and cannot establish evolved compression.|
|T09|Uniform independent 8-bit draws with replacement. Seven or more set bits gives exactly 9 successes out of 256. The plug-in information estimate is null at zero hits.|
|T10|One active-pool shock versus no shock. Recovery probability 0.25 is assumed. The endpoint sums normalized lost function over steps.|
|T11|Real uninterrupted GenesisEngine calibration. Use the existing board resume route for fork comparisons.|
|T12|Synthetic two-depot delivery. Three sensors with independent dropout and errors vote against a single-sensor baseline. Ties abstain. No physical control or learned policy.|

The reference models use independent seed runs as experimental units. The new
controls are not validated long campaigns. All remain unassessed. T06–T10
and T12 do not execute the full GenesisEngine protocol. JR5 commitments and
claim restrictions remain unchanged by the phase 3 delta.

## Methods and upstream references

- [Avida configuration](https://github.com/devosoft/avida/blob/47f13dadb547fcf10f620ace60247f38b30b8b16/avida-core/support/config/avida.cfg)
- [MABE2 quickstart](https://mabe2.readthedocs.io/en/latest/first_steps/01_quickstart.html)
- Functional information estimator: empirical probability of meeting a fixed complexity threshold over uniform independent 8-bit draws (plug-in estimate reported as null at zero hits).
