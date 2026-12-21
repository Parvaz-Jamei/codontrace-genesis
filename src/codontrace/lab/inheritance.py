"""Portable, bounded experiment shared by the standalone CLI and Studio."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Callable
from pathlib import Path

from codontrace.experiments.adaptive_foraging.coupled import HABITATS, study
from codontrace.experiments.adaptive_foraging.protocol import Plan

from .design import Data, encode, fields, load


def run(plan: Data, progress: Callable[[int, int], None] | None = None) -> Data:
    fields(plan, "version habitat generations population seeds noise mutation harvest fee trace")
    if plan["version"] != "inheritance-1" or plan["habitat"] not in HABITATS or type(plan["trace"]) is not bool:
        raise ValueError("invalid design")
    if not isinstance(plan["seeds"], list):
        raise ValueError("expected seed list")
    p = Plan(
        tuple(plan["seeds"]),
        generations=plan["generations"],
        size=plan["population"],
        noise=plan["noise"],
        mutation=plan["mutation"],
        harvest=plan["harvest"],
        fee=plan["fee"],
    )
    if p.size * p.generations * len(p.seeds) > 50000:
        raise ValueError("interactive budget exceeded")
    return study(p, plan["habitat"], trace=plan["trace"], progress=progress)


def verify(report: Data) -> Data:
    p = report["plan"]
    design = dict(
        version="inheritance-1",
        habitat=report["habitat"],
        population=p["size"],
        trace=report["trace"],
        **{key: p[key] for key in ("generations", "seeds", "noise", "mutation", "harvest", "fee")},
    )
    result = run(design)
    if encode(result) != encode(report):
        raise ValueError("replay mismatch")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("run", "check"))
    parser.add_argument("file", type=Path)
    parser.add_argument("--out", type=Path)
    a = parser.parse_args()
    try:
        data = load(a.file.read_text(encoding="utf-8"))
        report = (verify if a.action == "check" else run)(data)
        if a.out:
            with a.out.open("x", encoding="utf-8") as target:
                target.write(encode(report) + "\n")
        sys.stdout.write(report["digest"] + "\n")
    except (ValueError, TypeError, KeyError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
