"""Full-factorial counterfactual assay on common experience; no births or selection."""

from __future__ import annotations

import argparse
import sys
from itertools import product
from pathlib import Path
from typing import Any

from codontrace.experiments.adaptive_foraging.habitat import target
from codontrace.experiments.adaptive_foraging.io import read_report, write_report
from codontrace.experiments.adaptive_foraging.policy import STAY, Controller
from codontrace.experiments.adaptive_foraging.protocol import SLOTS, THRESHOLDS, WINDOW, Brain, Plan, stream
from codontrace.experiments.adaptive_foraging.study import freeze, restore, seal


def assay(p: Plan) -> dict[str, Any]:
    rows = []
    # Shared 12 observations in each seed. The fixed path exposes a balanced cue
    # schedule and full feedback even if a policy would have avoided a patch.
    for seed in p.seeds:
        rng = stream(seed, "probe", 0)
        deck = []
        for _ in range(3):
            block = list(range(4))
            rng.shuffle(block)
            deck.extend(block)
        goal = target(seed)
        evidence = [((goal >> c) & 1) ^ int(rng.randrange(1000) < p.noise) for c in deck]
        for slots, window, threshold in product(SLOTS, WINDOW, THRESHOLDS):
            controllers = [Controller(Brain(k, slots, window, threshold), "learn") for k in range(16)]
            for ctrl in controllers:
                for t, (cue, side) in enumerate(zip(deck, evidence, strict=True)):
                    ctrl.update(t, cue, 0, side == 0)
            for delay in (0, 3, 8, 20):
                predictions = [(cue, c.decide(12 + delay, cue)) for c in controllers for cue in range(4)]
                for flipped in (False, True):
                    moves = hits = actual = recalls = 0
                    loss = 0.0
                    for cue, d in predictions:
                        side = ((goal >> cue) & 1) ^ int(flipped)
                        right = d.guess == side
                        moves += int(d.action != STAY)
                        actual += int(d.action == side)
                        hits += int(right)
                        recalls += int(d.recalled)
                        loss += (d.numerator / d.denominator - int(right)) ** 2
                    n = len(predictions)
                    rows.append(
                        dict(
                            seed=seed,
                            slots=slots,
                            window=window,
                            threshold=threshold,
                            delay=delay,
                            reversed=flipped,
                            n=n,
                            memory_reads=recalls,
                            latent_accuracy=hits / n,
                            coverage=moves / n,
                            selective_error=1 - actual / moves if moves else None,
                            brier=loss / n,
                            correct_actions=actual / n,
                        )
                    )
    return seal(
        dict(
            schema="foraging_memory_probe_v1",
            design=freeze(p),
            rows=rows,
            unit="seed",
            exposure="forced_balanced_training",
            use="mechanism_only",
        )
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    data = assay(restore(read_report(args.plan)))
    write_report(args.out, data)
    sys.stdout.write(data["digest"] + "\n")


if __name__ == "__main__":
    main()
