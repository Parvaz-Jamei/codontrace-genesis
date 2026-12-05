"""JR5 PREREG v2 (draft): E2 exclusion path for whole-host extinction, and the migration-on record check.

v2 only. The v1 verdict (``jr5_verdict``) is unchanged: it still needs a
finite terminal uniparental frequency in [0, 1] for every run of the full
grid. Under v2 (PREREG_V2.md section 4, gap 8, and section 9, OD-V2-2,
approved by the owner on 2026-12-05) a seed whose whole host population dies before the horizon H
has no terminal frequency; it is an exclusion counted toward the cap of the
v1 E1 rule (``gate_e1.exclusion_cap_fraction`` = 0.2 of the cell), and above
the cap the cell is an instrument failure (``on_exceed_exclusion_cap``).
Every cell reports its extinction count, and every E2 contrast reports the
paired difference on the seeds that survived in both arms together with a
sensitivity pair that scores every extinct seed 0 and then 1. A directional
E2 result counts only when the survivor pairs and both scorings agree
(``v2_e2_decision``); the 20% cap applies to each cell and to the pairs each
contrast drops.

The migration-on check compares a run record's migration block with the v2
constants (``jr5_prereg_v2_constants.json``, ``migration_on``).
"""

from __future__ import annotations

import json
import math
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
from typing import Any

from codontrace.errors import ConfigurationError

V2_CONSTANTS_RELPATH = "docs/prereg/jr5/jr5_prereg_v2_constants.json"
STATUS_OK = "ok"
STATUS_INSTRUMENT_FAIL = "instrument_fail"


@dataclass(frozen=True)
class V2E2Run:
    """One E2 run of a v2 cell: a terminal frequency, or extinct before H with its generation."""

    seed: int
    terminal_uniparental_frequency: float | None
    extinction_generation: int | None = None

    def __post_init__(self) -> None:
        if isinstance(self.seed, bool) or not isinstance(self.seed, int):
            raise ConfigurationError("seed must be an integer.")
        freq, gen = self.terminal_uniparental_frequency, self.extinction_generation
        if (freq is None) == (gen is None):
            raise ConfigurationError(f"seed {self.seed}: exactly one of terminal frequency and extinction generation.")
        if freq is not None and (
            isinstance(freq, bool)
            or not isinstance(freq, (int, float))
            or not math.isfinite(float(freq))
            or not 0.0 <= float(freq) <= 1.0
        ):
            raise ConfigurationError(f"seed {self.seed}: terminal frequency must be finite and in [0, 1].")
        if gen is not None and (isinstance(gen, bool) or not isinstance(gen, int) or gen < 1):
            raise ConfigurationError(f"seed {self.seed}: extinction generation must be a positive integer.")

    @property
    def extinct(self) -> bool:
        return self.extinction_generation is not None


@dataclass(frozen=True)
class V2E2Cell:
    status: str
    seeds: tuple[int, ...]
    kept: dict[int, float]
    extinct_seeds: tuple[int, ...]
    cap: int


def exclusion_cap(n_runs: int, cap_fraction: float) -> int:
    """Largest number of exclusions allowed in a cell of ``n_runs``: floor(n * fraction), exactly (8 of 40)."""

    if isinstance(n_runs, bool) or not isinstance(n_runs, int) or n_runs < 1:
        raise ConfigurationError("a cell needs at least one run.")
    if not 0.0 <= cap_fraction < 1.0:
        raise ConfigurationError("the exclusion cap fraction must lie in [0, 1).")
    return math.floor(Fraction(str(cap_fraction)) * n_runs)


def v2_e2_cell(runs: Sequence[V2E2Run], *, horizon: int, cap_fraction: float) -> V2E2Cell:
    """Apply the v2 extinction exclusion to one E2 cell.

    Extinct seeds (census 0 at a generation <= H) are excluded and counted;
    more than the cap of them makes the cell an instrument failure. Seeds
    must be unique, and an extinction generation above H is refused.
    """

    seeds = tuple(r.seed for r in runs)
    if len(set(seeds)) != len(seeds):
        raise ConfigurationError("seeds must be unique within a cell.")
    for r in runs:
        if r.extinction_generation is not None and r.extinction_generation > horizon:
            raise ConfigurationError(f"seed {r.seed}: extinction after H is not an extinction before H.")
    cap = exclusion_cap(len(runs), cap_fraction)
    extinct = tuple(r.seed for r in runs if r.extinct)
    kept = {
        r.seed: float(r.terminal_uniparental_frequency) for r in runs if r.terminal_uniparental_frequency is not None
    }
    status = STATUS_INSTRUMENT_FAIL if len(extinct) > cap else STATUS_OK
    return V2E2Cell(status=status, seeds=seeds, kept=kept, extinct_seeds=extinct, cap=cap)


def v2_e2_contrast(treatment: V2E2Cell, control: V2E2Cell) -> dict[str, Any]:
    """Paired E2 contrast (treatment minus control) on the v2 exclusion path.

    ``paired``: per-seed differences on the seeds that survived in both
    cells. ``sensitivity``: per-seed differences on every seed of the cells
    with each extinct seed scored 0 (``extinct_as_0``) and then 1
    (``extinct_as_1``). Both cells must hold the same seeds. The status is
    an instrument failure when either cell is one.
    """

    if set(treatment.seeds) != set(control.seeds):
        raise ConfigurationError("a paired contrast needs the same seeds in both cells.")
    status = STATUS_INSTRUMENT_FAIL if STATUS_INSTRUMENT_FAIL in (treatment.status, control.status) else STATUS_OK
    both = sorted(treatment.kept.keys() & control.kept.keys())
    paired = {s: treatment.kept[s] - control.kept[s] for s in both}
    sensitivity: dict[str, dict[int, float]] = {}
    for label, score in (("extinct_as_0", 0.0), ("extinct_as_1", 1.0)):
        sensitivity[label] = {
            s: treatment.kept.get(s, score) - control.kept.get(s, score) for s in sorted(treatment.seeds)
        }
    return {
        "status": status,
        "paired": paired,
        "pairs_dropped": sorted(set(treatment.seeds) - set(both)),
        "extinct": {"treatment": list(treatment.extinct_seeds), "control": list(control.extinct_seeds)},
        "sensitivity": sensitivity,
    }


# ----------------------------------------------------------------- decision
OUTCOME_DIRECTIONAL = "directional"
OUTCOME_NOT_SIGNIFICANT = "not_significant"
OUTCOME_INCONCLUSIVE = "inconclusive"
OUTCOME_INSTRUMENT_FAIL = "instrument_fail"
ANALYSES = ("paired", "extinct_as_0", "extinct_as_1")


def v2_e2_decision(
    contrast: Mapping[str, Any],
    call: Callable[[Mapping[int, float]], int],
    *,
    cap_fraction: float,
) -> dict[str, Any]:
    """Turn one v2 E2 contrast into its outcome (PREREG_V2.md section 4, gap 8, decision rule).

    ``call`` is the registered E2 test of PREREG.md (applied unchanged): it
    maps per-seed differences to -1 or +1 when it rejects in that direction
    and to 0 when it does not. The rule:

    - instrument failure when either cell is one, or when the pairs dropped
      by the contrast (the union of the extinct seeds of both cells) exceed
      the cap floor(cap_fraction x seeds), the same 20% cap as each cell;
    - a directional result, in either direction, only when the survivor-pair
      analysis and both scorings (every extinct seed 0, then 1) reject in
      the same direction;
    - not significant when none of the three rejects;
    - inconclusive otherwise (the analyses disagree, so the result depends
      on what the extinct seeds would have shown).
    """

    seeds = contrast["sensitivity"]["extinct_as_0"].keys()
    cap = exclusion_cap(len(seeds), cap_fraction)
    dropped = len(contrast["pairs_dropped"])
    calls = {
        "paired": call(contrast["paired"]),
        "extinct_as_0": call(contrast["sensitivity"]["extinct_as_0"]),
        "extinct_as_1": call(contrast["sensitivity"]["extinct_as_1"]),
    }
    for name, value in calls.items():
        if value not in (-1, 0, 1) or isinstance(value, bool):
            raise ConfigurationError(f"the E2 test must return -1, 0 or +1 ({name} gave {value!r}).")
    if contrast["status"] == STATUS_INSTRUMENT_FAIL or dropped > cap:
        outcome, direction = OUTCOME_INSTRUMENT_FAIL, 0
    elif len(set(calls.values())) == 1 and calls["paired"] != 0:
        outcome, direction = OUTCOME_DIRECTIONAL, calls["paired"]
    elif set(calls.values()) == {0}:
        outcome, direction = OUTCOME_NOT_SIGNIFICANT, 0
    else:
        outcome, direction = OUTCOME_INCONCLUSIVE, 0
    return {
        "outcome": outcome,
        "direction": direction,
        "calls": calls,
        "pairs_dropped": dropped,
        "contrast_cap": cap,
    }


def e5_extinction_contrast(self_cell: V2E2Cell, outcross_cell: V2E2Cell) -> dict[str, Any]:
    """E5 report next to E2: share extinct by H, obligate self minus obligate outcross (reported only)."""

    if set(self_cell.seeds) != set(outcross_cell.seeds):
        raise ConfigurationError("the E5 contrast pairs the same seeds.")
    n = len(self_cell.seeds)
    share_self = len(self_cell.extinct_seeds) / n
    share_out = len(outcross_cell.extinct_seeds) / n
    return {"share_extinct_self": share_self, "share_extinct_outcross": share_out, "difference": share_self - share_out}


def load_v2_constants(root: str | Path) -> dict[str, Any]:
    """The v2 constants file from a repository checkout (refused when absent)."""

    path = Path(root) / V2_CONSTANTS_RELPATH
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ConfigurationError(f"{V2_CONSTANTS_RELPATH} is not readable under {root}.") from exc
    if not isinstance(data, dict):
        raise ConfigurationError(f"{V2_CONSTANTS_RELPATH} must hold an object.")
    return data


def check_migration_record(record: Mapping[str, Any], constants: Mapping[str, Any]) -> None:
    """Adapter check for a migration-on run record: its migration block equals the v2 constants block.

    The record must carry ``migration`` with exactly the registered keys and
    values (side, migrants per generation, source, timing, extinct
    populations) and an ``immigrants_total`` equal to M times the number of
    generations with a positive census after the census step.
    """

    block = constants.get("migration_on")
    if not isinstance(block, Mapping):
        raise ConfigurationError("the v2 constants have no migration_on block.")
    expected = {k: block[k] for k in ("side", "migrants_per_generation", "source", "timing", "into_extinct")}
    got = record.get("migration")
    if not isinstance(got, Mapping) or dict(got) != expected:
        raise ConfigurationError(f"migration-on record does not match the v2 constants: {got!r} != {expected!r}.")
    total, alive = record.get("immigrants_total"), record.get("generations_with_census")
    for name, value in (("immigrants_total", total), ("generations_with_census", alive)):
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise ConfigurationError(f"migration-on record needs a non-negative integer {name}.")
    assert isinstance(total, int) and isinstance(alive, int)
    if total != int(expected["migrants_per_generation"]) * alive:
        raise ConfigurationError("migration-on record: immigrants_total is not M per generation with a census.")
