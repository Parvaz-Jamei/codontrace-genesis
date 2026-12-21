"""Experimental unit, arm definitions and fixed resource offers."""

from __future__ import annotations

from dataclasses import dataclass

ECOLOGIES = ("native", "steady", "withdraw", "pulse0", "pulse1", "pulse2")
MODES = ("off", "bound", "permuted")


@dataclass(frozen=True)
class Plan:
    seeds: tuple[int, ...]
    ticks: int = 24
    food: int = 18
    masked: int = 6
    flipped: int = 1
    prize: int = 0

    def __post_init__(self) -> None:
        if (
            not isinstance(self.seeds, tuple)
            or not 1 <= len(self.seeds) <= 32
            or any(type(s) is not int or not 0 <= s < 2**31 for s in self.seeds)
            or len(set(self.seeds)) != len(self.seeds)
        ):
            raise ValueError("use 1 to 32 distinct 31-bit world seeds")
        for value, lo, hi in (
            (self.ticks, 6, 120),
            (self.food, 1, 64),
            (self.masked, 0, 15),
            (self.flipped, 0, 16),
            (self.prize, 0, 8),
        ):
            if type(value) is not int or not lo <= value <= hi:
                raise ValueError("invalid study parameters")
        if self.ticks % 6 or self.masked + self.flipped > 16:
            raise ValueError("use whole six-tick blocks and flip only visible symbols")


def offer(plan: Plan, ecology: str, tick: int) -> int | None:
    if ecology not in ECOLOGIES or not 0 <= tick < plan.ticks:
        raise ValueError("unknown environment or tick")
    if ecology == "native":
        return None
    if ecology == "steady":
        return plan.food
    if ecology == "withdraw":
        return plan.food if tick < plan.ticks // 2 else 0
    return 3 * plan.food if tick % 3 == int(ecology[-1]) else 0
