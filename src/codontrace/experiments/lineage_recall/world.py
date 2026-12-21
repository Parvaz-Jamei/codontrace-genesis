"""One-way adapter for ecology and organism-level memory charges."""

from __future__ import annotations

from dataclasses import replace
from fractions import Fraction
from typing import Any

from codontrace.engine_runtime import GenesisEngine
from codontrace.experiments.lineage_recall.memory import Deck, Matrix, bind, deck, probe
from codontrace.experiments.lineage_recall.protocol import MODES, Plan, offer
from codontrace.genesis.runtime_profiles import GenesisRuntimeProfile
from codontrace.rng import RNGManager
from codontrace.world import World2D

PHASE = ("bind", "retain", "probe")
RATE = (2, 1, 3)


def refresh(world: World2D, amount: int | None) -> dict[str, float]:
    before = sum(world.resources.values(), 0.0)
    if amount is None:
        return dict(previous=before, removed=0.0, offered=0.0, available=before)
    for position in tuple(world.resources):
        world.collect_resource(position)
    if amount:
        for x in range(world.width):
            for y in range(world.height):
                if (x, y) not in world.walls:
                    world.place_resource((x, y), float(amount))
    available = sum(world.resources.values(), 0.0)
    return dict(previous=before, removed=before, offered=available, available=available)


def run_world(plan: Plan, seed: int, ecology: str, mode: str) -> dict[str, Any]:
    if mode not in MODES:
        raise ValueError("invalid binding mode")
    spec = GenesisRuntimeProfile.life_loop_world(seed=seed, population=4, tick_count=plan.ticks)
    runner = GenesisEngine.from_spec(spec).runner
    if ecology != "native":
        policy = replace(runner.configs.runtime_resource_policy, respawn_enabled=False)
        runner.configs = replace(runner.configs, runtime_resource_policy=policy)
    ledger = runner.atp_ledger
    founders = {o.id: o.genome.to_compact() for o in runner.population.organisms}
    rows = []
    bank: dict[str, Matrix] = {}
    items: Deck
    for tick in range(plan.ticks):
        actors = {o.id: o for o in runner.population.organisms}
        if not actors:
            break
        food = refresh(runner.world, offer(plan, ecology, tick))
        runner.settle_atp(close=False)
        index = tick % 3
        phase = PHASE[index]
        if index == 0:
            bank = {}
            items = deck(plan, seed, tick // 3)
            cohort = sorted(actors) if mode != "off" else []
        action = "RECALL_" + phase.upper()
        cost0 = ledger.balance("sink:" + action)
        prize0 = ledger.balance("source:RECALL_PRIZE")
        harvest0 = ledger.balance("source:EAT_LUMEN")
        events: dict[str, Any] = {}
        charged = 0
        scores = {}
        for uid in cohort:
            if index and uid not in bank:
                continue
            if uid not in actors:
                events[uid] = dict(status="lost")
                bank.pop(uid, None)
                continue
            actor = actors[uid]
            width = 8 * (1 + int(actor.genome.to_compact()[0]))
            units = RATE[index] * (width // 8)
            entry = actor.atp_state.debit_runtime(
                units / 64, tick=tick, organism_id=uid, codon="RECALL", action=action, reason="association_probe"
            )
            if entry is None:
                events[uid] = dict(status="unfunded")
                bank.pop(uid, None)
                continue
            charged += units
            events[uid] = dict(status="paid", entry=entry, width=width)
            if index == 0:
                bank[uid] = bind(items.keys, items.labels if mode == "bound" else items.shuffled, width)
            elif index == 2:
                stats = probe(bank[uid], items)
                events[uid]["scores"] = stats
                scores[uid] = stats["logic_hits"]
        recipient = None
        if plan.prize and scores and max(scores.values()) > 0:
            best = max(scores.values())
            rng = RNGManager(seed=seed, namespace=f"lr.prize.{tick}")
            recipient = rng.choice(sorted(u for u, value in scores.items() if value == best))
            actors[recipient].atp_state.credit_runtime(
                plan.prize,
                tick=tick,
                organism_id=recipient,
                codon="RECALL",
                action="RECALL_PRIZE",
                reason="external_assay_reward",
            )
        runner.settle_atp(close=False)
        issued = prize0 - ledger.balance("source:RECALL_PRIZE")
        if ledger.balance("sink:" + action) - cost0 != Fraction(charged, 64) or issued != (
            plan.prize if recipient else 0
        ):
            raise RuntimeError("unreconciled memory receipts")
        runner.step_generation(seed=seed + tick)
        after = {o.id: o.genome.to_compact() for o in runner.population.organisms}
        parents = {
            r.organism_id: r.parent_id
            for r in runner.population.lineage
            if r.organism_id in after and r.organism_id not in actors
        }
        if set(parents) != after.keys() - actors.keys() or any(p not in actors for p in parents.values()):
            raise RuntimeError("unexpected ancestry")
        food["ending"] = sum(runner.world.resources.values(), 0.0)
        food["credited"] = float(harvest0 - ledger.balance("source:EAT_LUMEN"))
        rows.append(
            dict(
                tick=tick,
                phase=phase,
                food=food,
                events=events,
                cost_units=charged,
                granted=int(issued),
                recipient=recipient,
                after=after,
                births=parents,
                head=ledger.head,
            )
        )
    ledger.check()
    return dict(founders=founders, timeline=rows, totals={k: str(v) for k, v in ledger.totals().items()})
