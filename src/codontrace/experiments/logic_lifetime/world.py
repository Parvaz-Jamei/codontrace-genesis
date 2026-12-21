"""Genesis adapter. Learned gates are local to the holder and reset at birth."""

from __future__ import annotations

from dataclasses import replace
from fractions import Fraction
from typing import Any

from codontrace.engine_runtime import GenesisEngine
from codontrace.experiments.logic_lifetime.circuit import Case, decode
from codontrace.experiments.logic_lifetime.learner import batch
from codontrace.experiments.logic_lifetime.protocol import UNIT, Plan, fees, initial, winner
from codontrace.genesis.runtime_profiles import GenesisRuntimeProfile


def run_world(
    plan: Plan, seed: int, train: tuple[Case, ...], pricing: str, learning: str, reward: str
) -> dict[str, Any]:
    spec = GenesisRuntimeProfile.life_loop_world(seed=seed, tick_count=plan.ticks, population=4)
    native = tuple(spec.genome_bits)
    runner = GenesisEngine.from_spec(replace(spec, genome_bits=initial(plan, seed, native))).runner
    ledger = runner.atp_ledger
    founders = {o.id: o.genome.to_compact() for o in runner.population.organisms}
    acquired: dict[str, int] = {}
    timeline = []
    for tick in range(plan.ticks):
        actors = {o.id: o for o in runner.population.organisms}
        if not actors:
            break
        goal = plan.goal(tick)
        runner.settle_atp(close=False)
        start = ledger.balance("sink:LOGIC_TASK")
        pool = ledger.balance("source:LOGIC_PRIZE")
        scores: dict[str, Fraction] = {}
        events: dict[str, Any] = {}
        billed = 0
        for uid in sorted(actors):
            actor = actors[uid]
            code = actor.genome.to_compact()
            width, innate, priority = decode(code)
            current = acquired.get(uid, innate)
            costs = fees(plan, width, pricing, learning)
            amount = sum(costs.values())
            # Prepay one indivisible transaction. The gate scan never sees the held-out rows.
            entry = actor.atp_state.debit_runtime(
                amount / UNIT,
                tick=tick,
                organism_id=uid,
                codon="LOGIC",
                action="LOGIC_TASK",
                reason="composed_logic_batch",
            )
            event: dict[str, Any] = dict(width=width, innate=innate, pre=current, units=costs, entry=entry)
            events[uid] = event
            if entry is None:
                continue
            billed += amount
            scores[uid], proposal = batch(train, width, plan.delay, current, priority, goal, learning != "fixed")
            updated = proposal if learning == "learn" else current
            if learning == "learn":
                acquired[uid] = updated
            event.update(proposal=proposal, post=updated, train=str(scores[uid]))
        recipient = winner(scores, reward, seed, tick)
        if recipient is not None:
            actors[recipient].atp_state.credit_runtime(
                plan.prize,
                tick=tick,
                organism_id=recipient,
                codon="LOGIC",
                action="LOGIC_PRIZE",
                reason="external_logic_prize",
            )
        runner.settle_atp(close=False)
        posted = ledger.balance("sink:LOGIC_TASK") - start
        granted = pool - ledger.balance("source:LOGIC_PRIZE")
        if posted != Fraction(billed, UNIT) or granted != (plan.prize if recipient is not None else 0):
            raise RuntimeError("logic debit or subsidy did not reconcile")
        runner.step_generation(seed=seed + tick)
        after = {o.id: o.genome.to_compact() for o in runner.population.organisms}
        parents = {
            r.organism_id: r.parent_id
            for r in runner.population.lineage
            if r.organism_id in after and r.organism_id not in actors
        }
        if set(parents) != after.keys() - actors.keys() or any(p not in actors for p in parents.values()):
            raise RuntimeError("invalid single-parent census")
        # No writes to the genome and no copying to offspring.
        acquired = {uid: value for uid, value in acquired.items() if uid in after and uid in actors}
        timeline.append(
            dict(
                tick=tick,
                goal=goal,
                events=events,
                recipient=recipient,
                charged_units=billed,
                granted_atp=int(granted),
                births=parents,
                after=after,
                ledger_head=ledger.head,
            )
        )
    ledger.check()
    return dict(founders=founders, timeline=timeline, totals={k: str(v) for k, v in ledger.totals().items()})
