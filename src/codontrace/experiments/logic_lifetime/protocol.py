"""Design, billing and allocation. ATP is denominated in 1/256 units."""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from itertools import product

from codontrace.experiments.logic_lifetime.circuit import CASES, Case
from codontrace.rng import RNGManager

LEARNING = ("learn", "sham", "fixed")
PRICING = ("metered", "flat")
REWARDS = ("best", "lottery")
ARMS = tuple(product(PRICING, LEARNING, REWARDS))
PANELS = ("mixed", "native", "positive")
SCHEDULES = ("and", "or", "switch")
UNIT = 256


@dataclass(frozen=True)
class Plan:
    seeds: tuple[int, ...]
    ticks: int = 6
    delay: int = 2
    panel: str = "mixed"
    schedule: str = "and"
    prize: int = 4
    bit_rate: int = 1
    learning_rate_units: int = 1

    def __post_init__(self) -> None:
        if (
            not isinstance(self.seeds, tuple)
            or not 1 <= len(self.seeds) <= 64
            or any(type(s) is not int or not 0 <= s < 2**31 for s in self.seeds)
            or len(set(self.seeds)) != len(self.seeds)
        ):
            raise ValueError("use 1 to 64 distinct 31-bit world seeds")
        if self.panel not in PANELS or self.schedule not in SCHEDULES:
            raise ValueError("invalid panel or schedule")
        for value, lo, hi in (
            (self.ticks, 2, 64),
            (self.delay, 1, 16),
            (self.prize, 1, 8),
            (self.bit_rate, 1, 64),
            (self.learning_rate_units, 1, 64),
        ):
            if type(value) is not int or not lo <= value <= hi:
                raise ValueError("invalid horizon or energy coefficient")

    def goal(self, tick: int) -> str:
        if self.schedule == "switch":
            return "and" if tick < self.ticks // 2 else "or"
        return self.schedule


def split(seed: int) -> tuple[tuple[Case, ...], tuple[Case, ...]]:
    """Two training cases per pair of target subexpressions, fixed across switches."""
    rng = RNGManager(seed=seed, namespace="logic.split.v1")
    rows = []
    for u, v in product(range(2), repeat=2):
        bucket = [case for case in CASES if case[0] ^ case[2] == u and case[1] ^ case[3] == v]
        rng.shuffle(bucket)
        rows.extend(bucket[:2])
    return tuple(rows), tuple(case for case in CASES if case not in rows)


def initial(plan: Plan, seed: int, native: tuple[str, ...]) -> tuple[str, ...]:
    if plan.panel == "native":
        return native
    if plan.panel == "positive":
        return (*native[:2], "110100000", "110100100")
    rng = RNGManager(seed=seed, namespace="logic.founder.v1")
    members = [native[0]]
    for bit in (0, 0, 1):
        pool = [f"{bit}{p:06b}{suffix:02b}" for p in range(64) for suffix in range(4) if not bit or p not in (40, 41)]
        members.append(rng.choice([g for g in pool if g not in members]))
    rng.shuffle(members)
    return tuple(members)


def fees(plan: Plan, width: int, pricing: str, learning: str) -> dict[str, int]:
    if type(width) is not int or width not in (1, 2) or pricing not in PRICING or learning not in LEARNING:
        raise ValueError("invalid treatment")
    billed = width if pricing == "metered" else 1
    return dict(
        write=8 * billed * plan.bit_rate,
        hold=8 * billed * plan.delay * plan.bit_rate,
        gates=8 * 3,
        search=0 if learning == "fixed" else 6 * 8 * 3 * plan.learning_rate_units,
    )


def winner(scores: dict[str, Fraction], reward: str, seed: int, tick: int) -> str | None:
    if reward not in REWARDS:
        raise ValueError("invalid reward")
    if not scores:
        return None
    ids = sorted(scores)
    RNGManager(seed=seed, namespace=f"logic.prize.v1.{tick}").shuffle(ids)
    return ids[0] if reward == "lottery" else max(ids, key=scores.__getitem__)
