"""Frozen design and descriptive seed-block contrasts. No actor-level replication."""

from __future__ import annotations

import json
from dataclasses import asdict
from math import comb
from statistics import mean, median
from typing import Any

from codontrace.experiments.adaptive_foraging.protocol import ARMS, WORLDS, Plan, stream
from codontrace.experiments.adaptive_foraging.world import run_world
from codontrace.genesis.canonical import canonical_digest

VERSION = "adaptive_foraging_v1"
CONTRASTS = {
    "learning": ("learn", "sham"),
    "net": ("learn", "fixed"),
    "billing": ("sham", "fixed"),
    "abstention": ("learn", "forced"),
    "information": ("learn", "scrambled"),
    "mutation": ("learn", "clonal"),
    "capacity": ("learn", "small"),
    "retention": ("long", "short"),
    "no_mutation_learning": ("clonal", "sham_clonal"),
}
METRICS = (
    "optimal_mass",
    "occupancy",
    "restricted_lifetime",
    "final_innate",
    "coverage",
    "risk",
    "brier",
    "gain",
    "final_slots",
    "final_window",
)


def seal(d: dict[str, Any]) -> dict[str, Any]:
    return {**d, "digest": canonical_digest(d)}


def encode(d: dict[str, Any]) -> str:
    return json.dumps(d, sort_keys=True, allow_nan=False, separators=(",", ":"))


def freeze(p: Plan) -> dict[str, Any]:
    return seal(
        dict(
            schema=VERSION + "_plan",
            config={**asdict(p), "seeds": list(p.seeds)},
            worlds=list(WORLDS),
            arms=list(ARMS),
            primary="stable.learning.optimal_mass",
            unit="world_seed",
            secondary="exploratory",
            inference="descriptive_only",
        )
    )


def restore(saved: dict[str, Any]) -> Plan:
    cfg = saved["config"]
    if not isinstance(cfg, dict) or not isinstance(cfg.get("seeds"), list):
        raise ValueError("invalid design")
    p = Plan(**{**cfg, "seeds": tuple(cfg["seeds"])})
    if encode(freeze(p)) != encode(saved):
        raise ValueError("plan changed")
    return p


def pairs(rows: dict[str, dict[str, Any]]) -> dict[str, float | None]:
    d: dict[str, float | None] = {}
    for habitat in WORLDS:
        for name, (a, b) in CONTRASTS.items():
            left, right = [rows[habitat + "." + key] for key in (a, b)]
            for k in METRICS:
                x, y = [r["summary"].get(k, r["calibration"].get(k)) for r in (left, right)]
                d[f"{habitat}.{name}.{k}"] = None if x is None or y is None else float(x - y)
        for k in ("optimal_mass", "occupancy"):
            main = d[f"{habitat}.learning.{k}"]
            clonal = d[f"{habitat}.no_mutation_learning.{k}"]
            if main is None or clonal is None:
                raise ArithmeticError("missing unconditional endpoint")
            d[f"{habitat}.learning_mutation_interaction.{k}"] = main - clonal
    return d


def summarize_deltas(values: list[float | None]) -> dict[str, Any]:
    valid = [v for v in values if v is not None]
    return dict(
        n=len(valid),
        missing=len(values) - len(valid),
        mean=mean(valid) if valid else None,
        median=median(valid) if valid else None,
        positive=sum(v > 0 for v in valid),
        negative=sum(v < 0 for v in valid),
        ties=valid.count(0),
    )


def uncertainty(values: list[float]) -> dict[str, Any]:
    # Resample entire paired seed differences, not generations or individuals.
    n = len(values)
    nonzero = [x for x in values if x != 0]
    k = len(nonzero)
    count = sum(x > 0 for x in nonzero)
    sign = min(1.0, 2 * sum(comb(k, i) for i in range(min(count, k - count) + 1)) / 2**k) if k else None
    bounds = None
    loo = None
    if n >= 2:
        rng = stream(0, "paired_interval", 0)
        draws = sorted(mean([values[rng.randrange(n)] for _ in range(n)]) for _ in range(4000))
        bounds = [draws[99], draws[3899]]
        omitted = [mean(values[:i] + values[i + 1 :]) for i in range(n)]
        loo = [min(omitted), max(omitted)]
    return dict(seed_percentile_95=bounds, leave_one_out_range=loo, two_sided_sign_p=sign, nonzero_pairs=k)


def block(p: Plan, seed: int) -> dict[str, Any]:
    rows = {h + "." + a: run_world(p, seed, h, a) for h in WORLDS for a in ARMS}
    if len({r["founders"] for r in rows.values()}) != 1:
        raise ArithmeticError("founder mismatch")
    return dict(seed=seed, worlds=rows, paired=pairs(rows))


def run(p: Plan) -> dict[str, Any]:
    design = freeze(p)
    blocks = [block(p, s) for s in p.seeds]
    estimates = {k: summarize_deltas([b["paired"][k] for b in blocks]) for k in blocks[0]["paired"]}
    primary = design["primary"]
    detail = uncertainty([b["paired"][primary] for b in blocks])
    return seal(
        dict(
            schema=VERSION,
            design=design,
            blocks=blocks,
            estimates=estimates,
            primary_detail=detail,
            engine="independent_two_patch_world",
            claim_ceiling="runtime_observation",
            genetic_assimilation_established=False,
            metacognition_established=False,
        )
    )


def verify(saved: dict[str, Any], result: dict[str, Any]) -> None:
    p = restore(saved)
    if encode(result["design"]) != encode(saved) or canonical_digest(
        {k: v for k, v in result.items() if k != "digest"}
    ) != result.get("digest"):
        raise ValueError("changed plan or report digest")
    if encode(run(p)) != encode(result):
        raise ValueError("world replay mismatch")
