"""Finite conditional null for a fixed deck. No organism or reward feedback."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterator
from itertools import permutations
from typing import Any

from codontrace.experiments.lineage_recall.memory import COUNT, Deck, bind, deck, probe, retrieve
from codontrace.experiments.lineage_recall.protocol import Plan
from codontrace.genesis.canonical import canonical_digest


def pairings(rest: tuple[int, ...]) -> Iterator[tuple[tuple[int, int], ...]]:
    """Each unlabelled partition of eight exemplars into four pairs once."""
    if not rest:
        yield ()
        return
    for i in range(1, len(rest)):
        for later in pairings(rest[1:i] + rest[i + 1 :]):
            yield ((rest[0], rest[i]), *later)


def diagnostic(items: Deck, width: int) -> dict[str, Any]:
    observed = probe(bind(items.keys, items.labels, width), items)
    frequencies: Counter[int] = Counter()
    responses = 0
    for partition in pairings(tuple(range(COUNT))):
        assignments = [0] * COUNT
        for label, (i, j) in enumerate(partition):
            assignments[i] = assignments[j] = label
        matrix = bind(items.keys, tuple(assignments), width)
        # Permuting the rows commutes with the tie-abstaining lookup.
        predictions = [retrieve(matrix, q) for q in items.partial]
        known = [(i, answer) for i, answer in enumerate(predictions) if answer is not None]
        for perm in permutations(range(4)):
            frequencies[sum(perm[p] == items.labels[i] for i, p in known)] += 1
            responses += len(known)
    total = sum(frequencies.values())
    hits = sum(n * freq for n, freq in frequencies.items())
    if total != 2520 or 4 * hits != responses:
        raise ArithmeticError("balanced-label null failed")
    return dict(
        observed=observed,
        assignments=total,
        partial_hit_histogram={str(i): frequencies[i] for i in range(COUNT + 1)},
        null_accuracy=hits / (COUNT * total),
        excess=observed["partial_hits"] / COUNT - hits / (COUNT * total),
        indistinguishable_lures=sum(a[:width] == b[:width] for a, b in zip(items.partial, items.lures, strict=True)),
        visible_symbols=sum(x != 0 for cue in items.partial for x in cue[:width]),
    )


def diagnose(plan: Plan) -> dict[str, Any]:
    rows = []
    for seed in plan.seeds:
        for epoch in range(plan.ticks // 3):
            items = deck(plan, seed, epoch)
            for width in (8, 16):
                rows.append(dict(seed=seed, epoch=epoch, width=width, **diagnostic(items, width)))
    result = dict(
        schema="recall_deck_null_v1",
        seeds=list(plan.seeds),
        epochs=plan.ticks // 3,
        masked=plan.masked,
        flipped=plan.flipped,
        includes_unreached_epochs=True,
        inference="diagnostic_only",
        rows=rows,
    )
    return {**result, "digest": canonical_digest(result)}
