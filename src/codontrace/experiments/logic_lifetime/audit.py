"""Rescore births, phenotypes and receipts without advancing the engine."""

from __future__ import annotations

from fractions import Fraction
from statistics import mean
from typing import Any

from codontrace.experiments.logic_lifetime.circuit import Case, decode, improve, score
from codontrace.experiments.logic_lifetime.protocol import UNIT, Plan, fees, winner


def require(ok: bool, reason: str) -> None:
    if not ok:
        raise ValueError(f"logic audit: {reason}")


def garden(census: dict[str, str], goal: str) -> dict[str, Any]:
    """Reset learning and evaluate innate circuits under one constant goal."""
    decoded = [decode(g) for g in census.values()]
    values = [score(p, w, goal) for w, p, _ in decoded]
    return dict(
        n=len(decoded),
        wide=sum(w == 2 for w, _, _ in decoded),
        perfect=values.count(Fraction(1)),
        mean=float(mean(values)) if values else None,
    )


def inspect(
    plan: Plan,
    seed: int,
    train: tuple[Case, ...],
    test: tuple[Case, ...],
    pricing: str,
    learning: str,
    reward: str,
    world: dict[str, Any],
) -> dict[str, Any]:
    final_goal = plan.goal(plan.ticks - 1)
    before = world["founders"]
    base = garden(before, final_goal)
    history: dict[str, int] = {}
    births = swaps = retained = carried = changes = paid = missed = grant = diverse = 0
    totals = dict.fromkeys(("write", "hold", "gates", "search"), 0)
    net = Fraction()
    gain = Fraction()
    phases: dict[str, dict[str, int | float]] = {}
    census = []
    ancestry: list[dict[str, str] | None] = []
    founding_ids = set(before)
    seen_ids = set(before)
    for tick, row in enumerate(world["timeline"]):
        goal = plan.goal(tick)
        require(tick == row["tick"] and row["goal"] == goal and set(row["events"]) == set(before), "timeline")
        scores = {}
        billed = 0
        for uid, e in row["events"].items():
            width, innate, priority = decode(before[uid])
            current = history.get(uid, innate)
            require(
                (e["width"], e["innate"], e["pre"]) == (width, innate, current),
                "learned state crossed a birth or reset",
            )
            costs = fees(plan, width, pricing, learning)
            require(costs == e["units"], "fee schedule")
            if e["entry"] is None:
                missed += 1
                require("post" not in e and "train" not in e, "unfunded processing")
                continue
            for key, amount in costs.items():
                totals[key] += amount
                billed += amount
            paid += 1
            carried += int(current != innate)
            scores[uid] = score(current, width, goal, train)
            proposal = current if learning == "fixed" else improve(current, width, priority, goal, train)
            post = proposal if learning == "learn" else current
            require(e["proposal"] == proposal and post == e["post"] and str(scores[uid]) == e["train"], "update")
            changes += int(proposal != current)
            retained += int(post != current)
            history[uid] = post
            # This partition is observed only after the entire world has finished.
            observed = score(current, width, goal, test)
            net += observed - Fraction(1, 2)
            gain += observed - score(innate, width, goal, test)
            bucket = phases.setdefault(goal, dict(paid=0, sum_held_out=0.0))
            bucket["paid"] += 1
            bucket["sum_held_out"] += float(observed)
        expected = winner(scores, reward, seed, tick)
        require(
            row["recipient"] == expected
            and row["charged_units"] == billed
            and row["granted_atp"] == (plan.prize if scores else 0),
            "receipts",
        )
        diverse += int(len(set(scores.values())) > 1)
        grant += row["granted_atp"]
        after = row["after"]
        origins = row["births"]
        require(set(origins) == after.keys() - before.keys() and set(origins.values()) <= before.keys(), "ancestry")
        require(all(after[u] == before[u] for u in before.keys() & after.keys()), "survivor genome changed")
        require(seen_ids.isdisjoint(origins), "reused organism ID")
        seen_ids.update(origins)
        births += len(origins)
        swaps += sum(after[u][0] != before[parent][0] for u, parent in origins.items())
        history = {u: p for u, p in history.items() if u in after and u not in origins}
        if after:
            # Price decomposition uses the same reset phenotype in every generation.
            z = {u: score(p, w, final_goal) for u, g in before.items() for w, p, _ in [decode(g)]}
            weighted = mean(z[origins.get(u, u)] for u in after)
            updated = mean(score(p, w, final_goal) for w, p, _ in map(decode, after.values()))
            old = mean(z.values())
            ancestry.append(
                dict(selection=str(weighted - old), transmission=str(updated - weighted), change=str(updated - old))
            )
        else:
            ancestry.append(None)
        before = after
        census.append(garden(after, final_goal))
    t = {k: Fraction(v) for k, v in world["totals"].items()}
    require(t["clearing"] == 0 and t["sources_in"] == t["agents"] + t["sinks_out"] + t["reservoir"], "ATP balance")
    require(bool(census) and len(census) <= plan.ticks and (not before or len(census) == plan.ticks), "truncation")
    end = census[-1]
    return dict(
        descendants_at_end=len(before.keys() - founding_ids),
        price=ancestry,
        initial=base,
        final=end,
        common_garden_goal=final_goal,
        census=census,
        paid=paid,
        unpaid=missed,
        extinct=not before,
        births=births,
        capacity_changes_at_birth=swaps,
        proposals_changed=changes,
        retained_updates=retained,
        paid_with_acquired_state=carried,
        differentiated_ticks=diverse,
        fees_atp={k: v / UNIT for k, v in totals.items()},
        prizes_atp=grant,
        phases=phases,
        held_out_net_per_tick=float(net / plan.ticks),
        learned_minus_reset=float(gain / paid) if paid else None,
        innate_shift=end["mean"] - base["mean"] if before else None,
    )
