"""Preserve experimental-unit identity before projecting rows to positional vectors."""
from collections.abc import Mapping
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
