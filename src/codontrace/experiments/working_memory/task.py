"""Pure two-symbol recall task. The read function never sees the message."""

from __future__ import annotations

from itertools import product

MESSAGES = ((0, 0), (0, 1), (1, 0), (1, 1))
QUERIES = MESSAGES
MODES = ("intact", "drop_left", "drop_right", "erase", "sham")
State = tuple[int, int]


def validate(code: str, width: int) -> None:
    if type(width) is not int or width not in (1, 2):
        raise ValueError("width must be 1 or 2")
    if not isinstance(code, str) or len(code) != 9 or set(code) - {"0", "1"}:
        raise ValueError("expected nine binary symbols")


def write(code: str, message: State, width: int) -> State:
    validate(code, width)
    a, b = message
    return int(code[a]), int(code[b]) if width == 2 else 0


def hold(code: str, state: State, width: int, flips: State = (0, 0)) -> State:
    validate(code, width)
    left, right = state
    return int(code[2 + left]) ^ flips[0], (int(code[2 + right]) ^ flips[1]) if width == 2 else 0


def read(code: str, state: State, index: int, mask: int) -> int:
    # Locus 8 sets right-channel polarity. Neither input bit is available here.
    selected = state[index]
    return int(code[4 + 2 * selected + mask]) ^ (index * int(code[8]))


def evaluate(code: str, states: tuple[State, ...]) -> dict[str, int]:
    """Counterfactual probes of a frozen state, scored out of 16."""
    if len(states) != len(MESSAGES):
        raise ValueError("expected one state per message")
    scores = dict.fromkeys(MODES, 0)
    for message, state in zip(MESSAGES, states, strict=True):
        probes = (state, (0, state[1]), (state[0], 0), (0, 0), (state[0], state[1]))
        for mode, probe in zip(MODES, probes, strict=True):
            for index, mask in QUERIES:
                response = read(code, probe, index, mask)
                scores[mode] += int(response == (message[index] ^ mask))
    return scores


def trait(code: str, width: int, delay: int) -> int:
    if type(delay) is not int or not 1 <= delay <= 128:
        raise ValueError("invalid delay")
    states = tuple(write(code, m, width) for m in MESSAGES)
    for _ in range(delay):
        states = tuple(hold(code, s, width) for s in states)
    return evaluate(code, states)["intact"]


def classical_bound() -> int:
    """All 16 binary encoders and 256 decoders, including mask-dependent ones."""
    best = 0
    for enc in product(range(2), repeat=4):
        for dec in product(range(2), repeat=8):
            hits = sum(dec[4 * enc[k] + 2 * i + b] == (m[i] ^ b) for k, m in enumerate(MESSAGES) for i, b in QUERIES)
            best = max(best, hits)
    return best


def rank_check(delay: int) -> dict[str, int]:
    """Count strict rank reversals over unordered pairs of nine-bit genomes."""
    joint: dict[tuple[int, int], int] = {}
    for i in range(512):
        code = f"{i:09b}"
        item = (trait(code, 1, delay), trait(code, 2, delay))
        joint[item] = joint.get(item, 0) + 1
    reversals = sum(n * m for (a, b), n in joint.items() for (c, d), m in joint.items() if a < c and b > d)
    return dict(unordered_pairs=512 * 511 // 2, strict_reversals=reversals)
