"""Generate and independently replay composition and semantic activity panels."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from statistics import mean
from typing import Any

from codontrace.experiments.adaptive_foraging.io import read_report, write_report
from codontrace.experiments.adaptive_foraging.study import encode, seal
from codontrace.experiments.frontiers import activity, composition


def design(seeds: list[int], generations: int, size: int) -> dict[str, Any]:
    if (
        not isinstance(seeds, list)
        or not 1 <= len(seeds) <= 32
        or any(type(s) is not int or not 0 < s < 2**31 for s in seeds)
        or len(seeds) != len(set(seeds))
    ):
        raise ValueError("use distinct positive 31-bit seeds")
    if (
        type(generations) is not int
        or type(size) is not int
        or not 3 <= generations <= 256
        or not 4 <= size <= 96
        or size * generations * len(seeds) > 200000
    ):
        raise ValueError("invalid study size")
    return seal(
        dict(
            schema="frontiers_v1",
            seeds=seeds,
            generations=generations,
            size=size,
            train=[list(pair) for pair in composition.TRAIN],
            unit="seed",
            endpoints=["triple_accuracy", "sustained_first_appearances"],
            inference="descriptive",
        )
    )


def study(plan: dict[str, Any]) -> dict[str, Any]:
    g, n = plan["generations"], plan["size"]
    if encode(plan) != encode(design(plan["seeds"], g, n)):
        raise ValueError("design changed")
    blocks = []
    for seed in plan["seeds"]:
        logic = {m: composition.evolve(seed, m, g, n) for m in ("selection", "neutral", "shuffled")}
        growth = {m: activity.run(seed, m, g, n) for m in activity.MODES}
        for group in (logic, growth):
            if len({encode(r["initial"]) for r in group.values()}) != 1:
                raise ArithmeticError("unmatched initial programs")
        blocks.append(dict(seed=seed, logic=logic, activity=growth))
    result = {}
    for m in ("selection", "neutral", "shuffled"):
        result[m] = {key: mean(b["logic"][m]["scores"][key]["accuracy"] for b in blocks) for key in composition.TESTS}
    for arm in activity.MODES:
        result[arm] = {
            key: mean(b["activity"][arm]["history"][-1][key] for b in blocks)
            for key in ("sustained", "unique_total", "genotypes", "max_inputs", "best_parity")
        }
    return seal(
        dict(
            plan=plan,
            blocks=blocks,
            summary=result,
            enumeration=composition.exhaustive(),
            claim_ceiling="runtime_observation",
            open_endedness_established=False,
        )
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="action", required=True)
    p = modes.add_parser("plan")
    p.add_argument("--seeds", type=int, nargs="+", required=True)
    p.add_argument("--generations", type=int, default=96)
    p.add_argument("--size", type=int, default=32)
    p.add_argument("--out", type=Path, required=True)
    r = modes.add_parser("run")
    r.add_argument("plan", type=Path)
    r.add_argument("--out", type=Path, required=True)
    c = modes.add_parser("check")
    c.add_argument("plan", type=Path)
    c.add_argument("report", type=Path)
    args = parser.parse_args()
    try:
        data = (
            design(args.seeds, args.generations, args.size) if args.action == "plan" else study(read_report(args.plan))
        )
        if args.action == "check":
            if encode(read_report(args.report)) != encode(data):
                raise ValueError("replay mismatch")
        else:
            write_report(args.out, data)
        sys.stdout.write(data["digest"] + "\n")
    except (ValueError, TypeError, OSError, KeyError) as err:
        parser.error(str(err))


if __name__ == "__main__":
    main()
