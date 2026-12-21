"""Descriptive analysis. Each paired world seed contributes exactly one row."""

from __future__ import annotations

from fractions import Fraction
from statistics import mean
from typing import Any

from codontrace.experiments.working_memory.design import Plan, allocate
from codontrace.experiments.working_memory.task import MODES, trait


def _check(condition: bool, reason: str) -> None:
    if not condition:
        raise ValueError("working memory audit: " + reason)


def summarize(plan: Plan, seed: int, world: dict[str, Any]) -> dict[str, Any]:
    policy = world["policy"]
    width = world["width"]
    census = world["founders"]
    planned = completed = fees = prize = variable = changed = births = mutations = exceed = 0
    hits = dict.fromkeys(MODES, 0)
    first_perfect = 0 if any(trait(g, 2, plan.delay) == 16 for g in census.values()) else None
    price: list[dict[str, str] | None] = []
    for row in world["timeline"]:
        phase = row["phase"]
        if phase == "WRITE":
            planned += len(census)
        events = row["events"]
        scores = {}
        credits = {}
        units = 0
        for uid, event in events.items():
            if event["status"] != "paid":
                continue
            units += 1 if phase == "HOLD" else 2
            _check(width == 2 or all(s[1] == 0 for s in event["state"]), "extra storage")
            if phase != "READ":
                continue
            values = event["hits"]
            _check(values["intact"] == values["sham"] and values["erase"] == 8, "control mismatch")
            _check(width == 2 or values["intact"] <= 12, "one-bit bound")
            for mode in MODES:
                hits[mode] += values[mode]
            scores[uid] = values["intact"]
            credits[uid] = event["credit"]
            exceed += int(scores[uid] > 12)
        paid = sum(credits.values())
        _check(paid == (plan.prize if scores and policy != "none" else 0), "reward budget")
        _check(paid == row["prize"] and Fraction(units, 16) == row["fees"], "receipts")
        _check(credits == allocate(scores, policy, seed, row["tick"], plan.prize), "allocation")
        if scores:
            variable += int(len(set(scores.values())) > 1)
            changed += int(
                allocate(scores, "best", seed, row["tick"], plan.prize)
                != allocate(scores, "lottery", seed, row["tick"], plan.prize)
            )
        completed += len(scores)
        fees += units
        prize += paid
        after = row["after"]
        origins = row["births"]
        _check(set(origins) == after.keys() - census.keys(), "census")
        births += len(origins)
        mutations += sum(after[uid] != census[parent] for uid, parent in origins.items())
        if not after:
            price.append(None)
        else:
            # One common phenotype across all arms, independent of fees, noise and width.
            old = {uid: trait(g, 2, plan.delay) for uid, g in census.items()}
            new = [trait(g, 2, plan.delay) for g in after.values()]
            if first_perfect is None and 16 in new:
                first_perfect = row["tick"] + 1
            base = Fraction(sum(old.values()), 16 * len(old))
            weighted = Fraction(sum(old[origins.get(uid, uid)] for uid in after), 16 * len(after))
            final = Fraction(sum(new), 16 * len(new))
            price.append(
                dict(
                    initial=str(base),
                    selection=str(weighted - base),
                    transmission=str(final - weighted),
                    final=str(final),
                )
            )
        census = after
    totals = {k: Fraction(v) for k, v in world["ledger_totals"].items()}
    _check(
        totals["clearing"] == 0
        and totals["sources_in"] == totals["agents"] + totals["reservoir"] + totals["sinks_out"],
        "ledger balance",
    )
    _check(not census or len(world["timeline"]) == plan.episodes * (plan.delay + 2), "truncation")
    return dict(
        planned_actors=planned,
        completed_actors=completed,
        correct=hits,
        conditional_accuracy=hits["intact"] / (16 * completed) if completed else None,
        above_one_bit_completions=exceed,
        variable_rounds=variable,
        local_winner_changes=changed,
        fees_atp=fees / 16,
        subsidy_atp=prize,
        final_population=len(census),
        extinct=not census,
        births=births,
        mutated_births=mutations,
        first_perfect_clean_census=first_perfect,
        price_clean_two_bit=price,
        net_hits_per_episode=(hits["intact"] - 8 * completed) / plan.episodes,
    )


def paired(blocks: list[dict[str, Any]]) -> dict[str, Any]:
    rows = []
    for block in blocks:
        results = block["summary"]

        def endpoint(key: str) -> float:
            return float(results[key]["net_hits_per_episode"])

        one = endpoint("1_best") - endpoint("1_lottery")
        two = endpoint("2_best") - endpoint("2_lottery")
        rows.append(
            dict(
                seed=block["seed"],
                one_bit=one,
                two_bit=two,
                interaction=two - one,
                capacity_without_prize=endpoint("2_none") - endpoint("1_none"),
            )
        )
    return dict(
        by_seed=rows,
        mean={k: mean(r[k] for r in rows) for k in rows[0] if k != "seed"},
        units=len(rows),
        inference="descriptive_only",
    )
