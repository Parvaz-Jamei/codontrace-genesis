"""Preserve experimental-unit identity before projecting rows to positional vectors."""

import math
from collections.abc import Mapping
from statistics import mean, stdev
from typing import Any

from codontrace.errors import ConfigurationError


def campaign_seeds(data: Mapping[str, Any]) -> tuple[int, ...]:
    raw = data.get("seeds")
    if not isinstance(raw, (tuple, list)) or not raw or any(type(v) is not int for v in raw):
        raise ConfigurationError("campaign.seeds must be a non-empty sequence of integers")
    seeds = tuple(raw)
    if len(set(seeds)) != len(seeds):
        raise ConfigurationError("duplicate campaign seed")
    rows = data.get("seed_records")
    if not isinstance(rows, (list, tuple)) or len(rows) != len(seeds):
        raise ConfigurationError("expected one campaign row per declared seed")
    # Old anonymous fixture rows are positional. Never mix them with labelled rows.
    labelled = any(isinstance(row, Mapping) and "seed" in row for row in rows)
    for expected, row in zip(seeds, rows, strict=True):
        if not isinstance(row, Mapping):
            raise ConfigurationError("invalid campaign row")
        if labelled and (type(row.get("seed")) is not int or row["seed"] != expected):
            raise ConfigurationError("campaign seed order mismatch")
        for arm, record in row.items():
            if not isinstance(record, Mapping):
                continue
            if "seed" in record and (type(record["seed"]) is not int or record["seed"] != expected):
                raise ConfigurationError("arm seed mismatch")
            if "arm" in record and record["arm"] != arm:
                raise ConfigurationError("arm identity mismatch")
    return seeds


def measurement(value: Any) -> float:
    """Reject booleans and strings before a float conversion loses their type."""
    if type(value) not in (int, float):
        raise ConfigurationError("campaign measurement must be numeric")
    try:
        result = float(value)
    except OverflowError as exc:
        raise ConfigurationError("campaign measurement must be finite") from exc
    if not math.isfinite(result):
        raise ConfigurationError("campaign measurement must be finite")
    return result


def summary_errors(data: Mapping[str, Any]) -> list[str]:
    """Cross-check redundant campaign fields before adapters discard them."""
    schema = data.get("schema_version")
    if schema not in ("hard_experiment_01_v7", "hard_experiment_02_v1") or data.get("assay_failed"):
        return []
    field = "terminal_mean_fitness" if schema == "hard_experiment_01_v7" else "receiver_mean_terminal_runtime_atp"
    errors: set[str] = set()
    rows = data["seed_records"]
    n = len(rows)
    for c in data.get("paired_contrasts") or ():
        if not isinstance(c, Mapping):
            errors.add("replay_invalid_contrast")
            continue
        paired = c.get("paired_result") or {}
        if not isinstance(paired, Mapping):
            errors.add("replay_invalid_contrast")
            continue
        for key, block, expected in (
            ("n", c, n),
            ("n_pairs", c, n),
            ("sample_count", paired, n),
            ("dropped_pairs", c, 0),
        ):
            if key in block and (type(block[key]) is not int or block[key] != expected):
                errors.add("replay_pair_count")
        try:
            a, b = c["treatment_arm"], c["baseline_arm"]
            deltas = [measurement(row[a][field]) - measurement(row[b][field]) for row in rows]
            if not all(math.isfinite(x) for x in deltas):
                raise ConfigurationError("nonfinite paired difference")
            if n > 1:
                for key, fn in (("mean_delta", mean), ("sd_delta", stdev)):
                    if key in c and not math.isclose(measurement(c[key]), fn(deltas), rel_tol=1e-9, abs_tol=1e-10):
                        errors.add("replay_" + key + "_mismatch")
            for key, other in (("dz", "effect_size"), ("ci_low", "ci_low"), ("ci_high", "ci_high")):
                if (
                    paired.get(other) is not None
                    and c.get(key) is not None
                    and not math.isclose(measurement(c[key]), measurement(paired[other]), rel_tol=1e-9, abs_tol=1e-10)
                ):
                    errors.add("replay_nested_summary_mismatch")
        except (KeyError, TypeError, ArithmeticError, ConfigurationError):
            errors.add("replay_invalid_contrast")
    return sorted(errors)
