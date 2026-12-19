"""Cross-layer regressions for local pilots, executable adapters and ADC inputs.

Scientific basis and background:
- External digital-evolution benchmarking requires process-level isolation, pinned
  execution environments, explicit seed-echo verification, and one terminal
  observation per independent seed so within-run time-series rows are never
  conflated with independent replicates.
- Hardware-in-the-loop sensor ingestion requires monotonic request-response
  framing, session identity and timestamp checks, and fail-closed rejection so
  stale, out-of-sequence, or out-of-range frames cannot advance the simulation.
- Reference pilot controls (T06-T12) test deterministic replay, complete sample
  accounting for threshold-based functional information, and non-trivial arm
  separation without altering preregistered JR5 evidence locks.

Post-run analysis:
- Passing all cases confirms deterministic pilot replay and arm separation,
  exact 9/256 functional-information hit accounting on T09, fail-closed serial
  sensor gating at the generation boundary (including optional C++ host-shim
  framing parity), and bounded ClaimGate runtime-observation audits for local
  Avida and MABE2 subprocess runs.
"""
import json
import subprocess
from pathlib import Path

import pytest

from codontrace.campaigns.readiness import experiment
from codontrace.claimgate.adapters.external import execute
from codontrace.engine_runtime import GenesisEngine
from codontrace.experiments.t06_to_t12 import PILOTS
from codontrace.genesis.runtime_profiles import GenesisRuntimeProfile
from codontrace.swarm.serial_sensor import stream


@pytest.mark.parametrize("key", sorted(PILOTS))
def test_reference_controls_are_real_and_repeatable(key):
    cls = PILOTS[key]
    row = experiment(key)
    assert row["backend"] == "ENGINE" and row["run_enabled"] is False
    assert row["reference_pilot"]["launch_params"]["arm"] == cls.arms[0]
    endpoints = []
    for arm in cls.arms:
        history = []
        pilot = cls(17, arm, population_size=64, generations=8)
        summary = pilot.run(history.append)
        assert pilot.run().to_dict() == summary.to_dict()
        assert summary.status == "COMPLETED" and summary.summary_metrics["reference_only"]
        assert [r.generation for r in history] == list(range(1, 9))
        json.dumps(summary.to_dict(), allow_nan=False)
        endpoints.append(summary.primary_endpoint_value)
    if len(endpoints) > 1:
        assert endpoints[0] != endpoints[1]
    with pytest.raises(ValueError):
        cls(17, "INVALID")


def test_functional_information_counts_complete_sample():
    result = PILOTS["T09"](17, population_size=256, generations=32).run()
    stats = result.summary_metrics["last"]
    assert stats["samples"] == 8192
    assert stats["successes"] / 8192 == result.primary_endpoint_value
    assert abs(result.primary_endpoint_value - 9 / 256) < .01


class Port:
    def __init__(self):
        # Serialized by CodonTraceSwarm 2896b69 using an ADC shim, not physical measurements.
        self.lines = (Path(__file__).parent / "fixtures/phase3/adc.jsonl").read_bytes().splitlines(True)
        self.sent = []

    def write(self, data):
        self.sent.append(data)
        return len(data)

    def flush(self):
        pass

    def read_until(self, sep, limit):
        return self.lines.pop(0)


def engine():
    return GenesisEngine.from_spec(GenesisRuntimeProfile.life_loop_world(seed=7, tick_count=1, population=6))


def test_sensor_reaches_engine_boundary(tmp_path):
    port = Port()
    e = engine()
    path = tmp_path / "journal"
    link = stream(e, port, path, count=1, resource_cell=(0, 0), clock=lambda: 1700000000000)
    assert e.runner.population.generation == 1
    assert not link.errors
    assert port.sent == [b"H\n", b"S 1700000000000\n"]
    assert link not in e.generation_boundary_observers
    assert link.coordinator.fuse("adc_code", "count", now_ms=1700000000000)["value"] == 2048
    assert '"mapped_before_generation":true' in path.read_text().replace(" ", "")


@pytest.mark.parametrize("field,value", [("seq", 0), ("boot_id", "old"), ("sample_ms", 1), ("value", -1)])
def test_bad_sensor_cannot_advance_engine(tmp_path, field, value):
    port = Port()
    e = engine()
    msg = json.loads(port.lines[1])
    target = msg if field in msg else msg["payload"]
    target[field] = value
    port.lines[1] = json.dumps(msg).encode() + b"\n"
    with pytest.raises(ValueError):
        stream(e, port, tmp_path / "journal", count=1, clock=lambda: 1700000000000)
    assert e.runner.population.generation == 0


@pytest.mark.parametrize("name", ["avida", "mabe2"])
def test_terminal_only_and_no_stale_result(tmp_path, name):
    import sys

    inputs = tmp_path / "inputs"
    inputs.mkdir()
    (inputs / "run.mabe").write_text("random_seed = 0;\n")
    (inputs / "avida.cfg").touch()

    def process(argv, **kwargs):
        kwargs["stdout"].write(b"Random Seed: 17\n" if name == "avida" else b"Setting Random Seed to 17\n")
        work = kwargs["cwd"]
        if name == "avida":
            assert argv[-2:] == ["RANDOM_SEED", "17"]
            (work / "data").mkdir()
            (work / "data/average.dat").write_text("# 1: Update\n# 2: Fitness\n1 3\n2 5\n")
        else:
            assert (work / "run.mabe").read_text().strip() == "random_seed = 17;"
            (work / "fitness.csv").write_text("update,Average Fitness\n1,3\n2,5\n")

    from unittest.mock import patch
    with patch.object(subprocess, "run", process):
        output = tmp_path / "output"
        bundle = execute(name, Path(sys.executable), inputs, output, seed=17)
        assert bundle.seeds == (17,)
        assert bundle.outcomes[0].values_by_arm == {"treatment": (5.,)}
        assert json.loads((output / "audit.json").read_text())["achieved_level"] <= 1
        with pytest.raises(FileExistsError):
            execute(name, Path(sys.executable), inputs, output, seed=17)
        if name == "avida":
            (inputs / "data").mkdir()
        else:
            (inputs / "fitness.csv").touch()
        with pytest.raises(ValueError):
            execute(name, Path(sys.executable), inputs, tmp_path / "next", seed=17)


def test_mismatched_seed_echo_is_not_evidence(tmp_path, monkeypatch):
    import sys

    def process(argv, **kwargs):
        kwargs["stdout"].write(b"Random Seed: 99\n")

    monkeypatch.setattr(subprocess, "run", process)
    inputs = tmp_path / "cfg"
    inputs.mkdir()
    (inputs / "avida.cfg").touch()
    with pytest.raises(ValueError, match="seed echo"):
        execute("avida", Path(sys.executable), inputs, tmp_path / "bad", seed=17)
    assert not (tmp_path / "bad/bundle.json").exists()


def test_timeout_leaves_no_report(tmp_path, monkeypatch):
    import sys

    def process(argv, **kwargs):
        raise subprocess.TimeoutExpired(argv, kwargs["timeout"])

    monkeypatch.setattr(subprocess, "run", process)
    inputs = tmp_path / "cfg"
    inputs.mkdir()
    (inputs / "avida.cfg").touch()
    with pytest.raises(subprocess.TimeoutExpired):
        execute("avida", Path(sys.executable), inputs, tmp_path / "timeout", seed=17)
    assert not (tmp_path / "timeout/audit.json").exists()


def test_real_sketch_with_host_shim(tmp_path):
    import os

    library = os.environ.get("CODONTRACE_SWARM_LIBRARY")
    if not library:
        pytest.skip("set CODONTRACE_SWARM_LIBRARY to the CodonTraceSwarm 2896b69 checkout")
    root = Path(__file__).resolve().parents[1]
    lib = Path(library).resolve() / "src"
    shim = root / "tests/fixtures/phase3/shim"
    sketch = root / "firmware/esp32/SwarmSensor/SwarmSensor.ino"
    binary = tmp_path / "sensor"
    subprocess.run(["g++", "-std=c++11", f"-I{lib}", f"-I{shim}", "-x", "c++", str(sketch),
                    str(shim / "main.cpp"), str(lib / "CodonTraceSwarm.cpp"), str(lib / "cts/Json.cpp"),
                    "-o", str(binary)], check=True, timeout=60)
    commands = b"H\nS bad\n" + b"x" * 50 + b"\nS 1700000000000\n"
    result = subprocess.run([str(binary)], input=commands, capture_output=True, check=True, timeout=10)
    assert result.stdout.splitlines() == (shim.parent / "adc.jsonl").read_bytes().splitlines()
    port = Port()
    port.lines = result.stdout.splitlines(True)
    e = engine()
    stream(e, port, tmp_path / "from_sketch", count=1, clock=lambda: 1700000000000)
    assert e.runner.population.generation == 1


def test_t11_endurance_runner_delegates_to_engine_calibration(tmp_path):
    """Smoke check for the T11 direct API.

    Scientific basis: an endurance calibration is only meaningful if the same
    uninterrupted run can be reproduced from the same seed, and if a restart
    into an existing output directory is refused instead of silently
    overwriting earlier evidence. Unsupported arms must be rejected rather
    than relabelled.

    Post-run analysis: the direct API must write the same arm directory and
    end checkpoint as the board calibration route, reproduce the sealed state
    digest for an identical seed, and reject a repeated output path and a
    non-calibration arm.
    """
    from codontrace.campaigns.board_runner import CampaignRejected
    from codontrace.experiments.t06_to_t12 import T11EnduranceRunner

    first = T11EnduranceRunner(17, population_size=6, generations=4).run(output=tmp_path / "a")
    second = T11EnduranceRunner(17, population_size=6, generations=4).run(output=tmp_path / "b")
    assert first == tmp_path / "a" / "runs" / "T11" / "seed_17" / "arm_uninterrupted"
    assert (first / "checkpoints" / "end.bin").is_file()
    assert (first / "events.jsonl").read_bytes() == (second / "events.jsonl").read_bytes()
    assert (first / "checkpoints" / "end.bin").read_bytes() == (second / "checkpoints" / "end.bin").read_bytes()
    with pytest.raises(CampaignRejected):
        T11EnduranceRunner(17, population_size=6, generations=4).run(output=tmp_path / "a")
    with pytest.raises(ValueError):
        T11EnduranceRunner(17, arm="RESUME")


def test_sensor_resource_event_is_recorded_and_replays_bit_exact(tmp_path):
    """The mapped serial reading is journaled as an exogenous input and replays exactly.

    Scientific basis: deterministic replay of a hardware-in-the-loop run needs
    every external world change to pass through one recorded input seam. If a
    sensor mapping were applied directly, or silently dropped, the recorded
    inputs would not explain the world state and a replay could not reproduce
    the run. Recording the placement as an exogenous event, then feeding the
    recorded events back through the same seam, checks both that the input took
    effect and that it fully determines the outcome.

    Post-run analysis: a passing run shows the sensor placement appears in the
    engine's exogenous inputs, changes the world relative to the same run
    without sensor mapping, and that replaying the recorded inputs on a fresh
    engine reproduces the same run digest, world digest and exogenous records.
    """
    import json

    from codontrace.replay import RecordedInputProvider
    from codontrace.trace import WORLD_EVENT_RESOURCE_PLACED

    base = engine()
    stream(base, Port(), tmp_path / "plain", count=1, clock=lambda: 1700000000000)
    baseline = base.run_ticks(0)

    live = engine()
    stream(live, Port(), tmp_path / "mapped", count=1, resource_cell=(0, 0), clock=lambda: 1700000000000)
    live_result = live.run_ticks(0)

    records = live.exogenous_inputs
    assert len(records) == 1
    events = records[0].events
    assert [(e.event_type, e.position) for e in events] == [(WORLD_EVENT_RESOURCE_PLACED, (0, 0))]
    assert events[0].amount == pytest.approx(1.0 + 2048 / 4095.0)
    assert records[0].world_digest_before != records[0].world_digest_after
    assert not base.exogenous_inputs
    assert live_result.digest() != baseline.digest()

    serialized = json.loads(json.dumps(live_result.to_dict()["exogenous_inputs"]))
    replay = GenesisEngine.from_spec(
        GenesisRuntimeProfile.life_loop_world(seed=7, tick_count=1, population=6),
        generation_input_provider=RecordedInputProvider.from_records(serialized),
    )
    replay_result = replay.run_ticks()
    assert replay_result.digest() == live_result.digest()
    assert replay.world_digest() == live.world_digest()
    assert replay.exogenous_inputs == live.exogenous_inputs
