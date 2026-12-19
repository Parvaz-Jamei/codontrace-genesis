"""Picklable worker functions for the crash-safe runner tests.

A spawned process pool imports the module that defines each worker when it
unpickles the function. These workers therefore live apart from the test
module, which imports pytest, so the child process never loads the test
runner or its dependencies.
"""

from __future__ import annotations

import time
from typing import Any

from codontrace.campaigns.jr5_v2_runners import E1_RUN_SCHEMA, _seal


def staggered_runner(job: dict[str, Any]) -> dict[str, Any]:
    seed = int(job["seed"])
    if seed == 1:
        return _seal(
            {
                "schema": E1_RUN_SCHEMA,
                "kind": "e1",
                "cell_key": job["cell_key"],
                "seed": seed,
                "horizon": job["horizon"],
                "value": 1.0,
            }
        )
    if seed == 2:
        time.sleep(0.35)
        raise RuntimeError("injected worker failure on seed 2")
    # Slow sibling that must be terminated fail-fast rather than awaited for 30s.
    time.sleep(30.0)
    return _seal(
        {
            "schema": E1_RUN_SCHEMA,
            "kind": "e1",
            "cell_key": job["cell_key"],
            "seed": seed,
            "horizon": job["horizon"],
            "value": 3.0,
        }
    )


def fast_runner(job: dict[str, Any]) -> dict[str, Any]:
    return _seal(
        {
            "schema": E1_RUN_SCHEMA,
            "kind": "e1",
            "cell_key": job["cell_key"],
            "seed": int(job["seed"]),
            "horizon": int(job["horizon"]),
            "value": float(job["seed"]),
        }
    )
