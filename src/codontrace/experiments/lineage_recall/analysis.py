"""Finite-horizon ancestry and recognition diagnostics. No engine dependency."""

from __future__ import annotations

from collections import Counter
from fractions import Fraction
from statistics import mean
from typing import Any

from codontrace.experiments.lineage_recall.memory import COUNT
from codontrace.experiments.lineage_recall.protocol import Plan


def require(condition: bool, field: str) -> None:
    if not condition:
        raise ValueError(f"lineage recall audit: {field}")


def ratio(num: int, den: int) -> float | None:
    return num / den if den else None


def census(founders: dict[str, str], timeline: list[dict[str, Any]], ticks: int) -> dict[str, Any]:
    require(bool(founders) and 0 < len(timeline) <= ticks, "invalid census horizon")
    live = set(founders)
    root = {u: u for u in live}
    depth = dict.fromkeys(live, 0)
    born = dict.fromkeys(live, 0)
    lost: dict[str, int] = {}
    first = None
    path: list[dict[str, Any]] = []
    for t, row in enumerate(timeline, 1):
        after = set(row["after"])
        parents = row["births"]
        require(bool(live) and t == row["tick"] + 1 and set(parents) == after - live, "birth inventory")
        for u, p in parents.items():
            require(p in live and u not in depth, "parent or reused ID")
            root[u] = root[p]
            depth[u] = depth[p] + 1
            born[u] = t
        for u in live - after:
            lost[u] = t
        live = after
        families = Counter(root[u] for u in live)
        deep = sum(depth[u] >= 2 for u in live)
        if deep and first is None:
            first = t
        path.append(
            dict(
                time=t,
                n=len(live),
                founders_alive=len(live & founders.keys()),
                represented_founders=len(families),
                effective_founders=ratio(len(live) ** 2, sum(x * x for x in families.values())),
                deepest=max((depth[u] for u in live), default=None),
                deep_count=deep,
            )
        )
    require(not live or len(timeline) == ticks, "truncated nonempty world")
    children = born.keys() - founders.keys()
    eligible = [u for u in children if born[u] + 3 <= ticks]
    survived = sum(lost.get(u, ticks + 1) > born[u] + 3 for u in eligible)
    # Right-censored surviving families contribute the entire scheduled horizon.
    family_time = sum(r["represented_founders"] for r in path)
    return dict(
        path=path,
        births=len(children),
        peak_depth=max(depth.values()),
        first_grandchild=first,
        final_depth=path[-1]["deepest"],
        final_grandchildren_or_deeper=path[-1]["deep_count"],
        deep_occupancy=sum(r["deep_count"] > 0 for r in path) / ticks,
        final_population=len(live),
        extinction_time=None if live else len(path),
        restricted_lifetime=len(path),
        right_censored=bool(live),
        mean_founder_lineage_lifetime=(len(founders) + sum(r["represented_founders"] for r in path[:-1]))
        / len(founders),
        family_occupancy=family_time / (ticks * len(founders)),
        eligible_three_tick=len(eligible),
        survived_three_tick=survived,
        child_survival_three=ratio(survived, len(eligible)),
    )


def summarize(plan: Plan, ecology: str, mode: str, world: dict[str, Any]) -> dict[str, Any]:
    rows = world["timeline"]
    ancestry = census(world["founders"], rows, plan.ticks)
    counts: Counter[str] = Counter()
    offered = consumed = removed = 0.0
    planned = completed = fees = prize = 0
    before = world["founders"]
    depth = dict.fromkeys(before, 0)
    by_depth: dict[str, Counter[str]] = {name: Counter() for name in ("founder", "child", "deeper")}

    def group(uid: str) -> Counter[str]:
        return by_depth[("founder", "child", "deeper")[min(2, depth[uid])]]

    active: set[str] = set()
    for t, row in enumerate(rows):
        f = row["food"]
        require(f["previous"] - f["removed"] + f["offered"] == f["available"], "resource replacement")
        if ecology != "native":
            require(f["available"] - f["ending"] == f["credited"], "food to ATP mismatch")
        offered += f["offered"]
        consumed += f["credited"]
        removed += f["removed"]
        if t % 3 == 0:
            active = set(before) if mode != "off" else set()
            planned += len(active)
            for u in active:
                group(u)["planned"] += 1
        require(set(row["events"]) == active, "memory cohort")
        units = 0
        for uid, e in row["events"].items():
            if e["status"] != "paid":
                require(e["status"] == ("lost" if uid not in before else "unfunded"), "failure reason")
                active.remove(uid)
                continue
            width = 8 * (1 + int(before[uid][0]))
            require(e["width"] == width, "capacity")
            units += (2, 1, 3)[t % 3] * (width // 8)
            if t % 3 == 2:
                stats = e["scores"]
                for key in ("partial", "clean"):
                    require(0 <= stats[key + "_hits"] <= stats[key + "_answered"] <= COUNT, "recall count")
                require(
                    stats["partial_hits"] * 16 <= stats["logic_hits"] <= stats["partial_answered"] * 16, "logic count"
                )
                require(0 <= stats["novel_answered"] <= COUNT and 0 <= stats["lure_answered"] <= COUNT, "false alarm")
                counts.update(stats)
                group(uid).update(stats)
                group(uid)["completed"] += 1
                completed += 1
        require(units == row["cost_units"], "incorrect memory fee")
        require(row["granted"] == (plan.prize if row["recipient"] is not None else 0), "incorrect prize")
        fees += units
        prize += row["granted"]
        for child, parent in row["births"].items():
            depth[child] = depth[parent] + 1
        before = row["after"]
    totals = {k: Fraction(v) for k, v in world["totals"].items()}
    require(
        totals["clearing"] == 0
        and totals["sources_in"] == totals["agents"] + totals["sinks_out"] + totals["reservoir"],
        "ATP balance",
    )
    n = COUNT * completed
    depth_results = {
        name: dict(
            planned=c["planned"],
            completed=c["completed"],
            partial_accuracy=ratio(c["partial_hits"], COUNT * c["completed"]),
            planned_recall=ratio(c["partial_hits"], COUNT * c["planned"]),
            lure_false_alarm=ratio(c["lure_answered"], COUNT * c["completed"]),
        )
        for name, c in by_depth.items()
    }
    return dict(
        **ancestry,
        by_depth=depth_results,
        external_food_offered=offered if ecology != "native" else None,
        food_removed=removed,
        food_credited=consumed,
        memory_fees=fees / 64,
        external_prizes=prize,
        planned=planned,
        completed=completed,
        counts=dict(counts),
        clean_accuracy=ratio(counts["clean_hits"], n),
        partial_accuracy=ratio(counts["partial_hits"], n),
        planned_recall=ratio(counts["partial_hits"], COUNT * planned),
        coverage=ratio(counts["partial_answered"], n),
        precision_answered=ratio(counts["partial_hits"], counts["partial_answered"]),
        lure_false_alarm=ratio(counts["lure_answered"], n),
        novel_false_alarm=ratio(counts["novel_answered"], n),
        logic_accuracy=ratio(counts["logic_hits"], 16 * n),
        partial_excess=ratio(4 * counts["partial_hits"] - counts["partial_answered"], 4 * n),
    )


def contrasts(summary: dict[str, Any]) -> dict[str, float | None]:
    def depth(key: str) -> float:
        return float(summary[key]["deep_occupancy"])

    row: dict[str, float | None] = {}
    for mode in ("bound", "permuted", "off"):
        s = depth("steady_" + mode)
        row[mode + "_steady_minus_native"] = s - depth("native_" + mode)
        row[mode + "_steady_minus_withdraw"] = s - depth("withdraw_" + mode)
        row[mode + "_pulse_minus_steady"] = mean(depth(f"pulse{i}_{mode}") for i in range(3)) - s
    for name in ("native", "steady", "withdraw", "pulse0", "pulse1", "pulse2"):
        a, b = [summary[name + "_" + m]["planned_recall"] for m in ("bound", "permuted")]
        row[name + "_binding_gap"] = a - b if a is not None and b is not None else None
        row[name + "_binding_depth"] = depth(name + "_bound") - depth(name + "_permuted")
    return row
