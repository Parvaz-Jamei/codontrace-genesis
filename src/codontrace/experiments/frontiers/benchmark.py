"""Compare repeatability of native trajectories. No common fitness scale."""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path
from statistics import median
from typing import Any

from codontrace.claimgate.adapters.avida import parse_avida_dat
from codontrace.claimgate.adapters.external import execute
from codontrace.claimgate.adapters.mabe2 import parse_mabe2_csv
from codontrace.experiments.adaptive_foraging.io import read_report, write_report
from codontrace.experiments.adaptive_foraging.protocol import Plan
from codontrace.experiments.adaptive_foraging.study import seal
from codontrace.experiments.adaptive_foraging.world import run_world
from codontrace.genesis.canonical import canonical_digest


def series(clock: list[float], values: list[float], last: int) -> dict[str, Any]:
    if (
        len(clock) < 2
        or len(values) != len(clock)
        or not all(type(x) in (float, int) and math.isfinite(x) for x in clock + values)
    ):
        raise ValueError("invalid timeline")
    if (
        clock[-1] != last
        or any(t < 0 or int(t) != t for t in clock)
        or any(t >= u for t, u in zip(clock, clock[1:], strict=False))
    ):
        raise ValueError("invalid or truncated clock")
    return dict(clock=clock, values=values, terminal=values[-1], trace_digest=canonical_digest([clock, values]))


def external(name: str, binary: Path, inputs: Path, out: Path, seed: int, last: int) -> dict[str, Any]:
    bundle = execute(name, binary, inputs, out, seed=seed)
    metric = bundle.outcomes[0].metric
    if name == "avida":
        col, rows = parse_avida_dat((out / "work/data/average.dat").read_text(encoding="utf-8"))
        times = [r[col.index("update")] for r in rows]
        values = [r[col.index(metric)] for r in rows]
    else:
        cols, table = parse_mabe2_csv((out / "work/fitness.csv").read_text(encoding="utf-8"))
        times = [float(r[cols.index("Update")]) for r in table]
        values = [float(r[cols.index(metric)]) for r in table]
    if bundle.seeds != (seed,) or tuple(bundle.outcomes[0].values_by_arm["treatment"]) != (values[-1],):
        raise ValueError("terminal adapter mismatch")
    plan = read_report(out / "plan.json")
    return dict(
        **series(times, values, last),
        metric=metric,
        binary=plan["executable_sha256"],
        config=canonical_digest(plan["inputs"]),
        version=bundle.software.version,
    )


def native(seed: int, last: int) -> dict[str, Any]:
    w = run_world(Plan((seed,), generations=last), seed, "stable", "learn")
    n = [float(x["n"]) for x in w["history"]]
    return dict(
        **series([float(t + 1) for t in range(last)], n + [0.0] * (last - len(n)), last),
        metric="living_offspring",
        ledger=w["history"][-1]["head"],
        extinction=w["summary"]["extinction"],
    )


def compare(pairs: list[list[dict[str, Any]]]) -> dict[str, Any]:
    if not pairs or any(len(pair) != 2 for pair in pairs):
        raise ValueError("need paired replays")
    if any(
        a["clock"] != b["clock"] or a.get("config") != b.get("config") or a.get("binary") != b.get("binary")
        for a, b in pairs
    ):
        raise ValueError("unmatched execution")
    if len({x[0].get("binary") for x in pairs}) != 1 or len({x[0]["metric"] for x in pairs}) != 1:
        raise ValueError("backend changed")
    return dict(
        n=len(pairs),
        identical=sum(a == b for a, b in pairs),
        distinct_paths=len({a["trace_digest"] for a, _ in pairs}),
        terminal_median=median(a["terminal"] for a, _ in pairs),
        max_abs_repeat_gap=max(abs(x - y) for a, b in pairs for x, y in zip(a["values"], b["values"], strict=True)),
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("avida", "mabe2"):
        parser.add_argument("--" + name, type=Path, required=True)
        parser.add_argument("--" + name + "-inputs", type=Path, required=True)
    parser.add_argument("--seeds", type=int, nargs="+", required=True)
    parser.add_argument("--out", type=Path, required=True)
    a = parser.parse_args()
    if not 2 <= len(a.seeds) <= 32 or len(set(a.seeds)) != len(a.seeds) or not all(0 < s < 2**31 for s in a.seeds):
        parser.error("use 2 to 32 independent positive seeds")
    for inputs in (a.avida_inputs, a.mabe2_inputs):
        if a.out.resolve().is_relative_to(inputs.resolve()):
            parser.error("output overlaps inputs")
    a.out.mkdir(parents=True, exist_ok=False)
    design = seal(
        dict(seeds=a.seeds, replicates=2, ends=dict(avida=100, mabe2=25, genesis=25), scope="native_repeatability_only")
    )
    write_report(a.out / "design.json", design)
    records: dict[str, Any] = {}
    for name, last in design["ends"].items():
        pairs = []
        for seed in a.seeds:
            pair = []
            for repeat in range(2):
                out = a.out / f"{name}-{seed}-{repeat}"
                pair.append(
                    native(seed, last)
                    if name == "genesis"
                    else external(name, getattr(a, name), getattr(a, name + "_inputs"), out, seed, last)
                )
            pairs.append(pair)
        records[name] = dict(repeats=pairs, summary=compare(pairs))
    result = seal(dict(schema="native_repeat_v1", design=design, backends=records, performance_ranking=False))
    write_report(a.out / "results.json", result)
    sys.stdout.write(result["digest"] + "\n")
    if any(r["summary"]["identical"] != len(a.seeds) for r in records.values()):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
