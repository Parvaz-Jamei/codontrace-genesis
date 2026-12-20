"""Closed-generation engine. No imports from the population runner or ClaimGate."""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from codontrace.experiments.adaptive_foraging.ecology import breed, census, initialize, live
from codontrace.experiments.adaptive_foraging.habitat import schedule, target
from codontrace.experiments.adaptive_foraging.measurement import Calibration, decomposition, garden, trajectory
from codontrace.experiments.adaptive_foraging.protocol import ARMS, ENDOWMENT, WORLDS, Plan, founders
from codontrace.genesis.canonical import canonical_digest


def run_world(p: Plan, seed: int, world: str, mode: str, *, trace: bool = False) -> dict[str, Any]:
    if seed not in p.seeds or world not in WORLDS or mode not in ARMS:
        raise ValueError("unknown seed, habitat or controller")
    goal = target(seed)
    pop = founders(p, seed)
    initial = [asdict(a) for a in pop]
    ledger = initialize(pop)
    history = []
    records = []
    audit = Calibration()
    baseline = garden(pop, goal, mode)
    for g in range(1, p.generations + 1):
        trials = schedule(p, seed, g, world)
        lives = [live(a, p, mode, trials) for a in pop]
        for life in lives:
            audit.record(life)
        new, receipt = breed(pop, lives, p, seed, g, ledger, mode in ("clonal", "sham_clonal"))
        if trace:
            records.append(
                dict(
                    trials=[asdict(x) for x in trials],
                    actors=[dict(uid=a.uid, **asdict(life)) for a, life in zip(pop, lives, strict=True)],
                    **receipt,
                )
            )
        change = decomposition(pop, new, receipt["births"], goal)
        row = census(new, goal)
        history.append(
            dict(
                generation=g,
                **row,
                decisions=sum(life.decisions for life in lives),
                tickets=receipt["tickets"],
                birth_digest=canonical_digest(receipt["births"]),
                action_digest=canonical_digest([life.actions for life in lives]),
                change=change,
                head=receipt["head"],
            )
        )
        pop = new
        if not pop:
            break
    totals = ledger.totals()
    if (
        totals["agents"] != ENDOWMENT * len(pop)
        or totals["sources_in"] != ENDOWMENT * p.size + audit.counts["food"]
        or totals["reservoir"]
        or totals["clearing"]
        or totals["agents"] + totals["sinks_out"] != totals["sources_in"]
    ):
        raise ArithmeticError("budget mismatch")
    stats = trajectory(history, p.size, p.generations)
    return dict(
        seed=seed,
        world=world,
        arm=mode,
        founders=canonical_digest(initial),
        summary=stats,
        calibration=audit.summary(),
        initial_garden=baseline,
        garden=garden(pop, goal, mode),
        transfer=garden(pop, goal ^ 15, mode),
        totals={k: str(v) for k, v in totals.items()},
        history=history,
        trace=dict(founders=initial, records=records) if trace else None,
    )
