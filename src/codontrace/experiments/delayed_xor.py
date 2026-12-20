"""Small executable finite-state reference assay. Independent of the population engine."""
from __future__ import annotations

import argparse
import json
import sys
from itertools import product
from pathlib import Path
from typing import Any

from codontrace._version import __version__
from codontrace.errors import ConfigurationError
from codontrace.experiments._xor_io import read_report
from codontrace.genesis.canonical import canonical_digest
from codontrace.genesis.qd_search import MutationEmitter, RandomEmitter
from codontrace.rng import RNGManager

TRAIN = {"odd_only": (1, 3), "mixed": (1, 2)}
HELD_OUT = (4, 5, 7, 12)
REFERENCE = "01010110"
MODES = ("intact", "erase", "invert", "sham")


def validate_inputs(genome: str, a: int, b: int, delay: int, mode: str) -> None:
    if not isinstance(genome, str) or len(genome) != 8 or set(genome) - {"0", "1"}:
        raise ConfigurationError("controller requires exactly eight binary instructions")
    if any(type(x) is not int or x not in (0, 1) for x in (a, b)):
        raise ConfigurationError("inputs must be integer bits")
    if type(delay) is not int or not 1 <= delay <= 128 or mode not in MODES:
        raise ConfigurationError("invalid delay or memory intervention")


def predict(genome: str, a: int, b: int, delay: int, mode: str = "intact") -> int:
    """Write from A, update one bit per blank tick, then read only state and B."""
    validate_inputs(genome, a, b, delay, mode)
    state = int(genome[a])
    for _ in range(delay):
        state = int(genome[2 + state])
    if mode == "erase":
        state = 0
    elif mode == "invert":
        state = 1 - state
    elif mode == "sham":
        state = int(str(state))
    return int(genome[4 + 2 * state + b])


def evaluate(genome: str, delays: tuple[int, ...], mode: str = "intact") -> dict[str, Any]:
    if not delays or any(type(d) is not int for d in delays) or len(set(delays)) != len(delays):
        raise ConfigurationError("provide distinct integer delays")
    rows = []
    for delay, a, b in product(delays, (0, 1), (0, 1)):
        output = predict(genome, a, b, delay, mode)
        rows.append(dict(delay=delay, a=a, b=b, output=output, target=a ^ b))
    return {"accuracy": sum(row["output"] == row["target"] for row in rows) / len(rows),
            "trials": rows}


def _search(seed: int, budget: int, strategy: str, train: tuple[int, ...]) -> dict[str, Any]:
    initial = RNGManager(seed=seed, namespace="xor.initial.v1")
    random_emitter = RandomEmitter()
    genome = random_emitter.emit("0" * 8, initial)
    founder = genome
    rng = RNGManager(seed=seed, namespace="xor." + strategy)
    emitter = MutationEmitter() if strategy == "mutation" else random_emitter
    history = []
    best = -1.0
    for step in range(budget):
        candidate = genome if step == 0 else emitter.emit(genome, rng)
        score = evaluate(candidate, train)["accuracy"]
        # Accept ties to allow neutral drift. Never consult test scores during selection.
        if score >= best:
            genome, best = candidate, score
        history.append(dict(step=step, candidate=candidate, train=score, selected=genome))
    results = {mode: evaluate(genome, HELD_OUT, mode) for mode in MODES}
    return dict(strategy=strategy, founder=founder, final=genome, train=best, history=history,
                founder_test=evaluate(founder, HELD_OUT)["accuracy"], held_out=results)


def run(seeds: tuple[int, ...], budget: int = 64) -> dict[str, Any]:
    if not 1 <= len(seeds) <= 128 or any(type(s) is not int or s < 0 for s in seeds) or len(set(seeds)) != len(seeds):
        raise ConfigurationError("use 1 to 128 distinct nonnegative integer seeds")
    if type(budget) is not int or not 1 <= budget <= 512:
        raise ConfigurationError("budget must be an integer between 1 and 512")
    records = [dict(seed=s, design=name, mutation=_search(s, budget, "mutation", train),
                    random=_search(s, budget, "random", train))
               for s in seeds for name, train in TRAIN.items()]
    # Exact finite-space diagnostic, isolated from the search. No selection on held-out data.
    landscape = {}
    for name, train in TRAIN.items():
        perfect = [f"{i:08b}" for i in range(256) if evaluate(f"{i:08b}", train)["accuracy"] == 1]
        landscape[name] = dict(train_perfect=len(perfect), transfer_perfect=sum(
            evaluate(g, HELD_OUT)["accuracy"] == 1 for g in perfect))

    report = dict(schema="delayed_xor_reference_v1", software=__version__, backend="standalone_reference_model",
                  claim_ceiling="runtime_observation", train_delays={k: list(v) for k,v in TRAIN.items()}, landscape=landscape, test_delays=list(HELD_OUT),
                  evaluations_per_strategy=budget, experimental_unit="search_seed",
                  reference={k: evaluate(REFERENCE, HELD_OUT, k) for k in MODES}, records=records)
    return {**report, "digest": canonical_digest(report)}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--seeds", nargs="+", type=int)
    mode.add_argument("--check", type=Path, help="recompute an existing report from its seed list and budget")
    parser.add_argument("--html", type=Path, help="new offline report path")
    parser.add_argument("--budget", type=int)
    args = parser.parse_args()
    try:
        if args.check is not None:
            if args.budget is not None:
                parser.error("--check uses the stored budget")
            saved = read_report(args.check)
            if not isinstance(saved, dict) or not isinstance(saved.get("records"), list):
                raise ConfigurationError("invalid XOR report")
            seeds = tuple(row["seed"] for row in saved["records"] if row["design"] == "odd_only")
            report = run(seeds, saved["evaluations_per_strategy"])
            if json.dumps(report, sort_keys=True) != json.dumps(saved, sort_keys=True):
                raise ConfigurationError("XOR replay disagrees with saved record")
        else:
            report = run(tuple(args.seeds), 64 if args.budget is None else args.budget)
        if args.html:
            from codontrace.experiments.xor_report import render

            html = render(report)
            with args.html.open("x", encoding="utf-8") as file:
                file.write(html)
    except (OSError, ValueError, TypeError, KeyError) as exc:
        parser.error(str(exc))
    sys.stdout.write(json.dumps(report, sort_keys=True, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
