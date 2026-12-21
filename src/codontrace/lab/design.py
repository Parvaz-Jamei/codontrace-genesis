"""Portable, bounded studio designs. No evaluated expressions or script paths."""

from __future__ import annotations

import hashlib
import json
import math
from typing import Any

Data = dict[str, Any]
METRICS = ("population", "runtime", "learning", "resources", "genotypes", "entrants", "exits")
REDUCERS = ("last", "mean", "change", "min", "max", "at_least", "at_most")
LIMITS = {
    "atp": (0.1, 1000),
    "basal": (0, 100),
    "mutation": (0, 1),
    "respawn": (0, 1),
    "share": (0.01, 0.99),
    "cost": (0, 100),
}
DEFAULTS = {"atp": 14, "basal": 1.2, "mutation": 0.05, "respawn": 0.4, "share": 0.25, "cost": 1}


def encode(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, allow_nan=False, ensure_ascii=True, separators=(",", ":"))


def digest(obj: Any) -> str:
    return hashlib.sha256(encode(obj).encode()).hexdigest()


def load(raw: str) -> Data:
    def unique(items: list[tuple[str, Any]]) -> Data:
        result = dict(items)
        if len(result) != len(items):
            raise ValueError("duplicate key")
        return result

    obj = json.loads(raw, object_pairs_hook=unique)
    if type(obj) is not dict:
        raise ValueError("object required")
    return obj


def fields(obj: Any, required: str) -> None:
    if type(obj) is not dict or set(obj) != set(required.split()):
        raise ValueError("Expected fields: " + required)


def integer(value: Any, lo: int, hi: int, key: str) -> int:
    if type(value) is not int or not lo <= value <= hi:
        raise ValueError(f"{key} [{lo}, {hi}]")
    return value


def number(value: Any, lo: float, hi: float, key: str) -> float:
    if type(value) not in (int, float) or not lo <= value <= hi or not math.isfinite(value):
        raise ValueError(f"{key} [{lo}, {hi}]")
    return float(value)


def label(value: Any, n: int) -> str:
    if (
        type(value) is not str
        or not 1 <= len(value.strip()) <= n
        or any(ord(c) < 32 or 0xD800 <= ord(c) <= 0xDFFF for c in value)
    ):
        raise ValueError(f"text [1, {n}]")
    return value.strip()


def validate(raw: Data) -> Data:
    if type(raw) is not dict:
        raise ValueError("object required")
    raw = {"threshold": None, **raw}
    fields(raw, "threshold version question population ticks first_seed repeats metric reducer start arms")
    if raw["version"] != "genesis-lab-1" or raw["metric"] not in METRICS or raw["reducer"] not in REDUCERS:
        raise ValueError("version / metric / reducer")
    threshold = None
    if raw["reducer"] in ("at_least", "at_most"):
        threshold = number(raw["threshold"], 0, 1e9, "threshold")
    elif raw["threshold"] is not None:
        raise ValueError("unexpected threshold")
    ticks = integer(raw["ticks"], 1, 100, "ticks")
    n = integer(raw["population"], 2, 32, "population")
    reps = integer(raw["repeats"], 1, 30, "repeats")
    first = integer(raw["first_seed"], 1, 2**31 - 4096, "first_seed")
    start = integer(raw["start"], 0, ticks, "start")
    if raw["reducer"] == "change" and start == ticks:
        raise ValueError("change needs two observations")
    if type(raw["arms"]) is not list or not 1 <= len(raw["arms"]) <= 8:
        raise ValueError("arms [1, 8]")
    runs = reps * len(raw["arms"])
    if runs > 60 or runs * ticks * n > 24000:
        raise ValueError("budget: runs <= 60, runs × ticks × population <= 24000")
    arms = []
    names: set[str] = set()
    for arm in raw["arms"]:
        fields(arm, "name atp basal mutation respawn share cost events")
        name = label(arm["name"], 48)
        if name.casefold() in names:
            raise ValueError("duplicate name")
        names.add(name.casefold())
        if type(arm["events"]) is not list or len(arm["events"]) > 24:
            raise ValueError("events [0, 24]")
        events = []
        seen: set[tuple[int, int, int]] = set()
        for event in arm["events"]:
            fields(event, "tick x y amount")
            t = integer(event["tick"], 1, ticks, "tick")
            x = integer(event["x"], 0, (6 if n < 8 else n) - 1, "x")
            y = integer(event["y"], 0, 3, "y")
            if (t, x, y) in seen:
                raise ValueError("duplicate placement")
            seen.add((t, x, y))
            events.append(dict(tick=t, x=x, y=y, amount=number(event["amount"], 0, 1000, "amount")))
        arms.append(dict(name=name, events=events, **{k: number(arm[k], lo, hi, k) for k, (lo, hi) in LIMITS.items()}))
    return dict(
        version=raw["version"],
        question=label(raw["question"], 240),
        population=n,
        ticks=ticks,
        first_seed=first,
        repeats=reps,
        metric=raw["metric"],
        reducer=raw["reducer"],
        start=start,
        arms=arms,
        threshold=threshold,
    )


def preview(raw: Data) -> Data:
    plan = validate(raw)
    seeds = [plan["first_seed"] + i * (plan["ticks"] + 1) for i in range(plan["repeats"])]
    controls = plan["arms"][0]
    changes = [[k for k in (*LIMITS, "events") if arm[k] != controls[k]] for arm in plan["arms"][1:]]
    return dict(plan=plan, plan_hash=digest(plan), seeds=seeds, runs=len(seeds) * len(plan["arms"]), changes=changes)
