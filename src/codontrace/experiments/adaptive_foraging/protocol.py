"""Experimental unit, unlinked mutation streams and founder design."""

from __future__ import annotations

from dataclasses import dataclass

from codontrace.rng import RNGManager

ARMS = ("learn", "sham", "fixed", "forced", "scrambled", "clonal", "small", "long", "short", "sham_clonal")
WORLDS = ("stable", "reversal")
ENDOWMENT = 64
STEPS = 20
SLOTS = (1, 4, 8)
WINDOW = (3, 8, 20)
THRESHOLDS = (50, 60, 75)
# All six two-input maps with accuracy 1/2 on both XOR and XNOR.
START = (0, 3, 5, 10, 12, 15)


@dataclass(frozen=True)
class Plan:
    seeds: tuple[int, ...]
    generations: int = 64
    size: int = 18
    noise: int = 100
    mutation: int = 80
    metabolic_mutation: int = 0
    harvest: int = 9
    fee: int = 1

    def __post_init__(self) -> None:
        if (
            not isinstance(self.seeds, tuple)
            or not 1 <= len(self.seeds) <= 64
            or any(type(s) is not int or not 0 <= s < 2**31 for s in self.seeds)
            or len(set(self.seeds)) != len(self.seeds)
        ):
            raise ValueError("use distinct nonnegative 31-bit seeds")
        for value, lo, hi in (
            (self.generations, 1, 1000),
            (self.size, 6, 96),
            (self.noise, 0, 500),
            (self.mutation, 0, 1000),
            (self.metabolic_mutation, 0, 1000),
            (self.harvest, 0, 20),
            (self.fee, 0, 4),
        ):
            if type(value) is not int or not lo <= value <= hi:
                raise ValueError("invalid design parameter")
        if self.size % 6 or self.size * self.generations * len(self.seeds) > 500000:
            raise ValueError("use multiples of six and at most 500000 scheduled individuals per arm")


@dataclass(frozen=True)
class Brain:
    policy: int
    slots: int
    window: int
    threshold: int

    def __post_init__(self) -> None:
        if (
            any(type(x) is not int for x in (self.policy, self.slots, self.window, self.threshold))
            or not 0 <= self.policy < 16
            or self.slots not in SLOTS
            or self.window not in WINDOW
            or self.threshold not in THRESHOLDS
        ):
            raise ValueError("invalid cognitive genotype")

    def guess(self, cue: int) -> int:
        return (self.policy >> cue) & 1


@dataclass(frozen=True)
class Body:
    fast: bool = False

    def __post_init__(self) -> None:
        if type(self.fast) is not bool:
            raise ValueError("invalid metabolic genotype")


@dataclass(frozen=True)
class Adult:
    uid: int
    root: int
    brain: Brain
    body: Body


def stream(seed: int, channel: str, g: int) -> RNGManager:
    return RNGManager(seed=seed, namespace=f"forage.v1.{channel}.{g}")


def founders(p: Plan, seed: int) -> list[Adult]:
    rng = stream(seed, "init", 0)
    maps = list(START) * (p.size // 6)
    rng.shuffle(maps)
    genes = []
    for _ in range(3):
        v = list(range(3)) * (p.size // 3)
        rng.shuffle(v)
        genes.append(v)
    return [
        Adult(i, i, Brain(k, SLOTS[genes[0][i]], WINDOW[genes[1][i]], THRESHOLDS[genes[2][i]]), Body())
        for i, k in enumerate(maps)
    ]


def mutation_draws(p: Plan, seed: int, g: int) -> list[tuple[int, int, int]]:
    # Pre-draw per offspring slot. A change to one locus cannot consume another stream.
    cog = stream(seed, "brain", g)
    body = stream(seed, "body", g)
    return [(cog.randrange(1000), cog.randrange(10), body.randrange(1000)) for _ in range(p.size)]


def inherit(parent: Adult, uid: int, draw: tuple[int, int, int], p: Plan, clonal: bool) -> Adult:
    b = parent.brain
    prob, locus, phys = draw
    code, s, w, t = b.policy, b.slots, b.window, b.threshold
    if not clonal and prob < p.mutation:
        if locus < 4:
            code ^= 1 << locus
        elif locus < 6:
            s = SLOTS[(SLOTS.index(s) + 1 + locus % 2) % 3]
        elif locus < 8:
            w = WINDOW[(WINDOW.index(w) + 1 + locus % 2) % 3]
        else:
            t = THRESHOLDS[(THRESHOLDS.index(t) + 1 + locus % 2) % 3]
    fast = parent.body.fast ^ (not clonal and phys < p.metabolic_mutation)
    return Adult(uid, parent.root, Brain(code, s, w, t), Body(fast))
