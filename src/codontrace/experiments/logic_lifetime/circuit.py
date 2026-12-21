"""Finite two-stage circuits. Only the scorer and teacher see the goal."""

from __future__ import annotations

from fractions import Fraction
from functools import lru_cache
from itertools import product

Case = tuple[int, int, int, int]
CASES: tuple[Case, ...] = tuple((a, b, c, d) for a, b, c, d in product(range(2), repeat=4))
GATES = ("AND", "OR", "XOR", "NAND")
GOALS = ("and", "or")


def decode(genome: str) -> tuple[int, int, int]:
    if not isinstance(genome, str) or len(genome) != 9 or set(genome) - {"0", "1"}:
        raise ValueError("nine binary symbols required")
    return 1 + int(genome[0]), int(genome[1:7], 2), int(genome[7:], 2)


def gate(op: int, x: int, y: int) -> int:
    return (x & y, x | y, x ^ y, 1 - (x & y))[op]


def predict(program: int, memory: tuple[int, int], c: int, d: int) -> int:
    """The late inputs arrive after writing the first two bits."""
    u = gate(program >> 4, memory[0], c)
    v = gate((program >> 2) & 3, memory[1], d)
    return gate(program & 3, u, v)


def target(case: Case, goal: str) -> int:
    a, b, c, d = case
    if goal not in GOALS:
        raise ValueError("unknown goal")
    return ((a ^ c) & (b ^ d)) if goal == "and" else ((a ^ c) | (b ^ d))


@lru_cache(maxsize=8192)
def score(program: int, width: int, goal: str, cases: tuple[Case, ...] = CASES) -> Fraction:
    """Equal class weighting, exact arithmetic. No cache-dependent model costs."""
    if type(width) is not int or width not in (1, 2) or type(program) is not int or not 0 <= program < 64:
        raise ValueError("invalid circuit")
    if len(set(cases)) != len(cases) or any(row not in CASES for row in cases):
        raise ValueError("invalid or repeated input")
    counts = [0, 0]
    hits = [0, 0]
    for case in cases:
        a, b, c, d = case
        prediction = predict(program, (a, b if width == 2 else 0), c, d)
        label = target(case, goal)
        counts[label] += 1
        hits[label] += int(prediction == label)
    if 0 in counts:
        raise ValueError("both classes required")
    return (Fraction(hits[0], counts[0]) + Fraction(hits[1], counts[1])) / 2


def improve(program: int, width: int, priority: int, goal: str, train: tuple[Case, ...]) -> int:
    """One strict improvement after scanning all six single-locus neighbours."""
    best = program
    value = score(program, width, goal, train)
    for i in range(6):
        candidate = program ^ (1 << ((priority + i) % 6))
        quality = score(candidate, width, goal, train)
        if quality > value:
            best, value = candidate, quality
    return best


def landscape() -> dict[str, dict[str, dict[str, int | str]]]:
    result: dict[str, dict[str, dict[str, int | str]]] = {}
    for goal in GOALS:
        by_width: dict[str, dict[str, int | str]] = {}
        for width in (1, 2):
            values = [score(p, width, goal) for p in range(64)]
            by_width[str(width)] = dict(best=str(max(values)), perfect=values.count(Fraction(1)), programs=len(values))
        result[goal] = by_width
    return result
