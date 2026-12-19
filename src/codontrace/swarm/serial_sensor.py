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


def stream(engine: Any, port: Any, journal: Path, *, count: int,
           resource_cell: tuple[int, int] | None = None,
           clock: Callable[[], int] = lambda: time.time_ns() // 1_000_000) -> SwarmEngineLink:
    """The host timestamps requests. Reject stale, duplicate or wrong-session replies."""
    if type(count) is not int or count < 1 or count > engine.spec.tick_count:
        raise ValueError("invalid generation count")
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

    def map_resource(world: Any, fusion: dict[str, Any]) -> None:
        # Explicit model intervention, overwriting one resource pool before the step.
        if resource_cell is None or world.get_custom_cell(resource_cell) is not None:
            raise ValueError("resource mapping requires a non-custom cell")
        world.place_resource(resource_cell, 1.0 + fusion["value"] / 4095.0)

    hello = transfer(b"H\n", "hello", 0, clock())
    link = SwarmEngineLink(hub, quantity="adc_code", unit="count", clock_ms=clock, required=True,
                           environment_mapper=map_resource if resource_cell is not None else None).attach(engine)
    try:
        for i in range(count):
            start = clock()
            transfer(f"S {start}\n".encode("ascii"), "reading", i + 1, start)
            link.run_ticks(1)
    finally:
        engine.generation_boundary_observers.remove(link)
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
