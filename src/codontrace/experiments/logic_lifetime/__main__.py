"""Plan, run and replay a logic lifetime study."""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from typing import Any

from codontrace.experiments._xor_io import read_report, write_report
from codontrace.experiments.logic_lifetime.distribution import simulate
from codontrace.experiments.logic_lifetime.evidence import describe_verified
from codontrace.experiments.logic_lifetime.protocol import PANELS, SCHEDULES, Plan
from codontrace.experiments.logic_lifetime.study import freeze, restore, run, verify


def export(report: dict[str, Any], path: Path) -> None:
    rows = []
    for block in report["blocks"]:
        row = dict(seed=block["seed"], plan=report["design"]["digest"], **block["paired"])
        for arm, s in sorted(block["summary"].items()):
            for key in (
                "paid",
                "unpaid",
                "extinct",
                "births",
                "capacity_changes_at_birth",
                "retained_updates",
                "paid_with_acquired_state",
                "differentiated_ticks",
                "prizes_atp",
                "held_out_net_per_tick",
                "learned_minus_reset",
                "innate_shift",
                "descendants_at_end",
            ):
                row[arm + "_" + key] = s[key]
            for key in ("n", "wide", "mean", "perfect"):
                row[arm + "_end_" + key] = s["final"][key]
            for key, value in s["fees_atp"].items():
                row[arm + "_fee_" + key] = value
        rows.append(row)
    with path.open("x", encoding="utf-8", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="action", required=True)
    p = modes.add_parser("plan")
    p.add_argument("--seeds", type=int, nargs="+", required=True)
    p.add_argument("--ticks", type=int, default=6)
    p.add_argument("--delay", type=int, default=2)
    p.add_argument("--prize", type=int, default=4)
    p.add_argument("--panel", choices=PANELS, default="mixed")
    p.add_argument("--schedule", choices=SCHEDULES, default="and")
    p.add_argument("--bit-rate", type=int, default=1)
    p.add_argument("--learning-rate-units", type=int, default=1, help="cost per candidate gate evaluation in 1/256 ATP")
    p.add_argument("--out", type=Path, required=True)
    r = modes.add_parser("run")
    r.add_argument("plan", type=Path)
    r.add_argument("--out", type=Path, required=True)
    check = modes.add_parser("check")
    check.add_argument("plan", type=Path)
    check.add_argument("report", type=Path)
    check.add_argument("--csv", type=Path)
    check.add_argument("--evidence", type=Path, help="write descriptive evidence after successful replay")
    for action in ("model", "check-model"):
        m = modes.add_parser(action)
        m.add_argument("plan", type=Path)
        m.add_argument("--generations", type=int, default=24)
        m.add_argument("--mutation-permille", type=int, default=50)
        if action == "model":
            m.add_argument("--out", type=Path, required=True)
        else:
            m.add_argument("report", type=Path)
    a = parser.parse_args()
    try:
        if a.action == "plan":
            data = freeze(
                Plan(
                    seeds=tuple(a.seeds),
                    ticks=a.ticks,
                    delay=a.delay,
                    panel=a.panel,
                    schedule=a.schedule,
                    prize=a.prize,
                    bit_rate=a.bit_rate,
                    learning_rate_units=a.learning_rate_units,
                )
            )
            write_report(a.out, data)
        elif a.action in ("model", "check-model"):
            data = simulate(restore(read_report(a.plan)), a.generations, a.mutation_permille)
            if a.action == "model":
                write_report(a.out, data)
            elif json.dumps(data, sort_keys=True) != json.dumps(read_report(a.report), sort_keys=True):
                raise ValueError("model replay mismatch")
        elif a.action == "run":
            data = run(restore(read_report(a.plan)))
            write_report(a.out, data)
        else:
            data = read_report(a.report)
            verify(data, read_report(a.plan))
            if a.evidence is not None:
                write_report(a.evidence, describe_verified(data))
            if a.csv is not None:
                export(data, a.csv)
        sys.stdout.write(data["digest"] + "\n")
    except (ValueError, TypeError, KeyError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
