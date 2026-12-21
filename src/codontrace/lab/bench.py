"""Non-actuating serial checks and independent integration of external meter samples."""

from __future__ import annotations

import argparse
import csv
import math
import time
from collections.abc import Callable
from importlib import import_module
from pathlib import Path
from typing import TextIO

from codontrace.experiments.adaptive_foraging.coupled import TABLES, Gate
from codontrace.experiments.adaptive_foraging.protocol import Adult, Body, Brain

from .design import Data, encode


def meter(source: TextIO, instrument: str, max_gap: float) -> Data:
    if type(max_gap) not in (float, int) or not math.isfinite(max_gap) or max_gap <= 0 or not instrument.strip():
        raise ValueError("specify instrument and positive finite sample gap")
    rows = csv.reader(source, strict=True)
    if next(rows, None) != ["time_s", "voltage_V", "current_A"]:
        raise ValueError("expected simultaneous time_s,voltage_V,current_A")
    intervals = []
    previous = None
    start = 0.0
    peak_gap = 0.0
    for row in rows:
        t, v, i = map(float, row)
        power = v * i
        if not all(math.isfinite(x) and x >= 0 for x in (t, v, i, power)):
            raise ValueError("require finite, nonnegative load samples")
        if previous is None:
            start = t
        else:
            dt = t - previous[0]
            if dt <= 0 or (dt > max_gap and not math.isclose(dt, max_gap, rel_tol=1e-12)):
                raise ValueError("non-increasing time or missing samples")
            peak_gap = max(peak_gap, dt)
            intervals.append((previous[1] / 2 + power / 2) * dt)
        previous = (t, power)
    if previous is None or not intervals:
        raise ValueError("need at least two samples")
    duration = previous[0] - start
    joules = math.fsum(intervals)
    if not math.isfinite(joules) or not math.isfinite(joules / duration):
        raise ValueError("energy overflow")
    return dict(
        instrument=instrument.strip(),
        samples=len(intervals) + 1,
        duration_s=duration,
        energy_J=joules,
        mean_W=joules / duration,
        max_gap_s=peak_gap,
        allowed_gap_s=max_gap,
        method="trapezoid_of_simultaneous_power",
        calibration_verified=False,
    )


def analog(exchange: Callable[[str], str]) -> Data:
    if exchange("R") != f"READY 6 8 8 60 {TABLES}":
        raise ValueError("unexpected policy or firmware")
    gate = Gate(Adult(0, 0, Brain(6, 8, 8, 60), Body()), "learn")
    samples = []
    for tick in range(20):
        tag, raw, mv, decision = exchange(f"S{tick:02}").split(" ", 3)
        code = int(raw)
        if tag != "S" or not 0 <= code <= 4095 or not 0 <= int(mv) <= 5000:
            raise ValueError("bad ADC response")
        cue = code // 1024
        d = gate.decide(tick, cue)
        if decision != f"D {tick} {cue} {d.guess} {d.action} {d.numerator} {d.denominator}":
            raise ValueError("decision mismatch")
        # Artificial feedback, no actuator. Score against a fixed test function.
        found = d.action == int(cue in (0, 3))
        if exchange(f"F{tick:02}{int(found)}") != f"OK {tick}":
            raise ValueError("feedback mismatch")
        gate.update(tick, cue, d.action, found)
        samples.append(dict(tick=tick, adc=code, adjacent_mV=int(mv), cue=cue, decision=decision, synthetic_hit=found))
    return dict(
        samples=samples,
        covered_bins=sorted({x["cue"] for x in samples}),
        sensor_validated=False,
        feedback="synthetic",
        decision_match=True,
    )


def serial_run(port: str) -> Data:
    with import_module("serial").Serial(port, 115200, timeout=2, write_timeout=2) as dev:
        time.sleep(2)
        dev.reset_input_buffer()

        def exchange(request: str) -> str:
            dev.write((request + "\n").encode("ascii"))
            line: bytes = dev.read_until(b"\n", 96)
            if not line.endswith(b"\n"):
                raise ValueError("incomplete response")
            return line.rstrip(b"\r\n").decode("ascii")

        return analog(exchange)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    hardware = modes.add_parser("probe")
    hardware.add_argument("--port", required=True)
    power = modes.add_parser("meter")
    power.add_argument("csv", type=Path)
    power.add_argument("--instrument", required=True)
    power.add_argument("--max-gap", required=True, type=float)
    a = parser.parse_args()
    try:
        if a.mode == "meter":
            with a.csv.open(encoding="utf-8-sig", newline="") as src:
                result = meter(src, a.instrument, a.max_gap)
        else:
            result = serial_run(a.port)
        import sys

        sys.stdout.write(encode(result) + "\n")
    except (OSError, ValueError, ImportError, ArithmeticError, csv.Error) as e:
        parser.error(str(e))


if __name__ == "__main__":
    main()
