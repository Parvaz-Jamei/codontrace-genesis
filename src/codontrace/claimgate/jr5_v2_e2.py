"""JR5 PREREG v2 (draft): E2 rule for whole-host extinction, and the migration-on record check.

v2 only. The v1 verdict (``jr5_verdict``) is unchanged: it still needs a
finite terminal uniparental frequency in [0, 1] for every run of the full
grid. Under v2 (PREREG_V2.md section 4, gap 8, and section 9, OD-V2-2) a seed
whose whole host population dies before the horizon H has no terminal
frequency; it is an exclusion counted toward the 20% cap of the cell
(``gate_e1.exclusion_cap_fraction``), and above the cap the cell is an
instrument failure. A frozen-replay seed whose copassaged source died out
before H is a structural exclusion of the frozen-replay cell
(``replay_source_extinct_at``), counted toward the same cap; the last pool is
never held fixed.

Each contrast pairs both cells on the same seeds, so every seed falls in one
observed stratum: S11 (kept in both), S01 (missing in the treatment cell
only), S10 (missing in the control cell only), S00 (missing in both).

- Primary analysis: the registered E2 test on the S11 differences.
- Bounds: over S11, S01 and S10, every missing terminal frequency is set to an
  end of [0, 1]; ``bound_low`` scores missing treatment seeds 0 and missing
  control seeds 1, ``bound_high`` the reverse. S00 enters neither bound.
- Decision (``v2_e2_decision``): directional only when all three reject in
  the same direction; not significant when none rejects; inconclusive
  otherwise. Caps: each cell, and the union S01, S10 and S00 per contrast, at
  most floor(0.2 x seeds); above either the contrast is an instrument failure.
- Holm (``v2_e2_holm``): each contrast enters with p = the largest of its three
  two-sided p-values (a claim that needs all three to reject).
- Reported, never decisional: stratum sizes with the exact two-sided McNemar
  test of S01 against S10 (``extinction_discordance``), the same-score pair of
  the 2026-12-05 draft (``report_same_score``), a tipping-point grid
  (``tipping_point_grid``), the last census of every extinct run, and E5.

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
from typing import Any, TypeGuard

from codontrace.errors import ConfigurationError

V2_CONSTANTS_RELPATH = "docs/prereg/jr5/jr5_prereg_v2_constants.json"
STATUS_OK = "ok"
STATUS_INSTRUMENT_FAIL = "instrument_fail"


def _is_int(value: object) -> TypeGuard[int]:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_unit(value: object) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(float(value))
        and 0.0 <= float(value) <= 1.0
    )


@dataclass(frozen=True)
class V2E2Run:
    """One E2 run of a v2 cell: a terminal frequency, extinct before H, or a frozen replay without its source.

    Exactly one of ``terminal_uniparental_frequency``, ``extinction_generation``
    and ``replay_source_extinct_at`` is set. An extinct run also carries its
    last census with a positive count (generation, size, uniparental
    frequency), reported only; a run that is not extinct carries none.
    """

    seed: int
    terminal_uniparental_frequency: float | None
    extinction_generation: int | None = None
    last_census_generation: int | None = None
    last_census_size: int | None = None
    last_census_frequency: float | None = None
    replay_source_extinct_at: int | None = None

    def __post_init__(self) -> None:
        if not _is_int(self.seed):
            raise ConfigurationError("seed must be an integer.")
        freq, gen, src = self.terminal_uniparental_frequency, self.extinction_generation, self.replay_source_extinct_at
        if sum(x is not None for x in (freq, gen, src)) != 1:
            raise ConfigurationError(
                f"seed {self.seed}: exactly one of terminal frequency, extinction generation and replay source "
                "extinction."
            )
        if freq is not None and not _is_unit(freq):
            raise ConfigurationError(f"seed {self.seed}: terminal frequency must be finite and in [0, 1].")
        if gen is not None and (not _is_int(gen) or gen < 1):
            raise ConfigurationError(f"seed {self.seed}: extinction generation must be a positive integer.")
        if src is not None and (not _is_int(src) or src < 1):
            raise ConfigurationError(f"seed {self.seed}: replay source extinction must be a positive generation.")
        census = (self.last_census_generation, self.last_census_size, self.last_census_frequency)
        if gen is None:
            if any(x is not None for x in census):
                raise ConfigurationError(f"seed {self.seed}: last-census fields belong to an extinct run only.")
            return
        lg, size, lf = census
        if not _is_int(lg) or lg < 0 or lg >= gen:
            raise ConfigurationError(
                f"seed {self.seed}: last census generation must lie in [0, extinction generation)."
            )
        if not _is_int(size) or size < 1:
            raise ConfigurationError(f"seed {self.seed}: last census size must be a positive integer.")
        if not _is_unit(lf):
            raise ConfigurationError(f"seed {self.seed}: last census frequency must be finite and in [0, 1].")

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
    replay_excluded_seeds: tuple[int, ...] = ()


def exclusion_cap(n_runs: int, cap_fraction: float) -> int:
    """Largest number of exclusions allowed in a cell of ``n_runs``: floor(n * fraction), exactly (8 of 40)."""

    if isinstance(n_runs, bool) or not isinstance(n_runs, int) or n_runs < 1:
        raise ConfigurationError("a cell needs at least one run.")
    if not 0.0 <= cap_fraction < 1.0:
        raise ConfigurationError("the exclusion cap fraction must lie in [0, 1).")
    return math.floor(Fraction(str(cap_fraction)) * n_runs)


def v2_e2_cell(runs: Sequence[V2E2Run], *, horizon: int, cap_fraction: float) -> V2E2Cell:
    """Apply the v2 exclusions to one E2 cell.

    Extinct seeds (census 0 at a generation <= H) and frozen-replay seeds whose
    source died out before H are excluded and counted together; more than the
    cap of them makes the cell an instrument failure. Seeds must be unique,
    and a generation above H is refused.
    """

    seeds = tuple(r.seed for r in runs)
    if len(set(seeds)) != len(seeds):
        raise ConfigurationError("seeds must be unique within a cell.")
    for r in runs:
        if r.extinction_generation is not None and r.extinction_generation > horizon:
            raise ConfigurationError(f"seed {r.seed}: extinction after H is not an extinction before H.")
        if r.replay_source_extinct_at is not None and r.replay_source_extinct_at > horizon:
            raise ConfigurationError(f"seed {r.seed}: a replay source extinct after H is not an exclusion.")
    cap = exclusion_cap(len(runs), cap_fraction)
    extinct = tuple(r.seed for r in runs if r.extinct)
    replay = tuple(r.seed for r in runs if r.replay_source_extinct_at is not None)
    kept = {
        r.seed: float(r.terminal_uniparental_frequency) for r in runs if r.terminal_uniparental_frequency is not None
    }
    status = STATUS_INSTRUMENT_FAIL if len(extinct) + len(replay) > cap else STATUS_OK
    return V2E2Cell(status=status, seeds=seeds, kept=kept, extinct_seeds=extinct, cap=cap, replay_excluded_seeds=replay)


BOUND_SCORES: dict[str, tuple[float, float]] = {"bound_low": (0.0, 1.0), "bound_high": (1.0, 0.0)}


def _completed(
    treatment: Mapping[int, float], control: Mapping[int, float], seeds: Sequence[int], v_t: float, v_c: float
) -> dict[int, float]:
    return {s: treatment.get(s, v_t) - control.get(s, v_c) for s in seeds}


def v2_e2_contrast(treatment: V2E2Cell, control: V2E2Cell) -> dict[str, Any]:
    """Paired E2 contrast (treatment minus control) on the v2 extinction path.

    ``strata``: S11, S01, S10, S00 as sorted seed lists. ``paired``: the S11
    differences. ``bounds``: ``bound_low`` (missing treatment 0, missing
    control 1) and ``bound_high`` (the reverse) over S11, S01 and S10.
    ``report_same_score``: every missing seed scored 0 in both cells, then 1,
    over every seed (reported only). Both cells must hold the same seeds; the
    status is an instrument failure when either cell is one.
    """

    if set(treatment.seeds) != set(control.seeds):
        raise ConfigurationError("a paired contrast needs the same seeds in both cells.")
    status = STATUS_INSTRUMENT_FAIL if STATUS_INSTRUMENT_FAIL in (treatment.status, control.status) else STATUS_OK
    seeds = sorted(treatment.seeds)
    t_ok, c_ok = treatment.kept.keys(), control.kept.keys()
    strata = {
        "s11": [s for s in seeds if s in t_ok and s in c_ok],
        "s01": [s for s in seeds if s not in t_ok and s in c_ok],
        "s10": [s for s in seeds if s in t_ok and s not in c_ok],
        "s00": [s for s in seeds if s not in t_ok and s not in c_ok],
    }
    paired = {s: treatment.kept[s] - control.kept[s] for s in strata["s11"]}
    informative = sorted([*strata["s11"], *strata["s01"], *strata["s10"]])
    bounds = {
        name: _completed(treatment.kept, control.kept, informative, v_t, v_c)
        for name, (v_t, v_c) in BOUND_SCORES.items()
    }
    same = {
        label: _completed(treatment.kept, control.kept, seeds, score, score)
        for label, score in (("extinct_as_0", 0.0), ("extinct_as_1", 1.0))
    }
    return {
        "status": status,
        "seeds": seeds,
        "strata": strata,
        "paired": paired,
        "bounds": bounds,
        "pairs_dropped": sorted([*strata["s01"], *strata["s10"], *strata["s00"]]),
        "extinct": {"treatment": list(treatment.extinct_seeds), "control": list(control.extinct_seeds)},
        "replay_excluded": {
            "treatment": list(treatment.replay_excluded_seeds),
            "control": list(control.replay_excluded_seeds),
        },
        "values": {"treatment": dict(treatment.kept), "control": dict(control.kept)},
        "report_same_score": same,
    }


# ----------------------------------------------------------------- decision
OUTCOME_DIRECTIONAL = "directional"
OUTCOME_NOT_SIGNIFICANT = "not_significant"
OUTCOME_INCONCLUSIVE = "inconclusive"
OUTCOME_INSTRUMENT_FAIL = "instrument_fail"
ANALYSES = ("paired", "bound_low", "bound_high")


def _analyses(contrast: Mapping[str, Any]) -> dict[str, Mapping[int, float]]:
    return {
        "paired": contrast["paired"],
        "bound_low": contrast["bounds"]["bound_low"],
        "bound_high": contrast["bounds"]["bound_high"],
    }


def _contrast_cap(contrast: Mapping[str, Any], cap_fraction: float) -> tuple[int, int]:
    """(cap, dropped): the cap from the full seed count (all four strata), and the S01 + S10 + S00 count."""

    strata = contrast["strata"]
    n = sum(len(strata[k]) for k in ("s11", "s01", "s10", "s00"))
    return exclusion_cap(n, cap_fraction), len(contrast["pairs_dropped"])


def _check_calls(calls: Mapping[str, object]) -> None:
    for name, value in calls.items():
        if value not in (-1, 0, 1) or isinstance(value, bool):
            raise ConfigurationError(f"the E2 test must return -1, 0 or +1 ({name} gave {value!r}).")


def _combine(calls: Mapping[str, int]) -> tuple[str, int]:
    if len(set(calls.values())) == 1 and calls["paired"] != 0:
        return OUTCOME_DIRECTIONAL, calls["paired"]
    if set(calls.values()) == {0}:
        return OUTCOME_NOT_SIGNIFICANT, 0
    return OUTCOME_INCONCLUSIVE, 0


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

    - instrument failure when either cell is one, or when S01, S10 and S00
      together exceed floor(cap_fraction x seeds), the cap computed from the
      full seed count;
    - a directional result, in either direction, only when the primary
      analysis (S11), ``bound_low`` and ``bound_high`` reject in the same
      direction;
    - not significant when none of the three rejects;
    - inconclusive otherwise (the result depends on what the missing seeds
      would have shown).
    """

    cap, dropped = _contrast_cap(contrast, cap_fraction)
    calls = {name: call(diffs) for name, diffs in _analyses(contrast).items()}
    _check_calls(calls)
    if contrast["status"] == STATUS_INSTRUMENT_FAIL or dropped > cap:
        outcome, direction = OUTCOME_INSTRUMENT_FAIL, 0
    else:
        outcome, direction = _combine(calls)
    return {
        "outcome": outcome,
        "direction": direction,
        "calls": calls,
        "pairs_dropped": dropped,
        "contrast_cap": cap,
    }


def v2_e2_iut_p(contrast: Mapping[str, Any], p_fn: Callable[[Mapping[int, float]], float]) -> float:
    """The intersection-union p-value of a contrast: the largest two-sided p of its three analyses."""

    values = [float(p_fn(diffs)) for diffs in _analyses(contrast).values()]
    for v in values:
        if not math.isfinite(v) or not 0.0 <= v <= 1.0:
            raise ConfigurationError("a p-value must be finite and in [0, 1].")
    return max(values)


def v2_e2_holm(
    contrasts: Mapping[str, Mapping[str, Any]],
    *,
    p_fn: Callable[[Mapping[int, float]], float],
    call_at_level: Callable[[Mapping[int, float], float, float], int],
    family_alpha: float,
    levels: Sequence[float],
    cap_fraction: float,
) -> dict[str, Any]:
    """Holm step-down over the E2 contrasts, ordered by the intersection-union p.

    At step k (0-based, m contrasts) each of the three analyses of the contrast
    is called with ``call_at_level(diffs, family_alpha / (m - k), levels[k])``
    (the registered t and BCa agreement at that step). The step-down stops at
    the first contrast that is not directional; every later contrast is not
    significant. A contrast over a cap, or with a failed cell, is an
    instrument failure, and the family status is then an instrument failure.
    """

    names = sorted(contrasts)
    if len(levels) < len(names):
        raise ConfigurationError("one BCa level is needed for every Holm step.")
    out: dict[str, Any] = {}
    live: list[str] = []
    for name in names:
        cap, dropped = _contrast_cap(contrasts[name], cap_fraction)
        if contrasts[name]["status"] == STATUS_INSTRUMENT_FAIL or dropped > cap:
            out[name] = {"outcome": OUTCOME_INSTRUMENT_FAIL, "direction": 0, "step": None}
        else:
            live.append(name)
    p = {name: v2_e2_iut_p(contrasts[name], p_fn) for name in live}
    order = sorted(live, key=lambda n: (p[n], n))
    m = len(names)
    rejecting = True
    for step, name in enumerate(order):
        if not rejecting:
            out[name] = {"outcome": OUTCOME_NOT_SIGNIFICANT, "direction": 0, "step": step, "iut_p": p[name]}
            continue
        alpha = family_alpha / (m - step)
        calls = {a: call_at_level(diffs, alpha, float(levels[step])) for a, diffs in _analyses(contrasts[name]).items()}
        _check_calls(calls)
        outcome, direction = _combine(calls)
        out[name] = {
            "outcome": outcome,
            "direction": direction,
            "step": step,
            "iut_p": p[name],
            "alpha": alpha,
            "calls": calls,
        }
        if outcome != OUTCOME_DIRECTIONAL:
            rejecting = False
    family = STATUS_INSTRUMENT_FAIL if len(live) != len(names) else STATUS_OK
    return {"family_status": family, "order": order, "contrasts": out}


# ----------------------------------------------------------------- reports


def registered_calls(
    bootstrap: Mapping[str, Any],
) -> tuple[Callable[[Mapping[int, float]], float], Callable[[Mapping[int, float], float, float], int]]:
    """The registered E2 test of PREREG.md as the two callables the v2 rule takes.

    ``p_fn``: the two-sided paired t p-value of the per-seed differences.
    ``call_at_level(diffs, alpha, level)``: -1 or +1 only when the paired t
    test rejects at ``alpha`` and the paired BCa interval at ``level`` (the
    registered resamples and bootstrap seed) excludes 0 on the same side;
    otherwise 0. Both are the v1 verdict's own implementations, unchanged.
    """

    from codontrace.claimgate.jr5_verdict import _call, _Paired

    seed, resamples = int(bootstrap["seed"]), int(bootstrap["resamples"])

    def paired(diffs: Mapping[int, float]) -> _Paired:
        if len(diffs) < 2:
            raise ConfigurationError("a paired test needs at least two seeds.")
        return _Paired(tuple(float(diffs[s]) for s in sorted(diffs)), seed, resamples)

    def p_fn(diffs: Mapping[int, float]) -> float:
        return paired(diffs).p_two_sided()

    def call_at_level(diffs: Mapping[int, float], alpha: float, level: float) -> int:
        c = paired(diffs)
        return _call(c.p_two_sided() < alpha, c.estimate, c.bca(level)).direction

    return p_fn, call_at_level


def extinction_discordance(contrast: Mapping[str, Any]) -> dict[str, Any]:
    """Report: |S01|, |S10| and the exact two-sided McNemar p of S01 against S10 (binomial, 1/2)."""

    n01, n10 = len(contrast["strata"]["s01"]), len(contrast["strata"]["s10"])
    n = n01 + n10
    if n == 0:
        p = 1.0
    else:
        tail = sum(math.comb(n, i) for i in range(min(n01, n10) + 1))
        p = min(1.0, float(Fraction(2 * tail, 2**n)))
    return {
        "s01": n01,
        "s10": n10,
        "s11": len(contrast["strata"]["s11"]),
        "s00": len(contrast["strata"]["s00"]),
        "p": p,
    }


TIPPING_GRID = (0.0, 0.25, 0.5, 0.75, 1.0)


def tipping_point_grid(
    contrast: Mapping[str, Any],
    call: Callable[[Mapping[int, float]], int],
    grid: Sequence[float] = TIPPING_GRID,
) -> dict[tuple[float, float], int]:
    """Report: the registered test's call when missing treatment seeds score v_T and missing control seeds v_C.

    Over S11, S01 and S10 (S00 has no outcome in either cell). The corners
    (0, 1) and (1, 0) are ``bound_low`` and ``bound_high``.
    """

    strata = contrast["strata"]
    informative = sorted([*strata["s11"], *strata["s01"], *strata["s10"]])
    t, c = contrast["values"]["treatment"], contrast["values"]["control"]
    out: dict[tuple[float, float], int] = {}
    for v_t in grid:
        for v_c in grid:
            value = call(_completed(t, c, informative, float(v_t), float(v_c)))
            _check_calls({f"{v_t},{v_c}": value})
            out[(float(v_t), float(v_c))] = value
    return out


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
