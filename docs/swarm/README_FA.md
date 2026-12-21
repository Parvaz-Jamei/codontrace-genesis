# Genesis Wi-Fi Sensor Swarm — V1 (now in English)

This patch is built on `694af75a4047c98a24eb90e7f1c8bf10ff149d8c`. It has no firmware, no push, and no default change to the engine ecology. A microcontroller or a single-board computer only implements the network contract; Genesis takes the data and the capabilities, analyzes them, and sends a request.

## Setup

```bash
python -m pip install -e '.[swarm]'
# Set the API token from a secret manager or a secure environment; do not write it inside git.
python -m codontrace.swarm serve --host 127.0.0.1 --port 8765 --swarm-id lab
```

Standalone panel: `http://127.0.0.1:8765/swarm.html`. The main panel is untouched. Start/continue, pause, and stop concern acceptance of data and host commands; a physical stop of board sampling is possible only with a firmware capability and a confirmed response. Binding to the network with `--host 0.0.0.0` requires `CODONTRACE_API_TOKEN`. Outside localhost, put HTTP behind a reverse proxy with TLS. The console server itself does not terminate TLS.

For MQTT and the API in **one process**:

```bash
# Set CODONTRACE_MQTT_USERNAME and CODONTRACE_MQTT_PASSWORD outside the code.
python -m codontrace.swarm serve --swarm-id lab --mqtt-host broker.example --mqtt-port 8883 --ca-file ca.pem
```

The broker must have TLS, authentication, and an independent ACL for each node: each node publishes only on `genesis/swarm/lab/NODE/up` and subscribes only on `genesis/swarm/lab/NODE/down`. An announcement of wifi=true is not, by itself, proof of a Wi-Fi connection or of identity; those are the responsibility of the network and of authentication. QoS=1 may repeat a message: input is deduplicated by boot_id/seq, and firmware must execute command_id idempotently. retain is forbidden for telemetry and for commands. An MQTT transport ACK is not the same as executing the command; a response from the node is required.

## Message contract

`schema=genesis_swarm_v1`, `swarm_id`, `node_id`, `boot_id`, `seq` as an ascending integer, `kind`, and `payload` are required. The first message of every boot must be hello. All numbers are finite, times are UTC milliseconds, and the sampling clock is synchronized. A device with a relative clock must be mapped to UTC time in the adapter, and that uncertainty must be measured before a scientific run.

```json
{"schema":"genesis_swarm_v1","swarm_id":"lab","node_id":"esp01","boot_id":"boot1","seq":0,"kind":"hello","payload":{"wifi":true,"channels":{"temp":{"quantity":"temperature","unit":"degC"}},"operations":["sample","raw","features","result","set_rate","pipeline","capsule"]}}
```

Reading: `channel, sample_ms, value, processing_version`; optional: `raw` up to 256 values, `features` up to 32, `quality` in [0, 1], `reference` together with `reference_id` and `energy_j`. A reference is only declared data; the researcher must confirm that it is independent and that it is calibrated. A heartbeat has an empty payload. A reply includes `command_id, ok` and an optional message. Firmware advertises only the operations it actually supports. pipeline/capsule send bounded numeric settings, not arbitrary executable code.

Limits: 256 nodes per swarm, 32 sessions in the service, 256 pending commands, an archive of 1024 commands, display of 512 readings, and 128 engine boundaries. The full archive stays in events.jsonl; the panel does not load the full archive into RAM. The default TTL is 10 seconds, the allowed skew is 2 seconds, and alignment in fusion is one second. A rebooted device does not inherit the previous trust weight; a change of processing_version also resets the weight. When there is no valid data, the output is None, not a fabricated zero.

## API and the LLM tool

POST `/api/swarm` with `Authorization: Bearer TOKEN` and body `{"action":"snapshot","args":{"swarm_id":"lab"}}`. GET snapshot is protected as well. For HTTP nodes, `CODONTRACE_SWARM_NODE_TOKENS` can be set to a JSON object such as `{"lab/esp01":"secret"}`. This token allows only ingest for that same node; do not give the operator token to a node. Secrets are not recorded in the snapshot or in the log.

| action | parameters besides swarm_id | actual work |
|---|---|---|
| snapshot | — | real data and status, even when paused/stopped |
| ingest | message | intake of hello/reading/heartbeat/reply |
| command | node_id, operation, params; optional timeout_ms | pending, with a same-identity response and expiry |
| status | status: running/paused/stopped | control of host intake |
| fusion | quantity, unit; optional mode | median/mean/calibrated, with a check of unit and freshness |
| diagnosis | quantity, unit; optional reference, tolerance | an error candidate; no claim of causal diagnosis |
| plan | quantity, unit; optional budget | send an oldest-first request based on capability and availability |
| calibrate | key, reference, reference_id; optional scale | learn a weight on the declared reference |
| pipeline_fit | values, references, seed; optional rounds | evolutionary search of processing on the host |
| capsule_validate | candidate, baseline, values, references; optional minimum_gain | accept or reject transfer based on local validation |
| processing_contrast | frame, reference; optional tolerance | compare raw/processed with the reference |
| information_level | options, byte_budget, maximum_mse | choose raw/features/result under a JSON budget and the declared validation error |
| twin_fit | references, observations | a linear calibration twin, not a complete physical twin |
| coevolve | references, seed; optional rounds, disturbance_budget | limited co-adaptation of policy and disturbance on the host |

Every action rejects unknown fields. Information at the different levels must have a validation_id. The information_level output measures only the size of the useful payload, not radio energy or Wi-Fi overhead.

The tool `swarm_inspect` has been added to the catalog of scientific LLM tools: read-only, with swarm_id, and limited to selected_run_id if one has been selected. Analysis and charts come from the recorded history, including in pause/stop; charts are separated by quantity/unit. This patch does not give the LLM authority to send a hardware command; the operator uses the API. Extending this to automatic control requires a separate permission policy.

## A real connection to the engine

`SwarmEngineLink.attach(engine)` attaches to the real engine's generation_boundary_observers and records run_id, spec_digest, fusion, and commands. The default mode is **observer**. For data to affect the environment, provide a domain-specific mapper and use `link.run_ticks()`; the mapping is done before the engine step. A direct `engine.run_ticks()` does not run the input mapping. Sensor data is not necessarily digital ATP; a conversion of energy or of a physical quantity must carry a unit and must be tested. Pipeline evolution in this patch is on the host and must not be presented as the reproductive fitness of every ALife organism.

Use one shared coordinator, in one process, for engine/API/MQTT. The journal on the local filesystem is single-writer; the operating-system lock serializes writes, and a writer that has an old snapshot is stopped instead of forking the hash chain. This is not a distributed database and it is not a network-filesystem guarantee. On an fsync error, further writing is blocked; after inspecting the log, build a fresh coordinator. An incomplete record is fail-closed and is not deleted automatically.

## Experiment and replay

```bash
python -m codontrace.swarm probe --output swarm_probe --seeds 16 --samples 64
python -m codontrace.swarm replay --swarm-id lab --journal swarm_runs/lab/events.jsonl
python -m pytest -o addopts='' tests/test_swarm_protocol_runtime.py tests/test_swarm_engine_api.py
```

The probe really runs the ten paths and flushes metrics.jsonl live; the data are **synthetic**. Replay checks the hash chain, the configuration, and state_digest; replay is a decision of the host, not a reconstruction of the real world. A final scientific finding does not come from passing a unit test. The research plan and the controls are in RESEARCH_PLAN_FA.md.

Sample of the engine connection: `examples/swarm_engine_link.py`; this example is explicitly synthetic. Test report and limits: [VALIDATION.md](VALIDATION.md).

## V2 addition

The React tab "Layer Atlas" and the page `/simulation.html` were added. The previous sections are kept; the main-panel build file was updated because of the new tab. Guide: [Simulation Atlas](../simulation/README_FA.md).

## V4 — uncertainty, freshness, and conservative transfer

Three new tools and their API actions are described in the [V4 guide](DECISION_SUPPORT_V4_FA.md). freshness_plan is connected to the time and the capability of real nodes; uncertainty_interval and capsule_shadow require independent data and an independent reference. The 16-seed example report is readable by the LLM through the readonly tool `swarm_decision_report`. A scheduler recommendation or a rollback recommendation is not a physical command, and execution on the board must be proved with an independent ACK.

## V5: typed sensors and durability

Protocol v1 is kept, and v2 is added for scalar/vector/waveform/boolean/category. Support for the data is not the same as support by every algorithm. The real FDCxCapSense connection, host-configurable normalization, replay of a rotated journal, and the test and limit details: [AUDIT_V5_FA.md](AUDIT_V5_FA.md). Sample: `examples/swarm_generic_sensors.py`.

Code path of the common engine sections (journal, coordination core, channel descriptors, QD, decision support): [ENGINE_SECTIONS.md](ENGINE_SECTIONS.md).
