"""Exploratory counter-test with two pairs covering all four tokens."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from statistics import mean
from typing import Any

from codontrace.experiments.adaptive_foraging.io import read_report, write_report
from codontrace.experiments.adaptive_foraging.study import encode, seal
from codontrace.experiments.frontiers.__main__ import design
from codontrace.experiments.frontiers.composition import TARGET, TRIPLE, evolve, metrics, train_vector


def panel(plan: dict[str, Any]) -> dict[str, Any]:
    seeds, g, n = plan["seeds"], plan["generations"], plan["size"]
    if encode(plan) != encode(design(seeds, g, n)):
        raise ValueError("design changed")
    results = []
    for blocks, mask in ((5, 0x00FF00FF), (10, 0xFF00FF00)):
        compatible = [
            dict(word=w, transfer=metrics(w, TRIPLE)["accuracy"])
            for w in range(65536)
            if (train_vector(w) ^ TARGET) & mask == 0
        ]
        runs = [evolve(s, "selection", g, n, blocks=blocks) for s in seeds]
        results.append(
            dict(
                blocks=blocks,
                training_row_mask=mask,
                compatible=compatible,
                exact_fits=sum(r["curve"][-1] == 0 for r in runs),
                perfect_transfer=sum(r["scores"]["triples"]["accuracy"] == 1 for r in runs),
                mean_accuracy=mean(r["scores"]["triples"]["accuracy"] for r in runs),
                uniform_solution_mean=mean(item["transfer"] for item in compatible),
                runs=runs,
            )
        )
    return seal(dict(schema="partial_transfer_v1", plan=plan, analysis="exploratory", arms=results))


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan", type=Path)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    report = panel(read_report(args.plan))
    write_report(args.out, report)
    sys.stdout.write(report["digest"] + "\n")


if __name__ == "__main__":
    main()
