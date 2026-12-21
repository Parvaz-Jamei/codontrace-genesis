"""Factorial study and strict replay. No arm selection based on observed scores."""

from __future__ import annotations

import json
from dataclasses import asdict
from typing import Any

from codontrace._version import __version__
from codontrace.experiments.working_memory.analysis import paired, summarize
from codontrace.experiments.working_memory.design import POLICIES, Plan, founders, strata
from codontrace.experiments.working_memory.task import classical_bound, rank_check
from codontrace.experiments.working_memory.world import run_world
from codontrace.genesis.canonical import canonical_digest


def run(plan: Plan) -> dict[str, Any]:
    blocks = []
    for seed in plan.seeds:
        initial = founders(plan, seed)
        worlds = {}
        summary = {}
        for policy in POLICIES:
            for width in (1, 2):
                key = f"{width}_{policy}"
                world = run_world(plan, seed, initial, width, policy)
                worlds[key] = world
                summary[key] = summarize(plan, seed, world)
            if policy != "best":
                # Changing capacity cannot affect ecology when rewards ignore scores.
                paths = [[r["ledger_head"] for r in worlds[f"{w}_{policy}"]["timeline"]] for w in (1, 2)]
                if paths[0] != paths[1]:
                    raise RuntimeError("capacity leaked into control ecology")
        blocks.append(dict(seed=seed, worlds=worlds, summary=summary))
    config = {**asdict(plan), "seeds": list(plan.seeds)}
    data = dict(
        schema="wm_polarity_v1",
        software=__version__,
        plan=config,
        plan_digest=canonical_digest(config),
        claim_ceiling="runtime_observation",
        unit="world_seed",
        rank_check=rank_check(plan.delay),
        one_bit_max_hits=classical_bound(),
        clean_genome_histogram={str(k): len(v) for k, v in strata(plan.delay).items()},
        blocks=blocks,
        contrasts=paired(blocks),
    )
    return {**data, "digest": canonical_digest(data)}


def verify(data: dict[str, Any]) -> None:
    if data.get("schema") != "wm_polarity_v1" or data.get("digest") != canonical_digest(
        {k: v for k, v in data.items() if k != "digest"}
    ):
        raise ValueError("invalid study or digest")
    config = data["plan"]
    if not isinstance(config, dict) or not isinstance(config.get("seeds"), list):
        raise ValueError("invalid study plan")
    expected = run(Plan(**{**config, "seeds": tuple(config["seeds"])}))
    if json.dumps(data, sort_keys=True, allow_nan=False) != json.dumps(expected, sort_keys=True, allow_nan=False):
        raise ValueError("replay mismatch")
