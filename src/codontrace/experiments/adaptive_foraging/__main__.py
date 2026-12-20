"""Freeze, simulate, replay, and inspect a single lineage trace."""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path
from typing import Any

from codontrace.experiments.adaptive_foraging.io import read_report, write_report
from codontrace.experiments.adaptive_foraging.protocol import ARMS, WORLDS, Plan
from codontrace.experiments.adaptive_foraging.study import freeze, restore, run, seal, verify
from codontrace.experiments.adaptive_foraging.world import run_world


def export(data: dict[str, Any], path: Path) -> None:
    rows = []
    for b in data["blocks"]:
        for name, w in sorted(b["worlds"].items()):
            row = dict(plan=data["design"]["digest"], seed=b["seed"], arm=name, **w["summary"])
            row.update({k: v for k, v in w["calibration"].items() if k not in ("counts", "reliability")})
            for k in ("garden", "transfer"):
                row.update({k + "_" + field: v for field, v in w[k].items()})
            rows.append(row)
    with path.open("x", encoding="utf-8", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="action", required=True)
    plan = modes.add_parser("plan")
    plan.add_argument("--seeds", type=int, nargs="+", required=True)
    for k in ("generations", "size", "noise", "mutation", "metabolic_mutation", "harvest", "fee"):
        plan.add_argument("--" + k.replace("_", "-"), type=int, default=getattr(Plan, k))
    plan.add_argument("--out", type=Path, required=True)
    for name in ("run", "check", "trace"):
        sub = modes.add_parser(name)
        sub.add_argument("plan", type=Path)
        if name == "check":
            sub.add_argument("report", type=Path)
            sub.add_argument("--csv", type=Path)
        else:
            sub.add_argument("--out", type=Path, required=True)
        if name == "trace":
            sub.add_argument("--seed", type=int, required=True)
            sub.add_argument("--arm", choices=ARMS, required=True)
            sub.add_argument("--world", choices=WORLDS, required=True)
    a = parser.parse_args()
    try:
        if a.action == "plan":
            data = freeze(
                Plan(tuple(a.seeds), a.generations, a.size, a.noise, a.mutation, a.metabolic_mutation, a.harvest, a.fee)
            )
        else:
            saved = read_report(a.plan)
            p = restore(saved)
            if a.action == "check":
                data = read_report(a.report)
                verify(saved, data)
                if a.csv:
                    export(data, a.csv)
            elif a.action == "trace":
                data = seal(dict(design=saved, world=run_world(p, a.seed, a.world, a.arm, trace=True)))
            else:
                data = run(p)
        if a.action != "check":
            write_report(a.out, data)
        sys.stdout.write(data["digest"] + "\n")
    except (ValueError, TypeError, KeyError, OSError, ArithmeticError) as err:
        parser.error(str(err))


if __name__ == "__main__":
    main()
