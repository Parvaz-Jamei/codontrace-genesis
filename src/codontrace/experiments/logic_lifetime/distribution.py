"""Deterministic selection-mutation comparator. Never a Genesis ecology run."""

from __future__ import annotations

import math
from typing import Any

from codontrace.experiments.logic_lifetime.circuit import Case, decode, improve, score
from codontrace.experiments.logic_lifetime.protocol import LEARNING, PRICING, UNIT, Plan, fees, split
from codontrace.experiments.logic_lifetime.study import freeze
from codontrace.genesis.canonical import canonical_digest

CODES = tuple(f"{i:09b}" for i in range(512))
NEIGHBORS = tuple(tuple(i ^ (1 << j) for j in range(9)) for i in range(512))


def step(freq: list[float], fitness: list[float], mutation: float) -> list[float]:
    """Offspring either copy their parent's code or flip exactly one uniform bit."""
    if (
        len(freq) != 512
        or len(fitness) != 512
        or not 0 <= mutation <= 1
        or not math.isclose(math.fsum(freq), 1, rel_tol=0, abs_tol=1e-12)
    ):
        raise ValueError("invalid frequency vector or mutation probability")
    if any(not math.isfinite(x) or x < 0 for x in freq + fitness):
        raise ValueError("invalid mass or fitness")
    weights = [x * y for x, y in zip(freq, fitness, strict=True)]
    z = math.fsum(weights)
    if not math.isfinite(z) or z <= 0:
        raise ValueError("zero or invalid total weight")
    p = [w / z for w in weights]
    updated = [
        (1 - mutation) * p[i] + mutation * math.fsum(p[j] for j in neighbors) / 9
        for i, neighbors in enumerate(NEIGHBORS)
    ]
    # Correct only numerical drift, never a missing state.
    total = math.fsum(updated)
    if abs(total - 1) > 1e-12:
        raise ArithmeticError("probability mass lost")
    return [v / total for v in updated]


def lifetime(code: str, plan: Plan, train: tuple[Case, ...], mode: str) -> float:
    """Learning shapes parental selection weights only. Return no acquired genome."""
    width, program, priority = decode(code)
    values = []
    for tick in range(plan.ticks):
        goal = plan.goal(tick)
        values.append(float(score(program, width, goal, train)))
        if mode != "fixed":
            proposal = improve(program, width, priority, goal, train)
            if mode == "learn":
                program = proposal
    return math.fsum(values) / plan.ticks


def simulate(plan: Plan, generations: int = 24, mutation_permille: int = 50) -> dict[str, Any]:
    if plan.panel != "mixed" or plan.schedule == "switch":
        raise ValueError("distribution model uses the mixed protocol and a constant goal")
    if (
        type(generations) is not int
        or not 1 <= generations <= 128
        or type(mutation_permille) is not int
        or not 0 <= mutation_permille <= 1000
    ):
        raise ValueError("invalid distribution horizon or mutation")
    # Standardized initial distribution excludes both exact two-bit solutions.
    start = [float(g[0] == "0" or int(g[1:7], 2) not in (40, 41)) for g in CODES]
    initial = [x / sum(start) for x in start]
    blocks = []
    for seed in plan.seeds:
        train, test = split(seed)
        held = [float(score(p, w, plan.goal(0), test)) for w, p, _ in map(decode, CODES)]
        common = [float(score(p, w, plan.goal(0))) for w, p, _ in map(decode, CODES)]
        worlds = {}
        for mode in LEARNING:
            performance = [lifetime(g, plan, train, mode) for g in CODES]
            for price in PRICING:
                freq = initial.copy()
                cost = [sum(fees(plan, w, price, mode).values()) / UNIT for w in (1, 2)]
                fitness = [(1 + v) / (1 + cost[int(g[0])]) for v, g in zip(performance, CODES, strict=True)]
                history = []
                for generation in range(generations + 1):
                    history.append(
                        dict(
                            generation=generation,
                            wide=math.fsum(freq[256:]),
                            innate_full=math.fsum(x * y for x, y in zip(freq, common, strict=True)),
                            innate_test=math.fsum(x * y for x, y in zip(freq, held, strict=True)),
                            perfect_mass=math.fsum(x for x, y in zip(freq, common, strict=True) if y == 1),
                        )
                    )
                    if generation < generations:
                        freq = step(freq, fitness, mutation_permille / 1000)
                worlds[price + "_" + mode] = dict(history=history, final_frequencies=freq)
        blocks.append(dict(seed=seed, worlds=worlds))
    data = dict(
        schema="logic_distribution_v1",
        backend="deterministic_frequency_model",
        claim_ceiling="runtime_observation",
        plan=freeze(plan),
        generations=generations,
        mutation_permille=mutation_permille,
        blocks=blocks,
    )
    return {**data, "digest": canonical_digest(data)}
