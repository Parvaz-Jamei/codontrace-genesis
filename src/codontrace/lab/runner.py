"""One engine path for Python clients, CLI and the local studio."""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import replace
from statistics import fmean, stdev

from codontrace.engine import GenesisEngine
from codontrace.genesis.runtime_profiles import GenesisRuntimeProfile
from codontrace.trace import WORLD_EVENT_RESOURCE_PLACED, WORLD_EVENT_RESOURCE_REMOVED, WorldEvent
from codontrace.world import World2D

from .design import Data, digest, encode, preview


def observe(engine: GenesisEngine, ticks: int, measure: Callable[[GenesisEngine], Data]) -> Data:
    """Collect initial and post-generation measurements on any configured engine.

    The caller owns the engine and supplies a read-only, JSON-compatible measurement.
    """
    if type(ticks) is not int or ticks < 1:
        raise ValueError("ticks")
    import copy

    series = [copy.deepcopy(measure(engine))]

    def sample(*, generation_index: int) -> None:
        series.append(copy.deepcopy(measure(engine)))

    engine.generation_boundary_observers.append(sample)
    try:
        result = engine.run_ticks(ticks)
    finally:
        engine.generation_boundary_observers.remove(sample)
    if len(series) != ticks + 1:
        raise RuntimeError("missing observations")
    return dict(
        series=series,
        spec_hash=engine.spec.digest(),
        run_hash=result.digest(),
        source_hash=result.manifest.source_digest,
        world_hash=engine.world_digest(),
        inputs=[r.to_dict() for r in engine.exogenous_inputs],
    )


def build(plan: Data, arm: Data, seed: int) -> GenesisEngine:
    spec = GenesisRuntimeProfile.life_loop_world(seed=seed, tick_count=plan["ticks"], population=plan["population"])
    cfg = spec.population_configs
    if cfg is None:
        raise RuntimeError("missing ecology")
    cfg = replace(
        cfg,
        mutation=replace(cfg.mutation, bit_flip_rate=arm["mutation"]),
        reproduction=replace(cfg.reproduction, parent_atp_cost=arm["cost"], offspring_atp_fraction=arm["share"]),
        metabolism=replace(cfg.metabolism, basal_runtime_atp_cost=arm["basal"]),
        runtime_resource_policy=replace(cfg.runtime_resource_policy, respawn_rate=arm["respawn"]),
    )
    spec = replace(
        spec,
        population_configs=cfg,
        initial_runtime_atp=arm["atp"],
        mutation_config=cfg.mutation,
        reproduction_config=cfg.reproduction,
    )

    def inputs(*, generation_index: int, world_view: World2D) -> list[WorldEvent]:
        events: list[WorldEvent] = []
        for event in arm["events"]:
            if event["tick"] != generation_index + 1:
                continue
            pos = (event["x"], event["y"])
            amount = event["amount"]
            events.append(
                WorldEvent(
                    schema_version=1,
                    step=generation_index,
                    sequence=len(events),
                    event_type=WORLD_EVENT_RESOURCE_PLACED if amount else WORLD_EVENT_RESOURCE_REMOVED,
                    position=pos,
                    source="lab",
                    reason="planned_resource_override",
                    amount=amount,
                    before={"resource": world_view.resource_amount(pos)},
                    after={"resource": amount},
                )
            )
        return events

    return GenesisEngine.from_spec(spec, generation_input_provider=inputs if arm["events"] else None)


def trial(plan: Data, arm: Data, seed: int) -> Data:
    engine = build(plan, arm, seed)
    previous: set[str] | None = None

    def measure(e: GenesisEngine) -> Data:
        nonlocal previous
        pop = e.runner.population
        members = pop.organisms
        ids = {o.id for o in members}
        old = previous if previous is not None else ids
        previous = ids
        return dict(
            tick=pop.generation,
            population=len(members),
            runtime=math.fsum(o.atp_state.runtime.current_atp for o in members),
            learning=math.fsum(o.atp_state.learning.current_atp for o in members if o.atp_state.learning is not None),
            resources=math.fsum(e.runner.world.resources.values()),
            genotypes=len({o.genome.to_compact() for o in members}),
            entrants=len(ids - old),
            exits=len(old - ids),
        )

    data = observe(engine, plan["ticks"], measure)
    values = [row[plan["metric"]] for row in data["series"][plan["start"] :]]
    reducer = plan["reducer"]
    score = reduce_observations(values, reducer, plan["threshold"])
    if not math.isfinite(score) or sum(len(batch["events"]) for batch in data["inputs"]) != len(arm["events"]):
        raise RuntimeError("incomplete trial")
    return dict(**data, arm=arm["name"], seed=seed, score=score)


def reduce_observations(values: list[float], reducer: str, threshold: float | None) -> float:
    if threshold is not None:
        return fmean(int(v >= threshold if reducer == "at_least" else v <= threshold) for v in values)
    return {
        "last": values[-1],
        "change": values[-1] - values[0],
        "min": min(values),
        "max": max(values),
        "mean": fmean(values),
    }[reducer]


def summarize(values: list[float]) -> Data:
    return dict(
        n=len(values), mean=fmean(values), mcse=stdev(values) / math.sqrt(len(values)) if len(values) > 1 else None
    )


def execute(raw: Data, progress: Callable[[int, int], None] | None = None) -> Data:
    report = preview(raw)
    plan = report["plan"]
    rows = []
    for seed in report["seeds"]:
        for arm in plan["arms"]:
            rows.append(trial(plan, arm, seed))
            if progress is not None:
                progress(len(rows), report["runs"])
    if len({r["source_hash"] for r in rows}) != 1:
        raise RuntimeError("source changed during study")
    summary = []
    baseline = [r["score"] for r in rows if r["arm"] == plan["arms"][0]["name"]]
    for i, arm in enumerate(plan["arms"]):
        group = [r for r in rows if r["arm"] == arm["name"]]
        values = [r["score"] for r in group]
        paired = [a - b for a, b in zip(values, baseline, strict=True)]
        curve = [fmean(r["series"][t][plan["metric"]] for r in group) for t in range(plan["ticks"] + 1)]
        summary.append(
            dict(
                name=arm["name"],
                score=summarize(values),
                curve=curve,
                difference=dict(**summarize(paired), values=paired) if i else None,
            )
        )
    report.update(rows=rows, summary=summary, unit="seed", scope="exploratory", backend="GenesisEngine.life_loop_world")
    return dict(report, report_hash=digest(report))


def replay(report: Data) -> Data:
    copy = dict(report)
    if copy.pop("report_hash", None) != digest(copy):
        raise ValueError("report hash mismatch")
    repeated = execute(report["plan"])
    if encode(repeated) != encode(report):
        raise ValueError("replay mismatch")
    return repeated
