"""Evolve truth tables using a restricted grammar and evaluate unseen syntax."""

from __future__ import annotations

from functools import lru_cache
from itertools import product
from typing import Any

from codontrace.experiments.logic_lifetime.circuit import gate
from codontrace.rng import RNGManager

# Each token occurs exactly once in each training position.
TRAIN = ((0, 1), (1, 2), (2, 3), (3, 0))
SWAP = tuple((b, a) for a, b in TRAIN)
UNSEEN = tuple(pair for pair in product(range(4), repeat=2) if pair not in TRAIN + SWAP)
TRIPLE = tuple(product(range(4), repeat=3))
TESTS = {"train": TRAIN, "swapped": SWAP, "other_pairs": UNSEEN, "triples": TRIPLE}


def decode(word: int) -> tuple[int, ...]:
    if type(word) is not int or not 0 <= word < 65536:
        raise ValueError("invalid policy")
    return tuple((word >> (4 * i)) & 15 for i in range(4))


def evaluate(code: tuple[int, ...], ops: tuple[int, ...], bits: tuple[int, ...]) -> int:
    if len(bits) != len(ops) + 1:
        raise ValueError("wrong arity")
    value = bits[0]
    for op, x in zip(ops, bits[1:], strict=True):
        value = (code[op] >> (2 * value + x)) & 1
    return value


def oracle(ops: tuple[int, ...], bits: tuple[int, ...]) -> int:
    y = bits[0]
    for op, x in zip(ops, bits[1:], strict=True):
        y = gate(op, y, x)
    return y


@lru_cache(maxsize=512)
def truth(ops: tuple[int, ...]) -> int:
    return sum(oracle(ops, bits) << i for i, bits in enumerate(product((0, 1), repeat=len(ops) + 1)))


@lru_cache(maxsize=256)
def pair(a: int, b: int) -> int:
    return sum(evaluate((a, b), (0, 1), bits) << i for i, bits in enumerate(product((0, 1), repeat=3)))


def train_vector(word: int) -> int:
    code = decode(word)
    return sum(pair(code[a], code[b]) << (8 * i) for i, (a, b) in enumerate(TRAIN))


TARGET = sum(truth(ops) << (8 * i) for i, ops in enumerate(TRAIN))


def metrics(word: int, ops_set: tuple[tuple[int, ...], ...]) -> dict[str, Any]:
    code = decode(word)
    errors = total = perfect = 0
    for ops in ops_set:
        mask = sum(evaluate(code, ops, bits) << i for i, bits in enumerate(product((0, 1), repeat=len(ops) + 1)))
        diff = (mask ^ truth(ops)).bit_count()
        perfect += int(diff == 0)
        errors += diff
        total += 2 ** (1 + len(ops))
    return dict(
        correct=total - errors, rows=total, accuracy=1 - errors / total, perfect_programs=perfect, programs=len(ops_set)
    )


def exhaustive() -> dict[str, Any]:
    hist = [0] * 33
    solutions = []
    for word in range(65536):
        errors = (TARGET ^ train_vector(word)).bit_count()
        hist[errors] += 1
        if not errors:
            solutions.append(dict(word=word, tables=list(decode(word)), transfer=metrics(word, TRIPLE)))
    return dict(error_histogram=hist, solutions=solutions)


def objective(seed: int, mode: str) -> int:
    if mode not in ("selection", "neutral", "shuffled"):
        raise ValueError("unknown mode")
    if mode != "shuffled":
        return TARGET
    rng = RNGManager(seed=seed, namespace="composition.labels.v1")
    out = 0
    for i, ops in enumerate(TRAIN):
        labels = [truth(ops) >> j & 1 for j in range(8)]
        rng.shuffle(labels)
        out |= sum(x << (8 * i + j) for j, x in enumerate(labels))
    return out


def evolve(seed: int, mode: str, generations: int, size: int, *, blocks: int = 15) -> dict[str, Any]:
    if not 1 <= generations <= 512 or not 2 <= size <= 128:
        raise ValueError("invalid search budget")
    rng = RNGManager(seed=seed, namespace="composition.search.v1")
    target = objective(seed, mode)
    if type(blocks) is not int or not 1 <= blocks <= 15:
        raise ValueError("invalid training blocks")
    mask = sum(255 << (8 * i) for i in range(4) if blocks & (1 << i))
    pop = [rng.randrange(65536) for _ in range(size)]
    start = pop.copy()
    curve = []
    for g in range(generations + 1):
        losses = [((target ^ train_vector(w)) & mask).bit_count() for w in pop]
        # Uniform first slot in the neutral arm, without best-of-run selection.
        chosen = 0 if mode == "neutral" else losses.index(min(losses))
        champion = pop[chosen]
        curve.append(losses[chosen])
        if g == generations:
            break
        new = []
        for i in range(size):
            group = [rng.randrange(size) for _ in range(3)]
            flip = 1 << rng.randrange(16)
            parent = group[0] if mode == "neutral" else min(group, key=losses.__getitem__)
            new.append(champion if i == 0 and mode != "neutral" else pop[parent] ^ flip)
        pop = new
    # Test outcomes are unavailable during evolution.
    return dict(
        mode=mode,
        seed=seed,
        initial=start,
        word=champion,
        tables=list(decode(champion)),
        curve=curve,
        training_objective=target,
        first_fit=curve.index(0) if 0 in curve else None,
        scores={k: metrics(champion, v) for k, v in TESTS.items()},
    )
