"""Only the world adapter advances the Genesis population or touches ATP accounts."""

from __future__ import annotations

from dataclasses import replace
from fractions import Fraction
from typing import Any

from codontrace.engine_runtime import GenesisEngine
from codontrace.experiments.working_memory.design import Plan, allocate
from codontrace.experiments.working_memory.task import MESSAGES, State, evaluate, hold, write
from codontrace.genesis.runtime_profiles import GenesisRuntimeProfile
from codontrace.rng import RNGManager

# Fixed assay costs across capacity arms, per organism in sixteenths of ATP.
FEES = {"WRITE": 2, "HOLD": 1, "READ": 2}


def run_world(plan: Plan, seed: int, initial: tuple[str, ...], width: int, policy: str) -> dict[str, Any]:
    phases = ["WRITE"] + ["HOLD"] * plan.delay + ["READ"]
    spec = GenesisRuntimeProfile.life_loop_world(seed=seed, tick_count=len(phases) * plan.episodes, population=4)
    runner = GenesisEngine.from_spec(replace(spec, genome_bits=initial)).runner
    ledger = runner.atp_ledger
    start = {o.id: o.genome.to_compact() for o in runner.population.organisms}
    timeline = []
    states: dict[str, tuple[State, ...]] = {}
    for tick in range(spec.tick_count):
        actors = {o.id: o for o in runner.population.organisms}
        if not actors:
            break
        phase = phases[tick % len(phases)]
        if phase == "WRITE":
            cohort = sorted(actors)
            codes = {uid: actors[uid].genome.to_compact() for uid in cohort}
            states = {}
        runner.settle_atp(close=False)
        sink = "sink:WM_" + phase
        src = "source:WM_PRIZE"
        debit = ledger.balance(sink)
        credit = ledger.balance(src)
        events: dict[str, Any] = {}
        scores: dict[str, int] = {}
        count = 0
        fee = Fraction(FEES[phase], 16)
        for uid in cohort:
            if phase != "WRITE" and uid not in states:
                continue
            if uid not in actors:
                events[uid] = dict(status="lost")
                states.pop(uid, None)
                continue
            account = actors[uid].atp_state
            index = account.debit_runtime(
                float(fee), tick=tick, organism_id=uid, codon="WM", action="WM_" + phase, reason="working_memory_assay"
            )
            if index is None:
                events[uid] = dict(status="unfunded")
                states.pop(uid, None)
                continue
            count += 1
            genome = codes[uid]
            event: dict[str, Any] = dict(status="paid", entry=index, code=genome)
            if phase == "WRITE":
                states[uid] = tuple(write(genome, m, width) for m in MESSAGES)
            elif phase == "HOLD":
                rng = RNGManager(seed=seed, namespace=f"wm.noise.v1.{tick}.{uid}")
                flips = tuple(
                    (int(rng.randrange(1000) < plan.noise_permille), int(rng.randrange(1000) < plan.noise_permille))
                    for _ in MESSAGES
                )
                states[uid] = tuple(hold(genome, s, width, f) for s, f in zip(states[uid], flips, strict=True))
                event["noise_draws"] = [list(pair) for pair in flips]
            else:
                probes = evaluate(genome, states[uid])
                scores[uid] = probes["intact"]
                event["hits"] = probes
            event["state"] = [list(s) for s in states[uid]]
            events[uid] = event
        payments = allocate(scores, policy, seed, tick, plan.prize)
        for uid, amount in payments.items():
            events[uid]["credit"] = amount
            if amount:
                actors[uid].atp_state.credit_runtime(
                    float(amount),
                    tick=tick,
                    organism_id=uid,
                    codon="WM",
                    action="WM_PRIZE",
                    reason="external_assay_prize",
                )
        runner.settle_atp(close=False)
        posted = ledger.balance(sink) - debit
        issued = credit - ledger.balance(src)
        if posted != fee * count or issued != sum(payments.values()):
            raise RuntimeError("unbalanced assay transactions")
        runner.step_generation(seed=seed + tick)
        after = {o.id: o.genome.to_compact() for o in runner.population.organisms}
        origins = {
            r.organism_id: r.parent_id
            for r in runner.population.lineage
            if r.organism_id in after and r.organism_id not in actors
        }
        if set(origins) != after.keys() - actors.keys() or any(p not in actors for p in origins.values()):
            raise RuntimeError("missing asexual parent")
        timeline.append(
            dict(
                tick=tick,
                phase=phase,
                events=events,
                fees=float(posted),
                prize=int(issued),
                ledger_head=ledger.head,
                after=after,
                births=origins,
            )
        )
    ledger.check()
    return dict(
        width=width,
        policy=policy,
        founders=start,
        timeline=timeline,
        ledger_totals={k: str(v) for k, v in ledger.totals().items()},
    )
