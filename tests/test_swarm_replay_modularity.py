"""Regression tests for swarm GenerationInputProvider replay and one-way modularity.

Scientific basis: deterministic replay requires that exogenous inputs are
journaled once and read back only from that journal, so a replayed run
reproduces the recorded digests bit for bit. A one-way dependency, where
optional swarm modules depend on the engine and never the reverse, keeps the
engine's replay contract independent of hardware or transport layers.

Post-run analysis: a passing suite verifies bit-exact digest reproduction
for swarm-mapped GenerationInputProvider runs under RecordedInputProvider
and confirms that swarm modules do not mutate world resources directly or
invert the engine dependency; any failure indicates a replay or modularity
boundary violation.
"""

from __future__ import annotations

import ast
import json
from pathlib import Path

from codontrace.engine import GenesisEngine
from codontrace.genesis.runtime_profiles import GenesisRuntimeProfile
from codontrace.replay import RecordedInputProvider
from codontrace.rng import RNGManager
from codontrace.trace import WORLD_EVENT_RESOURCE_PLACED, WorldEvent
from codontrace.world import World2D

REPO_ROOT = Path(__file__).resolve().parents[1]
SWARM_DIR = REPO_ROOT / "src" / "codontrace" / "swarm"
FORBIDDEN_WORLD_MUTATION_CALLS = frozenset({"place_resource", "place_resource_event"})


class SwarmMappedInputProvider:
    """Maps deterministic swarm sensor telemetry into validated WorldEvents."""

    def __init__(self, *, readings: tuple[float, ...], seed: int = 23) -> None:
        self._readings = readings
        self._rng = RNGManager(seed=seed, namespace="swarm/sensor-input-provider")

    def __call__(self, *, generation_index: int, world_view: World2D) -> list[WorldEvent]:
        reading = self._readings[generation_index % len(self._readings)]
        amount = round(1.0 + max(0.0, float(reading)), 6)
        x = self._rng.randrange(world_view.width)
        y = self._rng.randrange(world_view.height)
        return [
            WorldEvent(
                schema_version=1,
                step=generation_index,
                sequence=0,
                event_type=WORLD_EVENT_RESOURCE_PLACED,
                position=(x, y),
                amount=amount,
                source="swarm_sensor",
                reason="swarm_mapped_resource",
                after={"resource": amount},
            )
        ]


def test_swarm_mapped_inputs_replay_bit_exact_with_recorded_input_provider() -> None:
    spec = GenesisRuntimeProfile.life_loop_world(seed=7, tick_count=5, population=4)
    baseline = GenesisEngine.from_spec(spec).run_ticks()

    provider = SwarmMappedInputProvider(readings=(0.25, 0.75, 1.50, 0.50, 2.00))
    live_engine = GenesisEngine.from_spec(spec, generation_input_provider=provider)
    live_result = live_engine.run_ticks()

    assert live_engine.exogenous_inputs
    assert live_result.digest() != baseline.digest()

    serialized = json.loads(json.dumps(live_result.to_dict()["exogenous_inputs"]))
    replay_provider = RecordedInputProvider.from_records(serialized)
    replay_engine = GenesisEngine.from_spec(spec, generation_input_provider=replay_provider)
    replay_result = replay_engine.run_ticks()

    assert replay_engine.spec.digest() == live_engine.spec.digest()
    assert replay_result.digest() == live_result.digest()
    assert replay_result.snapshot.digest() == live_result.snapshot.digest()
    assert replay_engine.world_digest() == live_engine.world_digest()
    assert replay_result.snapshot.world_digest == live_result.snapshot.world_digest
    assert replay_engine.exogenous_inputs == live_engine.exogenous_inputs


def _find_direct_place_resource_calls(source: str) -> list[tuple[int, str]]:
    tree = ast.parse(source)
    violations: list[tuple[int, str]] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            if node.func.attr in FORBIDDEN_WORLD_MUTATION_CALLS:
                violations.append((node.lineno, node.func.attr))
    return violations


def test_swarm_modules_do_not_bypass_engine_with_direct_place_resource() -> None:
    found: list[str] = []
    for py_file in sorted(SWARM_DIR.rglob("*.py")):
        rel = py_file.relative_to(REPO_ROOT).as_posix()
        for lineno, attr in _find_direct_place_resource_calls(py_file.read_text(encoding="utf-8")):
            found.append(f"{rel}:{lineno}: direct .{attr}() call")
    assert not found, "Swarm modules must route world mutations via GenerationInputProvider:\n" + "\n".join(found)


def test_place_resource_guard_catches_direct_mutation_bypass() -> None:
    bad_snippet = (
        "def map_resource(world, reading):\n"
        "    world.place_resource((1, 2), reading)\n"
        "    world.place_resource_event((1, 2), reading)\n"
    )
    caught = _find_direct_place_resource_calls(bad_snippet)
    assert caught == [(2, "place_resource"), (3, "place_resource_event")]


def test_one_way_swarm_to_engine_import_direction() -> None:
    from tests.characterization._imports import chains

    engine_core = (
        "codontrace.engine",
        "codontrace.engine_runtime",
        "codontrace.engine_spec",
        "codontrace.engine_results",
        "codontrace.engine_digest",
        "codontrace.replay",
        "codontrace.world",
        "codontrace.rng",
    )
    found = chains(engine_core, ("codontrace.swarm",))
    assert not found, f"engine-core must never import codontrace.swarm: {found}"
