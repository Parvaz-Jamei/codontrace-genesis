"""Request one UTC-tagged ADC reading per generation from the SwarmSensor sketch."""
from __future__ import annotations

import argparse
import sys
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from codontrace.swarm.engine import SwarmEngineLink
from codontrace.swarm.protocol import decode
from codontrace.swarm.runtime import SwarmCoordinator
from codontrace.trace import WORLD_EVENT_RESOURCE_PLACED, WorldEvent


class _SensorResourceProvider:
    """Supplies the mapped sensor resource as an exogenous world event.

    The engine applies and journals the event through its generation input
    seam before the step, so the placement is replayable from the recorded
    inputs instead of being a direct world mutation.
    """

    def __init__(self, cell: tuple[int, int], previous: Any) -> None:
        self.cell = cell
        self.previous = previous
        self.pending: float | None = None
        self.prior_digest: str | None = None

    def verify_staged_inputs(self, *, generation_index: int, tick_index: int, world_digest_after: str) -> None:
        # A recorded prefix has its own postcondition before the live ADC event.
        verify = getattr(self.previous, "verify_staged_inputs", None)
        if self.prior_digest is not None and callable(verify):
            verify(generation_index=generation_index, tick_index=tick_index, world_digest_after=self.prior_digest)

    def __call__(self, *, generation_index: int, world_view: Any) -> list[WorldEvent]:
        events: list[WorldEvent] = []
        if self.previous is not None:
            events.extend(self.previous(generation_index=generation_index, world_view=world_view.clone()))
        self.prior_digest = None
        if events:
            for event in events:
                world_view.apply_world_event(event)
            self.prior_digest = world_view.digest()
        if self.pending is None:
            return events
        if world_view.is_wall(self.cell) or world_view.get_custom_cell(self.cell) is not None:
            raise ValueError("resource mapping blocked by preceding inputs")
        amount, self.pending = self.pending, None
        before = world_view.resource_amount(self.cell)
        events.append(WorldEvent(
            schema_version=1,
            step=generation_index,
            sequence=len(events),
            event_type=WORLD_EVENT_RESOURCE_PLACED,
            position=self.cell,
            amount=amount,
            source="swarm_sensor",
            reason="serial_adc_mapped_resource",
            before={"resource": before},
            after={"resource": amount},
        ))
        return events


def stream(engine: Any, port: Any, journal: Path, *, count: int,
           resource_cell: tuple[int, int] | None = None,
           clock: Callable[[], int] = lambda: time.time_ns() // 1_000_000) -> SwarmEngineLink:
    """The host timestamps requests. Reject stale, duplicate or wrong-session replies."""
    if type(count) is not int or count < 1 or count > engine.spec.tick_count:
        raise ValueError("invalid generation count")
    if resource_cell is not None and (
        not isinstance(resource_cell, tuple) or len(resource_cell) != 2
        or any(type(coord) is not int for coord in resource_cell)
        or not engine.runner.world.in_bounds(resource_cell)
        or engine.runner.world.is_wall(resource_cell)
        or engine.runner.world.get_custom_cell(resource_cell) is not None
    ):
        raise ValueError("invalid resource mapping cell")
    if journal.exists():
        raise FileExistsError(journal)
    hub = SwarmCoordinator("genesis", journal=journal)

    def transfer(request: bytes, kind: str, seq: int, start: int) -> dict[str, Any]:
        if port.write(request) != len(request):
            raise OSError("incomplete serial write")
        port.flush()
        raw = port.read_until(b"\n", 8192)
        now = clock()
        if not raw.endswith(b"\n") or not 0 <= now - start <= 1000:
            raise TimeoutError("missing or stale serial response")
        msg = decode(raw)
        if (msg["swarm_id"], msg["node_id"], msg["kind"], msg["seq"]) != ("genesis", "esp32", kind, seq):
            raise ValueError("unexpected device frame")
        if kind == "reading":
            data = msg["payload"]
            if (msg["boot_id"] != hello["boot_id"] or data["sample_ms"] != start
                    or data["channel"] != "adc35" or data["valid"] is not True):
                raise ValueError("wrong session, timestamp or sensor")
            value = data["value"]
            if type(value) not in (int, float) or not 0 <= value <= 4095 or int(value) != value:
                raise ValueError("invalid 12-bit ADC code")
        if hub.ingest(msg, now_ms=now).get("accepted") is not True:
            raise ValueError("coordinator rejected frame")
        return msg

    provider: _SensorResourceProvider | None = None
    previous_provider = getattr(engine, "generation_input_provider", None)

    def map_resource(world: Any, fusion: dict[str, Any]) -> None:
        # Explicit model intervention, overwriting one resource pool before the step.
        # The placement itself is handed to the engine's generation input seam.
        if resource_cell is None or world.get_custom_cell(resource_cell) is not None:
            raise ValueError("resource mapping requires a non-custom cell")
        if provider is not None:
            provider.pending = 1.0 + fusion["value"] / 4095.0

    hello = transfer(b"H\n", "hello", 0, clock())
    if resource_cell is not None:
        provider = _SensorResourceProvider((resource_cell[0], resource_cell[1]), previous_provider)
        engine.generation_input_provider = provider
    link = SwarmEngineLink(hub, quantity="adc_code", unit="count", clock_ms=clock, required=True,
                           environment_mapper=map_resource if resource_cell is not None else None).attach(engine)
    try:
        for i in range(count):
            start = clock()
            transfer(f"S {start}\n".encode("ascii"), "reading", i + 1, start)
            link.run_ticks(1)
    finally:
        engine.generation_boundary_observers.remove(link)
        link.engine = None
        if provider is not None:
            engine.generation_input_provider = previous_provider
    return link


def main() -> None:
    import serial

    from codontrace.engine_runtime import GenesisEngine
    from codontrace.genesis.runtime_profiles import GenesisRuntimeProfile

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("port")
    parser.add_argument("journal", type=Path)
    parser.add_argument("--generations", type=int, default=4)
    parser.add_argument("--resource-cell", type=int, nargs=2)
    args = parser.parse_args()
    engine = GenesisEngine.from_spec(GenesisRuntimeProfile.life_loop_world(
        seed=7, tick_count=args.generations, population=6))
    with serial.Serial(args.port, 115200, timeout=1, write_timeout=1) as port:
        time.sleep(5)
        port.reset_input_buffer()
        stream(engine, port, args.journal, count=args.generations,
               resource_cell=tuple(args.resource_cell) if args.resource_cell else None)
    sys.stdout.write(f"{engine.runner.population.generation} {engine.runner.world.digest()}\n")
    sys.stdout.flush()


if __name__ == "__main__":
    main()
