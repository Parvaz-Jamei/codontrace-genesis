"""Reproduce the two deployed policies from the frozen designs."""

import argparse
import sys
from pathlib import Path

from codontrace.experiments.adaptive_foraging.io import read_report
from codontrace.experiments.adaptive_foraging.study import encode, restore, seal
from codontrace.experiments.adaptive_foraging.world import run_world
from codontrace.experiments.frontiers.__main__ import design
from codontrace.experiments.frontiers.composition import evolve


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("trace", type=Path)
    p.add_argument("front", type=Path)
    a = p.parse_args()
    saved = read_report(a.trace)
    plan = restore(saved["design"])
    world = run_world(plan, 100, "stable", "learn", trace=True)
    if encode(seal(dict(design=saved["design"], world=world))) != encode(saved):
        p.error("foraging replay failed")
    records = world["trace"]["records"]
    births = [b for b in records[-1]["births"] if b[0] == 1730]
    if len(records) != 96 or len(births) != 1:
        p.error("missing deployed individual")
    policy, slots, window, threshold = births[0][3:7]
    report = read_report(a.front)
    if encode(report["plan"]) != encode(design(list(range(401, 417)), 96, 32)):
        p.error("unexpected logic design")
    champion = evolve(401, "selection", 96, 32)
    if encode(champion) != encode(report["blocks"][0]["logic"]["selection"]):
        p.error("logic replay failed")
    header = Path(__file__).resolve().parents[1] / "firmware/esp32/DecisionProbe/Policy.h"
    expected = [
        f"constexpr unsigned Policy = {policy}, Slots = {slots}, Window = {window}, Threshold = {threshold};",
        f"constexpr uint16_t Tables = {champion['word']};",
    ]
    if [s for s in header.read_text().splitlines() if s.startswith("constexpr")] != expected:
        p.error("firmware constants differ from replay")
    sys.stdout.write("\n".join(expected) + "\n")


if __name__ == "__main__":
    main()
