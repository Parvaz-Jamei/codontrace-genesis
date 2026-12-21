"""Frozen study plan and RNG streams separate from native ecology."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

from codontrace.experiments.working_memory.task import trait
from codontrace.genesis.runtime_profiles import LIFE_LOOP_EATER_GENOME, LIFE_LOOP_WAITER_GENOME
from codontrace.rng import RNGManager

POLICIES = ("best", "lottery", "none")
PANELS = ("stratified", "native", "calibration", "rank_control")


@dataclass(frozen=True)
class Plan:
    seeds: tuple[int, ...]
    delay: int = 1
    episodes: int = 3
    panel: str = "stratified"
    noise_permille: int = 0
    prize: int = 4

    def __post_init__(self) -> None:
        if (
            not isinstance(self.seeds, tuple)
            or not 1 <= len(self.seeds) <= 64
            or any(type(s) is not int or not 0 <= s < 2**31 for s in self.seeds)
            or len(set(self.seeds)) != len(self.seeds)
        ):
            raise ValueError("require 1 to 64 distinct nonnegative 31-bit seeds")
        if self.panel not in PANELS:
            raise ValueError("unknown founder panel")
        for value, lo, hi in (
            (self.delay, 1, 12),
            (self.episodes, 1, 20),
            (self.noise_permille, 0, 1000),
            (self.prize, 1, 8),
        ):
            if type(value) is not int or not lo <= value <= hi:
                raise ValueError("invalid study parameters")


@lru_cache(maxsize=12)
def strata(delay: int) -> dict[int, tuple[str, ...]]:
    buckets: dict[int, list[str]] = {}
    for i in range(512):
        code = f"{i:09b}"
        buckets.setdefault(trait(code, 2, delay), []).append(code)
    return {hits: tuple(group) for hits, group in buckets.items()}


def founders(plan: Plan, seed: int) -> tuple[str, ...]:
    eater = LIFE_LOOP_EATER_GENOME
    if plan.panel == "native":
        return (eater, eater, eater, LIFE_LOOP_WAITER_GENOME)
    rng = RNGManager(seed=seed, namespace="wm.founders.v1")
    if plan.panel == "rank_control":
        return (eater, eater, "010101101", "010101000")
    if plan.panel == "calibration":
        return (eater, eater, "010101100", "010110010")
    buckets = strata(plan.delay)
    members = [eater] + [rng.choice(tuple(c for c in buckets[n] if c != eater)) for n in (4, 8, 12)]
    rng.shuffle(members)
    return tuple(members)


def allocate(scores: dict[str, int], policy: str, seed: int, tick: int, prize: int) -> dict[str, int]:
    if policy not in POLICIES:
        raise ValueError("invalid policy")
    payout = dict.fromkeys(scores, 0)
    if not scores or policy == "none":
        return payout
    # Coupling the priority order guarantees identical payments on ties.
    priority = sorted(scores)
    RNGManager(seed=seed, namespace=f"wm.priority.v1.{tick}").shuffle(priority)
    winner = priority[0] if policy == "lottery" else max(priority, key=scores.__getitem__)
    payout[winner] = prize
    return payout
