"""Causal order: choose, move, observe local intake, update the current lifetime only."""

from __future__ import annotations

from dataclasses import dataclass, field

from codontrace.experiments.adaptive_foraging.protocol import STEPS, Brain

STAY = -1


@dataclass(frozen=True)
class Decision:
    guess: int
    action: int
    numerator: int
    denominator: int
    recalled: bool


@dataclass
class Controller:
    brain: Brain
    mode: str
    history: list[tuple[int, int, int]] = field(default_factory=list, init=False)

    @property
    def slots(self) -> int:
        return 1 if self.mode == "small" else self.brain.slots

    @property
    def window(self) -> int:
        return STEPS if self.mode == "long" else 3 if self.mode == "short" else self.brain.window

    def cost(self, fee: int) -> int:
        return 0 if self.mode == "fixed" else fee * (2 + self.slots + int(self.window >= 8) + int(self.window == STEPS))

    def decide(self, t: int, cue: int) -> Decision:
        innate = self.brain.guess(cue)
        # One pseudo-observation per route plus one for the innate choice.
        votes = [1, 1]
        votes[innate] += 1
        for born, key, value in self.history:
            if key == cue and t - born <= self.window:
                votes[value] += 1
        if self.mode in ("fixed", "sham", "sham_clonal"):
            return Decision(innate, innate, 2, 3, False)
        n = sum(votes)
        guess = innate if votes[0] == votes[1] else int(votes[1] > votes[0])
        scout = n == 3
        move = scout or self.mode == "forced" or 100 * votes[guess] >= self.brain.threshold * n
        return Decision(guess, guess if move else STAY, votes[guess], n, not scout)

    def update(self, t: int, cue: int, action: int, found: bool) -> None:
        if action == STAY or self.mode == "fixed":
            return
        # Exactly one of the two patches contains food. A miss reveals the other.
        self.history.append((t, cue, action if found else 1 - action))
        self.history = self.history[-self.slots :]
