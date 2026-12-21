"""Shared one-bit primitives. No engine or experiment-runner dependency."""

from __future__ import annotations

import json
from itertools import product
from typing import Any

from codontrace.experiments import delayed_xor as reference

PAIRS = tuple(product((0, 1), repeat=2))
# Units per lane. Each founder processes all four lanes in one atomic debit.
UNITS = {"WRITE": 2, "HOLD": 1, "READ": 2}


def encode(data: Any) -> str:
    return json.dumps(data, sort_keys=True, allow_nan=False, separators=(",", ":"))


def read_outputs(code: str, memory: list[int]) -> dict[str, list[int]]:
    outputs = {}
    for mode in reference.MODES:
        states = memory.copy()
        if mode == "erase":
            states = [0] * len(states)
        elif mode == "invert":
            states = [1 - s for s in states]
        elif mode == "sham":
            states = [int(str(s)) for s in states]
        outputs[mode] = [int(code[4 + 2 * s + b]) for s, (_, b) in zip(states, PAIRS, strict=True)]
    return outputs
