"""Matched factorial design. No statistical claim unlock and no selection of seeds."""

from __future__ import annotations

import json
from dataclasses import asdict
from statistics import mean
from typing import Any

from codontrace._version import __version__
from codontrace.experiments.logic_lifetime.audit import inspect, require
from codontrace.experiments.logic_lifetime.circuit import landscape
from codontrace.experiments.logic_lifetime.protocol import ARMS, PRICING, Plan, split
from codontrace.experiments.logic_lifetime.world import run_world
from codontrace.genesis.canonical import canonical_digest

VERSION = "logic_lifetime_v1"


def freeze(plan: Plan) -> dict[str, Any]:
    config = {**asdict(plan), "seeds": list(plan.seeds)}
    data = dict(schema=VERSION + "_plan", config=config)
    return {**data, "digest": canonical_digest(data)}


def restore(saved: dict[str, Any]) -> Plan:
    cfg = saved["config"]
    if not isinstance(cfg, dict) or not isinstance(cfg.get("seeds"), list):
        raise ValueError("invalid design")
    plan = Plan(**{**cfg, "seeds": tuple(cfg["seeds"])})
    if freeze(plan) != saved:
        raise ValueError("changed or incomplete plan")
    return plan


def contrasts(summary: dict[str, Any]) -> dict[str, float | None]:
    def endpoint(key: str) -> float:
        return float(summary[key]["held_out_net_per_tick"])

    row: dict[str, float | None] = {}
    for price in PRICING:

        def diff(policy: str, price: str = price) -> float:
            return endpoint(f"{price}_learn_{policy}") - endpoint(f"{price}_sham_{policy}")

        row[price + "_learning"] = diff("best")
        row[price + "_learning_by_reward"] = diff("best") - diff("lottery")
        row[price + "_search_cost"] = endpoint(price + "_sham_best") - endpoint(price + "_fixed_best")
        pairs = [summary[price + "_" + mode + "_best"] for mode in ("learn", "sham")]
        row[price + "_innate_shift_difference"] = (
            pairs[0]["innate_shift"] - pairs[1]["innate_shift"]
            if all(x["births"] and x["descendants_at_end"] and not x["extinct"] for x in pairs)
            else None
        )
    row["capacity_tariff"] = endpoint("metered_learn_best") - endpoint("flat_learn_best")
    return row


def run(plan: Plan) -> dict[str, Any]:
    blocks: list[dict[str, Any]] = []
    for seed in plan.seeds:
        train, test = split(seed)
        worlds = {}
        summary = {}
        for pricing, learning, reward in ARMS:
            key = f"{pricing}_{learning}_{reward}"
            world = run_world(plan, seed, train, pricing, learning, reward)
            worlds[key] = world
            summary[key] = inspect(plan, seed, train, test, pricing, learning, reward, world)
        require(all(w["founders"] == world["founders"] for w in worlds.values()), "founder mismatch")
        for price in PRICING:
            paths = [
                [(r["ledger_head"], r["after"]) for r in worlds[f"{price}_{mode}_lottery"]["timeline"]]
                for mode in ("learn", "sham")
            ]
            require(paths[0] == paths[1], "reward-independent learning leaked into ecology")
        blocks.append(
            dict(
                seed=seed,
                train=[list(c) for c in train],
                test=[list(c) for c in test],
                worlds=worlds,
                summary=summary,
                paired=contrasts(summary),
            )
        )
    estimates = {}
    for key in blocks[0]["paired"]:
        values = [b["paired"][key] for b in blocks if b["paired"][key] is not None]
        estimates[key] = dict(
            available=len(values), missing=len(blocks) - len(values), mean=mean(values) if values else None
        )
    data = dict(
        schema=VERSION,
        software=__version__,
        design=freeze(plan),
        unit="world_seed",
        claim_ceiling="runtime_observation",
        inference="descriptive_only",
        blocks=blocks,
        common_garden_landscape=landscape(),
        estimates=estimates,
    )
    return {**data, "digest": canonical_digest(data)}


def verify(report: dict[str, Any], saved: dict[str, Any]) -> None:
    plan = restore(saved)
    require(report.get("design") == saved and report.get("schema") == VERSION, "different protocol")
    require(report.get("digest") == canonical_digest({k: v for k, v in report.items() if k != "digest"}), "digest")
    require(
        json.dumps(report, sort_keys=True, allow_nan=False) == json.dumps(run(plan), sort_keys=True, allow_nan=False),
        "replay mismatch",
    )
