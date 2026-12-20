"""Fresh-seed follow-up of the stable environment. Separate lock and smaller arm set."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

from codontrace.experiments.adaptive_foraging.io import read_report, write_report
from codontrace.experiments.adaptive_foraging.protocol import Plan
from codontrace.experiments.adaptive_foraging.study import encode, seal, summarize_deltas, uncertainty
from codontrace.experiments.adaptive_foraging.world import run_world

MODES = ("learn", "forced", "sham")


def design(p: Plan) -> dict[str, Any]:
    from dataclasses import asdict

    return seal(
        dict(
            schema="stable_followup_v1",
            config={**asdict(p), "seeds": list(p.seeds)},
            modes=list(MODES),
            primary="learn-sham",
            endpoint="optimal_mass",
            world="stable",
            decomposition=["forced-sham", "learn-forced"],
            unit="world_seed",
            early_generations=min(32, p.generations),
        )
    )


def execute(p: Plan) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    for seed in p.seeds:
        worlds = {m: run_world(p, seed, "stable", m) for m in MODES}
        if len({w["founders"] for w in worlds.values()}) != 1:
            raise ArithmeticError("unmatched backgrounds")
        arms = {}
        for m, w in worlds.items():
            n = min(32, p.generations)
            arms[m] = dict(
                **w["summary"],
                early=sum(r["optimal"] for r in w["history"][:n]) / (p.size * n),
                ledger=w["history"][-1]["head"],
                world_digest=seal(w)["digest"],
                garden=w["garden"],
                transfer=w["transfer"],
                calibration=w["calibration"],
            )
        row: dict[str, Any] = dict(seed=seed, arms=arms)
        rows.append(row)
    summary = {}
    for left, right in (("learn", "sham"), ("forced", "sham"), ("learn", "forced")):
        contrasts = {}
        for metric in ("optimal_mass", "early", "occupancy", "final_innate"):
            delta = []
            for row in rows:
                a, b = [row["arms"][m][metric] for m in (left, right)]
                delta.append(a - b if a is not None and b is not None else None)
            contrasts[metric] = summarize_deltas(delta)
            if metric == "optimal_mass":
                contrasts[metric].update(uncertainty([float(v) for v in delta if v is not None]))
        summary[left + "-" + right] = contrasts
    return seal(
        dict(
            design=design(p),
            rows=rows,
            summary=summary,
            claim_ceiling="runtime_observation",
            external_replication=False,
        )
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="action", required=True)
    a = modes.add_parser("plan")
    a.add_argument("--seeds", type=int, nargs="+", required=True)
    a.add_argument("--generations", type=int, default=192)
    a.add_argument("--out", type=Path, required=True)
    for name in ("run", "check"):
        c = modes.add_parser(name)
        c.add_argument("plan", type=Path)
        if name == "check":
            c.add_argument("report", type=Path)
        else:
            c.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.action == "plan":
            data = design(Plan(tuple(args.seeds), generations=args.generations))
        else:
            d = read_report(args.plan)
            cfg = d["config"]
            p = Plan(**{**cfg, "seeds": tuple(cfg["seeds"])})
            if encode(design(p)) != encode(d):
                raise ValueError("follow-up design mismatch")
            data = execute(p)
        if args.action == "check":
            if encode(read_report(args.report)) != encode(data):
                raise ValueError("follow-up replay mismatch")
        else:
            write_report(args.out, data)
        sys.stdout.write(data["digest"] + "\n")
    except (ValueError, TypeError, KeyError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
