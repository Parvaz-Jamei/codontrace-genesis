# Swarm/Atlas V5 — confirmed fixes and configurable sensors (now in English)

Basis b29 / `694af75`, the user's attached V4 ZIP input, date 2026-10-11. The evolution core, the scientific RNG, and the expected digest have not been altered. Previous UI capability has not been removed; old generated files have been replaced by a single build.

## Evaluation of the team report

The substance of the build defects, a journal without recovery/rotation, a fixed client ID, a default path that depends on the CWD, the bridge exception, and the scalar limit was confirmed from the V4 code. The paho test in an environment without the extra also raised ModuleNotFoundError. print and the catalog count were corrected, without removing CLI output or the capability test. The number of tools is 17, and required names and uniqueness are checked as well.

The "16/16" fixed controls in the V4 report are 16 repetitions of a deterministic fixture; they are not 16 independent experiments. That earlier text has not been removed, but it must be read with this explanation. Interval coverage is still computed from independent traces; a limitation of that kind belongs to the deterministic controls.

Three failures observed at the start of the general suite were also reproduced on b29 without the patch:

- test_idea2_engine_seed_variance_survival
- test_p2_survival_varies_across_seeds
- test_p3_four_quantities_match_and_stay_a_planted_mirror

The general collection count at the time of review was 3007. The full general run did not finish; this package does not claim all-repository green. The tests of the changes and the dedicated digest were run. The order-dependent digest result in the team report was not reproduced in our dedicated run; the baseline number was not changed, and that claim should not be treated as "solved."

## Implementation changes

### Build and graphics

One multi-entry Vite build produces both the console and simulation.html; build:simulation uses this same path, so that one does not wipe the other's output. emptyOutDir=true, the real public assets are kept, and swarm.html has its own source in console/public. The server.browser chunk comes from the real build; packaging includes every required output file. The upgrade deletes only the specified generated assets that have the baseline hash.

File-reference search: 126 local references checked, zero missing files. Each of 145 static files returned 200 over real HTTP. 33 UI tests, and typecheck/build, passed. The sensor-page DOM was checked against the real API, FDC information, the normalization setting, and stop/archive. This test is not a substitute for a layout review in a native or mobile browser, or for a board test.

### Journal and recovery

The active journal rotates as numbered segments; the default threshold is four MiB, and it is configurable in the constructor. Archives are not deleted, and the hash/sequence chain is checked on replay. The cap on active growth is not the cap on total disk use; disk space is required for the archive and for long-term retention. This version has no automatic checkpoint or retention, and it does not throw away valid history in order to shrink the file.

A write error does not commit in-memory state, and journal_health=recovery_required appears. `journal_recover` is an explicit administrative action; it checks that the tail, the chain, and the config are complete, then fsyncs the file. It does not silently truncate an incomplete or corrupt tail. If the write had completed on disk before the fsync error, recovery may adopt that valid record; state_changed shows this. Before repeating a command after recovery, check its identifier and its state.

The inter-process write lock is nonblocking on POSIX; an old writer is not allowed to fork the chain without a replay. The hash chain is not cryptographic proof of authenticity against an attacker who has write access.

### Engine bridge and MQTT

The optional link records an expected bridge IO/validation error in last_error/errors, and the independent digital engine continues. If required=True, or if environment_mapper carries sensor data into the world, missing fresh data raises an error before the step; an evidence error at the boundary is not hidden either. We do not blindly swallow a programming error or an unexpected error. The run_ticks wrapper must be used for mapping.

Every MqttSwarmBridge has a unique infrastructure identifier, stable across reconnect of the same object; an explicit client_id is also possible. The caller must not repeat an explicit ID across concurrent processes. Generating an infrastructure UUID does not touch the scientific RNG. Callback API version 2, TLS, and reconnect backoff are kept. The MQTT test was run with the extra installed; a missing dependency is skipped only in the optional test, not in the Swarm job that has the extra.

The storage default is independent of the CWD and is `~/.local/share/codontrace/swarm_runs`. In deployment, set the absolute path `CODONTRACE_SWARM_DIR`; a relative path is rejected. This path must be writable for the service user.

### Recorder

The committed snapshot of the same generation that the core already built is used; a snapshot/digest is not produced again only for the recorder. Only the lineage for the interval between two frames is serialized. Each frame has its own atomic publish, and the full history is not rewritten.

The lineage scan is still O(total lineage), and the core's own snapshot retention has not changed; we do not call the remaining growth "a complete fix of engine performance." A long-term hardware benchmark on Orange Pi remains. The schema, the real event, and not inferring death from disappearance are preserved.

## Generic sensors: a real path, not merely a name on a list

Version 1 works without a change to the previous contract. Version 2, with schema=`genesis_swarm_v2`, is received on the same endpoint `/api/swarm` and on the MQTT route. There are five current value types: scalar, vector with axes, a short waveform with length and an optional sample_period_us, boolean, and category. All of them have archive/inspection/export; the current fusion and pipeline accept only a valid scalar.

Independence from a vendor/driver means that an arbitrary Wi-Fi board sends JSON that matches the contract; the engine does not run that board's I2C/SPI driver or its firmware. Camera/large image, quaternion averaging, angular filtering, and covariance fusion are not implemented in this version. For a new sensor that is one of the five types, a descriptor/config is enough; for a new processing type, the adapter/schema must be extended.

Required v2 descriptor: value_type, measurement_model (direct/derived/proxy/raw), feature_id, source_unit, and config_id. derived/proxy requires model_id. axes, coordinate_frame, waveform length/period, range, and rate_hz are bounded and configurable. The channel unit and quantity are explicit; a difference between source and output unit without normalization is rejected.

normalization: affine with scale/offset, or a table with 2..64 knots and no extrapolation. evidence_id identifies the producer's evidence; the engine does not guarantee that a calibration exists, or its quality, from a string. Standard scalar uncertainty is accepted only for an affine/identity transform, with the source unit, and it is transformed by the absolute value of the scale. Propagated uncertainty for a nonlinear or table model is not built automatically.

A v2 reading has valid/status/config_id in addition to the v1 fields. invalid is only null; zero, NaN, and the last value do not stand in for it under the name of a fresh reading. source_value/source_unit and sensor_descriptor/digest are kept. A scalar reference must have reference_unit equal to the normalized unit. Limited flat metadata is allowed for registers/status/clock. Measurement shape/type and config are checked before commit.

Fusion checks that feature_id, measurement_model, and model_id match; direct/derived, or mismatched places, are not merged. A rate outside the declared capability is rejected. A scalar capsule/pipeline is rejected on a vector or a category.

The operator action `configure_channel` changes host normalization/range transactionally; the old frame and the previous trust are cleared, and invalid data does not remain for analysis until the next sample. This action does not reprogram firmware and does not claim a hardware ACK. On reboot, the old host override is cleared so that the device's new config is not misinterpreted.

The panel at /swarm.html shows metadata, the data type, source/normalized, and the color of vector axes; a waveform is shown on the window chart, and boolean/category are shown in a textual status table. The normalization/range editor has a JSON validator and, after apply, waits for a fresh sample. A channel stays selectable even without a new frame.

## Connecting your own FDCxCapSense

Code version 0.6.13 / commit `215031db9a6bc37ac26cd1d2b6dca96bbe3b4da7` was read, and the host unit plus the native smoke/contract passed. The Python adapter `fdc_sample` takes the original reading; toSample alone is not enough, because raw/CAPDAC or the clock would be lost.

FDC1004/Q1: raw24 signed, capacitancePf, capdacCode/enabled, diagnosticFlags, and channel/status are kept. The final value in pF is only scaled to F; CAPDAC is not applied again. A read error — even if the library returns a zero placeholder — is turned into null/invalid.

FDC2212/2214: rawCode, reference frequency, divider, multiplier, and dataReady are kept; the frequency output in Hz originates in the model's reference clock. Conversion from LC to capacitance is not done in this adapter, because L, parasitic, and model uncertainty are required. An invalid variant/channel/clock/status is rejected.

FDC2112/2114: the frequency-conversion path in the current library version is NotSupported. The adapter rejects a fabricated success output, and it can archive a NotSupported status together with raw metadata. If you use a raw-only driver, declare it as quantity raw_code and measurement_model raw in a separate descriptor; do not claim exact Hz/PF support.

`fdc_decode` on the API is an operator-only adapter preview; it does not ingest by itself. A hello with the returned channel, and a reading with the returned payload, must be sent; the complete sample is in examples/swarm_generic_sensors.py. Firmware has no dependency on the Python code and can publish this same schema directly from any library.

## Sample run

```bash
python examples/swarm_generic_sensors.py --output simulation_runs/generic_probe
```

The sample is synthetic; an existing output is not overwritten. It includes FDC, vector, boolean, category, waveform, a rotated journal, and a snapshot at stop. The scope of this example is the integration contract, not a measurement of a real device and not a scientific discovery.

## Scientific continuation in five phases

1. Lock quantity/unit/model/type and clock/reference for each family, and run the validator and fault fixtures.
2. Record a real trace of several device/day values, with raw, source/normalized, config, and calibration; keep the confidence heuristic separate from uncertainty.
3. Measure the sensing budget, the interval, and the shadow guard on a matched baseline and in an eight-arm factorial; keep the true reference separate, and keep every negative result.
4. Real policy transfer has command, then ACK, then a new processing_version; report quality, latency, real bytes, and measured energy independently of digital fitness.
5. A locked experiment on an unseen device/day, with drift/packet loss/corruption, and the criteria latency, event preservation, coverage, and false rollback; a valid positive result is accepted, and the threshold is not changed after seeing the test.

Primary sources read: TI FDC1004 Rev C, TI FDC2214, IETF RFC8428 SenML, W3C SSN/SOSA, BIPM VIM calibration/uncertainty, the Paho Client API, and Vite emptyOutDir; the links are in SOURCES.md and in the supplementary report that accompanies the package. The contract is inspired by the standards; without an official validator we do not claim SenML conformance. The parts of the method have prior work; innovation of the combination needs the result of a comparative experiment.
