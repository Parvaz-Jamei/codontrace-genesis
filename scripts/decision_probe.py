"""Cross-check compiled controller against the Python policy with no actuation."""

from __future__ import annotations

import argparse
import subprocess
import sys
import time
from itertools import product
from pathlib import Path
from typing import Any

from codontrace.experiments.adaptive_foraging.io import write_report
from codontrace.experiments.adaptive_foraging.policy import Controller
from codontrace.experiments.adaptive_foraging.protocol import Brain
from codontrace.experiments.adaptive_foraging.study import seal
from codontrace.experiments.frontiers.composition import oracle
from codontrace.rng import RNGManager


def vectors() -> list[tuple[str, str]]:
    ready = "READY 6 8 8 60 30440"
    result = [
        ("R", ready),
        ("F001", "ERR"),
        ("D004", "ERR"),
        ("D010", "ERR"),
        ("C010", "C 0"),
        ("C0x0", "ERR"),
        ("C00", "ERR"),
    ]
    for depth in (1, 2, 3):
        for ops in product(range(4), repeat=depth):
            for bits in product(range(2), repeat=depth + 1):
                line = f"C{bits[0]}" + "".join(f"{o}{v}" for o, v in zip(ops, bits[1:], strict=True))
                result.append((line, f"C {oracle(ops, bits)}"))
    rng = RNGManager(seed=3301, namespace="probe.v1")
    for _ in range(32):
        ctrl = Controller(Brain(6, 8, 8, 60), "learn")
        result.append(("R", ready))
        for t in range(20):
            cue = rng.randrange(4)
            d = ctrl.decide(t, cue)
            cmd = f"D{t:02}{cue}"
            result.append((cmd, f"D {t} {cue} {d.guess} {d.action} {d.numerator} {d.denominator}"))
            if t == 0:
                result.append((cmd, "ERR"))
            if d.action == -1:
                result.append((f"F{t:02}1", "ERR"))
            found = d.action == rng.randrange(2)
            result.append((f"F{t:02}{int(found)}", f"OK {t}"))
            ctrl.update(t, cue, d.action, found)
        result.append(("D200", "ERR"))
    return result


def test_device(port: str, rows: list[tuple[str, str]]) -> list[str]:
    import serial

    replies = []
    with serial.Serial(port, 115200, timeout=2, write_timeout=2) as dev:
        time.sleep(2)
        dev.reset_input_buffer()
        for request, expected in rows:
            dev.write((request + "\n").encode("ascii"))
            line = dev.read_until(b"\n", 96)
            if not line.endswith(b"\n") or line.rstrip(b"\r\n").decode("ascii") != expected:
                raise ValueError(f"serial mismatch at vector {len(replies)}")
            replies.append(expected)
    return replies


def check(rows: list[tuple[str, str]], answers: list[str], mode: str) -> dict[str, Any]:
    if len(answers) != len(rows):
        raise ValueError("answer count")
    for i, ((_, expected), value) in enumerate(zip(rows, answers, strict=True)):
        if value != expected:
            raise ValueError(f"controller mismatch at {i}")
    return seal(
        dict(
            mode=mode,
            vectors=len(rows),
            errors_expected=sum(r == "ERR" for _, r in rows),
            expected_abstentions=sum(r.startswith("D ") and " -1 " in r for _, r in rows),
            sensor_validated=False,
            motors=False,
            passed=True,
        )
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--host", type=Path)
    source.add_argument("--port")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    rows = vectors()
    if args.host:
        proc = subprocess.run(
            [str(args.host.resolve(strict=True))],
            input="".join(q + "\n" for q, _ in rows),
            stdout=subprocess.PIPE,
            text=True,
            timeout=30,
            check=True,
        )
        replies = proc.stdout.splitlines()
    else:
        replies = test_device(args.port, rows)
    data = check(rows, replies, "host_cpp" if args.host else "serial_loop")
    write_report(args.out, data)
    sys.stdout.write(data["digest"] + "\n")


if __name__ == "__main__":
    main()
