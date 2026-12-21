"""Matched ecology by recall experiment and strict replay."""

from __future__ import annotations

import json
from dataclasses import asdict
from statistics import mean
from typing import Any

from codontrace._version import __version__
from codontrace.experiments.lineage_recall.analysis import contrasts, require, summarize
from codontrace.experiments.lineage_recall.protocol import ECOLOGIES, MODES, Plan, offer
from codontrace.experiments.lineage_recall.world import run_world
from codontrace.genesis.canonical import canonical_digest


def freeze(plan: Plan) -> dict[str, Any]:
    d = dict(schema="lineage_recall_plan_v1", config={**asdict(plan), "seeds": list(plan.seeds)})
    return {**d, "digest": canonical_digest(d)}


def restore(data: dict[str, Any]) -> Plan:
    cfg = data["config"]
    if not isinstance(cfg, dict) or not isinstance(cfg.get("seeds"), list):
        raise ValueError("invalid design")
    p = Plan(**{**cfg, "seeds": tuple(cfg["seeds"])})
    require(freeze(p) == data, "plan changed")
    return p


def run(plan: Plan) -> dict[str, Any]:
    blocks: list[dict[str, Any]] = []
    for seed in plan.seeds:
        worlds = {}
        summary = {}
        for ecology in ECOLOGIES:
            for mode in MODES:
                k = ecology + "_" + mode
                w = run_world(plan, seed, ecology, mode)
                worlds[k] = w
                summary[k] = summarize(plan, ecology, mode, w)
            if not plan.prize:
                paths = [
                    [(r["after"], r["head"]) for r in worlds[ecology + "_" + m]["timeline"]]
                    for m in ("bound", "permuted")
                ]
                require(paths[0] == paths[1], "binding changed unpaid ecology")
        require(all(w["founders"] == worlds["native_off"]["founders"] for w in worlds.values()), "founder mismatch")
        blocks.append(dict(seed=seed, worlds=worlds, summary=summary, paired=contrasts(summary)))
    estimates = {}
    for k in blocks[0]["paired"]:
        values = [b["paired"][k] for b in blocks if b["paired"][k] is not None]
        estimates[k] = dict(mean=mean(values) if values else None, n=len(values), missing=len(blocks) - len(values))
    data = dict(
        schema="lineage_recall_v1",
        software=__version__,
        design=freeze(plan),
        unit="world_seed",
        claim_ceiling="runtime_observation",
        inference="descriptive_only",
        blocks=blocks,
        estimates=estimates,
        scheduled_per_cell={
            e: sum(offer(plan, e, t) or 0 for t in range(plan.ticks)) for e in ECOLOGIES if e != "native"
        },
    )
    return {**data, "digest": canonical_digest(data)}


def verify(data: dict[str, Any], saved: dict[str, Any]) -> None:
    plan = restore(saved)
    require(data.get("design") == saved, "wrong plan")
    require(canonical_digest({k: v for k, v in data.items() if k != "digest"}) == data.get("digest"), "report digest")
    require(
        json.dumps(data, sort_keys=True, allow_nan=False) == json.dumps(run(plan), sort_keys=True, allow_nan=False),
        "replay mismatch",
    )
