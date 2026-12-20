"""Descriptive companion for replayed v1 reports, without changing their digests."""

from __future__ import annotations

from statistics import mean, median
from typing import Any

from codontrace.experiments.logic_lifetime.protocol import PRICING
from codontrace.genesis.canonical import canonical_digest


def describe_verified(report: dict[str, Any]) -> dict[str, Any]:
    """Caller must first verify against the saved plan. Count each seed once."""
    blocks = report["blocks"]
    arms = {}
    for key in sorted(blocks[0]["summary"]):
        rows = [b["summary"][key] for b in blocks]
        arms[key] = dict(
            seeds=len(rows),
            seeds_with_births=sum(r["births"] > 0 for r in rows),
            births=sum(r["births"] for r in rows),
            seeds_extinct=sum(r["extinct"] for r in rows),
            seeds_with_final_descendants=sum(r["descendants_at_end"] > 0 for r in rows),
            final_descendants=sum(r["descendants_at_end"] for r in rows),
            seeds_with_only_founders_at_end=sum(not r["extinct"] and not r["descendants_at_end"] for r in rows),
        )
    pairs = {}
    for price in PRICING:
        diffs = [b["paired"][price + "_learning"] for b in blocks]
        shifts = [b["paired"][price + "_innate_shift_difference"] for b in blocks]
        eligible = [v for v in shifts if v is not None]
        pairs[price] = dict(
            n=len(diffs),
            positive=sum(x > 0 for x in diffs),
            negative=sum(x < 0 for x in diffs),
            tied=diffs.count(0),
            mean=mean(diffs),
            median=median(diffs),
            paired_innate_shift_n=len(eligible),
            paired_innate_shift_missing=len(shifts) - len(eligible),
            paired_innate_shift_mean=mean(eligible) if eligible else None,
        )
    data = dict(
        schema="logic_evidence_v1",
        report_digest=report["digest"],
        plan_digest=report["design"]["digest"],
        unit="world_seed",
        endpoint="held_out_net_per_tick_learn_minus_sham_best",
        inference="descriptive_only",
        execution="external_genome_decoder",
        prize="external_atp_credit",
        native_action=False,
        learned_state_inherited=False,
        genetic_assimilation_established=False,
        arms=arms,
        contrasts=pairs,
    )
    return {**data, "digest": canonical_digest(data)}
