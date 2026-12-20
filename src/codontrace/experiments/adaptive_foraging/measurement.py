"""Common garden, exact trait accounting and observer-only calibration."""

from __future__ import annotations

from collections import Counter
from fractions import Fraction
from typing import Any

from codontrace.experiments.adaptive_foraging.ecology import Life
from codontrace.experiments.adaptive_foraging.policy import STAY, Controller
from codontrace.experiments.adaptive_foraging.protocol import STEPS, Adult


def ratio(x: float, n: int) -> float | None:
    return x / n if n else None


def garden(pop: list[Adult], goal: int, mode: str) -> dict[str, Any]:
    # Identical noiseless exposure for all lines, followed by four parallel probes.
    # No write, reward or reproduction on test. Also test a fresh controller.
    innate = trained = correct_moves = moves = 0
    for a in pop:
        c = Controller(a.brain, mode)
        for t in range(12):
            cue = t % 4
            d = c.decide(t, cue)
            c.update(t, cue, d.action, d.action == ((goal >> cue) & 1))
        fresh = Controller(a.brain, mode)
        for cue in range(4):
            answer = (goal >> cue) & 1
            innate += int(fresh.decide(12, cue).guess == answer)
            q = c.decide(12, cue)
            trained += int(q.guess == answer)
            correct_moves += int(q.action == answer)
            moves += int(q.action != STAY)
    n = 4 * len(pop)
    return dict(
        reset=ratio(innate, n),
        trained=ratio(trained, n),
        gain=ratio(trained - innate, n),
        coverage=ratio(moves, n),
        successful_actions=ratio(correct_moves, n),
    )


def decomposition(pop: list[Adult], new: list[Adult], rows: list[list[int]], goal: int) -> dict[str, Any]:
    # Trait change = differential reproduction + mutation, including density lottery.
    if not new:
        return {}

    def traits(a: Adult) -> tuple[int, ...]:
        b = a.brain
        return (4 - (b.policy ^ goal).bit_count(), b.slots, b.window, b.threshold, int(a.body.fast))

    by_id = {a.uid: a for a in pop}
    parents = [by_id[r[1]] for r in rows]
    if len(parents) != len(new):
        raise ArithmeticError("missing births")
    columns = [list(zip(*(traits(a) for a in group), strict=True)) for group in (pop, parents, new)]
    result = {}
    for i, name in enumerate(("innate", "slots", "window", "threshold", "fast")):
        old, selected, after = [Fraction(sum(col[i]), len(col[i]) * (4 if not i else 1)) for col in columns]
        result[name] = [float(selected - old), float(after - selected)]
    return result


class Calibration:
    def __init__(self) -> None:
        self.counts: Counter[str] = Counter()
        self.squared = 0.0
        self.bins = [[0.0, 0.0, 0.0] for _ in range(5)]

    def record(self, life: Life) -> None:
        for name in (
            "decisions",
            "attempts",
            "hits",
            "failures",
            "abstained_errors",
            "recalled",
            "learned_gain",
            "food",
            "memory",
            "maintenance",
            "motion",
        ):
            self.counts[name] += getattr(life, name)
        self.squared += life.brier
        for cell, local in zip(self.bins, life.bins, strict=True):
            for i, value in enumerate(local):
                cell[i] += value

    def summary(self) -> dict[str, Any]:
        c = self.counts
        n = c["decisions"]
        m = c["attempts"]
        if sum(b[0] for b in self.bins) != n or c["failures"] + c["abstained_errors"] + c["hits"] != n:
            raise ArithmeticError("calibration counts")
        return dict(
            counts=dict(c),
            coverage=ratio(m, n),
            risk=ratio(c["failures"], m),
            withheld_risk=ratio(c["abstained_errors"], n - m),
            brier=ratio(self.squared, n),
            gain=ratio(c["learned_gain"], n),
            ece=ratio(sum(abs(b[1] - b[2]) for b in self.bins), n),
            reliability=[
                dict(n=int(k), confidence=ratio(conf, int(k)), accuracy=ratio(acc, int(k)))
                for k, conf, acc in self.bins
            ],
        )


def trajectory(history: list[dict[str, Any]], capacity: int, horizon: int) -> dict[str, Any]:
    end = history[-1]
    extinct = not end["n"]
    first = next((r["generation"] for r in history if r["optimal"]), None)
    established = next(
        (
            a["generation"]
            for a, b, c in zip(history, history[1:], history[2:], strict=False)
            if all(x["n"] and 2 * x["optimal"] >= x["n"] for x in (a, b, c))
        ),
        None,
    )
    return dict(
        extinction=end["generation"] if extinct else None,
        censored=not extinct,
        restricted_lifetime=end["generation"],
        alive_fraction=sum(bool(r["n"]) for r in history) / horizon,
        occupancy=sum(r["n"] for r in history) / (capacity * horizon),
        first_optimal=first,
        established=established,
        optimal_mass=sum(r["optimal"] for r in history) / (capacity * horizon),
        final_n=end["n"],
        final_roots=end["roots"],
        final_innate=end["innate"],
        final_slots=end["slots"],
        final_window=end["window"],
        final_threshold=end["threshold"],
        final_fast=end["fast"],
        reached_horizon=not extinct,
        completed_trials=sum(r["decisions"] for r in history),
        scheduled_trials=capacity * horizon * STEPS,
    )
