"""One cohort at a time. No performance prize, immigration or extinction reset."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from typing import Any

from codontrace.atp_ledger import WorldATPLedger, agent_account
from codontrace.experiments.adaptive_foraging.habitat import Lane, Trial
from codontrace.experiments.adaptive_foraging.policy import STAY, Controller
from codontrace.experiments.adaptive_foraging.protocol import (
    ENDOWMENT,
    Adult,
    Plan,
    inherit,
    mutation_draws,
    stream,
)


@dataclass
class Life:
    energy: int = ENDOWMENT
    food: int = 0
    maintenance: int = 0
    motion: int = 0
    memory: int = 0
    attempts: int = 0
    failures: int = 0
    decisions: int = 0
    abstained_errors: int = 0
    hits: int = 0
    brier: float = 0.0
    recalled: int = 0
    learned_gain: int = 0
    bins: list[list[float]] = field(default_factory=lambda: [[0.0, 0.0, 0.0] for _ in range(5)])
    actions: str = ""


def live(a: Adult, p: Plan, mode: str, trials: list[Trial], *, controller: Controller | None = None) -> Life:
    if controller is None:
        controller = Controller(a.brain, mode)
    elif controller.brain != a.brain or controller.mode != mode or controller.history:
        raise ValueError("controller must match this newborn and have empty memory")
    life = Life()
    life.memory = controller.cost(p.fee)
    life.energy -= life.memory
    basal = 2 + int(a.body.fast)
    for t, trial in enumerate(trials):
        # Must have enough for either action before accepting the next trial.
        if life.energy < basal + 1:
            break
        cue = trial.scrambled if mode == "scrambled" else trial.cue
        d = controller.decide(t, cue)
        lane = Lane.stock(trial.occupied, a.body, p)
        life.energy -= basal
        life.maintenance += basal
        if d.action != STAY:
            life.motion += 1
            life.energy -= 1
        intake = lane.visit(d.action)
        life.food += intake
        life.energy += intake
        life.actions += ".LR"[d.action + 1]
        if p.harvest:
            controller.update(t, cue, d.action, intake > 0)
        # Observer-only scoring, including latent choices at abstentions.
        correct = int(d.guess == trial.occupied)
        confidence = d.numerator / d.denominator
        life.decisions += 1
        life.recalled += int(d.recalled)
        life.hits += correct
        life.learned_gain += correct - int(a.brain.guess(cue) == trial.occupied)
        life.brier += (confidence - correct) ** 2
        cell = life.bins[min(4, int((confidence - 0.5) * 10))]
        cell[0] += 1
        cell[1] += confidence
        cell[2] += correct
        if d.action == STAY:
            life.abstained_errors += 1 - correct
        else:
            life.attempts += 1
            life.failures += 1 - correct
    if life.energy != ENDOWMENT + life.food - life.maintenance - life.motion - life.memory or life.energy < 0:
        raise ArithmeticError("unbalanced lifetime")
    return life


def initialize(adults: list[Adult]) -> WorldATPLedger:
    book = WorldATPLedger("adaptive_foraging", checkpoint_every=4)
    book.fund_reservoir(float(len(adults) * ENDOWMENT), tick=0)
    for a in adults:
        book.open_agent(str(a.uid), float(ENDOWMENT), tick=0)
    book.close_tick(0, {str(a.uid): float(ENDOWMENT) for a in adults})
    return book


def breed(
    adults: list[Adult], lives: list[Life], p: Plan, seed: int, g: int, book: WorldATPLedger, clonal: bool
) -> tuple[list[Adult], dict[str, Any]]:
    # Capacity lottery over whole, pre-funded offspring. No replacement.
    tickets = []
    for a, life in zip(adults, lives, strict=True):
        account = agent_account(str(a.uid))
        if life.food:
            book.post("source:FORAGE", account, float(life.food), tick=g, memo="collected")
        for cost, name in ((life.memory, "MEMORY"), (life.motion, "MOVE"), (life.maintenance, "BASAL")):
            if cost:
                book.post(account, "sink:" + name, float(cost), tick=g, memo=name)
        tickets.extend([a] * (life.energy // ENDOWMENT))
    book.check({str(a.uid): float(life.energy) for a, life in zip(adults, lives, strict=True)})
    stream(seed, "density", g).shuffle(tickets)
    parents = tickets[: p.size]
    draws = mutation_draws(p, seed, g)
    births = []
    children = []
    for slot, parent in enumerate(parents):
        child = inherit(parent, g * p.size + slot, draws[slot], p, clonal)
        book.open_agent(
            str(child.uid), float(ENDOWMENT), tick=g, funded_from=agent_account(str(parent.uid)), memo="parent_transfer"
        )
        children.append(child)
        births.append(
            [
                child.uid,
                parent.uid,
                child.root,
                child.brain.policy,
                child.brain.slots,
                child.brain.window,
                child.brain.threshold,
                int(child.body.fast),
            ]
        )
    for a in adults:
        book.close_agent(str(a.uid), tick=g, to="sink:SENESCENCE")
    head = book.close_tick(g, {str(a.uid): float(ENDOWMENT) for a in children})
    return children, dict(head=head, births=births, tickets=len(tickets))


def census(adults: list[Adult], goal: int) -> dict[str, Any]:
    n = len(adults)
    roots = Counter(a.root for a in adults)
    matches = [4 - (a.brain.policy ^ goal).bit_count() for a in adults]
    return dict(
        n=n,
        roots=len(roots),
        effective_roots=n * n / sum(k * k for k in roots.values()) if n else None,
        innate=sum(matches) / (4 * n) if n else None,
        reverse_innate=1 - sum(matches) / (4 * n) if n else None,
        optimal=matches.count(4),
        slots=sum(a.brain.slots for a in adults) / n if n else None,
        window=sum(a.brain.window for a in adults) / n if n else None,
        threshold=sum(a.brain.threshold for a in adults) / n if n else None,
        fast=sum(a.body.fast for a in adults),
    )
