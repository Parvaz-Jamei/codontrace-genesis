"""Individual lanes in a shared sequence of two-patch foraging trials."""

from __future__ import annotations

from dataclasses import dataclass

from codontrace.experiments.adaptive_foraging.policy import STAY
from codontrace.experiments.adaptive_foraging.protocol import STEPS, Body, Plan, stream


@dataclass(frozen=True)
class Trial:
    cue: int
    occupied: int
    scrambled: int


def target(seed: int) -> int:
    return 6 if seed % 2 == 0 else 9


def schedule(p: Plan, seed: int, g: int, world: str) -> list[Trial]:
    # The latent rule is shared by all agents and arms. Random flips perturb food location.
    rng = stream(seed, "world", g)
    cues = list(range(4)) * (STEPS // 4)
    rng.shuffle(cues)
    scrambled = cues.copy()
    stream(seed, "shuffle", g).shuffle(scrambled)
    result = []
    for i, c in enumerate(cues):
        side = ((target(seed) >> c) & 1) ^ int(world == "reversal" and i >= STEPS // 2)
        result.append(Trial(c, side ^ int(rng.randrange(1000) < p.noise), scrambled[i]))
    return result


@dataclass
class Lane:
    left: int
    right: int
    position: int = STAY
    used: bool = False

    @classmethod
    def stock(cls, side: int, body: Body, p: Plan) -> Lane:
        food = p.harvest + 2 * int(body.fast and p.harvest > 0)
        return cls(food if side == 0 else 0, food if side == 1 else 0)

    def visit(self, action: int) -> int:
        if self.used or action not in (STAY, 0, 1):
            raise ValueError("invalid or repeated visit")
        self.used = True
        self.position = action
        if action == STAY:
            return 0
        if action == 0:
            intake, self.left = self.left, 0
        else:
            intake, self.right = self.right, 0
        return intake
