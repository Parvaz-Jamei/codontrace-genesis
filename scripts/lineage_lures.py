"""Offline, paired near-lure errors by visible distance. No survival filtering."""

from __future__ import annotations

import argparse
import csv
from collections import Counter
from collections.abc import Iterator
from pathlib import Path

from codontrace.experiments._xor_io import read_report
from codontrace.experiments.lineage_recall.memory import bind, deck, retrieve
from codontrace.experiments.lineage_recall.protocol import Plan
from codontrace.experiments.lineage_recall.study import restore


def strata(plan: Plan) -> Iterator[dict[str, int]]:
    for seed in plan.seeds:
        for width in (8, 16):
            groups: list[Counter[str]] = [Counter() for _ in range(4)]
            for epoch in range(plan.ticks // 3):
                d = deck(plan, seed, epoch)
                weights = bind(d.keys, d.labels, width)
                for target, lure, label in zip(d.partial, d.lures, d.labels, strict=True):
                    distance = sum(a != b for a, b in zip(target[:width], lure[:width], strict=True))
                    bucket = groups[distance]
                    recalled = retrieve(weights, target)
                    response = retrieve(weights, lure)
                    bucket["pairs"] += 1
                    bucket["target_hits"] += int(recalled == label)
                    bucket["lure_responses"] += int(response is not None)
                    bucket["lure_source_label"] += int(response == label)
                    bucket["hit_and_reject"] += int(recalled == label and response is None)
            for distance, g in enumerate(groups):
                yield dict(
                    seed=seed,
                    width=width,
                    distance=distance,
                    pairs=g["pairs"],
                    target_hits=g["target_hits"],
                    lure_responses=g["lure_responses"],
                    lure_source_label=g["lure_source_label"],
                    hit_and_reject=g["hit_and_reject"],
                )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    rows = list(strata(restore(read_report(args.plan))))
    with args.output.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
