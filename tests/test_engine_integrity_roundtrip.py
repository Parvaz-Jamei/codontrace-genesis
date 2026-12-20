"""Integration contracts at replay, live generation and serial boundaries."""

from dataclasses import replace

import pytest

from codontrace.engine import GenesisEngine
from codontrace.errors import ReplayError
from codontrace.genesis.runtime_profiles import GenesisRuntimeProfile
from codontrace.replay import RecordedInputProvider
from codontrace.swarm.serial_sensor import stream
from codontrace.trace import WORLD_EVENT_RESOURCE_PLACED, WorldEvent


def fresh(provider=None):
    spec = GenesisRuntimeProfile.life_loop_world(seed=7, tick_count=2, population=4)
    return GenesisEngine.from_spec(spec, generation_input_provider=provider)


def source(*, generation_index, world_view):
    return [
        WorldEvent(
            schema_version=1,
            step=generation_index,
            sequence=0,
            event_type=WORLD_EVENT_RESOURCE_PLACED,
            position=(0, 0),
            amount=1.5,
            source="exogenous",
            reason="test",
            after={"resource": 1.5},
        )
    ]


@pytest.mark.parametrize("change", [{"world_digest_after": "0" * 64}, {"tick_index": 1}])
def test_bad_provenance_cannot_change_live_state(change):
    original = fresh(source)
    original._apply_generation_inputs(source, tick_index=0)
    record = replace(original.exogenous_inputs[0], **change)
    replay = fresh(RecordedInputProvider([record]))
    before = replay.world_digest()
    with pytest.raises(ReplayError):
        replay.run_ticks(1)
    assert replay.world_digest() == before
    assert not replay.exogenous_inputs and not replay.tick_results


@pytest.mark.parametrize("bad", [True, False, 1.0, "1", -1])
def test_invalid_ticks(bad):
    engine = fresh()
    with pytest.raises(ValueError):
        engine.run_ticks(bad)
    assert not engine.tick_results


@pytest.mark.parametrize("cell", [(True, 1), (-1, 0), (999, 0), (0,), ("0", 1)])
def test_bad_mapping_rejected_before_io(tmp_path, cell):
    engine = fresh(source)
    with pytest.raises(ValueError):
        stream(engine, object(), tmp_path / "journal", count=1, resource_cell=cell)
    assert engine.generation_input_provider is source
    assert not engine.tick_results and not (tmp_path / "journal").exists()


@pytest.mark.parametrize("bad", [True, False, -1, float("nan"), float("inf"), float("-inf"), 10**400])
def test_bad_resource_cannot_mutate_world(bad):
    from codontrace.errors import ConfigurationError
    from codontrace.world import World2D

    w = World2D(2, 2, resources={(0, 0): 3.0})
    before = w.digest()
    with pytest.raises(ConfigurationError):
        w.place_resource((0, 0), bad)
    event = source(generation_index=0, world_view=w)[0]
    event.after["resource"] = bad
    with pytest.raises(ConfigurationError):
        w.apply_world_event(event)
    with pytest.raises(ConfigurationError):
        World2D.from_dict(dict(w.to_dict(), resources=[[[0, 0], bad]]))
    with pytest.raises(ConfigurationError):
        World2D(2, 2, resources={(0, 0): bad})
    assert w.digest() == before


def test_sensor_appends_after_verified_replay_prefix():
    from codontrace.swarm.serial_sensor import _SensorResourceProvider

    original = fresh(source)
    original._apply_generation_inputs(source, tick_index=0)
    record = original.exogenous_inputs[0]
    for valid in (False, True):
        previous = RecordedInputProvider([record if valid else replace(record, world_digest_after="0" * 64)])
        sensor = _SensorResourceProvider((0, 0), previous)
        sensor.pending = 2.0
        e = fresh(sensor)
        before = e.world_digest()
        if not valid:
            with pytest.raises(ReplayError):
                e._apply_generation_inputs(sensor, tick_index=0)
            assert e.world_digest() == before
            continue
        e._apply_generation_inputs(sensor, tick_index=0)
        assert e.exogenous_inputs[0].events[-1].before == {"resource": 1.5}
        assert e.runner.world.resource_amount((0, 0)) == 2.0


def test_interrupted_step_invalidates_previous_evidence():
    e = fresh()
    e.run_ticks(0)

    def abort(*, generation_index):
        raise RuntimeError("interrupted")

    e.generation_boundary_observers.append(abort)
    with pytest.raises(RuntimeError, match="interrupted"):
        e.run_ticks(1)
    assert e._last_result is None and len(e.tick_results) == 1


def test_serial_journal_agrees_with_engine_and_detaches(tmp_path):
    import json
    from pathlib import Path
    from unittest.mock import Mock

    port = Mock()
    port.write.side_effect = len
    port.read_until.side_effect = (Path(__file__).parent / "fixtures/phase3/adc.jsonl").read_bytes().splitlines(True)
    e = fresh()
    path = tmp_path / "sensor"
    link = stream(e, port, path, count=1, resource_cell=(0, 0), clock=lambda: 1700000000000)
    row = json.loads(path.read_text().splitlines()[-1])
    record = e.exogenous_inputs[0]
    assert record.world_digest_after != record.world_digest_before
    assert record.world_digest_after in json.dumps(row)
    assert record.world_digest_before in json.dumps(row)
    assert e.generation_input_provider is None and link.engine is None
    with pytest.raises(ValueError):
        link.run_ticks(1)
