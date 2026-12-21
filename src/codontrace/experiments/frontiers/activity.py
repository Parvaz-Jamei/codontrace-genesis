"""Finite-window semantic activity in a growing register program grammar."""

from __future__ import annotations

from collections import Counter
from functools import lru_cache
from typing import Any

from codontrace.rng import RNGManager

MASK = (1 << 64) - 1
INPUTS = tuple(sum(((row >> i) & 1) << row for row in range(64)) for i in range(6))
Tape = tuple[int, ...]
MODES = ("novelty", "target", "drift", "frozen")
TARGET = INPUTS[0] ^ INPUTS[1] ^ INPUTS[2] ^ INPUTS[3] ^ INPUTS[4] ^ INPUTS[5]


@lru_cache(maxsize=32768)
def behavior(tape: Tape) -> int:
    y = INPUTS[0]
    for token in tape:
        if not 0 <= token < 24:
            raise ValueError("unknown gate/input")
        x = INPUTS[token % 6]
        y = (y & x, y | x, y ^ x, MASK ^ (y & x))[token // 6]
    return y


def mutate(tape: Tape, event: int, index: int, token: int) -> Tape:
    i = index % (len(tape) + 1)
    if event < 30:
        return tape[:i] + (token,) + tape[i:]
    if not tape or event >= 80:
        return tape
    j = index % len(tape)
    if event < 50:
        return tape[:j] + tape[j + 1 :]
    return tape[:j] + (token,) + tape[j + 1 :]


def support(mask: int) -> int:
    return sum(any(((mask >> j) ^ (mask >> (j ^ (1 << i)))) & 1 for j in range(64)) for i in range(6))


def persistence(prior: tuple[int, int, int], child: int, g: int) -> tuple[int, int, int]:
    # Age can extend only along a direct, semantically unchanged chain.
    return (child, prior[1], prior[2] + 1) if child == prior[0] else (child, g, 1)


def run(seed: int, mode: str, generations: int, size: int) -> dict[str, Any]:
    if mode not in MODES or not 1 <= generations <= 512 or not 2 <= size <= 128:
        raise ValueError("invalid activity study")
    rng = RNGManager(seed=seed, namespace="activity.v1")
    pop: list[Tape] = [(rng.randrange(24),) for _ in range(size)]
    init = [list(t) for t in pop]
    ages = [(behavior(t), 0, 1) for t in pop]
    first = {entry[0]: 0 for entry in ages}
    persistent: set[int] = set()
    archive: Counter[int] = Counter()
    genotypes = set(pop)
    history = []
    for g in range(generations + 1):
        masks = [a[0] for a in ages]
        counts = Counter(masks)
        new = []
        for m, start, age in ages:
            if m not in first:
                first[m] = g
                new.append(m)
            if age >= 3 and first[m] == start and start > 0:
                persistent.add(m)
        genotypes.update(pop)
        history.append(
            dict(
                g=g,
                distinct=len(counts),
                unique_total=len(first),
                genotypes=len(genotypes),
                new=len(new),
                sustained=len(persistent),
                max_inputs=max(map(support, counts)),
                mean_length=sum(map(len, pop)) / size,
                best_parity=max(64 - (m ^ TARGET).bit_count() for m in masks),
                effective=size**2 / sum(v * v for v in counts.values()),
            )
        )
        if g == generations:
            break

        def rank(i: int) -> int:
            if mode == "novelty":
                return archive[masks[i]] + counts[masks[i]]
            return (masks[i] ^ TARGET).bit_count()

        offspring = []
        links = []
        for _ in range(size):
            group = [rng.randrange(size) for _ in range(3)]
            parent = group[0] if mode in ("drift", "frozen") else min(group, key=rank)
            # Fixed draws per child preserve paired mutation proposals across arms.
            event = rng.randrange(100)
            token = rng.randrange(24)
            index = rng.randrange(2**30)
            child = pop[parent] if mode == "frozen" else mutate(pop[parent], event, index, token)
            offspring.append(child)
            links.append(persistence(ages[parent], behavior(child), g + 1))
        archive.update(masks)
        pop = offspring
        ages = links
    eligible = sum(0 < g <= generations - 2 for g in first.values())
    return dict(
        seed=seed,
        mode=mode,
        initial=init,
        history=history,
        eligible=eligible,
        persistent_masks=sorted(f"{m:016x}" for m in persistent),
        retention=len(persistent) / eligible if eligible else None,
        final_programs=[list(t) for t in pop],
        open_endedness_established=False,
    )
