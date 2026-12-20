"""Online register batch. The independent analytic scorer lives in circuit.py."""

from __future__ import annotations

from fractions import Fraction

from codontrace.experiments.logic_lifetime.circuit import Case, predict, target


def batch(
    train: tuple[Case, ...], width: int, delay: int, program: int, priority: int, goal: str, search: bool
) -> tuple[Fraction, int]:
    """Pay once for storage, then reuse the same retained states for every gate scan."""
    if len(train) != 8 or width not in (1, 2) or delay < 1:
        raise ValueError("invalid batch")
    registers = [(a, b if width == 2 else 0) for a, b, _, _ in train]
    # Ideal latches: an internal hold cycle costs ATP but cannot corrupt a bit.
    for _ in range(delay):
        registers = [(a, b) for a, b in registers]
    late = [(c, d) for _, _, c, d in train]
    labels = [target(case, goal) for case in train]
    positives = sum(labels)
    negatives = len(labels) - positives
    if not positives or not negatives:
        raise ValueError("binary labels required")

    def assess(candidate: int) -> Fraction:
        answers = [predict(candidate, r, c, d) for r, (c, d) in zip(registers, late, strict=True)]
        weighted = sum(
            (negatives if y else positives) for answer, y in zip(answers, labels, strict=True) if answer == y
        )
        return Fraction(weighted, 2 * positives * negatives)

    value = assess(program)
    proposals = [(value, program)]
    if search:
        for i in range(6):
            candidate = program ^ (1 << ((priority + i) % 6))
            proposals.append((assess(candidate), candidate))
    # Stable ties retain the original or the first best proposal.
    return value, max(proposals, key=lambda x: x[0])[1]
