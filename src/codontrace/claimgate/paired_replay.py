"""Recompute the HE01 lock and HE02 information-control families from paired ATP rows.

This is deterministic statistical replay, not an independent simulation replication.
The experiment, not the submitted p-values, fixes the contrasts and inferential RNG.
"""
from __future__ import annotations

import math
from functools import lru_cache
from statistics import mean, stdev
from typing import Any

from codontrace.claimgate.schema import ClaimgateBundle
from codontrace.errors import ConfigurationError
from codontrace.genesis.statistical_protocol import bootstrap_ci_paired, sign_flip_permutation_detail

METRIC = "receiver_mean_terminal_runtime_atp"
SEED = 20260911
BASELINES = {
    "source_bias_on": ("source_bias_off", "capsules_off", "capsules_content_null"),
    "treatment": ("content_null", "channel_off", "capsules_shuffled"),
}


def _close(value: object, target: float) -> bool:
    return (type(value) in (float, int) and isinstance(value, (float, int))
            and math.isclose(value, target, rel_tol=1e-9, abs_tol=1e-10))


@lru_cache(maxsize=32)
def _replay(d: tuple[float, ...], with_ci: bool) -> tuple[float, str, int, float | None, tuple[float, float] | None]:
    detail = sign_flip_permutation_detail(d, seed=SEED)
    bounds = bootstrap_ci_paired(d, method="bca", seed=SEED, resamples=10000) if with_ci else None
    return detail.p, detail.method, detail.n_patterns, detail.floor, bounds


def _profile(bundle: ClaimgateBundle) -> str | None:
    extra = bundle.extra or {}
    names = {arm.name for arm in bundle.arms}
    adapter = extra.get("adapter")
    experiment = extra.get("experiment_id")
    if (adapter == "codontrace_hard_experiment_02" or experiment == "hard_experiment_02_food_patch_deme"
            or {"treatment", "capsules_shuffled", "content_null"} <= names):
        return "treatment"
    if (extra.get("campaign_schema") in ("hard_experiment_01_v6", "hard_experiment_01_v7")
            or {"source_bias_on", "capsules_content_null"} <= names):
        return "source_bias_on"
    return None


def replay_family(bundle: ClaimgateBundle) -> dict[str, Any]:
    """Return machine-readable discrepancies, never a new claim level."""
    arm = _profile(bundle)
    if arm is None:
        return {"status": "unsupported", "errors": [], "comparisons": []}
    errors: set[str] = set()
    rows: list[dict[str, Any]] = []
    extra = bundle.extra or {}
    if extra.get("campaign_summary_errors"):
        errors.add("replay_campaign_summary_mismatch")
    raw = extra.get("raw_p_values")
    out = [o for o in bundle.outcomes if o.metric == METRIC]
    comparisons = bundle.comparisons
    n = len(bundle.seeds)
    if not 2 <= n <= 256:
        errors.add("replay_sample_size_outside_2_256")
    if len(out) != 1 or extra.get("primary_outcome") != METRIC:
        errors.add("replay_primary_metric")
    expected = {(arm, b) for b in BASELINES[arm]}
    if len(comparisons) != len(expected) or {(c.a, c.b) for c in comparisons} != expected:
        errors.add("replay_family_mismatch")
    if not isinstance(raw, (tuple, list)) or len(raw) != len(expected):
        errors.add("replay_raw_p_missing")
    if not errors and isinstance(raw, (tuple, list)):
        values = out[0].values_by_arm
        for c, declared in zip(comparisons, raw, strict=True):
            if c.test != "paired_sign_flip_bca" or c.correction != "holm":
                errors.add("replay_method_mismatch")
            a, b = values.get(c.a, ()), values.get(c.b, ())
            if len(a) != n or len(b) != n:
                errors.add("replay_pair_count")
                continue
            d = tuple(x-y for x, y in zip(a, b, strict=True))
            if not all(math.isfinite(x) for x in d):
                errors.add("replay_nonfinite_difference")
                continue
            try:
                sd = stdev(d)
                if not sd:
                    errors.add("replay_undefined_dz")
                    continue
                dz = mean(d) / sd
                if not math.isfinite(dz) or not _close(c.effect_size, dz):
                    errors.add("replay_dz_mismatch")
                ci = arm == "source_bias_on" or c.ci_low is not None or c.ci_high is not None
                p, method, count, floor, bounds = _replay(d, ci)
                if not _close(declared, p):
                    errors.add("replay_raw_p_mismatch")
                if bounds and (not _close(c.ci_low, bounds[0]) or not _close(c.ci_high, bounds[1])):
                    errors.add("replay_bca_mismatch")
                rows.append(dict(a=c.a, b=c.b, n=n, mean_delta=mean(d), dz=dz, p_raw=p,
                                 method=method, patterns=count, resolution_floor=floor,
                                 at_floor=floor is not None and p == floor, ci95_bca=bounds))
            except (ArithmeticError, ValueError, ConfigurationError):
                errors.add("replay_statistic_undefined")
        if len(rows) == len(expected):
            running = 0.0
            for rank, i in enumerate(sorted(range(len(rows)), key=lambda j: rows[j]["p_raw"])):
                running = max(running, min(1.0, (len(rows)-rank)*rows[i]["p_raw"]))
                rows[i]["p_holm"] = running
                if not _close(comparisons[i].p, running):
                    errors.add("replay_holm_mismatch")
                if (arm == "treatment" and rows[i]["b"] == "capsules_shuffled"
                        and extra.get("decision_rule_passed") is True
                        and (running >= 0.05 or rows[i]["dz"] <= 0)):
                    errors.add("replay_information_control_failed")
    return dict(status="inconsistent" if errors else "consistent", errors=sorted(errors),
                comparisons=rows, inferential_seed=SEED, metric=METRIC)


def exact_sensitivity(bundle: ClaimgateBundle) -> dict[str, Any]:
    """Secondary two-sided enumeration. Never replace the registered Monte Carlo analysis."""
    from codontrace.genesis.statistical_protocol import holm_correction, meet_in_the_middle_sign_flip_p

    if replay_family(bundle)["status"] != "consistent" or len(bundle.seeds) > 32:
        raise ConfigurationError("exact sensitivity requires a consistent HE family with 2 to 32 pairs")
    values = next(o.values_by_arm for o in bundle.outcomes if o.metric == METRIC)
    rows: list[dict[str, Any]] = []
    for c in bundle.comparisons:
        d = tuple(x-y for x, y in zip(values[c.a], values[c.b], strict=True))
        rows.append(dict(a=c.a, b=c.b, p_raw=meet_in_the_middle_sign_flip_p(d)))
    adjusted = holm_correction([r["p_raw"] for r in rows])
    for row, adj in zip(rows, adjusted, strict=True):
        row["p_holm"] = adj
    return dict(analysis="secondary_only", contributes_to_claim=False,
                sign_patterns=1 << len(bundle.seeds), comparisons=rows)
