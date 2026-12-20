"""Correlation matrix lookup. A query contains no label, identity or target circuit."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

from codontrace.experiments.lineage_recall.protocol import Plan
from codontrace.experiments.logic_lifetime.circuit import CASES, predict
from codontrace.rng import RNGManager

Key = tuple[int, ...]
Matrix = tuple[Key, ...]
SIZE = 16
COUNT = 8


@dataclass(frozen=True)
class Deck:
    keys: tuple[Key, ...]
    labels: tuple[int, ...]
    shuffled: tuple[int, ...]
    partial: tuple[Key, ...]
    lures: tuple[Key, ...]
    novel: tuple[Key, ...]


def deck(plan: Plan, seed: int, epoch: int) -> Deck:
    rng = RNGManager(seed=seed, namespace=f"lr.deck.{epoch}")
    keys: list[Key] = []
    while len(keys) < COUNT * 2:
        key = tuple(2 * rng.randrange(2) - 1 for _ in range(SIZE))
        if key not in keys:
            keys.append(key)
    labels = list(range(4)) * 2
    rng.shuffle(labels)
    shuffled = labels.copy()
    RNGManager(seed=seed, namespace=f"lr.permute.{epoch}").shuffle(shuffled)

    def degrade(key: Key, order: list[int]) -> Key:
        copy = list(key)
        for i in order[: plan.masked]:
            copy[i] = 0
        for i in order[plan.masked : plan.masked + plan.flipped]:
            copy[i] *= -1
        return tuple(copy)

    partial = []
    lures = []
    novel = []
    for i, key in enumerate(keys[:COUNT]):
        order = list(range(SIZE))
        rng.shuffle(order)
        partial.append(degrade(key, order))
        novel.append(degrade(keys[COUNT + i], order))
        near = key
        while near in keys:
            pool = list(range(SIZE))
            rng.shuffle(pool)
            indices = pool[:3]
            near = tuple(-v if j in indices else v for j, v in enumerate(key))
        lures.append(degrade(near, order))
    return Deck(tuple(keys[:COUNT]), tuple(labels), tuple(shuffled), tuple(partial), tuple(lures), tuple(novel))


def bind(keys: tuple[Key, ...], labels: tuple[int, ...], width: int) -> Matrix:
    if width not in (8, 16) or len(keys) != COUNT or sorted(labels) != [0, 0, 1, 1, 2, 2, 3, 3]:
        raise ValueError("invalid associations")
    if any(len(x) != SIZE or set(x) - {-1, 1} for x in keys):
        raise ValueError("invalid key")
    # Superpose the two examples of each class. No raw exemplars are retained.
    return tuple(
        tuple(sum(k[i] for k, label in zip(keys, labels, strict=True) if label == c) for i in range(width))
        for c in range(4)
    )


def retrieve(weights: Matrix, cue: Key) -> int | None:
    if len(cue) != SIZE or set(cue) - {-1, 0, 1}:
        raise ValueError("invalid cue")
    visible = cue[: len(weights[0])]
    scores = [sum(x * y for x, y in zip(row, visible, strict=True)) for row in weights]
    maximum = max(scores)
    # Strictly more than half of the visible count, with a unique maximizer.
    if scores.count(maximum) != 1 or 2 * maximum <= sum(x != 0 for x in visible):
        return None
    return scores.index(maximum)


@lru_cache(maxsize=32)
def logic_hits(label: int, answer: int | None) -> int:
    if answer is None:
        return 0
    # The recalled label selects the final gate of a two-XOR circuit.
    return sum(predict(40 + answer, (a, b), c, d) == predict(40 + label, (a, b), c, d) for a, b, c, d in CASES)


def probe(weights: Matrix, items: Deck) -> dict[str, int]:
    result = {}
    for name, cues in (
        ("clean", items.keys),
        ("partial", items.partial),
        ("lure", items.lures),
        ("novel", items.novel),
    ):
        outputs = [retrieve(weights, key) for key in cues]
        result[name + "_answered"] = sum(v is not None for v in outputs)
        if name in ("clean", "partial"):
            pairs = list(zip(items.labels, outputs, strict=True))
            result[name + "_hits"] = sum(a == b for a, b in pairs)
            if name == "partial":
                result["logic_hits"] = sum(logic_hits(a, b) for a, b in pairs)
    return result
