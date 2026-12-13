"""JR5 realised-w pilot (PREREG section 7): runner for the E1 instrument check.

The pilot measures the engine's realised per-generation odds ratio w of an
all-female asexual line against obligate outcrossers before any
confirmatory seed runs: m = 0.5, N = 200, T = 5, one population per seed,
seeds 13201-13240, the full section-4 engine config. Every setting comes
from the locked prereg constants (``realised_w_pilot``, ``gate_e1``,
``seeds``, ``validity`` and ``host_mating_arm_modes.engine_config``), read
through ``load_e1_gate_spec`` so the plan digest and the constants sha256
are verified first. The one exception is the population design (below):
the prereg does not fix it, and each of its fields can move realised w. It
is therefore pinned by its digest in a pre-pilot ``DEVIATIONS.md`` entry,
and the pilot mode refuses any design whose digest that entry does not name.

Per population: the founders are N organisms on the outcross locus, of which
the registered founder share (0.2N) are marked as the asexual lineage. Each
generation is one ``run_generations(1)`` step of ``LifeLoopEcologyArm`` (the
registered timing harness) with no parasite (avirulent arm, passage
absent). The census row records the asexual count out of the census; the
E1 fit is the registered bias-reduced logit, loaded from the file the prereg
names (``gate_e1.fit.implementation``) and pinned by sha256 here. The cell is
then evaluated by ``evaluate_e1_pilot_cell``, the E1 cell rule with the
pilot's seed block, so exclusion, cap, TOST and the 95% check are E1's own
code. The pilot passes exactly when that cell passes (the 90% interval
inside the registered bounds with the exclusion cap respected; inside those
bounds the 95% interval always excludes 1). The runner itself does not write
that readable decision: it writes a SHA-256 commitment of the withheld per-seed
fit records. ``write_pilot_gate`` is the only function that verifies the
commitment and then writes ``result.json``.

The demography that turns an engine step into a generation at census N is
not fixed by the prereg. It is a ``PopulationDesign`` (generation model and
the harness settings), recorded with its digest in every output. Under the
``discrete_uniform_census`` model one generation is one
``run_generations(1)`` step during which the engine's max-age death removes
every organism alive at its start; the step's offspring are then thinned to
N uniformly without replacement (RNGManager fork ``jr5/e1/census/<g>``), all
kept when there are N or fewer; a step with no offspring ends the population,
which is then not a fit input: extinction before the horizon is an exclusion
that counts toward the exclusion cap (DEVIATIONS.md, 2026-11-28 entry on
extinction before T). Any birth refused at the soft carrying
capacity stops the run. Mate search under that model is locked
(``DISCRETE_CENSUS_MATE_SEARCH``: global search, no mate cap, chamber
wait 2, timeout 'fail'). ``PILOT_POPULATION_DESIGN`` is the decided design
(discrete census, brood 6, one event per lifetime, census re-endowment); the
pilot mode refuses to run while it is None, and unless the latest design
line of the verified deviations log names its digest in an entry that
declares no pilot seed ran before it. The smoke mode
(development and tests) runs any design on seeds outside every registered
and sealed block, at a host N below the pilot's, and never produces a pilot
decision. Smoke mode is blind: invariants and the fit are run in memory, but
no smoke file, log line or error text holds a census, asexual, per-type,
births or mothers count, a fixation or loss generation, a fit convergence
flag or a realised-w estimate, so a design cannot be tuned on w. Births are
withheld because only mothers bear offspring: with the sex ratio known, a
births series gives the asexual share.

Outputs, all under one output directory that may not lie in the prereg
folder or the packaged constants: ``run.json`` (configuration, fixed at
the first start, checked on every resume), ``progress.log`` (append-only
JSON lines: per-seed start and end, rows written, invariant names, ETA;
never a per-seed estimate or generation series in pilot mode), a private
log for full failure text, public ``seeds/seed-<s>.jsonl`` (blinded in
pilot mode), ``withheld/seed-<s>.jsonl`` (the full rows, not printed),
``populations.csv`` (no estimates in pilot mode), ``commitment.json``
(pilot mode: SHA-256 of the withheld records, the run record, the
generation series and the analysis specification) and ``manifest.json``
(sha256 and size of every file). ``result.json`` is written only by the
later gate step, after the commitment is checked against an external
anchor. Files are written to a temporary name, synced and renamed into
place. The scientific
files hold no timestamps, so a one-shot and a resumed run write the same
bytes. A seed whose final file exists is kept only if its sha256 matches the
previous manifest and, in pilot mode, its rows pass the invariants again
and its fit is recomputed to the stored fit row; a smoke seed is run again
in memory and must give the same bytes. A seed whose run was killed is re-run
on the same seed and the incomplete file is kept beside it, never replaced.

The run stops at the first broken invariant or non-finite number. The only
random draw outside the engine is the census thinning, through RNGManager
from the run seed; the engine draws from the run seed through RNGManager.
"""

from __future__ import annotations

import argparse
import csv
import functools
import hashlib
import importlib.util
import io
import json
import math
import os
import platform
import re
import subprocess
import sys
import time
import traceback
from collections.abc import Callable, Iterator, Mapping, Sequence
from dataclasses import asdict, dataclass, field, replace
from datetime import UTC, date, datetime
from pathlib import Path
from types import ModuleType
from typing import Any

from codontrace._types import JsonValue
from codontrace.campaigns.jr5_commitments import record_and_push, remote_attempts, verify_remote_anchor
from codontrace.campaigns.jr5_e1_gate import (
    CONSTANTS_RELPATH,
    LOCKED_PREREG_MANIFEST_DIGEST,
    PREREG_RELDIR,
    E1CellResult,
    E1GateSpec,
    E1Population,
    evaluate_e1_pilot_cell,
    load_e1_gate_spec,
)
from codontrace.campaigns.jr5_seed_guard import refuse_jr5_low_sealed_seeds
from codontrace.campaigns.jr5_v2 import (
    AUXILIARY_CHECK_KEYS,
    MIGRATION_ROW_KIND,
    V2_FOUNDER_PROGRAM,
    V2_RECORD_RELPATH,
    V2_SEED_BLOCKS,
    apply_host_migration,
    auxiliary_check_counts,
    check_founder_homozygous_prefixes,
    executed_actions,
    frozen_founder_pool,
    refuse_v2_reserved_seed,
    verify_v2_record,
)
from codontrace.campaigns.jr5_v2_lock import V2Lock, active_v2_block, active_v2_lock, check_v2_block_seeds
from codontrace.errors import ConfigurationError
from codontrace.genesis.canonical import canonical_digest
from codontrace.preregistration.jr5_locked_plan import (
    DEVIATIONS_RELPATH,
    deviations_log_entries,
    read_deviations_log,
    verify_deviations_log,
    verify_jr5_record_at_root,
)

__all__ = [
    "DESIGN_DIGEST_LINE",
    "DISCRETE_CENSUS_MATE_SEARCH",
    "FIT_IMPLEMENTATION_SHA256",
    "GENERATION_MODELS",
    "PRE_PILOT_LINE",
    "PILOT_POPULATION_DESIGN",
    "PilotInvariantError",
    "PopulationDesign",
    "RealisedWPilotSpec",
    "build_population",
    "census_row",
    "check_output_dir",
    "check_pilot_seeds",
    "check_smoke_seeds",
    "fit_population",
    "load_realised_w_pilot_spec",
    "main",
    "pilot_decision",
    "run_pilot",
    "write_pilot_gate",
    "write_commitment_anchor",
    "verify_withheld_commitment",
    "adopt_recorded_precommitment_gate",
    "verify_gate_result",
    "official_pilot_run_count",
    "require_official_pilot_attempt",
    "spec_from_constants",
    "verified_pilot_design_digest",
]

RUN_SCHEMA = "jr5_realised_w_pilot_run_v1"
RESULT_SCHEMA = "jr5_realised_w_pilot_result_v1"
COMMITMENT_SCHEMA = "jr5_realised_w_pilot_commitment_v2"
# Official first pilot date (DEVIATIONS / recorded FAIL at d5c1a3a). A
# one-rerun defect entry must be dated after this day.
OFFICIAL_PILOT_DATE = date(2026, 11, 28)
ENGINE_DEFECT_TEST_LINE = re.compile(r"^- Engine defect test: (\S+)$")
ENGINE_DEFECT_PRE_LINE = re.compile(r"^- Pre-fix: fail at ([0-9a-f]{40})$")
ENGINE_DEFECT_POST_LINE = re.compile(r"^- Post-fix: pass at ([0-9a-f]{40})$")
ENGINE_DEFECT_HEADING = re.compile(r"^## (\d{4}-\d{2}-\d{2}):")
# The owner's 2026-12-05 decision: E1 on 13201-13240 is an instrument failure.
# Once such an entry exists, no further official attempt on that block runs.
E1_INSTRUMENT_FAILURE_HEADING = re.compile(
    r"^## (\d{4}-\d{2}-\d{2}): realised-w pilot recorded as an E1 instrument failure\b"
)
MAX_OFFICIAL_PILOT_ATTEMPTS = 2
TESTER_RECORD_DIR = "docs/reviews/jr5/"
TESTER_TEST_LINE = re.compile(r"^- Approved engine defect test: (\S+)$")
TESTER_ENTRY_LINE = re.compile(r"^- Defect entry sha256: ([0-9a-f]{64})$")
COMMITMENTS_REMOTE_DEFAULT = "origin"
COMMITMENTS_BRANCH = "jr5/commitments"
COMMITMENT_PREFIX = "jr5_realised_w_pilot_withheld"
ANCHOR_SCHEMA = "jr5_withheld_commitment_anchor_v1"
WITHHELD_DIRNAME = "withheld"
PRIVATE_LOG_NAME = "private.log"
WITHHELD_FIT_KEYS = ("seed", "log_w", "fixed_generation", "lost_generation", "population_lost_generation")
# Written by the gate step, never by the run; excluded from the run manifest.
GATE_OUTPUT_NAMES = frozenset({"result.json", "gate-manifest.json"})
# The first official pilot (d5c1a3a) has no commitment. Its gate was computed
# at 17c246a and recorded in the 868ec96 DEVIATIONS entry (digest below).
PRECOMMITMENT_PILOT_HEAD = "d5c1a3a626549c0a9f131849a26f1e439c78f5e2"
PRECOMMITMENT_GATE_DIGEST = (
    "jr5_realised_w_pilot_gate_recompute:b4c4b16aea5922b9e97ad7bae4df1e5658c3da5d9368e021b94602b17cf1fe19"
)
OFFICIAL_PILOT_BLOCK = (13201, 13240)
PINNED_CHECKOUT_ROOT = Path(__file__).resolve().parents[3]
READABLE_GATE_KEYS = frozenset(
    {
        "pilot_passed",
        "ratio_ci90",
        "ratio_ci",
        "ratio_ci95",
        "equivalent",
        "excludes_null",
        "exclusion_interval",
        "exclusion_interval_log",
        "tost",
        "cap_exceeded",
        "excluded",
        "exclusion_cap_exceeded",
        "n_used",
        "passed",
    }
)
MODE_PILOT = "pilot"
MODE_SMOKE = "smoke"
# A v2 run inside v2_run_scope (lock verified, one named v2 block): E1 cells and the H runs.
MODE_V2_RUN = "v2_run"
# sha256 of tests/_jr5_e1_fit.py, the fit the prereg names
# (gate_e1.fit.implementation). A changed file is refused: the pilot rule
# says the estimator is never changed.
FIT_IMPLEMENTATION_SHA256 = "1fecda121b2dae21e680f95d2ae0fc6671fd82452773b1ad399f92a4b86b2118"
# Generation models a design may name. Wired: the engine's own overlapping
# generations (one run_generations(1) step, parents stay) and discrete
# generations at census N (DISCRETE_UNIFORM_CENSUS, below). The others are
# refused until their code is reviewed.
DISCRETE_UNIFORM_CENSUS = "discrete_uniform_census"
GENERATION_MODELS = (
    "engine_overlapping",
    "parent_removal_each_generation",
    "resample_to_census",
    "founders_below_census",
    DISCRETE_UNIFORM_CENSUS,
)
_WIRED_GENERATION_MODELS = frozenset({"engine_overlapping", DISCRETE_UNIFORM_CENSUS})
# Mate search every discrete_uniform_census design must use (OD-B3, Option
# A): global search (radius None) and no per-generation outcross mate cap,
# so pairing success is about 1 and E1 measures the cost of males only, not
# a spatial pairing cost; chamber wait 2 ticks with timeout 'fail'. Recorded
# in the deviations log; the HOLD radius of 1 is not taken.
DISCRETE_CENSUS_MATE_SEARCH: dict[str, int | str | None] = {
    "mate_search_radius": None,
    "outcross_mates_per_generation_cap": None,
    "chamber_max_birth_wait_ticks": 2,
    "chamber_timeout_policy": "fail",
}
# RNGManager fork that thins one generation's offspring to the census N.
CENSUS_FORK = "jr5/e1/census/{generation}"
# Sink the world ATP ledger closes a thinned organism's remainder to.
CENSUS_THINNING_SINK = "sink:jr5_census_thinning"
# Census re-endowment: the recruit's endowment comes from this source; its
# remaining runtime ATP goes to CENSUS_THINNING_SINK with this reason.
CENSUS_ENDOWMENT_SOURCE = "source:jr5_census_endowment"
CENSUS_REENDOWMENT_DEBIT_REASON = "jr5_census_reendowment_remainder"
# Engine refusals that mean the soft carrying capacity was binding.
CAPACITY_REFUSAL_REASONS = frozenset({"max_population_reached", "population_capacity_reached"})
# The chamber timeout policy each registered unmated-outcrosser rule
# (host_mating_arm_modes.engine_config.unmated_outcrosser) requires. An
# unmated outcrosser may not fall back to an asexual copy: that would remove
# the cost of males the pilot measures.
CHAMBER_TIMEOUT_FOR_UNMATED_OUTCROSSER = {"refused_no_selfing_at_timeout": "fail"}
# The pre-pilot DEVIATIONS entry names the design with this line, and states
# that no pilot seed ran before it with the second.
DESIGN_DIGEST_LINE = re.compile(
    r"^- Realised-w pilot population design: `(jr5_e1_population_design:[0-9a-f]{64})`$", re.M
)
DESIGN_LINE_PREFIX = "- Realised-w pilot population design:"
# Any log line holding this token, or opening like a design line (indented,
# any case, with or without the colon), must be a strict design line.
DESIGN_DIGEST_TOKEN = "jr5_e1_population_design"
_DESIGN_LINE_OPENING = "- realised-w pilot population design"
PRE_PILOT_LINE = "- Pilot seeds run before this entry: none."
# Paths under the repo root the runner never writes into.
_PROTECTED_RELDIRS = (PREREG_RELDIR, "src", "tests")
_ATTEMPT_COPY = re.compile(r"\.(killed|failed)-[0-9]+$")


class PilotInvariantError(ConfigurationError):
    """A run invariant broke; the run stops at the first one."""


def _now() -> str:
    return datetime.now(UTC).astimezone().isoformat(timespec="seconds")


def _sha256_bytes(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _sha256_file(path: Path) -> str:
    return _sha256_bytes(path.read_bytes())


def _mapping(value: object, what: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise ConfigurationError(f"{what} must be a mapping.")
    return value


def _number(value: object, what: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)):
        raise ConfigurationError(f"{what} must be a finite number.")
    return float(value)


def _integer(value: object, what: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ConfigurationError(f"{what} must be an integer.")
    return value


def _text(value: object, what: str) -> str:
    if not isinstance(value, str) or not value:
        raise ConfigurationError(f"{what} must be a non-empty string.")
    return value


def _block(value: object, what: str) -> tuple[int, int]:
    if not isinstance(value, Sequence) or isinstance(value, str) or len(value) != 2:
        raise ConfigurationError(f"{what} must be a [first, last] pair.")
    first, last = _integer(value[0], what), _integer(value[1], what)
    if last < first:
        raise ConfigurationError(f"{what} must have first <= last.")
    return (first, last)


def _overlaps(a: tuple[int, int], b: tuple[int, int]) -> bool:
    return a[0] <= b[1] and b[0] <= a[1]


# --------------------------------------------------------------------- spec


@dataclass(frozen=True, slots=True)
class RealisedWPilotSpec:
    """Pilot settings, each read from the locked constants and cross-checked against E1."""

    gate: E1GateSpec
    seed_block: tuple[int, int]
    populations: int
    sex_ratio: float
    host_n: int
    horizon: int
    founder_share: float
    ci_level: float
    bounds: tuple[float, float]
    on_fail: str
    max_reruns_after_fix: int
    fit_tol: float
    fit_max_iter: int
    fit_implementation: str
    max_ledger_residual: float
    other_blocks: tuple[tuple[str, int, int], ...]
    sealed_ranges: tuple[tuple[int, int], ...]
    engine_config: Mapping[str, Any] = field(compare=False)

    @property
    def seeds(self) -> range:
        return range(self.seed_block[0], self.seed_block[1] + 1)

    def to_record(self) -> dict[str, JsonValue]:
        return {
            "constants_sha256": self.gate.constants_sha256,
            "prereg_plan_digest": self.gate.prereg_manifest_sha256,
            "seed_block": list(self.seed_block),
            "populations": self.populations,
            "sex_ratio": self.sex_ratio,
            "host_n": self.host_n,
            "horizon": self.horizon,
            "founder_share": self.founder_share,
            "ci_level": self.ci_level,
            "bounds": list(self.bounds),
            "on_fail": self.on_fail,
            "max_reruns_after_fix": self.max_reruns_after_fix,
            "fit_tol": self.fit_tol,
            "fit_max_iter": self.fit_max_iter,
            "fit_implementation": self.fit_implementation,
            "max_ledger_residual": self.max_ledger_residual,
            "engine_config": json.loads(json.dumps(self.engine_config)),
        }


def load_realised_w_pilot_spec(root: str | Path | None = None) -> RealisedWPilotSpec:
    """Verify the lock (through the E1 gate loader), then read and cross-check the pilot block.

    Refused unless every stated pilot number agrees with E1 at the pilot's
    sex ratio: horizon = gate_e1.generations[m], bounds = the registered E1
    bounds, ci_level = the E1 TOST level, populations = the seed block size
    = gate_e1.populations_per_cell, host N gated, estimator the E1 one, the
    outcross fee 0.0 in both the pilot block and the section-4 engine config,
    diploid_meiosis on in both; and unless the seed block lies outside every
    other registered block and every sealed range.
    """

    gate = load_e1_gate_spec(root)
    base = Path(root) if root is not None else Path(__file__).resolve().parents[3]
    raw = (base / CONSTANTS_RELPATH).read_bytes()
    if _sha256_bytes(raw) != gate.constants_sha256:
        raise ConfigurationError("constants file changed after the lock was verified.")
    return spec_from_constants(gate, _mapping(json.loads(raw.decode("utf-8")), "constants"))


def spec_from_constants(gate: E1GateSpec, constants: Mapping[str, Any]) -> RealisedWPilotSpec:
    """Decode and cross-check the pilot block; ``load_realised_w_pilot_spec`` verifies the bytes first."""

    pilot = _mapping(constants.get("realised_w_pilot"), "realised_w_pilot")
    g = _mapping(constants.get("gate_e1"), "gate_e1")
    seeds = _mapping(constants.get("seeds"), "seeds")
    validity = _mapping(constants.get("validity"), "validity")
    modes = _mapping(constants.get("host_mating_arm_modes"), "host_mating_arm_modes")
    engine = _mapping(modes.get("engine_config"), "host_mating_arm_modes.engine_config")
    if pilot.get("confirmatory") is not False or pilot.get("enters_claims") is not False:
        raise ConfigurationError("realised_w_pilot must be non-confirmatory and enter no claim.")
    if pilot.get("engine_config") != "host_mating_arm_modes.engine_config":
        raise ConfigurationError("realised_w_pilot.engine_config must name host_mating_arm_modes.engine_config.")
    if pilot.get("estimator") != "same_as_gate_e1" or pilot.get("fit") != "bias_reduced":
        raise ConfigurationError("realised_w_pilot must use the E1 bias-reduced estimator.")
    block = _block(pilot.get("seed_block"), "realised_w_pilot.seed_block")
    if _block(seeds.get("realised_w_pilot_block"), "seeds.realised_w_pilot_block") != block:
        raise ConfigurationError("realised_w_pilot.seed_block disagrees with seeds.realised_w_pilot_block.")
    populations = _integer(pilot.get("populations"), "realised_w_pilot.populations")
    if populations != block[1] - block[0] + 1 or populations != gate.populations_per_cell:
        raise ConfigurationError("realised_w_pilot.populations must equal its seed block and the E1 cell size.")
    m = _number(pilot.get("sex_ratio"), "realised_w_pilot.sex_ratio")
    low, high = gate.ratio_bounds(m)
    bounds = tuple(_number(b, "realised_w_pilot.bounds") for b in pilot.get("bounds", ()))
    if bounds != (low, high):
        raise ConfigurationError("realised_w_pilot.bounds must equal the registered E1 bounds.")
    host_n = _integer(pilot.get("host_n"), "realised_w_pilot.host_n")
    if host_n != gate.host_n_gate:
        raise ConfigurationError("realised_w_pilot.host_n must be the gated E1 host N.")
    horizon = _integer(pilot.get("horizon"), "realised_w_pilot.horizon")
    generations = _mapping(g.get("generations"), "gate_e1.generations")
    if horizon != _integer(generations.get(str(m)), f"gate_e1.generations[{m}]") or horizon < 1:
        raise ConfigurationError("realised_w_pilot.horizon must equal the E1 horizon at its sex ratio.")
    ci = _number(pilot.get("ci_level"), "realised_w_pilot.ci_level")
    if ci != 1.0 - 2.0 * gate.alpha:
        raise ConfigurationError("realised_w_pilot.ci_level must be the E1 TOST level.")
    share = _number(g.get("founder_uniparental_frequency"), "gate_e1.founder_uniparental_frequency")
    if not 0.0 < share < 1.0 or g.get("founder") != "all_female_asexual":
        raise ConfigurationError("gate_e1 founder share must be in (0, 1) and all-female asexual.")
    if pilot.get("diploid_meiosis") is not True:
        raise ConfigurationError("realised_w_pilot.diploid_meiosis must be true.")
    if _number(pilot.get("outcross_mating_fee_atp"), "realised_w_pilot.outcross_mating_fee_atp") != 0.0:
        raise ConfigurationError("realised_w_pilot.outcross_mating_fee_atp must be 0.0.")
    sexual = _mapping(engine.get("sexual_recombination"), "engine_config.sexual_recombination")
    life = _mapping(engine.get("closed_loop_hp_life"), "engine_config.closed_loop_hp_life")
    if sexual.get("diploid_meiosis") is not True:
        raise ConfigurationError("engine_config.sexual_recombination.diploid_meiosis must be true.")
    if _number(life.get("outcross_runtime_atp"), "engine_config.closed_loop_hp_life.outcross_runtime_atp") != 0.0:
        raise ConfigurationError("engine_config outcross_runtime_atp must be 0.0.")
    fit = _mapping(g.get("fit"), "gate_e1.fit")
    implementation = fit.get("implementation")
    if not isinstance(implementation, str) or fit.get("on_no_convergence") != "raise":
        raise ConfigurationError("gate_e1.fit must name its implementation and raise on no convergence.")
    residual = _number(validity.get("atp_ledger_max_residual"), "validity.atp_ledger_max_residual")
    other: list[tuple[str, int, int]] = []
    for name in ("confirmatory_block", "e1_calibration_block", "pilot_block"):
        first, last = _block(seeds.get(name), f"seeds.{name}")
        if _overlaps(block, (first, last)):
            raise ConfigurationError(f"realised-w pilot block overlaps seeds.{name}.")
        other.append((name, first, last))
    sealed_raw = seeds.get("sealed_ranges")
    if not isinstance(sealed_raw, Sequence) or isinstance(sealed_raw, str):
        raise ConfigurationError("seeds.sealed_ranges must be a list.")
    sealed = tuple(_block(r, "seeds.sealed_ranges") for r in sealed_raw)
    for r in sealed:
        if _overlaps(block, r):
            raise ConfigurationError(f"realised-w pilot block overlaps sealed range {r[0]}-{r[1]}.")
    return RealisedWPilotSpec(
        gate=gate,
        seed_block=block,
        populations=populations,
        sex_ratio=m,
        host_n=host_n,
        horizon=horizon,
        founder_share=share,
        ci_level=ci,
        bounds=(low, high),
        on_fail=_text(pilot.get("on_fail"), "realised_w_pilot.on_fail"),
        max_reruns_after_fix=_integer(pilot.get("max_reruns_after_fix"), "realised_w_pilot.max_reruns_after_fix"),
        fit_tol=_number(fit.get("tol"), "gate_e1.fit.tol"),
        fit_max_iter=_integer(fit.get("max_iter"), "gate_e1.fit.max_iter"),
        fit_implementation=implementation,
        max_ledger_residual=residual,
        other_blocks=tuple(other),
        sealed_ranges=sealed,
        engine_config=engine,
    )


# --------------------------------------------------------------- seed guards


def check_pilot_seeds(spec: RealisedWPilotSpec, seeds: Sequence[int]) -> tuple[int, ...]:
    """Pilot mode: every seed lies in the registered block, each once."""

    if spec.seed_block == V2_PILOT_BLOCK:
        # The v2 block runs only under a verified lock; without one this refuses.
        return check_v2_block_seeds(seeds, "realised_w_pilot", v2_pilot_lock(spec), root=PINNED_CHECKOUT_ROOT)
    chosen = tuple(seeds)
    if not chosen:
        raise ConfigurationError("no pilot seeds given.")
    refuse_jr5_low_sealed_seeds(chosen, context="JR5 realised-w pilot")
    for s in chosen:
        refuse_v2_reserved_seed(s, "pilot seed")
        if isinstance(s, bool) or not isinstance(s, int) or s not in spec.seeds:
            raise ConfigurationError(f"seed {s!r} is outside the realised-w pilot block {spec.seed_block}.")
    if len(set(chosen)) != len(chosen):
        raise ConfigurationError("pilot seeds must not repeat.")
    return chosen


def check_smoke_seeds(spec: RealisedWPilotSpec, seeds: Sequence[int]) -> tuple[int, ...]:
    """Smoke mode: no seed may touch the pilot block, another registered block, a sealed range or the v2 block."""

    chosen = tuple(seeds)
    if not chosen:
        raise ConfigurationError("no smoke seeds given.")
    blocks = [("realised_w_pilot", *spec.seed_block), *spec.other_blocks]
    for s in chosen:
        if isinstance(s, bool) or not isinstance(s, int) or s < 0:
            raise ConfigurationError(f"smoke seed {s!r} must be a non-negative integer.")
        refuse_v2_reserved_seed(s, "smoke seed")
        refuse_jr5_low_sealed_seeds([s], context="JR5 smoke path")
        for name, first, last in blocks:
            if first <= s <= last:
                raise ConfigurationError(f"smoke seed {s} lies in the registered {name} block.")
        for first, last in spec.sealed_ranges:
            if first <= s <= last:
                raise ConfigurationError(f"smoke seed {s} lies in sealed range {first}-{last}.")
    if len(set(chosen)) != len(chosen):
        raise ConfigurationError("smoke seeds must not repeat.")
    return chosen


def check_output_dir(out_dir: str | Path, root: str | Path | None = None) -> Path:
    """Refuse an output directory inside the prereg folder, the source or test tree, or the repo root.

    The directory may not be, lie inside, or contain ``docs/prereg/jr5``,
    ``src`` (the packaged constants included) or ``tests``, may not be the
    repo root itself, and
    may not contain any file listed in the prereg ``record.json`` manifest.
    """

    base = (Path(root) if root is not None else Path(__file__).resolve().parents[3]).resolve()
    out = Path(out_dir).resolve()
    if out == base:
        raise ConfigurationError("output directory must not be the repository root.")
    for rel in _PROTECTED_RELDIRS:
        protected = (base / rel).resolve()
        if out == protected or protected in out.parents or out in protected.parents:
            raise ConfigurationError(f"output directory must not be or contain {rel}.")
    record = base / PREREG_RELDIR / "record.json"
    if record.is_file():
        manifest = _mapping(json.loads(record.read_text(encoding="utf-8")).get("manifest"), "record manifest")
        for entry in manifest.get("files", []):
            locked = (base / str(entry[0])).resolve()
            if locked == out or out in locked.parents:
                raise ConfigurationError(f"output directory must not contain the locked file {entry[0]}.")
    if out.exists() and not out.is_dir():
        raise ConfigurationError("output path exists and is not a directory.")
    return out


# ------------------------------------------------------------------ design


@dataclass(frozen=True, slots=True)
class PopulationDesign:
    """Demography of one E1 population on ``LifeLoopEcologyArm``.

    Founders are always ``host_n`` organisms (PREREG section 7: founder
    count 0.2N and founder frequency 0.2). ``soft_k_multiple`` scales
    ``host_n`` to the harness's soft carrying capacity. The other fields are
    ``LifeLoopEcologyArm.boot`` arguments. The sexual and mating-fee settings
    are not here: they come from the locked section-4 engine config.
    """

    label: str
    generation_model: str
    soft_k_multiple: float
    world_size: int
    enable_max_age_death: bool
    max_age_ticks: int | None
    birth_atp: float
    basal_runtime_atp_cost: float
    passage_refill_mode: str
    resource_bolus_amount: float
    food_patches: tuple[tuple[int, int], ...]
    founder_spatial_policy: str
    mating_locus_lock: bool
    mate_search_radius: int | None
    outcross_mates_per_generation_cap: int | None
    chamber_max_birth_wait_ticks: int | None
    chamber_timeout_policy: str
    founder_windows: tuple[str, ...]
    # Discrete-census fecundity and endowment (opt-in; the defaults are the
    # earlier designs and are left out of to_record, so their digests hold).
    # brood_size b: children per reproduction event, each with its own
    # meiosis and sex draw, sharing the endowment E as E/b. The cap limits
    # each organism to that many events in its life (1 = semelparous).
    # census_reendowment: every recruit kept by the census starts the next
    # generation with birth_atp, booked from source:jr5_census_endowment.
    brood_size: int = 1
    max_reproduction_events_per_lifetime: int | None = None
    census_reendowment: bool = False
    # PREREG v2 (opt-in; defaults are left out of to_record, so every v1
    # design digest holds). founder_program: the coding prefix of every
    # founder; when set, the design is a v2 design: it boots only after the
    # v2 record verifies, uses the v2 homozygosity boot check and the run-time
    # checks A1-A3. migrants_per_generation: M host immigrants per generation
    # from the frozen founder pool after the census (migration-on arm; the
    # census thins to N - M first).
    founder_program: str | None = None
    migrants_per_generation: int = 0

    def __post_init__(self) -> None:
        if not self.label or not self.founder_windows or self.world_size < 1:
            raise ConfigurationError("population design needs a label, founder windows and a world size.")
        if not math.isfinite(self.soft_k_multiple) or self.soft_k_multiple < 1.0:
            raise ConfigurationError("soft_k_multiple must be a finite number >= 1.")
        if self.generation_model not in GENERATION_MODELS:
            raise ConfigurationError(f"generation_model must be one of {GENERATION_MODELS}.")
        if not isinstance(self.enable_max_age_death, bool):
            raise ConfigurationError("enable_max_age_death must be true or false.")
        age = self.max_age_ticks
        if age is not None and (isinstance(age, bool) or not isinstance(age, int) or age < 1):
            raise ConfigurationError("max_age_ticks must be a positive integer or None.")
        if self.enable_max_age_death and age is None:
            raise ConfigurationError("enable_max_age_death needs max_age_ticks.")
        if self.generation_model == DISCRETE_UNIFORM_CENSUS:
            # Discrete generations: every parent is removed by the engine's
            # max-age death during the step that makes its offspring.
            if not self.enable_max_age_death:
                raise ConfigurationError(f"{DISCRETE_UNIFORM_CENSUS} needs enable_max_age_death.")
            if self.chamber_timeout_policy != "fail":
                raise ConfigurationError(f"{DISCRETE_UNIFORM_CENSUS} needs chamber_timeout_policy 'fail'.")
            # Mate search locked for the discrete census (OD-B3, Option A):
            # global search, no per-generation mate cap, chamber wait 2.
            for name, locked in DISCRETE_CENSUS_MATE_SEARCH.items():
                value = getattr(self, name)
                if value != locked or type(value) is not type(locked):
                    raise ConfigurationError(
                        f"{DISCRETE_UNIFORM_CENSUS} needs {name} = {locked!r} (the locked mate search)."
                    )
        elif self.enable_max_age_death:
            raise ConfigurationError(f"max-age death is part of {DISCRETE_UNIFORM_CENSUS} only.")
        b = self.brood_size
        if isinstance(b, bool) or not isinstance(b, int) or b < 1:
            raise ConfigurationError("brood_size must be a positive integer.")
        cap = self.max_reproduction_events_per_lifetime
        if cap is not None and (isinstance(cap, bool) or not isinstance(cap, int) or cap < 1):
            raise ConfigurationError("max_reproduction_events_per_lifetime must be a positive integer or None.")
        if not isinstance(self.census_reendowment, bool):
            raise ConfigurationError("census_reendowment must be true or false.")
        if (b != 1 or cap is not None or self.census_reendowment) and not self.discrete:
            raise ConfigurationError(
                f"brood_size, the lifetime event cap and census re-endowment are part of {DISCRETE_UNIFORM_CENSUS} only."
            )
        program = self.founder_program
        if program is not None and (
            not isinstance(program, str) or len(program) != 15 or set(program) - {"0", "1"} or not self.discrete
        ):
            raise ConfigurationError(f"founder_program must be 15 bits of 0 and 1, in {DISCRETE_UNIFORM_CENSUS} only.")
        mig = self.migrants_per_generation
        if isinstance(mig, bool) or not isinstance(mig, int) or mig < 0:
            raise ConfigurationError("migrants_per_generation must be a non-negative integer.")
        if mig and (program is None or not self.census_reendowment):
            raise ConfigurationError(
                "migrants_per_generation needs a v2 design (founder_program) with census re-endowment."
            )
        if b > 1 and self.soft_k_multiple < 1 + b:
            # (1 + b) N: N parents plus b offspring each, so the soft carrying
            # capacity never decides which offspring are born.
            raise ConfigurationError("soft_k_multiple must be at least 1 + brood_size.")

    def soft_k(self, host_n: int) -> int:
        k = self.soft_k_multiple * host_n
        if k != int(k):
            raise ConfigurationError("soft_k_multiple * host_n must be an integer.")
        return int(k)

    @property
    def discrete(self) -> bool:
        return self.generation_model == DISCRETE_UNIFORM_CENSUS

    def to_record(self) -> dict[str, JsonValue]:
        """Every field, so the digest covers the whole design."""

        payload: dict[str, Any] = asdict(self)
        for name, default in _DESIGN_OPT_IN_DEFAULTS.items():
            if payload[name] == default and type(payload[name]) is type(default):
                del payload[name]
        payload["food_patches"] = [list(p) for p in self.food_patches]
        payload["founder_windows"] = list(self.founder_windows)
        record: dict[str, JsonValue] = json.loads(json.dumps(payload))
        return record

    def digest(self) -> str:
        return canonical_digest(self.to_record(), prefix="jr5_e1_population_design")


_DESIGN_OPT_IN_DEFAULTS: dict[str, Any] = {
    "brood_size": 1,
    "max_reproduction_events_per_lifetime": None,
    "census_reendowment": False,
    "founder_program": None,
    "migrants_per_generation": 0,
}

# The pilot population design, pinned by its digest in the pre-pilot
# DEVIATIONS.md entry of 2026-11-28. Every field is a locked choice or follows
# from one by rule, fixed before any candidate run and checked only against
# outcome-blind criteria (census exactly N, no loss, no capacity refusal,
# ledger closed, births within [N, bN]) on seeds outside every registered and
# sealed block:
# - discrete census, max-age death after 2 ticks (every parent removed);
# - brood b = 6, one reproduction event per lifetime, census re-endowment to
#   birth_atp (each generation starts like generation 0, so the census does
#   not collapse);
# - birth_atp, basal cost, refill mode, bolus, food patches, founder layout
#   and mating-locus lock are the selfing-hold harness constants (unchanged);
# - mate search is DISCRETE_CENSUS_MATE_SEARCH (OD-B3);
# - soft_k_multiple = 1 + b (N parents plus b offspring each never meet the
#   soft cap) and world_size = ceil(sqrt((1 + b) * 200)) = 38 (one cell each);
# - founder windows: the JR5 window cycle (inert without a parasite).
# Pilot mode still refuses unless the verified log names this digest.
PILOT_POPULATION_DESIGN: PopulationDesign | None = PopulationDesign(
    label="jr5-e1-pilot-discrete-census-b6",
    generation_model=DISCRETE_UNIFORM_CENSUS,
    soft_k_multiple=7.0,
    world_size=38,
    enable_max_age_death=True,
    max_age_ticks=2,
    birth_atp=48.0,
    basal_runtime_atp_cost=0.05,
    passage_refill_mode="generation_boundary_resource_bolus",
    resource_bolus_amount=20.0,
    food_patches=((0, 0), (0, 1), (1, 0), (1, 1), (2, 0), (2, 1), (3, 0), (3, 1)),
    founder_spatial_policy="food_patch_interleaved",
    mating_locus_lock=True,
    mate_search_radius=None,
    outcross_mates_per_generation_cap=None,
    chamber_max_birth_wait_ticks=2,
    chamber_timeout_policy="fail",
    founder_windows=("000000", "000001", "001000", "001001"),
    brood_size=6,
    max_reproduction_events_per_lifetime=1,
    census_reendowment=True,
)

# The v2 realised-w pilot design (PREREG_V2 gap 1, N = 200, m = 0.5): the v1
# pilot design with one change, the v2 homozygous founder program. Pinned by
# its digest in the pre-pilot entry of DEVIATIONS_V2.md, which the v2 record
# hashes.
V2_PILOT_POPULATION_DESIGN: PopulationDesign | None = (
    None
    if PILOT_POPULATION_DESIGN is None
    else replace(
        PILOT_POPULATION_DESIGN, label="jr5-v2-e1-pilot-discrete-census-b6", founder_program=V2_FOUNDER_PROGRAM
    )
)
V2_DEVIATIONS_RELPATH = "docs/prereg/jr5/DEVIATIONS_V2.md"
V2_PILOT_BLOCK = V2_SEED_BLOCKS["realised_w_pilot"]


def v2_pilot_lock(spec: RealisedWPilotSpec) -> V2Lock | None:
    """The active v2 lock when ``spec`` is the v2 realised-w pilot specification, else None."""

    lock = active_v2_lock()
    if lock is None or spec.seed_block != V2_PILOT_BLOCK:
        return None
    return lock


def v2_realised_w_pilot_spec(spec: RealisedWPilotSpec) -> RealisedWPilotSpec:
    """The v2 pilot: the v1 specification on the v2 block, with the v1 pilot block added to the refused blocks.

    Every analysis number (N, T, bounds, CI level, estimator, cap) is the
    v1 one (PREREG_V2 gap 1 and section 3); only the seed block moves.
    """

    if spec.seed_block == V2_PILOT_BLOCK:
        return spec
    others = (*spec.other_blocks, ("v1_realised_w_pilot", *spec.seed_block))
    return replace(spec, seed_block=V2_PILOT_BLOCK, other_blocks=others)


def pilot_design() -> PopulationDesign | None:
    """The official pilot design: the v2 one inside a v2 lock scope, else the v1 one."""

    return V2_PILOT_POPULATION_DESIGN if active_v2_lock() is not None else PILOT_POPULATION_DESIGN


def verified_v2_pilot_design_digest(root: str | Path | None = None) -> tuple[str, str]:
    """(design digest, entry heading) from the pre-pilot entry of DEVIATIONS_V2.md, hashed by the v2 record."""

    from codontrace.preregistration import PreregistrationRecord

    base = Path(root) if root is not None else PINNED_CHECKOUT_ROOT
    verify_v2_record(base)
    record = PreregistrationRecord.from_json((base / V2_RECORD_RELPATH).read_text(encoding="utf-8"))
    listed = dict(record.manifest.files).get(V2_DEVIATIONS_RELPATH)
    raw = (base / V2_DEVIATIONS_RELPATH).read_bytes()
    if listed is None or listed != _sha256_bytes(raw):
        raise ConfigurationError("DEVIATIONS_V2.md is not the file the v2 record hashes.")
    named: list[tuple[str, str]] = []
    for entry in deviations_log_entries(raw.decode("utf-8")):
        found = DESIGN_DIGEST_LINE.findall(entry)
        claimed = [line for line in entry.splitlines() if _claims_design(line)]
        if len(claimed) != len(found) or len(found) > 1:
            raise ConfigurationError("a DEVIATIONS_V2.md design line is malformed or repeated.")
        if found:
            if PRE_PILOT_LINE not in entry.splitlines():
                raise ConfigurationError("the DEVIATIONS_V2.md design entry does not state that no pilot seed ran.")
            named.append((found[0], entry.splitlines()[0]))
    if not named:
        raise ConfigurationError("no DEVIATIONS_V2.md entry names the v2 pilot population design.")
    return named[-1]


def _claims_design(line: str) -> bool:
    """True for a line that names or opens a design line, strict or not."""

    return DESIGN_DIGEST_TOKEN in line or line.lstrip().lower().startswith(_DESIGN_LINE_OPENING)


def verified_pilot_design_digest(root: str | Path | None = None) -> tuple[str, str]:
    """(design digest, entry heading) from the latest design line of the verified deviations log.

    The log is verified through the locked-plan check (record.json fresh
    hashes, accepted checkpoints, chain, last entry = the plan digest); the
    bytes parsed here must be the bytes record.json lists. The latest entry
    with a design line wins; it must name exactly one design and state that
    no pilot seed ran before it. Refused when no entry names a design.
    """

    base = Path(root) if root is not None else Path(__file__).resolve().parents[3]
    manifest, plan = verify_jr5_record_at_root(base, locked_plan_digest=LOCKED_PREREG_MANIFEST_DIGEST)
    try:
        text = read_deviations_log(base / DEVIATIONS_RELPATH)
    except OSError as exc:
        raise ConfigurationError("DEVIATIONS.md is not readable.") from exc
    listed = dict(manifest.files).get(DEVIATIONS_RELPATH)
    if listed != _sha256_bytes(text.encode("utf-8")):
        raise ConfigurationError("DEVIATIONS.md changed after record.json was verified.")
    verify_deviations_log(text, expected_plan_digest=plan)
    named: list[tuple[str, str]] = []
    for entry in deviations_log_entries(text):
        found = DESIGN_DIGEST_LINE.findall(entry)
        claimed = [line for line in entry.splitlines() if _claims_design(line)]
        if len(claimed) != len(found):
            # A design line that is not exactly one 64-hex digest is refused, so
            # a malformed later entry cannot leave an earlier design in force;
            # so is any other line naming a design digest or opening like a
            # design line (indented, no colon, another prefix, inside prose),
            # which the strict pattern would not read.
            raise ConfigurationError("a DEVIATIONS.md design line is malformed (it needs one 64-hex digest).")
        if len(found) > 1:
            raise ConfigurationError("a DEVIATIONS.md entry names more than one pilot population design.")
        if found:
            if PRE_PILOT_LINE not in entry.splitlines():
                raise ConfigurationError(
                    "the DEVIATIONS.md design entry does not state that no pilot seed ran before it."
                )
            named.append((found[0], entry.splitlines()[0]))
    if not named:
        raise ConfigurationError("no DEVIATIONS.md entry names a pilot population design.")
    return named[-1]


def _guard_boot(spec: RealisedWPilotSpec, mode: str, seed: int) -> None:
    """Second barrier, immediately before an engine boot: the seed must pass its mode's guard again.

    The v2 block 14000-14999 is refused first, in every mode, so no JR5 boot
    path can run a v2 seed before the v2 lock and a reviewed v2 runner exist.
    """

    if mode == MODE_PILOT and spec.seed_block == V2_PILOT_BLOCK:
        check_pilot_seeds(spec, [seed])
        return
    if mode == MODE_V2_RUN:
        block = active_v2_block()
        if block is None:
            raise ConfigurationError("a v2 run needs a v2 run scope (verified lock and one v2 block).")
        check_v2_block_seeds([seed], block, active_v2_lock(), root=PINNED_CHECKOUT_ROOT)
        return
    refuse_v2_reserved_seed(seed, "boot seed")
    refuse_jr5_low_sealed_seeds([seed], context="JR5 engine boot")
    if mode == MODE_SMOKE:
        check_smoke_seeds(spec, [seed])
    elif mode == MODE_PILOT:
        check_pilot_seeds(spec, [seed])
    else:
        raise ConfigurationError(f"mode must be {MODE_PILOT!r} or {MODE_SMOKE!r}.")


def build_population(
    spec: RealisedWPilotSpec,
    design: PopulationDesign,
    seed: int,
    host_n: int,
    *,
    mode: str = MODE_SMOKE,
    host_mating: str = "obligate_outcross",
    uniparental: bool = True,
    host_mutation: float = 0.0,
    recombination_prob: float | None = None,
) -> Any:
    """One E1 population: founders, asexual share, section-4 engine config, no parasite.

    The seed passes its mode's guard here too (smoke by default), so a direct
    caller cannot boot the engine on a registered or sealed seed.

    The keyword options serve the v2 H runs and default to the E1 setup:
    ``host_mating`` ``obligate_self`` boots selfing founders (locus 000) with
    the hermaphrodite-only type set; ``uniparental`` False boots no asexual
    founder (the pure E5 and mutation-load arms); ``host_mutation`` sets the
    host bit-flip rate (0 unless a mutation-load arm); ``recombination_prob``
    0.0 turns meiotic crossover off (the recombination-off arm).
    """

    _guard_boot(spec, mode, seed)
    from codontrace.genesis.closed_loop_hp_arm01 import ARM_AVIRULENT, FOUNDER_PROGRAM, LifeLoopEcologyArm

    if design.founder_program is not None:
        # A v2 design runs only on the frozen v2 text and code.
        verify_v2_record(Path(__file__).resolve().parents[3])
    if design.migrants_per_generation >= host_n:
        raise ConfigurationError("migrants_per_generation must be smaller than host N.")
    from codontrace.genesis.host_parasite_life_plugin import OUTCROSS_OUT_BITS, hp_life_config

    if design.generation_model not in _WIRED_GENERATION_MODELS:
        raise ConfigurationError(f"generation model {design.generation_model!r} is not wired in this runner.")
    engine = spec.engine_config
    sexual = _mapping(engine.get("sexual_recombination"), "engine_config.sexual_recombination")
    life = _mapping(engine.get("closed_loop_hp_life"), "engine_config.closed_loop_hp_life")
    locus = _mapping(engine.get("outcross_locus"), "engine_config.outcross_locus")
    types = _mapping(engine.get("mating_type_set"), "engine_config.mating_type_set")
    if locus.get("obligate_outcross") != OUTCROSS_OUT_BITS:
        raise ConfigurationError("the engine's outcross allele differs from the registered obligate_outcross locus.")
    if engine.get("delayed_selfing") is not False:
        raise ConfigurationError("engine_config.delayed_selfing must be false.")
    policy = required_chamber_timeout_policy(spec)
    if design.chamber_timeout_policy != policy:
        raise ConfigurationError(
            f"chamber_timeout_policy must be {policy!r}, as the registered unmated_outcrosser rule requires."
        )
    # Room for every organism alive in a step: N parents plus their offspring,
    # 3N for one child per event and (1 + b) N for a brood of b.
    room = max(3, 1 + design.brood_size) * host_n
    if design.discrete and design.world_size**2 < room:
        raise ConfigurationError(
            f"{DISCRETE_UNIFORM_CENSUS} needs world_size >= ceil(sqrt(max(3, 1 + brood_size) * host_n)) "
            "so every parent and offspring has room."
        )
    if host_mating not in ("obligate_outcross", "obligate_self"):
        raise ConfigurationError("host_mating must be obligate_outcross or obligate_self.")
    if host_mating == "obligate_self" and uniparental:
        raise ConfigurationError("a self arm has no uniparental mutant.")
    if not 0.0 <= float(host_mutation) <= 1.0:
        raise ConfigurationError("host_mutation must lie in [0, 1].")
    asexual_n = spec.founder_share * host_n
    if uniparental and (asexual_n != int(asexual_n) or int(asexual_n) < 1):
        raise ConfigurationError("founder share times host N must be a positive integer.")
    stride = 1.0 / spec.founder_share
    if stride != int(stride):
        raise ConfigurationError("founder share must be 1/k for an even spread of asexual founders.")
    windows = design.founder_windows
    arm = LifeLoopEcologyArm.boot(
        arm=ARM_AVIRULENT,
        seed=seed,
        birth_atp=design.birth_atp,
        founders=[
            ("selfing" if host_mating == "obligate_self" else "outcross", windows[i % len(windows)])
            for i in range(host_n)
        ],
        world_size=design.world_size,
        soft_carrying_capacity=design.soft_k(host_n),
        basal_runtime_atp_cost=design.basal_runtime_atp_cost,
        passage_refill_mode=design.passage_refill_mode,
        resource_bolus_amount=design.resource_bolus_amount,
        food_patches=design.food_patches,
        founder_spatial_policy=design.founder_spatial_policy,
        two_fold_cost_sex=bool(sexual.get("two_fold_cost_sex")),
        mating_locus_lock=design.mating_locus_lock,
        selfing_birth_atp_endowment=_number(life.get("selfing_birth_atp_endowment"), "selfing_birth_atp_endowment"),
        mate_search_radius=design.mate_search_radius,
        outcross_mates_per_generation_cap=design.outcross_mates_per_generation_cap,
        chamber_max_birth_wait_ticks=design.chamber_max_birth_wait_ticks,
        chamber_timeout_policy=design.chamber_timeout_policy,
        founder_program=design.founder_program,
        jr5_v2_lock_checked=(mode == MODE_PILOT and v2_pilot_lock(spec) is not None)
        or (mode == MODE_V2_RUN and active_v2_lock() is not None),
    )
    configs = arm.runner.configs
    sexual_cfg = replace(
        configs.sexual_recombination,
        enabled=sexual.get("enabled") is True,
        mating_types_enabled=sexual.get("mating_types_enabled") is True,
        sex_assignment=str(sexual.get("sex_assignment")),
        pairing_policy=str(sexual.get("pairing_policy")),
        two_fold_cost_sex=sexual.get("two_fold_cost_sex") is True,
        hermaphrodite_selfing=sexual.get("hermaphrodite_selfing") is True,
        diploid_meiosis=sexual.get("diploid_meiosis") is True,
        mating_type_set=tuple(str(t) for t in types.get(host_mating, ())),
        sex_ratio=spec.sex_ratio,
        recombination_prob=(
            configs.sexual_recombination.recombination_prob if recombination_prob is None else float(recombination_prob)
        ),
        # A v2 discrete design has non-overlapping generations: the chamber
        # closes at the end of each step (DEVIATIONS_V2, A3 entry).
        close_chamber_at_step_end=design.discrete and design.founder_program is not None,
    )
    life_cfg = replace(
        hp_life_config(configs.closed_loop_hp_life),
        outcross_enabled=life.get("outcross_enabled") is True,
        selfing_birth_atp_endowment=_number(life.get("selfing_birth_atp_endowment"), "selfing_birth_atp_endowment"),
        outcross_runtime_atp=_number(life.get("outcross_runtime_atp"), "outcross_runtime_atp"),
    )
    arm.runner.configs = replace(configs, sexual_recombination=sexual_cfg, closed_loop_hp_life=life_cfg)
    if host_mutation:
        mutation = replace(arm.runner.configs.mutation, bit_flip_rate=float(host_mutation))
        arm.runner.configs = replace(arm.runner.configs, mutation=mutation)
    if design.discrete:
        # Set after boot (the harness has no boot argument for it); replace()
        # re-runs PopulationConfigs.__post_init__, which carries both fields
        # into death_monitoring, where the engine applies them.
        arm.runner.configs = replace(arm.runner.configs, enable_max_age_death=True, max_age_ticks=design.max_age_ticks)
        if design.brood_size != 1 or design.max_reproduction_events_per_lifetime is not None:
            # max_population is the soft carrying capacity (1 + b) N or more
            # (PopulationDesign), so a capacity refusal still stops the run.
            reproduction = replace(
                arm.runner.configs.reproduction,
                brood_size=design.brood_size,
                max_reproduction_events_per_lifetime=design.max_reproduction_events_per_lifetime,
            )
            arm.runner.configs = replace(arm.runner.configs, reproduction=reproduction)
        runner = arm.runner
        arm.runner = _refusal_counting_runner_class()(
            population=runner.population,
            world=runner.world,
            configs=runner.configs,
            nexus_layer=runner.nexus_layer,
            atp_ledger=runner.atp_ledger,
        )
    step = int(stride)
    organisms = tuple(
        replace(org, asexual_lineage=uniparental and (index % step == 0))
        for index, org in enumerate(arm.runner.population.organisms)
    )
    arm.runner.population = replace(arm.runner.population, organisms=organisms)
    if design.founder_program is None:
        check_founder_coding_prefixes(organisms, len(FOUNDER_PROGRAM))
    else:
        check_founder_homozygous_prefixes(organisms, len(FOUNDER_PROGRAM))
    return arm


def required_chamber_timeout_policy(spec: RealisedWPilotSpec) -> str:
    """The chamber timeout policy the registered unmated_outcrosser rule requires; refuse an unknown rule."""

    rule = spec.engine_config.get("unmated_outcrosser")
    policy = CHAMBER_TIMEOUT_FOR_UNMATED_OUTCROSSER.get(rule) if isinstance(rule, str) else None
    if policy is None:
        raise ConfigurationError(f"engine_config.unmated_outcrosser {rule!r} has no chamber timeout policy here.")
    return policy


def capacity_refusals(result: Any) -> int:
    """Births one engine step refused because the population was at its soft carrying capacity."""

    count = 0
    for trace in result.traces:
        for event in trace.events:
            if event.world_delta.get("reproduction_blocked_reason") in CAPACITY_REFUSAL_REASONS:
                count += 1
    return count


@functools.cache
def _refusal_counting_runner_class() -> type:
    """A PopulationRunner that records, per step, the births refused at capacity.

    ``run_generations`` discards each step's result; the discrete census
    model needs it, because any capacity refusal means the soft carrying
    capacity chose which offspring were born.
    """

    from codontrace.genesis.population_runner import PopulationRunner

    @dataclass(slots=True)
    class RefusalCountingRunner(PopulationRunner):
        capacity_refusals: list[int] = field(default_factory=list)

        def step_generation(self, *, seed: int | None = None, rng: Any = None) -> Any:
            result = PopulationRunner.step_generation(self, seed=seed, rng=rng)
            self.capacity_refusals.append(capacity_refusals(result))
            return result

    return RefusalCountingRunner


def thin_to_census(organisms: Sequence[Any], host_n: int, seed: int, generation: int) -> tuple[Any, ...]:
    """Keep ``host_n`` of the offspring, uniformly without replacement; all of them if there are no more.

    The draw is a Fisher-Yates shuffle of the sorted ids by the RNGManager fork
    ``jr5/e1/census/<generation>`` of the run seed, so it depends only on the
    seed, the generation and the set of ids. Kept organisms stay in the
    engine's order. No organism is copied.
    """

    from codontrace.rng import RNGManager

    if len(organisms) <= host_n:
        return tuple(organisms)
    ids = sorted(o.id for o in organisms)
    if len(set(ids)) != len(ids):
        raise PilotInvariantError("offspring ids are not unique.")
    RNGManager(seed=seed).fork(CENSUS_FORK.format(generation=generation)).shuffle(ids)
    keep = set(ids[:host_n])
    return tuple(o for o in organisms if o.id in keep)


def apply_census(arm: Any, host_n: int, seed: int, generation: int, *, endowment_atp: float | None = None) -> int:
    """Thin the population to ``host_n`` (see thin_to_census) and book the removed ATP; return the number removed.

    With ``endowment_atp`` (census re-endowment) every kept recruit then
    starts the next generation with exactly that runtime ATP: its remaining
    runtime ATP is debited to ``sink:jr5_census_thinning`` and the endowment
    is credited from ``source:jr5_census_endowment``, and the world ledger
    must still close.
    """

    from codontrace.genesis.atp import organism_atp_accounts

    runner = arm.runner
    organisms = runner.population.organisms
    kept = thin_to_census(organisms, host_n, seed, generation)
    if len(kept) == len(organisms) and endowment_atp is None:
        return 0
    if endowment_atp is not None:
        _reendow_recruits(kept, float(endowment_atp), tick=int(runner.population.generation))
    runner.population = replace(runner.population, organisms=kept)
    ledger = runner.atp_ledger
    mirrors = ledger.sync_accounts(
        organism_atp_accounts(kept), tick=int(runner.population.generation), close_to=CENSUS_THINNING_SINK
    )
    ledger.check(mirrors)
    return len(organisms) - len(kept)


def _reendow_recruits(kept: Sequence[Any], endowment: float, *, tick: int) -> None:
    """Set every kept recruit's runtime ATP to ``endowment`` with two booked entries (see apply_census)."""

    if not math.isfinite(endowment) or endowment <= 0.0:
        raise ConfigurationError("the census endowment must be a finite positive ATP amount.")
    for org in kept:
        account = org.atp_state
        remaining = account.runtime_available
        if remaining > 0.0:
            account.debit_runtime(
                remaining,
                tick=tick,
                organism_id=org.id,
                codon="000",
                action=CENSUS_THINNING_SINK.split(":", 1)[1],
                reason=CENSUS_REENDOWMENT_DEBIT_REASON,
            )
        account.credit_runtime(
            endowment,
            tick=tick,
            organism_id=org.id,
            codon="000",
            action=CENSUS_ENDOWMENT_SOURCE.split(":", 1)[1],
            reason=CENSUS_ENDOWMENT_SOURCE.split(":", 1)[1],
        )
        if account.runtime_available != endowment:
            raise PilotInvariantError(f"recruit {org.id} holds {account.runtime_available} ATP after re-endowment.")


def check_founder_coding_prefixes(founders: Sequence[Any], prefix_bits: int, codon_width: int = 3) -> None:
    """Boot check: every founder carries the same coding prefix on each homolog.

    The homologs are the even and odd codons of the genome (split_diploid_homologs);
    the coding prefix is the first ``prefix_bits`` bits (the shared program,
    before the mating locus and the recognition window). Identical prefixes
    across founders mean recombination between founders cannot make a new
    coding prefix; within a founder the two homologs may still differ.
    """

    from codontrace.genesis.birth import split_diploid_homologs

    if prefix_bits < 1 or prefix_bits % codon_width:
        raise ConfigurationError("the coding prefix must be a positive whole number of codons.")
    prefixes = set()
    for org in founders:
        bits = org.genome.to_compact()
        if len(bits) < prefix_bits:
            raise PilotInvariantError(f"founder {org.id} is shorter than the coding prefix.")
        prefixes.add(split_diploid_homologs(bits[:prefix_bits], codon_width))
    if len(prefixes) != 1:
        raise PilotInvariantError("founder homologs differ in their coding prefix.")


# ------------------------------------------------------------------ census


def _ledger_residual(arm: Any) -> float:
    ledger = arm.runner.atp_ledger
    if ledger is None:
        raise PilotInvariantError("the population has no world ATP ledger to check.")
    try:
        ledger.check()
    except Exception as exc:
        raise PilotInvariantError(f"world ATP ledger check failed: {exc}") from exc
    totals = ledger.totals()
    residual = totals["sources_in"] - totals["sinks_out"] - totals["agents"] - totals["reservoir"] - totals["clearing"]
    return float(residual)


def _fee_atp(arm: Any) -> float:
    total = 0.0
    for org in arm.runner.population.organisms:
        ledger = org.atp_state.runtime.to_dict().get("ledger", [])
        if isinstance(ledger, list):
            for entry in ledger:
                if isinstance(entry, dict) and entry.get("reason") == "outcross_runtime_cost":
                    total += float(entry.get("amount", 0.0))
    return total


def census_row(
    arm: Any, generation: int, seen: set[str], genome_length: int, seed: int, *, births: int | None = None
) -> dict[str, Any]:
    """Census of one generation: counts by type, asexual count, census, births, ledger and fee.

    ``births`` defaults to the ids not seen at an earlier census; the
    discrete census model passes the step's offspring count before thinning.
    """

    from codontrace.genesis.population import mating_type_census

    population = arm.runner.population
    sexual = arm.runner.configs.effective_sexual_config
    ids = [o.id for o in population.organisms]
    new = sum(1 for i in ids if i not in seen)
    seen.update(ids)
    lengths = sorted({len(o.genome.to_compact()) for o in population.organisms})
    counts = mating_type_census(population, seed=seed + 1, sexual=sexual)
    return {
        "kind": "generation",
        "generation": generation,
        "census": len(ids),
        "asexual": sum(1 for o in population.organisms if o.asexual_lineage),
        "counts": counts,
        "births": (new if births is None else births) if generation > 0 else 0,
        "genome_lengths": lengths,
        "genome_length_founders": genome_length,
        "ledger_residual": _ledger_residual(arm),
        "outcross_fee_atp": _fee_atp(arm),
    }


# Keys a smoke (blind) generation row keeps on disk: pooled checks only, no
# census, asexual, per-type or births count, so no series w could be fitted
# from. Births are left out because males place no offspring: with the sex
# ratio known, the births series gives the asexual share. They stay in memory
# for the births_present and census_is_thinned_offspring checks.
SMOKE_ROW_KEYS = (
    "kind",
    "generation",
    "genome_lengths",
    "genome_length_founders",
    "ledger_residual",
    "outcross_fee_atp",
    "parents_survived",
    "newborns_removed",
    "capacity_refusals",
    # Migration-on designs only: the immigrant count (the fixed M) and the
    # digest of the migration journal, never the immigrants' classes.
    "immigrants",
    "migration_digest",
)


def disk_row(row: Mapping[str, Any], mode: str) -> dict[str, Any]:
    """The public generation row: smoke keys only, marked blinded, in both modes.

    The full row, including estimates and the generation series, is written
    only under ``withheld/`` in pilot mode and is never printed.
    """

    kept = {k: row[k] for k in SMOKE_ROW_KEYS if k in row}
    kept["blinded"] = True
    return kept


def public_fit_row(fit_row: Mapping[str, Any], mode: str) -> dict[str, Any]:
    """The public fit row. Smoke already withholds estimates; pilot drops them too."""

    if mode != MODE_PILOT:
        return dict(fit_row)
    return {"kind": "fit", "seed": fit_row["seed"], "blinded": True}


def check_row(
    row: Mapping[str, Any],
    previous: Mapping[str, Any] | None,
    spec: RealisedWPilotSpec,
    soft_k: int,
    *,
    host_n: int | None = None,
    blinded: bool = False,
) -> list[str]:
    """Invariant names that hold for ``row``; raise PilotInvariantError at the first that does not.

    Blinded (smoke) runs check the same invariants on the full row in memory,
    but the error names only the invariant and the generation, never a count.
    """

    checked: list[str] = []

    def need(name: str, ok: bool, detail: str) -> None:
        if not ok:
            where = f"invariant {name} broke at generation {row.get('generation')}"
            raise PilotInvariantError(f"{where} (details withheld: blind run)" if blinded else f"{where}: {detail}")
        checked.append(name)

    numbers = [row["census"], row["asexual"], row["births"], row["ledger_residual"], row["outcross_fee_atp"]]
    need("finite", all(isinstance(v, (int, float)) and math.isfinite(float(v)) for v in numbers), f"{numbers}")
    census, asexual = int(row["census"]), int(row["asexual"])
    need("census_positive", census >= 1, f"census {census}")
    need("asexual_within_census", 0 <= asexual <= census, f"asexual {asexual} of {census}")
    need("census_within_soft_k", census <= soft_k, f"census {census} > soft K {soft_k}")
    need(
        "counts_sum_to_census",
        sum(row["counts"].values()) == census and row["counts"].get("asexual", 0) == asexual,
        f"{row['counts']}",
    )
    need(
        "genome_length_conserved", row["genome_lengths"] == [row["genome_length_founders"]], f"{row['genome_lengths']}"
    )
    need("ledger_residual", abs(float(row["ledger_residual"])) <= spec.max_ledger_residual, f"{row['ledger_residual']}")
    need("outcross_fee_zero", float(row["outcross_fee_atp"]) == 0.0, f"{row['outcross_fee_atp']}")
    if "parents_survived" in row:
        # Discrete census model (generation >= 1).
        need("parents_removed", row["parents_survived"] == 0, f"{row['parents_survived']} parents survived")
        need("newborns_kept", row["newborns_removed"] == 0, f"{row['newborns_removed']} newborns removed")
        need("no_capacity_refusal", row["capacity_refusals"] == 0, f"{row['capacity_refusals']} births refused")
        if host_n is None:
            raise ConfigurationError("a discrete census row is checked against the host N.")
        births = int(row["births"])
        immigrants = int(row.get("immigrants", 0))
        kept = census - immigrants
        need(
            "census_is_thinned_offspring",
            kept == min(births, host_n - immigrants) and row["thinned"] == births - kept,
            f"census {census}, offspring {births}, thinned {row['thinned']}, N {host_n}, immigrants {immigrants}",
        )
        if "migration" in row:
            journal = row["migration"]
            need(
                "migration_journal",
                isinstance(journal, list)
                and len(journal) == immigrants
                and all(isinstance(j, dict) and j.get("kind") == MIGRATION_ROW_KIND for j in journal),
                f"{immigrants} immigrants, journal {journal!r}",
            )
    for key in AUXILIARY_CHECK_KEYS:
        if key in row:
            need(key, row[key] == 0, f"{row[key]} violations")
    if previous is None:
        need("founder_share", asexual == round(spec.founder_share * census) and census >= 1, f"{asexual} of {census}")
    else:
        need("generation_step", row["generation"] == previous["generation"] + 1, "generation index")
        need(
            "births_present",
            int(row["births"]) >= 1,
            "no births: the population did not reproduce, so the asexual share cannot change",
        )
        was_fixed = previous["asexual"] == previous["census"]
        was_lost = previous["asexual"] == 0
        if "immigrants" not in row:
            # Immigrants from the founder pool re-seed both classes, so
            # fixation and loss are absorbing only without migration.
            need("fixation_absorbing", not was_fixed or asexual == census, "asexual line lost fixation")
            need("loss_absorbing", not was_lost or asexual == 0, "asexual line reappeared")
    return checked


# --------------------------------------------------------------------- fit


def load_fit(spec: RealisedWPilotSpec, root: str | Path | None = None) -> tuple[ModuleType, str]:
    """Load the registered fit file by path; refuse it unless its sha256 is the pinned one."""

    base = Path(root) if root is not None else Path(__file__).resolve().parents[3]
    path = base / spec.fit_implementation
    try:
        raw = path.read_bytes()
    except OSError as exc:
        raise ConfigurationError(f"registered fit {spec.fit_implementation} is not readable.") from exc
    digest = _sha256_bytes(raw)
    if digest != FIT_IMPLEMENTATION_SHA256:
        raise ConfigurationError("registered fit file does not match its pinned sha256.")
    module_spec = importlib.util.spec_from_file_location("_jr5_registered_e1_fit", path)
    if module_spec is None or module_spec.loader is None:
        raise ConfigurationError("registered fit file cannot be loaded.")
    module = importlib.util.module_from_spec(module_spec)
    module_spec.loader.exec_module(module)
    if getattr(module, "TOL", None) != spec.fit_tol or getattr(module, "MAX_ITER", None) != spec.fit_max_iter:
        raise ConfigurationError("registered fit tolerance or iteration cap disagrees with gate_e1.fit.")
    return module, digest


def fit_population(
    fit_module: ModuleType, spec: RealisedWPilotSpec, rows: Sequence[Mapping[str, Any]]
) -> tuple[float | None, int | None, int | None, bool]:
    """(log w, fixed generation, lost generation, converged) from the census rows.

    log w is the slope of the bias-reduced logit of asexual count out of
    census against generation over all generations 0 to T. Fixed: the first
    generation with count = census; lost: the first with count 0. A fit that
    does not converge raises for a population kept by the exclusion rule
    (gate_e1.fit.on_no_convergence) and gives None for an excluded one.
    """

    import numpy as np

    x = np.array([float(r["generation"]) for r in rows], dtype=float)
    k = np.array([float(r["asexual"]) for r in rows], dtype=float)
    n = np.array([float(r["census"]) for r in rows], dtype=float)
    fixed = next((int(r["generation"]) for r in rows if r["asexual"] == r["census"]), None)
    lost = next((int(r["generation"]) for r in rows if r["asexual"] == 0), None)
    excluded = fixed is not None and fixed < spec.gate.early_fixation_generation
    try:
        beta = fit_module.fit_logit(k, n, x, bias_reduced=True, tol=spec.fit_tol, max_iter=spec.fit_max_iter)
    except RuntimeError:
        if excluded:
            return None, fixed, lost, False
        raise
    slope = float(beta[1])
    if not math.isfinite(slope) or not math.isfinite(float(beta[0])):
        if excluded:
            return None, fixed, lost, False
        raise PilotInvariantError("the bias-reduced fit returned a non-finite estimate.")
    return slope, fixed, lost, True


def pilot_decision(spec: RealisedWPilotSpec, populations: Sequence[E1Population]) -> tuple[E1CellResult, bool]:
    """The E1 cell rule on the pilot block; the pilot passes exactly when that cell passes."""

    cell = evaluate_e1_pilot_cell(spec.gate, spec.sex_ratio, spec.host_n, populations, spec.seed_block)
    return cell, cell.passed


# ------------------------------------------------------------------ runner


class _Progress:
    def __init__(self, path: Path) -> None:
        self.path = path

    def write(self, event: str, **fields: Any) -> None:
        line = json.dumps({"ts": _now(), "event": event, **fields}, sort_keys=True, default=str)
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(line + "\n")
            fh.flush()


def _json_bytes(payload: Any) -> bytes:
    return (json.dumps(payload, sort_keys=True, indent=1, allow_nan=False) + "\n").encode("utf-8")


def _git_head(root: Path) -> str | None:
    head = root / ".git"
    try:
        if head.is_file():
            gitdir = Path(head.read_text(encoding="utf-8").split(":", 1)[1].strip())
            head = gitdir if gitdir.is_absolute() else root / gitdir
        ref = (head / "HEAD").read_text(encoding="utf-8").strip()
        if ref.startswith("ref: "):
            name = ref[5:]
            loose = head / name
            if loose.is_file():
                return loose.read_text(encoding="utf-8").strip()
            common = head / "commondir"
            base = (head / common.read_text(encoding="utf-8").strip()).resolve() if common.is_file() else head
            loose = base / name
            if loose.is_file():
                return loose.read_text(encoding="utf-8").strip()
            packed = base / "packed-refs"
            if packed.is_file():
                for line in packed.read_text(encoding="utf-8").splitlines():
                    if line.endswith(" " + name):
                        return line.split(" ", 1)[0]
            return None
        return ref
    except OSError:
        return None


def _mating_types(arm: Any, seed: int) -> dict[str, str]:
    """Mating type of every live organism, read as census_row reads it."""

    from codontrace.genesis.population import mating_type_of

    population = arm.runner.population
    sexual = arm.runner.configs.effective_sexual_config
    return {o.id: mating_type_of(population, o.id, seed=seed + 1, sexual=sexual) for o in population.organisms}


def _discrete_step(
    arm: Any,
    generation: int,
    host_n: int,
    seed: int,
    *,
    endowment_atp: float | None = None,
    design: PopulationDesign | None = None,
    pool: Sequence[Any] | None = None,
    per_mother_out: dict[str, int] | None = None,
) -> dict[str, Any]:
    """One discrete generation: one engine step, then the census of its offspring at N.

    During the step the engine's max-age death removes every organism alive
    at its start; the step's offspring are then thinned to N (thin_to_census).
    Returns the pooled step record checked by check_row.

    A v2 design (``design.founder_program`` set) adds the A1-A3 violation
    counts (jr5_v2.auxiliary_check_counts). With ``migrants_per_generation``
    M > 0 the census keeps N - M recruits and M immigrants from ``pool`` join
    after it (jr5_v2.apply_host_migration); the step then carries the
    immigrant count and one journal row per immigrant.

    ``per_mother_out``, when given, is filled with the step's offspring count
    per mother id (before thinning); the v2 H runs read their birth-rank
    signal from it. It does not change the returned step.
    """

    runner = arm.runner
    v2 = design is not None and design.founder_program is not None
    migrants = design.migrants_per_generation if design is not None else 0
    start_types = _mating_types(arm, seed) if v2 else {}
    start = {o.id for o in runner.population.organisms}
    known = start | {r.organism_id for r in runner.population.lineage}
    arm.run_generations(1)
    runner = arm.runner
    alive = {o.id for o in runner.population.organisms}
    records = [r for r in runner.population.lineage if r.organism_id not in known]
    born = {r.organism_id for r in records}
    if per_mother_out is not None:
        for r in records:
            if r.parent_id is not None:
                per_mother_out[r.parent_id] = per_mother_out.get(r.parent_id, 0) + 1
    refusals = runner.capacity_refusals[-1] if runner.capacity_refusals else 0
    step: dict[str, Any] = {
        "births": len(born),
        "parents_survived": len(start & alive),
        "newborns_removed": len(born - alive),
        "capacity_refusals": int(refusals),
    }
    step["thinned"] = (
        apply_census(arm, host_n - migrants, seed, generation, endowment_atp=endowment_atp) if alive else 0
    )
    if v2 and design is not None:
        per_mother: dict[str, int] = {}
        for r in records:
            if r.parent_id is not None:
                per_mother[r.parent_id] = per_mother.get(r.parent_id, 0) + 1
        recruit_types = _mating_types(arm, seed)
        actions = {o.id: executed_actions(o) for o in arm.runner.population.organisms}
        step.update(
            auxiliary_check_counts(
                start_types=start_types,
                births_per_mother=per_mother,
                recruit_types=recruit_types,
                recruit_actions=actions,
                brood_size=design.brood_size,
            )
        )
    if migrants and design is not None:
        if pool is None:
            raise ConfigurationError("host migration needs the frozen founder pool.")
        rows = apply_host_migration(arm, pool, migrants, seed, generation, birth_atp=design.birth_atp) if alive else []
        step["immigrants"] = len(rows)
        step["migration"] = rows
        step["migration_digest"] = canonical_digest(json.loads(json.dumps(rows)), prefix="jr5_migration_journal")
    return step


def _run_seed(
    spec: RealisedWPilotSpec,
    design: PopulationDesign,
    seed: int,
    host_n: int,
    horizon: int,
    fit_module: ModuleType,
    on_row: Callable[[dict[str, Any], list[str]], None],
    mode: str,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Run one population; ``on_row`` gets each full row (the caller writes disk_row of it).

    Under the discrete census model a generation with no offspring ends the
    population: a ``population_lost`` record is passed instead of a row, and
    the population is not a fit input.
    """

    _guard_boot(spec, mode, seed)
    arm = build_population(spec, design, seed, host_n, mode=mode)
    soft_k = design.soft_k(host_n)
    blinded = True
    founders = arm.runner.population.organisms
    lengths = {len(o.genome.to_compact()) for o in founders}
    if len(lengths) != 1:
        raise PilotInvariantError("founders differ in genome length.")
    genome_length = lengths.pop()
    pool = frozen_founder_pool(founders) if design.migrants_per_generation else None
    seen: set[str] = set()
    rows: list[dict[str, Any]] = []
    previous: dict[str, Any] | None = None
    lost_at: int | None = None
    for generation in range(horizon + 1):
        step: dict[str, int] | None = None
        if generation > 0:
            if design.discrete:
                if design.founder_program is not None:
                    step = _discrete_step(
                        arm,
                        generation,
                        host_n,
                        seed,
                        endowment_atp=design.birth_atp if design.census_reendowment else None,
                        design=design,
                        pool=pool,
                    )
                elif design.census_reendowment:
                    step = _discrete_step(arm, generation, host_n, seed, endowment_atp=design.birth_atp)
                else:
                    step = _discrete_step(arm, generation, host_n, seed)
            else:
                arm.run_generations(1)
        if step is not None and not arm.runner.population.organisms:
            marker = {"kind": "population_lost", "generation": generation, **step}
            checked = check_lost(marker, blinded=blinded)
            on_row(marker, checked)
            lost_at = generation
            break
        row = census_row(arm, generation, seen, genome_length, seed, births=None if step is None else step["births"])
        if step is not None:
            row.update(step)
        checked = check_row(row, previous, spec, soft_k, host_n=host_n, blinded=blinded)
        rows.append(row)
        on_row(row, checked)
        previous = row
    return rows, _fit_row(fit_module, spec, rows, seed, mode, lost_at)


def check_lost(marker: Mapping[str, Any], *, blinded: bool = False) -> list[str]:
    """A lost population (no offspring) must still have lost every parent to the max-age death."""

    if marker.get("births") != 0 or marker.get("parents_survived") != 0 or marker.get("newborns_removed") != 0:
        where = f"invariant parents_removed broke at generation {marker.get('generation')}"
        raise PilotInvariantError(f"{where} (details withheld: blind run)" if blinded else f"{where}: {dict(marker)}")
    return ["parents_removed"]


def _fit_row(
    fit_module: ModuleType,
    spec: RealisedWPilotSpec,
    rows: Sequence[Mapping[str, Any]],
    seed: int,
    mode: str,
    lost_at: int | None = None,
) -> dict[str, Any]:
    """The fit row. A lost population is not fitted. Smoke mode is blind: the fit runs, but the
    row holds no estimate, no convergence flag, no fixation or loss generation and no series."""

    if lost_at is None:
        log_w, fixed, lost, converged = fit_population(fit_module, spec, rows)
    else:
        log_w, fixed, lost, converged = None, None, None, False
    if mode not in (MODE_PILOT, MODE_V2_RUN):
        # No convergence flag either: an early stop can signal asexual fixation.
        return {
            "kind": "fit",
            "seed": seed,
            "log_w": None,
            "blinded": True,
            "population_lost_generation": lost_at,
        }
    return {
        "kind": "fit",
        "seed": seed,
        "log_w": log_w,
        "blinded": False,
        "fixed_generation": fixed,
        "lost_generation": lost,
        "converged": converged,
        "population_lost_generation": lost_at,
        "generations": [r["generation"] for r in rows],
        "asexual": [r["asexual"] for r in rows],
        "census": [r["census"] for r in rows],
    }


def _read_json(path: Path, what: str) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError) as exc:
        raise ConfigurationError(f"{what} is not readable JSON; it is never rewritten.") from exc


def _line(record: Mapping[str, Any]) -> str:
    return json.dumps(record, sort_keys=True, allow_nan=False) + "\n"


def _seed_bytes(
    spec: RealisedWPilotSpec,
    design: PopulationDesign,
    seed: int,
    host_n: int,
    horizon: int,
    fit_module: ModuleType,
    mode: str,
) -> tuple[bytes, dict[str, Any]]:
    """Run the seed again in memory: (the bytes its file would hold, its fit row)."""

    lines: list[str] = []
    _rows, fit_row = _run_seed(
        spec, design, seed, host_n, horizon, fit_module, lambda row, _c: lines.append(_line(disk_row(row, mode))), mode
    )
    lines.append(_line(public_fit_row(fit_row, mode)))
    return "".join(lines).encode("utf-8"), fit_row


def _verify_kept_seed(
    path: Path,
    seed: int,
    spec: RealisedWPilotSpec,
    soft_k: int,
    horizon: int,
    fit_module: ModuleType,
    mode: str,
    listed_sha256: str | None,
    *,
    host_n: int | None = None,
    design: PopulationDesign | None = None,
) -> dict[str, Any]:
    """A kept seed file is used only if it would be written again as it is.

    Pilot mode re-checks the stored rows and recomputes the fit row from them.
    A smoke file holds no census series to re-check, so the seed is run
    again in memory and must give the same bytes.
    """

    raw = path.read_bytes()
    if listed_sha256 is not None and _sha256_bytes(raw) != listed_sha256:
        raise ConfigurationError(f"{path.name} differs from the previous manifest; it is never rewritten.")
    if mode != MODE_PILOT:
        if design is None or host_n is None:
            raise ConfigurationError("a kept smoke seed is re-verified by running it again.")
        again, fit_row = _seed_bytes(spec, design, seed, host_n, horizon, fit_module, mode)
        if again != raw:
            raise ConfigurationError(f"{path.name} differs from a re-run of its seed; it is never rewritten.")
        return fit_row
    try:
        records = [json.loads(line) for line in raw.decode("utf-8").splitlines()]
    except (UnicodeError, ValueError) as exc:
        raise ConfigurationError(f"{path.name} is not JSON lines; it is never rewritten.") from exc
    if not records or not isinstance(records[-1], dict) or records[-1].get("kind") != "fit":
        raise ConfigurationError(f"{path.name} exists without its fit row; it is never rewritten.")
    stored = records[-1]
    if stored.get("seed") != seed:
        raise ConfigurationError(f"{path.name} holds the fit row of another seed.")
    body = records[:-1]
    lost_at: int | None = None
    if body and isinstance(body[-1], dict) and body[-1].get("kind") == "population_lost":
        marker = body.pop()
        lost_at = marker.get("generation")
        if lost_at != len(body) or lost_at < 1:
            raise ConfigurationError(f"{path.name} marks a population loss at the wrong generation.")
        check_lost(marker, blinded=True)
    rows = body
    expected = list(range(horizon + 1)) if lost_at is None else list(range(lost_at))
    if [r.get("generation") for r in rows] != expected:
        raise ConfigurationError(f"{path.name} does not hold generations 0 to {expected[-1] if expected else 0}.")
    previous: dict[str, Any] | None = None
    for row in rows:
        check_row(row, previous, spec, soft_k, host_n=host_n, blinded=True)
        previous = row
    if _fit_row(fit_module, spec, rows, seed, mode, lost_at) != stored:
        raise ConfigurationError(f"{path.name} fit row does not match its rows; it is never rewritten.")
    return dict(stored)


def _fsync_dir(directory: Path) -> None:
    fd = os.open(directory, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _atomic_write(path: Path, data: bytes, *, mode: int | None = None) -> None:
    """Write to a temporary name, sync, rename into place and sync the directory."""

    tmp = path.with_name(path.name + ".tmp")
    flags = os.O_WRONLY | os.O_CREAT | os.O_TRUNC
    fd = os.open(tmp, flags, 0o600 if mode is not None else 0o666)
    try:
        with os.fdopen(fd, "wb") as fh:
            fd = -1
            fh.write(data)
            fh.flush()
            os.fsync(fh.fileno())
    finally:
        if fd >= 0:
            os.close(fd)
    if mode is not None:
        os.chmod(tmp, mode)
    os.replace(tmp, path)
    if mode is not None:
        os.chmod(path, mode)
    _fsync_dir(path.parent)


def _manifest(out: Path, run_info: Mapping[str, Any]) -> dict[str, Any]:
    files: list[dict[str, Any]] = []
    for path in sorted(p for p in out.rglob("*") if p.is_file() and p.name != "manifest.json"):
        if path.name in GATE_OUTPUT_NAMES:
            continue
        files.append(
            {"path": path.relative_to(out).as_posix(), "sha256": _sha256_file(path), "bytes": path.stat().st_size}
        )
    # The body is the scientific files: not the log, and not the kept copies of
    # killed or failed attempts, so a resumed run has the same body digest as
    # a one-shot run.
    body = [
        f
        for f in files
        if f["path"] not in ("progress.log", PRIVATE_LOG_NAME) and not _ATTEMPT_COPY.search(str(f["path"]))
    ]
    return {
        "schema": RUN_SCHEMA,
        "run": dict(run_info),
        "files": files,
        "body_digest": canonical_digest({"files": body}, prefix="jr5_realised_w_pilot_body"),
    }


def _previous_manifest_shas(out: Path, *, required: bool = False) -> dict[str, str]:
    path = out / "manifest.json"
    if not path.exists():
        if required:
            raise ConfigurationError("manifest.json is missing; the gate fails.")
        return {}
    stored = _read_json(path, "manifest.json")
    files = stored.get("files") if isinstance(stored, dict) else None
    if not isinstance(files, list):
        raise ConfigurationError("manifest.json has no file list; it is never rewritten.")
    shas: dict[str, str] = {}
    for entry in files:
        if (
            not isinstance(entry, dict)
            or not isinstance(entry.get("path"), str)
            or not isinstance(entry.get("sha256"), str)
        ):
            raise ConfigurationError("manifest.json file entries must name a path and a sha256.")
        shas[entry["path"]] = entry["sha256"]
    return shas


def _populations_csv(run_seeds: Sequence[int], fits: Mapping[int, Mapping[str, Any]], mode: str) -> bytes:
    """Public table: seed and a completion flag only. Estimates stay in withheld files."""

    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(["seed", "complete"])
    for seed in run_seeds:
        writer.writerow([seed, "yes" if seed in fits else "no"])
    return buffer.getvalue().encode("utf-8")


def _withheld_seed_path(out: Path, seed: int) -> Path:
    return out / WITHHELD_DIRNAME / f"seed-{seed}.jsonl"


def _public_seed_path(out: Path, seed: int) -> Path:
    return out / "seeds" / f"seed-{seed}.jsonl"


def _series_from_rows(rows: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    series: list[dict[str, Any]] = []
    for row in rows:
        if not isinstance(row, Mapping):
            continue
        if row.get("kind") not in ("generation", "population_lost", "census_row"):
            continue
        series.append(
            {
                "kind": row.get("kind"),
                "generation": row.get("generation"),
                "births": row.get("births"),
                "census": row.get("census"),
                "asexual": row.get("asexual"),
            }
        )
    return series


def _fits_and_series_from_withheld(
    out: Path, seeds: Sequence[int], listed: Mapping[str, str]
) -> tuple[dict[int, dict[str, Any]], dict[int, list[dict[str, Any]]]]:
    fits: dict[int, dict[str, Any]] = {}
    series: dict[int, list[dict[str, Any]]] = {}
    if not (out / "manifest.json").is_file():
        raise ConfigurationError("manifest.json is missing; the gate fails.")
    for seed in seeds:
        path = _withheld_seed_path(out, seed)
        if not path.is_file():
            raise ConfigurationError(f"withheld seed file {seed} is missing; the gate fails.")
        raw = path.read_bytes()
        rel = f"{WITHHELD_DIRNAME}/seed-{seed}.jsonl"
        expected = listed.get(rel)
        if expected is None:
            raise ConfigurationError(f"manifest.json has no entry for {rel}; the gate fails.")
        if _sha256_bytes(raw) != expected:
            raise ConfigurationError(f"withheld seed file {seed} does not match the run manifest.")
        try:
            records = [json.loads(line) for line in raw.decode("utf-8").splitlines()]
        except (UnicodeError, ValueError) as exc:
            raise ConfigurationError(f"withheld seed file {seed} is not JSON lines.") from exc
        if not records or not isinstance(records[-1], dict) or records[-1].get("kind") != "fit":
            raise ConfigurationError(f"withheld seed file {seed} has no fit row.")
        fit = records[-1]
        if fit.get("seed") != seed:
            raise ConfigurationError(f"withheld seed file {seed} holds the fit row of another seed.")
        fits[int(seed)] = dict(fit)
        series[int(seed)] = _series_from_rows(records[:-1])
    return fits, series


def commitment_payload(
    fits: Mapping[int, Mapping[str, Any]],
    series: Mapping[int, Sequence[Mapping[str, Any]]],
    run_info: Mapping[str, Any],
    spec: RealisedWPilotSpec,
) -> dict[str, Any]:
    """The committed object: fit records, generation series, run.json fields, analysis spec."""

    records = []
    for seed in sorted(fits):
        row = fits[seed]
        records.append(
            {
                "seed": seed,
                **{key: row.get(key) for key in WITHHELD_FIT_KEYS if key != "seed"},
                "series": list(series.get(seed, ())),
            }
        )
    return {
        "run": {
            "design_digest": run_info.get("design_digest"),
            "fit_sha256": run_info.get("fit_sha256"),
            "host_n": run_info.get("host_n"),
            "horizon": run_info.get("horizon"),
            "git_head": run_info.get("git_head"),
            "mode": run_info.get("mode"),
            "attempt": run_info.get("attempt"),
            "pinned_code_sha": run_info.get("pinned_code_sha"),
            "seed_block": list(spec.seed_block),
            **{key: run_info[key] for key in ("rerun_after_fix", "tester_approval") if run_info.get(key)},
        },
        "spec": {
            "constants_sha256": spec.gate.constants_sha256,
            "prereg_plan_digest": spec.gate.prereg_manifest_sha256,
            "seed_block": list(spec.seed_block),
            "host_n": spec.host_n,
            "horizon": spec.horizon,
            "bounds": list(spec.bounds),
        },
        "records": records,
    }


def withheld_commitment_digest(
    fits: Mapping[int, Mapping[str, Any]],
    series: Mapping[int, Sequence[Mapping[str, Any]]],
    run_info: Mapping[str, Any],
    spec: RealisedWPilotSpec,
) -> str:
    """SHA-256 commitment of the withheld payload (canonical encoding)."""

    return canonical_digest(commitment_payload(fits, series, run_info, spec), prefix=COMMITMENT_PREFIX)


def write_withheld_commitment(
    out: Path,
    fits: Mapping[int, Mapping[str, Any]],
    series: Mapping[int, Sequence[Mapping[str, Any]]],
    run_info: Mapping[str, Any],
    spec: RealisedWPilotSpec,
) -> dict[str, Any]:
    """Write commitment.json (digest and seed list only, no estimates)."""

    body = {
        "schema": COMMITMENT_SCHEMA,
        "seeds": [int(s) for s in sorted(fits)],
        "digest": withheld_commitment_digest(fits, series, run_info, spec),
    }
    _atomic_write(out / "commitment.json", _json_bytes(body))
    return body


def official_block() -> tuple[int, int]:
    """The official pilot block: the v2 one inside a v2 lock scope, else 13201-13240."""

    return V2_PILOT_BLOCK if active_v2_lock() is not None else OFFICIAL_PILOT_BLOCK


def official_seed_set() -> set[int]:
    first, last = official_block()
    return set(range(first, last + 1))


def official_overlap(seeds: Sequence[object]) -> list[int]:
    """Official-block seeds in ``seeds``. A non-int seed is refused."""

    official = official_seed_set()
    found: list[int] = []
    for item in seeds:
        if isinstance(item, bool) or not isinstance(item, int):
            raise ConfigurationError(f"seed {item!r} is not an int.")
        if item in official:
            found.append(item)
    return found


_SHA40 = re.compile(r"^[0-9a-f]{40}$")


def check_run_against_constants(run_info: Mapping[str, Any], spec: RealisedWPilotSpec) -> None:
    """For an official block, compare design and fit sha to the module constants, not to run.json itself."""

    seeds = run_info.get("seeds")
    if not isinstance(seeds, Sequence) or not official_overlap(list(seeds)):
        return
    official_design = pilot_design()
    if official_design is None:
        raise ConfigurationError("the official pilot design is not decided.")
    if run_info.get("design_digest") != official_design.digest():
        raise ConfigurationError("run design digest does not match PILOT_POPULATION_DESIGN.")
    if run_info.get("fit_sha256") != FIT_IMPLEMENTATION_SHA256:
        raise ConfigurationError("run fit sha does not match FIT_IMPLEMENTATION_SHA256.")
    if run_info.get("horizon") != spec.horizon:
        raise ConfigurationError("run horizon does not match the pinned specification.")
    if run_info.get("host_n") != spec.host_n:
        raise ConfigurationError("run host N does not match the pinned specification.")


def _git_out(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", "-C", str(repo), *args], check=False, capture_output=True, text=True)


def _is_commit(repo: Path, sha: object) -> bool:
    if not isinstance(sha, str) or not _SHA40.match(sha):
        return False
    probe = _git_out(repo, "rev-parse", "--verify", "--quiet", f"{sha}^{{commit}}")
    return probe.returncode == 0 and probe.stdout.strip() == sha


def _is_ancestor(repo: Path, older: str, newer: str) -> bool:
    return _git_out(repo, "merge-base", "--is-ancestor", older, newer).returncode == 0


def check_tester_approval(
    approval: str,
    root: str | Path | None = None,
    *,
    test_id: str,
    entry: Mapping[str, str],
    repo: str | Path | None = None,
) -> None:
    """Require a reviewed tester commit that approves this exact defect entry.

    ``approval`` must be a 40-hex commit in the pinned checkout (``repo`` in
    tests), a strict ancestor of its HEAD, that adds a tester record under
    ``docs/reviews/jr5/`` naming the exact pytest node id and the sha256 of the
    DEVIATIONS defect entry. A path, a free-text reference, HEAD itself, or a
    commit that adds no such record is refused. The entry's pre-fix and
    post-fix shas must be commits, pre an ancestor of post, post an ancestor
    of HEAD, and the post-fix tree must contain the named test. ``root`` is
    not consulted: a caller tree cannot supply its own approval.
    """

    base = Path(repo) if repo is not None else PINNED_CHECKOUT_ROOT
    if not isinstance(approval, str) or not _SHA40.match(approval):
        raise ConfigurationError("tester approval must be the 40-hex sha of a reviewed tester commit.")
    if not _is_commit(base, approval):
        raise ConfigurationError("tester approval sha is not a commit in the pinned checkout.")
    head = _git_out(base, "rev-parse", "HEAD").stdout.strip()
    if approval == head or not _is_ancestor(base, approval, head):
        raise ConfigurationError("tester approval must be a reviewed commit that precedes the launched code.")
    added = _git_out(base, "diff-tree", "--no-commit-id", "--root", "-r", "--diff-filter=A", "--name-only", approval)
    records = [name for name in added.stdout.split() if name.startswith(TESTER_RECORD_DIR)]
    entry_sha = entry.get("entry_sha256")
    approved = False
    for rel in records:
        body = _git_out(base, "show", f"{approval}:{rel}").stdout.splitlines()
        tests = {m.group(1) for line in body if (m := TESTER_TEST_LINE.match(line.rstrip()))}
        digests = {m.group(1) for line in body if (m := TESTER_ENTRY_LINE.match(line.rstrip()))}
        if tests == {test_id} and digests == {entry_sha}:
            approved = True
    if not approved:
        raise ConfigurationError(
            "tester approval commit adds no tester record naming this exact test id and defect entry digest."
        )
    pre, post = entry.get("pre"), entry.get("post")
    if not _is_commit(base, pre) or not _is_commit(base, post):
        raise ConfigurationError("the defect entry's pre-fix and post-fix shas must be commits in the pinned checkout.")
    assert isinstance(pre, str) and isinstance(post, str)
    if pre == post or not _is_ancestor(base, pre, post) or not _is_ancestor(base, post, head):
        raise ConfigurationError("the pre-fix sha must precede the post-fix sha, which must precede the launched code.")
    test_file, _, test_name = test_id.partition("::")
    func = test_name.split("::")[-1].split("[")[0]
    shown = _git_out(base, "show", f"{post}:{test_file}")
    if shown.returncode != 0 or not re.search(rf"^\s*def {re.escape(func)}\(", shown.stdout, re.M):
        raise ConfigurationError("the post-fix commit does not contain the named engine test.")


def e1_instrument_failure_recorded(root: str | Path | None = None) -> bool:
    """True once a post-pilot DEVIATIONS entry records E1 as an instrument failure."""

    roots = [PINNED_CHECKOUT_ROOT]
    if root is not None:
        roots.append(Path(root))
    for base in roots:
        log_path = base / DEVIATIONS_RELPATH
        if not log_path.is_file():
            continue
        for entry in deviations_log_entries(read_deviations_log(log_path)):
            for line in entry.splitlines():
                m = E1_INSTRUMENT_FAILURE_HEADING.match(line)
                if m and date.fromisoformat(m.group(1)) > OFFICIAL_PILOT_DATE:
                    return True
    return False


def official_engine_defect_entry(root: str | Path | None, test_id: str) -> dict[str, str] | None:
    """A post-pilot DEVIATIONS entry that names the exact pytest node id and records pre-fail / post-pass shas."""

    if not test_id or "::" not in test_id:
        return None
    roots = [PINNED_CHECKOUT_ROOT]
    if root is not None:
        roots.append(Path(root))
    for base in roots:
        log_path = base / DEVIATIONS_RELPATH
        if not log_path.is_file():
            continue
        for entry in deviations_log_entries(read_deviations_log(log_path)):
            heading = None
            for line in entry.splitlines():
                heading = ENGINE_DEFECT_HEADING.match(line)
                if heading:
                    break
            if heading is None:
                continue
            try:
                entry_date = date.fromisoformat(heading.group(1))
            except ValueError:
                continue
            if entry_date <= OFFICIAL_PILOT_DATE:
                continue
            named = pre = post = None
            for line in entry.splitlines():
                text = line.rstrip()
                m = ENGINE_DEFECT_TEST_LINE.match(text)
                if m and m.group(1) == test_id:
                    named = m.group(1)
                m = ENGINE_DEFECT_PRE_LINE.match(text)
                if m:
                    pre = m.group(1)
                m = ENGINE_DEFECT_POST_LINE.match(text)
                if m:
                    post = m.group(1)
            if named and pre and post:
                return {
                    "test_id": named,
                    "pre": pre,
                    "post": post,
                    "date": heading.group(1),
                    "entry_sha256": _sha256_bytes(entry.encode("utf-8")),
                }
    return None


def commitments_block(run_info: Mapping[str, Any], spec: RealisedWPilotSpec) -> tuple[int, int]:
    seeds = list(run_info.get("seeds") or spec.seeds)
    if official_overlap(seeds):
        return official_block()
    return (int(min(seeds)), int(max(seeds)))


def verify_official_remote_anchor(
    run_info: Mapping[str, Any],
    spec: RealisedWPilotSpec,
    digest: str,
    *,
    commitments_repo: str | Path | None,
    commitments_remote: str | None,
    commitments_branch: str,
    recorded_tip: str | None,
    required: bool,
) -> dict[str, Any] | None:
    """For an official block (or when required), compare the digest to jr5/commitments on the remote."""

    seeds = list(run_info.get("seeds") or [])
    official = bool(official_overlap(seeds))
    if not official and not required:
        return None
    if not commitments_repo or not commitments_remote:
        raise ConfigurationError("an official pilot gate must compare the digest to jr5/commitments on the remote.")
    attempt = run_info.get("attempt")
    if not isinstance(attempt, int) or isinstance(attempt, bool) or attempt < 1:
        raise ConfigurationError("run.json has no official attempt number.")
    if official:
        check_official_attempt_binding(run_info, int(attempt))
    if not isinstance(recorded_tip, str) or not recorded_tip:
        raise ConfigurationError(
            "the external sidecar has no recorded commitments tip from the record step; the gate fails."
        )
    block = commitments_block(run_info, spec)
    anchored = verify_remote_anchor(
        commitments_repo,
        block=block,
        attempt=int(attempt),
        digest=digest,
        remote=commitments_remote,
        branch=commitments_branch,
        recorded_tip=recorded_tip,
    )
    if official:
        present = remote_attempts(commitments_repo, block=block, remote=commitments_remote, branch=commitments_branch)
        later = [a for a in present if a > int(attempt)]
        if later:
            raise ConfigurationError(f"jr5/commitments also anchors later attempts {later}; refused.")
        if set(range(1, int(attempt) + 1)) - set(present):
            raise ConfigurationError("jr5/commitments attempts for this block are not contiguous; refused.")
    return anchored


def check_official_attempt_binding(run_info: Mapping[str, Any], attempt: int) -> None:
    """Bind the run's attempt number to the official count (P2) and the E1 decision (P7).

    The attempt must equal the official completions declared before this run
    plus one, and may not exceed two. No official attempt is accepted once
    E1 is recorded as an instrument failure. Attempt 2 also needs the
    post-pilot engine-defect entry and a verified tester approval, both
    recorded in run.json at launch and re-checked here.

    Inside a v2 lock scope the official block is the v2 pilot block
    (14201-14240). It has one commitment attempt and no rerun fields, as at
    launch (``require_official_pilot_attempt``); the v1 E1 decision and the
    v1 run count cover 13201-13240 only and are not consulted for it.
    """

    if active_v2_lock() is not None:
        seeds = run_info.get("seeds")
        if official_block() != V2_PILOT_BLOCK or not isinstance(seeds, list) or not seeds:
            raise ConfigurationError("a v2 attempt binding needs the run's seeds on the v2 pilot block.")
        if len(official_overlap(seeds)) != len(seeds):
            raise ConfigurationError("a v2 pilot run with seeds outside 14201-14240 is refused.")
        if attempt != 1:
            raise ConfigurationError(
                f"the v2 realised-w pilot has one commitment attempt; attempt {attempt} is refused."
            )
        if run_info.get("rerun_after_fix") or run_info.get("tester_approval"):
            raise ConfigurationError("the v2 realised-w pilot has no rerun path; a second attempt is refused.")
        return
    if e1_instrument_failure_recorded():
        raise ConfigurationError(
            "E1 is recorded as an instrument failure; no official 13201-13240 attempt is accepted (no same-seed rerun)."
        )
    expected = official_pilot_run_count(None) + 1
    if attempt != expected:
        raise ConfigurationError(
            f"run.json attempt {attempt} is not the official attempt {expected} (declared runs plus this one)."
        )
    if attempt > MAX_OFFICIAL_PILOT_ATTEMPTS:
        raise ConfigurationError("an official attempt above two is refused.")
    if attempt >= 2:
        test_id = run_info.get("rerun_after_fix")
        approval = run_info.get("tester_approval")
        entry = official_engine_defect_entry(None, test_id) if isinstance(test_id, str) else None
        if entry is None or not isinstance(approval, str):
            raise ConfigurationError(
                "official attempt 2 needs the engine-defect entry and the tester approval in run.json."
            )
        check_tester_approval(approval, test_id=str(test_id), entry=entry)


def write_commitment_anchor(path: str | Path, digest: str, **meta: Any) -> dict[str, Any]:
    """Write the digest to an external anchor file (outside the run directory)."""

    if RECORDED_TIP_KEYS & set(meta):
        raise ConfigurationError("only the record step writes the recorded commitments tip.")
    return _write_anchor_sidecar(path, digest, **meta)


RECORDED_TIP_KEYS = frozenset({"commitments_tip", "commitments_rel"})


def _write_anchor_sidecar(path: str | Path, digest: str, **meta: Any) -> dict[str, Any]:
    dest = Path(path)
    if dest.exists() and dest.is_dir():
        dest = dest / "commitment.anchor.json"
    body: dict[str, Any] = {"schema": ANCHOR_SCHEMA, "digest": digest}
    body.update(meta)
    dest.parent.mkdir(parents=True, exist_ok=True)
    _atomic_write(dest, _json_bytes(body))
    return body


def read_commitment_anchor(path: str | Path) -> str:
    """Return the anchored digest, or raise if the anchor is missing or malformed."""

    stored = _read_json(Path(path), "commitment anchor")
    if stored.get("schema") != ANCHOR_SCHEMA:
        raise ConfigurationError("commitment anchor has the wrong schema.")
    digest = stored.get("digest")
    if not isinstance(digest, str) or not digest:
        raise ConfigurationError("commitment anchor has no digest.")
    return digest


def verify_withheld_commitment(
    out_dir: str | Path,
    fits: Mapping[int, Mapping[str, Any]],
    series: Mapping[int, Sequence[Mapping[str, Any]]],
    run_info: Mapping[str, Any],
    spec: RealisedWPilotSpec,
    *,
    anchor: str | Path,
    commitments_repo: str | Path | None = None,
    commitments_remote: str | None = None,
    commitments_branch: str = COMMITMENTS_BRANCH,
    require_remote: bool | None = None,
) -> str:
    """Return the stored digest, or raise if it does not match the payload or the official remote.

    Official blocks are compared to jr5/commitments on the remote (exactly one
    anchor per block and attempt). A local sidecar is not enough: rewriting
    withheld files and regenerating commitment.json, the manifest and a local
    anchor with this module's own functions must still fail.
    """

    out = Path(out_dir)
    if not (out / "manifest.json").is_file():
        raise ConfigurationError("manifest.json is missing; the gate fails.")
    stored = _read_json(out / "commitment.json", "commitment.json")
    digest = withheld_commitment_digest(fits, series, run_info, spec)
    if stored.get("schema") != COMMITMENT_SCHEMA:
        raise ConfigurationError("commitment.json has the wrong schema.")
    if stored.get("digest") != digest:
        raise ConfigurationError("withheld-fit commitment does not match the seed files.")
    if stored.get("seeds") != [int(s) for s in sorted(fits)]:
        raise ConfigurationError("commitment.json seed list does not match the seed files.")
    listed = _previous_manifest_shas(out, required=True)
    commit_sha = listed.get("commitment.json")
    if commit_sha is None:
        raise ConfigurationError("manifest.json has no entry for commitment.json; the gate fails.")
    if _sha256_file(out / "commitment.json") != commit_sha:
        raise ConfigurationError("commitment.json differs from the run manifest.")
    anchor_record = _read_json(Path(anchor), "commitment anchor")
    if anchor_record.get("schema") != ANCHOR_SCHEMA:
        raise ConfigurationError("commitment anchor has the wrong schema.")
    anchored = anchor_record.get("digest")
    if not isinstance(anchored, str) or not anchored:
        raise ConfigurationError("commitment anchor has no digest.")
    if anchored != digest:
        raise ConfigurationError("commitment digest does not match the external anchor.")
    check_run_against_constants(run_info, spec)
    # Only the record step writes this, to the external sidecar; run.json is never trusted for it.
    recorded_tip = anchor_record.get("commitments_tip")
    official = bool(official_overlap(list(run_info.get("seeds") or [])))
    must_remote = official if require_remote is None else require_remote
    verify_official_remote_anchor(
        run_info,
        spec,
        digest,
        commitments_repo=commitments_repo,
        commitments_remote=commitments_remote,
        commitments_branch=commitments_branch,
        recorded_tip=recorded_tip if isinstance(recorded_tip, str) else None,
        required=must_remote,
    )
    return digest


def adopt_recorded_precommitment_gate(record_path: str | Path | None = None) -> dict[str, Any]:
    """Return the already-recorded gate of the first official pilot, without recomputing it.

    That run (head d5c1a3a) has no commitment.json. Its gate was computed at
    17c246a and recorded in the 868ec96 DEVIATIONS entry. A later path must
    not compute a different decision.
    """

    recorded: dict[str, Any] = {
        "schema": "jr5_realised_w_pilot_precommitment_gate",
        "run_head": PRECOMMITMENT_PILOT_HEAD,
        "outcome": "fail",
        "pilot_passed": False,
        "decision_written": True,
        "n_used": 40,
        "excluded": 0,
        "extinct": 0,
        "cap_exceeded": False,
        "commitment": None,
        "digest": PRECOMMITMENT_GATE_DIGEST,
        "adopted": True,
    }
    if record_path is None:
        return recorded
    path = Path(record_path)
    if not path.is_file():
        raise ConfigurationError(f"no recorded precommitment gate at {path}.")
    stored = _read_json(path, "recorded precommitment gate")
    digest = stored.get("digest") or stored.get("record_digest") or stored.get("gate_digest")
    if digest != PRECOMMITMENT_GATE_DIGEST:
        raise ConfigurationError("recorded precommitment gate digest does not match the DEVIATIONS entry.")
    if stored.get("pilot_passed") is True or (stored.get("cell") or {}).get("passed") is True:
        raise ConfigurationError("recorded precommitment gate cannot be a pass; the recorded outcome is fail.")
    recorded["record"] = str(path)
    return recorded


def is_precommitment_pilot_run(out_dir: str | Path) -> bool:
    """True for the finished official pilot that has no commitment (head d5c1a3a)."""

    out = Path(out_dir)
    if (out / "commitment.json").is_file():
        return False
    run_path = out / "run.json"
    if not run_path.is_file():
        return False
    run_info = _read_json(run_path, "run.json")
    if not isinstance(run_info, dict):
        return False
    return run_info.get("git_head") == PRECOMMITMENT_PILOT_HEAD and run_info.get("mode") == MODE_PILOT


def load_pinned_realised_w_pilot_spec() -> RealisedWPilotSpec:
    """Load the analysis specification from this checkout, never from a caller --root."""

    spec = load_realised_w_pilot_spec(PINNED_CHECKOUT_ROOT)
    return v2_realised_w_pilot_spec(spec) if active_v2_lock() is not None else spec


def write_pilot_gate(
    out_dir: str | Path,
    *,
    anchor: str | Path,
    root: str | Path | None = None,
    spec: RealisedWPilotSpec | None = None,
    commitments_repo: str | Path | None = None,
    commitments_remote: str | None = None,
    commitments_branch: str = COMMITMENTS_BRANCH,
    require_remote: bool | None = None,
) -> dict[str, Any]:
    """Verify the withheld commitment against the external anchor, then write result.json.

    This is the only path that writes a readable pilot decision. ``run_pilot``
    does not call it. Official launchers must run the two steps separately so
    the commitment can be checked before the decision is opened.

    The analysis specification is loaded from the pinned checkout of this
    module, not from ``root``, unless the caller passes ``spec`` (tests).
    ``root`` is accepted only so older official wrappers keep the same
    signature; it is not used to choose bounds or the rule.

    A population that died out before the horizon is not fitted. It is an
    exclusion and counts toward the exclusion cap (DEVIATIONS.md, 2026-11-28
    entry on extinction before T); above the cap the cell, and so the pilot,
    fails.

    The already-run official pilot that has no commitment is not handled
    here: use ``adopt_recorded_precommitment_gate``.
    """

    if spec is None:
        pilot_spec = load_pinned_realised_w_pilot_spec()
        if root is not None:
            other = load_realised_w_pilot_spec(root)
            if (
                other.gate.constants_sha256 != pilot_spec.gate.constants_sha256
                or other.gate.prereg_manifest_sha256 != pilot_spec.gate.prereg_manifest_sha256
                or other.bounds != pilot_spec.bounds
                or other.seed_block != pilot_spec.seed_block
            ):
                raise ConfigurationError(
                    "the analysis specification at --root differs from the pinned specification; the gate fails."
                )
    else:
        pilot_spec = spec
    out = Path(out_dir)
    if is_precommitment_pilot_run(out):
        raise ConfigurationError(
            "this run has no commitment; adopt the recorded precommitment gate rather than recomputing it."
        )
    if not (out / "manifest.json").is_file():
        raise ConfigurationError("manifest.json is missing; the gate fails.")
    run_info = _read_json(out / "run.json", "run.json")
    listed = _previous_manifest_shas(out, required=True)
    for key in ("run.json", "commitment.json"):
        if key not in listed:
            raise ConfigurationError(f"manifest.json has no entry for {key}; the gate fails.")
    ignore = {"progress.log", PRIVATE_LOG_NAME}
    for rel, sha in listed.items():
        if rel in ignore:
            continue
        path = out / rel
        if not path.is_file() or _sha256_file(path) != sha:
            raise ConfigurationError(f"{rel} does not match the run manifest.")
    missing = [s for s in pilot_spec.seeds if not _withheld_seed_path(out, s).is_file()]
    if missing:
        raise ConfigurationError(f"the run is missing withheld seed files {missing}; the gate needs the whole block.")
    fits, series = _fits_and_series_from_withheld(out, list(pilot_spec.seeds), listed)
    digest = verify_withheld_commitment(
        out,
        fits,
        series,
        run_info,
        pilot_spec,
        anchor=anchor,
        commitments_repo=commitments_repo,
        commitments_remote=commitments_remote,
        commitments_branch=commitments_branch,
        require_remote=require_remote,
    )
    committed = commitment_payload(fits, series, run_info, pilot_spec)
    check_run_against_constants(committed["run"] | {"seeds": run_info.get("seeds")}, pilot_spec)
    if committed["spec"]["constants_sha256"] != pilot_spec.gate.constants_sha256:
        raise ConfigurationError("the pinned analysis specification does not match the committed payload.")
    progress = _Progress(out / "progress.log")
    lost_populations = sorted(s for s, f in fits.items() if f.get("population_lost_generation") is not None)
    summary: dict[str, Any] = {
        "mode": MODE_PILOT,
        "seeds_done": len(fits),
        "decision_written": False,
        "commitment": digest,
    }
    if lost_populations:
        summary["populations_lost"] = len(lost_populations)
    populations = [
        E1Population(
            seed=s,
            log_w=fits[s].get("log_w"),
            fixed_generation=fits[s].get("fixed_generation"),
            lost_generation=fits[s].get("lost_generation"),
            extinct_generation=fits[s].get("population_lost_generation"),
        )
        for s in sorted(fits)
    ]
    cell, passed = pilot_decision(pilot_spec, populations)
    result: dict[str, Any] = {
        "schema": RESULT_SCHEMA,
        "constants_sha256": pilot_spec.gate.constants_sha256,
        "prereg_plan_digest": pilot_spec.gate.prereg_manifest_sha256,
        "design_digest": run_info.get("design_digest"),
        "fit_sha256": run_info.get("fit_sha256"),
        "cell": cell.to_record(),
        "pilot_passed": passed,
        "on_fail": pilot_spec.on_fail,
        "max_reruns_after_fix": pilot_spec.max_reruns_after_fix,
        "confirmatory": False,
        "enters_claims": False,
        "commitment": digest,
    }
    result["digest"] = canonical_digest(
        {k: v for k, v in result.items() if k != "digest"}, prefix="jr5_realised_w_pilot_result"
    )
    _atomic_write(out / "result.json", _json_bytes(result))
    _write_gate_manifest(out, result=result, commitment=digest)
    verify_gate_result(
        out,
        anchor=anchor,
        spec=pilot_spec,
        commitments_repo=commitments_repo,
        commitments_remote=commitments_remote,
        commitments_branch=commitments_branch,
        require_remote=require_remote,
    )
    summary.update(decision_written=True, pilot_passed=passed, ratio_ci90=cell.ratio_ci90())
    progress.write(
        "decision",
        pilot_passed=passed,
        ratio_ci90=cell.ratio_ci90(),
        excluded=len(cell.excluded_seeds),
        cap_exceeded=cell.exclusion_cap_exceeded,
    )
    return summary


GATE_MANIFEST_NAME = "gate-manifest.json"
GATE_MANIFEST_SCHEMA = "jr5_realised_w_pilot_gate_manifest_v1"


def _write_gate_manifest(out: Path, *, result: Mapping[str, Any], commitment: str) -> dict[str, Any]:
    """Record the result file digest so a later check can compare it to the run artefacts."""

    body = {
        "schema": GATE_MANIFEST_SCHEMA,
        "result_sha256": _sha256_file(out / "result.json"),
        "result_digest": result["digest"],
        "commitment": commitment,
    }
    _atomic_write(out / GATE_MANIFEST_NAME, _json_bytes(body))
    return body


def verify_gate_result(
    out_dir: str | Path,
    *,
    anchor: str | Path,
    spec: RealisedWPilotSpec | None = None,
    result_path: str | Path | None = None,
    commitments_repo: str | Path | None = None,
    commitments_remote: str | None = None,
    commitments_branch: str = COMMITMENTS_BRANCH,
    require_remote: bool | None = None,
) -> dict[str, Any]:
    """Refuse unless result.json matches the run manifest, the commitment, and the anchor.

    The result's self-digest is not enough: a rewritten decision can carry a
    rewritten digest. This recomputes the withheld-fit commitment, compares it
    to commitment.json and the external anchor, checks result.json against
    the gate manifest, and requires the stored decision to match a
    recomputation from the committed records. Anything missing is a failure.
    """

    out = Path(out_dir)
    result_file = Path(result_path) if result_path is not None else out / "result.json"
    if not result_file.is_file():
        raise ConfigurationError("result.json is missing; the gate record cannot be used.")
    if not (out / "manifest.json").is_file():
        raise ConfigurationError("manifest.json is missing; the gate record cannot be used.")
    if not (out / "commitment.json").is_file():
        raise ConfigurationError("commitment.json is missing; the gate record cannot be used.")
    if not (out / GATE_MANIFEST_NAME).is_file():
        raise ConfigurationError("gate-manifest.json is missing; the gate record cannot be used.")
    if is_precommitment_pilot_run(out):
        raise ConfigurationError(
            "this run has no commitment; adopt the recorded precommitment gate rather than using result.json."
        )
    pilot_spec = spec if spec is not None else load_pinned_realised_w_pilot_spec()
    run_info = _read_json(out / "run.json", "run.json")
    listed = _previous_manifest_shas(out, required=True)
    for key in ("run.json", "commitment.json"):
        if key not in listed:
            raise ConfigurationError(f"manifest.json has no entry for {key}; the gate record cannot be used.")
        if _sha256_file(out / key) != listed[key]:
            raise ConfigurationError(f"{key} does not match the run manifest.")
    stored_result = _read_json(result_file, "result.json")
    if not isinstance(stored_result, dict):
        raise ConfigurationError("result.json must hold an object.")
    body = {k: v for k, v in stored_result.items() if k != "digest"}
    expected_digest = canonical_digest(body, prefix="jr5_realised_w_pilot_result")
    if stored_result.get("digest") != expected_digest:
        raise ConfigurationError("result.json digest does not match its body.")
    listed_gate = _read_json(out / GATE_MANIFEST_NAME, GATE_MANIFEST_NAME)
    if listed_gate.get("schema") != GATE_MANIFEST_SCHEMA:
        raise ConfigurationError("gate-manifest.json has the wrong schema.")
    if listed_gate.get("result_sha256") != _sha256_file(result_file):
        raise ConfigurationError("result.json does not match the gate manifest.")
    if listed_gate.get("result_digest") != stored_result.get("digest"):
        raise ConfigurationError("result.json digest does not match the gate manifest.")
    missing = [s for s in pilot_spec.seeds if not _withheld_seed_path(out, s).is_file()]
    if missing:
        raise ConfigurationError(f"the run is missing withheld seed files {missing}; the gate record cannot be used.")
    fits, series = _fits_and_series_from_withheld(out, list(pilot_spec.seeds), listed)
    digest = verify_withheld_commitment(
        out,
        fits,
        series,
        run_info,
        pilot_spec,
        anchor=anchor,
        commitments_repo=commitments_repo,
        commitments_remote=commitments_remote,
        commitments_branch=commitments_branch,
        require_remote=require_remote,
    )
    if listed_gate.get("commitment") != digest:
        raise ConfigurationError("gate-manifest.json commitment does not match the anchored digest.")
    if stored_result.get("commitment") != digest:
        raise ConfigurationError("result.json commitment does not match the anchored digest.")
    # Recompute the decision from the committed records and require a match.
    populations = [
        E1Population(
            seed=s,
            log_w=fits[s].get("log_w"),
            fixed_generation=fits[s].get("fixed_generation"),
            lost_generation=fits[s].get("lost_generation"),
            extinct_generation=fits[s].get("population_lost_generation"),
        )
        for s in sorted(fits)
    ]
    cell, passed = pilot_decision(pilot_spec, populations)
    recomputed: dict[str, Any] = {
        "schema": RESULT_SCHEMA,
        "constants_sha256": pilot_spec.gate.constants_sha256,
        "prereg_plan_digest": pilot_spec.gate.prereg_manifest_sha256,
        "design_digest": run_info.get("design_digest"),
        "fit_sha256": run_info.get("fit_sha256"),
        "cell": cell.to_record(),
        "pilot_passed": passed,
        "on_fail": pilot_spec.on_fail,
        "max_reruns_after_fix": pilot_spec.max_reruns_after_fix,
        "confirmatory": False,
        "enters_claims": False,
        "commitment": digest,
    }
    recomputed["digest"] = canonical_digest(
        {k: v for k, v in recomputed.items() if k != "digest"}, prefix="jr5_realised_w_pilot_result"
    )
    if stored_result.get("digest") != recomputed["digest"] or stored_result.get("pilot_passed") is not passed:
        raise ConfigurationError("result.json does not match a recomputation from the committed records.")
    return stored_result


def official_pilot_run_count(root: str | Path | None = None) -> int:
    """How many official 13201-13240 completions the pinned checkout (and optional root) declare.

    The pinned checkout is always included. A caller-supplied tree cannot
    hide the first official run by omitting DEVIATIONS.md or run.json.
    """

    declared = _official_pilot_run_count_at(PINNED_CHECKOUT_ROOT)
    if root is not None:
        declared = max(declared, _official_pilot_run_count_at(Path(root)))
    return declared


def _official_pilot_run_count_at(base: Path) -> int:
    declared = 0
    log_path = base / DEVIATIONS_RELPATH
    if log_path.is_file():
        for entry in deviations_log_entries(read_deviations_log(log_path)):
            for line in entry.splitlines():
                if not line.startswith("- Pilot seeds run before this entry:"):
                    continue
                rest = line.split(":", 1)[1].strip()
                if rest.lower().startswith("none"):
                    continue
                if rest.startswith("13201-13240"):
                    if "twice" in rest or "a second" in rest:
                        declared = max(declared, 2)
                    else:
                        declared = max(declared, 1)
    for run_json in base.glob("runs/jr5-realised-w-pilot*/run.json"):
        try:
            data = json.loads(run_json.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if data.get("seeds") == list(range(OFFICIAL_PILOT_BLOCK[0], OFFICIAL_PILOT_BLOCK[1] + 1)):
            declared = max(declared, 1)
    return declared


def engine_defect_entry_names_test(root: str | Path | None, test_id: str) -> bool:
    """True if a post-pilot DEVIATIONS entry names the exact pytest node id and records pre-fail / post-pass shas."""

    return official_engine_defect_entry(root, test_id) is not None


def require_official_pilot_attempt(
    root: str | Path | None,
    seeds: Sequence[int],
    *,
    rerun_after_fix: str | None,
    tester_approval: str | None,
) -> None:
    """Refuse a second official 13201-13240 run without a defect entry, and a third always.

    Any overlap with the official block is guarded, including a partial block.
    The attempt count always includes the pinned checkout, so a stripped
    ``root`` cannot reset it. The defect entry must be dated after the
    official pilot, name the exact pytest node id, and record a fail sha
    before the fix and a pass sha after it. The tester approval must be a
    40-hex commit or a path to an existing file.
    """

    if not official_overlap(list(seeds)):
        return
    if active_v2_lock() is not None:
        # The v2 pilot has one attempt; a rerun needs its own reviewed v2 rule.
        if rerun_after_fix or tester_approval:
            raise ConfigurationError("the v2 realised-w pilot has no rerun path; a second attempt is refused.")
        return
    if e1_instrument_failure_recorded(root):
        raise ConfigurationError(
            "E1 is recorded as an instrument failure (DEVIATIONS 2026-12-05); "
            "no official 13201-13240 run is started and there is no same-seed rerun."
        )
    count = official_pilot_run_count(root)
    if count >= 2:
        raise ConfigurationError("the official realised-w pilot has already been run twice; a third run is refused.")
    if count >= 1:
        if not rerun_after_fix:
            raise ConfigurationError(
                "a second official pilot run needs --rerun-after-fix <engine test id> (PREREG section 7)."
            )
        if not tester_approval:
            raise ConfigurationError(
                "a second official pilot run needs --tester-approved-diagnosis <40-hex commit or reviewable file>."
            )
        entry = official_engine_defect_entry(root, rerun_after_fix)
        if entry is None:
            raise ConfigurationError(
                "DEVIATIONS.md has no post-pilot engine-defect entry naming that exact test id "
                "with a pre-fix fail sha and a post-fix pass sha; the second run is refused."
            )
        check_tester_approval(tester_approval, test_id=rerun_after_fix, entry=entry)


def _write_seed(
    out: Path,
    seed: int,
    index: int,
    of: int,
    pilot_spec: RealisedWPilotSpec,
    run_design: PopulationDesign,
    run_n: int,
    run_t: int,
    fit_module: ModuleType,
    mode: str,
    progress: _Progress,
) -> tuple[dict[str, Any], int]:
    """Run one seed and write its public and withheld files atomically; return (fit row, rows written).

    Each seed's files depend on that seed alone, so seeds may run in any order or in parallel
    without changing a byte (``_run_seeds_parallel``).
    """

    final = _public_seed_path(out, seed)
    withheld_final = _withheld_seed_path(out, seed)
    partial = final.with_name(final.name + ".partial")
    withheld_partial = withheld_final.with_name(withheld_final.name + ".partial")
    if partial.exists() or withheld_partial.exists():
        killed = 1
        while final.with_name(f"{final.name}.killed-{killed}").exists():
            killed += 1
        if partial.exists():
            partial.rename(final.with_name(f"{final.name}.killed-{killed}"))
        if withheld_partial.exists():
            withheld_partial.rename(withheld_final.with_name(f"{withheld_final.name}.killed-{killed}"))
        progress.write("seed_rerun_same_seed", seed=seed, killed_copy=killed)
    progress.write("seed_start", seed=seed, index=index, of=of)
    rows_written = 0
    if mode == MODE_PILOT:
        withheld_partial.parent.mkdir(parents=True, exist_ok=True)
        os.chmod(withheld_partial.parent, 0o700)
        wfd = os.open(withheld_partial, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        wfh_cm = os.fdopen(wfd, "w", encoding="utf-8")
    else:
        wfh_cm = None
    with partial.open("w", encoding="utf-8") as fh:
        wfh = wfh_cm.__enter__() if wfh_cm is not None else None

        def on_row(
            row: dict[str, Any],
            checked: list[str],
            _fh: io.TextIOBase = fh,
            _wfh: io.TextIOBase | None = wfh,
        ) -> None:
            nonlocal rows_written
            if _wfh is not None:
                _wfh.write(_line(row))
                _wfh.flush()
            _fh.write(_line(disk_row(row, mode)))
            _fh.flush()
            rows_written += 1
            shown: dict[str, Any] = {"seed": seed, "generation": row["generation"]}
            event = "generation" if row["kind"] == "generation" else "population_lost"
            progress.write(event, invariants_ok=checked, **shown)

        try:
            _rows, fit_row = _run_seed(pilot_spec, run_design, seed, run_n, run_t, fit_module, on_row, mode)
            public_fit = public_fit_row(fit_row, mode)
            if wfh is not None:
                wfh.write(_line(fit_row))
                wfh.flush()
                os.fsync(wfh.fileno())
            fh.write(_line(public_fit))
            fh.flush()
            os.fsync(fh.fileno())
            rows_written += 1
        finally:
            if wfh_cm is not None:
                wfh_cm.__exit__(None, None, None)
    if mode == MODE_PILOT:
        os.chmod(withheld_partial, 0o600)
        os.replace(withheld_partial, withheld_final)
        os.chmod(withheld_final, 0o600)
        _fsync_dir(withheld_final.parent)
    os.replace(partial, final)
    _fsync_dir(final.parent)
    return fit_row, rows_written


def _pool_seed(job: tuple[Any, ...]) -> int:
    """Worker entry: run one seed in a fresh process under the caller's v2 lock scope (if any)."""

    out, seed, index, of, spec, design, host_n, horizon, base, mode, log_path, lock = job
    fit_module, _sha = load_fit(spec, base)
    progress = _Progress(Path(log_path))
    if lock is None:
        _write_seed(Path(out), seed, index, of, spec, design, host_n, horizon, fit_module, mode, progress)
    else:
        from codontrace.campaigns.jr5_v2_lock import v2_lock_scope

        with v2_lock_scope(lock):
            _write_seed(Path(out), seed, index, of, spec, design, host_n, horizon, fit_module, mode, progress)
    return int(seed)


def _run_seeds_parallel(
    out: Path,
    run_seeds: Sequence[int],
    spec: RealisedWPilotSpec,
    design: PopulationDesign,
    host_n: int,
    horizon: int,
    base: Path,
    mode: str,
    progress: _Progress,
    workers: int,
) -> None:
    """Write the files of every seed that has none, in up to ``workers`` spawned processes.

    The serial loop that follows finds every file, re-verifies it from its rows and builds
    the fits in seed order, so nothing downstream depends on completion order. The first
    failure cancels the rest and is raised.
    """

    import multiprocessing
    from concurrent.futures import FIRST_EXCEPTION, ProcessPoolExecutor, wait

    todo = [
        (index, seed)
        for index, seed in enumerate(run_seeds)
        if not _withheld_seed_path(out, seed).exists() and not _public_seed_path(out, seed).exists()
    ]
    if len(todo) < 2:
        return
    lock = active_v2_lock()
    progress.write("parallel_start", seeds=len(todo), workers=min(workers, len(todo)))
    jobs = [
        (
            str(out),
            seed,
            index,
            len(run_seeds),
            spec,
            design,
            host_n,
            horizon,
            str(base),
            mode,
            str(progress.path),
            lock,
        )
        for index, seed in todo
    ]
    with ProcessPoolExecutor(
        max_workers=min(workers, len(todo)), mp_context=multiprocessing.get_context("spawn")
    ) as pool:
        pending = {pool.submit(_pool_seed, job) for job in jobs}
        while pending:
            done, pending = wait(pending, return_when=FIRST_EXCEPTION)
            for fut in done:
                exc = fut.exception()
                if exc is not None:
                    for other in pending:
                        other.cancel()
                    raise exc


def run_pilot(
    out_dir: str | Path,
    *,
    mode: str = MODE_PILOT,
    seeds: Sequence[int] | None = None,
    design: PopulationDesign | None = None,
    host_n: int | None = None,
    horizon: int | None = None,
    root: str | Path | None = None,
    spec: RealisedWPilotSpec | None = None,
    anchor: str | Path | None = None,
    rerun_after_fix: str | None = None,
    tester_approved_diagnosis: str | None = None,
    commitments_repo: str | Path | None = None,
    commitments_remote: str | None = None,
    commitments_branch: str = COMMITMENTS_BRANCH,
    pinned_code_sha: str | None = None,
    workers: int = 1,
) -> dict[str, Any]:
    """Run (or resume) the pilot or a smoke run; return the run summary.

    ``workers`` > 1 (pilot mode only) runs the seeds that have no file yet in
    that many processes; each seed's files depend on that seed alone, and the
    gate, the commitment and the manifest are then built in seed order from
    the kept files exactly as in a serial run, so the body digest is the same.

    Pilot mode: ``seeds`` default to the whole registered block,
    ``host_n``/``horizon`` must be left at the registered values and the
    design is ``PILOT_POPULATION_DESIGN`` (refused while None, and unless the
    verified deviations log names its digest in a pre-pilot entry). The
    decision is written only when every seed of the block is complete; a
    population extinct before the horizon is an exclusion counted toward the
    cap. Smoke
    mode: an explicit design, seeds outside every registered and sealed
    block and a host N below the pilot's; blind (no w estimate is written);
    no decision.
    """

    pilot_spec = spec if spec is not None else load_realised_w_pilot_spec(root)
    base = (Path(root) if root is not None else Path(__file__).resolve().parents[3]).resolve()
    out = check_output_dir(out_dir, base)
    if mode == MODE_PILOT:
        if design is not None or host_n is not None or horizon is not None:
            raise ConfigurationError("pilot mode takes no design, host N or horizon override.")
        if active_v2_lock() is not None:
            pilot_spec = v2_realised_w_pilot_spec(pilot_spec)
        chosen_design = pilot_design()
        if chosen_design is None:
            raise ConfigurationError(
                "the pilot population design is not decided (PILOT_POPULATION_DESIGN is None); no pilot seed runs."
            )
        run_design = chosen_design
        if v2_pilot_lock(pilot_spec) is not None:
            pinned, _heading = verified_v2_pilot_design_digest(base)
        else:
            pinned, _heading = verified_pilot_design_digest(base)
        if pinned != run_design.digest():
            raise ConfigurationError("the pilot population design is not the one the DEVIATIONS.md entry pins.")
        run_seeds = check_pilot_seeds(pilot_spec, list(pilot_spec.seeds) if seeds is None else seeds)
        require_official_pilot_attempt(
            base, run_seeds, rerun_after_fix=rerun_after_fix, tester_approval=tester_approved_diagnosis
        )
        run_n, run_t = pilot_spec.host_n, pilot_spec.horizon
    elif mode == MODE_SMOKE:
        if design is None or seeds is None or host_n is None:
            raise ConfigurationError("smoke mode needs a design, seeds and a host N.")
        run_design = design
        run_seeds = check_smoke_seeds(pilot_spec, seeds)
        if isinstance(host_n, bool) or not isinstance(host_n, int) or not 1 <= host_n < pilot_spec.host_n:
            raise ConfigurationError("smoke host N must be an integer below the pilot host N.")
        run_n = host_n
        run_t = pilot_spec.horizon if horizon is None else horizon
        if isinstance(run_t, bool) or not isinstance(run_t, int) or run_t < 1:
            raise ConfigurationError("smoke horizon must be a positive integer.")
    else:
        raise ConfigurationError(f"mode must be {MODE_PILOT!r} or {MODE_SMOKE!r}.")
    fit_module, fit_sha = load_fit(pilot_spec, base)
    import numpy as np

    run_info: dict[str, Any] = {
        "schema": RUN_SCHEMA,
        "mode": mode,
        "blinded": True,
        "seeds": list(run_seeds),
        "host_n": run_n,
        "horizon": run_t,
        "spec": pilot_spec.to_record(),
        "design": run_design.to_record(),
        "design_digest": run_design.digest(),
        "fit_sha256": fit_sha,
        "git_head": _git_head(base),
        "python": platform.python_version(),
        "numpy": str(np.__version__),
        "attempt": (
            (official_pilot_run_count(base) + 1)
            if official_overlap(list(run_seeds)) and v2_pilot_lock(pilot_spec) is None
            else 1
        ),
        "pinned_code_sha": pinned_code_sha or _git_head(base),
    }
    if mode == MODE_PILOT and rerun_after_fix:
        run_info["rerun_after_fix"] = rerun_after_fix
        run_info["tester_approval"] = tester_approved_diagnosis
    if official_overlap(list(run_seeds)):
        if not _SHA40.match(str(run_info["pinned_code_sha"] or "")):
            raise ConfigurationError("an official pilot must bind the commitment to a 40-hex pinned code sha.")
        if pinned_code_sha is None or pinned_code_sha != run_info["git_head"]:
            raise ConfigurationError("an official pilot needs --pinned-code-sha equal to the checkout HEAD.")
        if mode == MODE_PILOT and not commitments_remote:
            raise ConfigurationError("an official pilot must push the commitment to jr5/commitments at commit time.")
    out.mkdir(parents=True, exist_ok=True)
    (out / "seeds").mkdir(exist_ok=True)
    withheld_dir = out / WITHHELD_DIRNAME
    withheld_dir.mkdir(exist_ok=True)
    if mode == MODE_PILOT:
        os.chmod(withheld_dir, 0o700)
    run_path = out / "run.json"
    progress = _Progress(out / "progress.log")
    soft_k = run_design.soft_k(run_n)
    if run_path.exists():
        stored = _read_json(run_path, "run.json")
        if not isinstance(stored, dict):
            raise ConfigurationError("run.json must hold an object.")
        same = {k: v for k, v in stored.items() if k not in ("git_head", "python", "numpy")}
        mine = {k: v for k, v in json.loads(json.dumps(run_info)).items() if k not in ("git_head", "python", "numpy")}
        if same != mine:
            raise ConfigurationError("run.json in the output directory belongs to a different configuration.")
        progress.write("resume", run_digest=canonical_digest(mine, prefix="jr5_rwp_run"), git_head=run_info["git_head"])
    else:
        _atomic_write(run_path, _json_bytes(run_info))
        progress.write(
            "start",
            run_digest=canonical_digest(json.loads(json.dumps(run_info)), prefix="jr5_rwp_run"),
            mode=mode,
            seeds=len(run_seeds),
            host_n=run_n,
            horizon=run_t,
            design_digest=run_design.digest(),
        )
    listed = _previous_manifest_shas(out)
    fits: dict[int, dict[str, Any]] = {}
    durations: list[float] = []
    try:
        if isinstance(workers, bool) or not isinstance(workers, int) or workers < 1:
            raise ConfigurationError("workers must be a positive integer.")
        if workers > 1 and mode == MODE_PILOT:
            _run_seeds_parallel(out, run_seeds, pilot_spec, run_design, run_n, run_t, base, mode, progress, workers)
        for index, seed in enumerate(run_seeds):
            final = _public_seed_path(out, seed)
            withheld_final = _withheld_seed_path(out, seed)
            if withheld_final.exists() or final.exists():
                fits[seed] = _verify_kept_seed(
                    withheld_final if mode == MODE_PILOT else final,
                    seed,
                    pilot_spec,
                    soft_k,
                    run_t,
                    fit_module,
                    mode,
                    listed.get(
                        f"{WITHHELD_DIRNAME}/{withheld_final.name}" if mode == MODE_PILOT else f"seeds/{final.name}"
                    ),
                    host_n=run_n,
                    design=run_design,
                )
                progress.write(
                    "seed_kept", seed=seed, sha256=_sha256_file(withheld_final if withheld_final.exists() else final)
                )
                continue
            started = time.monotonic()
            fit_row, rows_written = _write_seed(
                out, seed, index, len(run_seeds), pilot_spec, run_design, run_n, run_t, fit_module, mode, progress
            )
            fits[seed] = fit_row
            elapsed = time.monotonic() - started
            durations.append(elapsed)
            remaining = sum(1 for s in run_seeds[index + 1 :] if not _withheld_seed_path(out, s).exists())
            end_fields: dict[str, Any] = {
                "seed": seed,
                "rows_written": rows_written,
                "seconds": round(elapsed, 3),
                "eta_seconds": round(remaining * (sum(durations) / len(durations)), 1),
                "sha256": _sha256_file(final),
            }
            progress.write("seed_end", **end_fields)
    except Exception as exc:
        private = out / PRIVATE_LOG_NAME
        with private.open("a", encoding="utf-8") as pfh:
            pfh.write(f"{type(exc).__name__}: {exc}\n{traceback.format_exc()}\n")
            pfh.flush()
            os.fsync(pfh.fileno())
        progress.write("failed", error=type(exc).__name__)
        for partial in sorted((out / "seeds").glob("*.partial")):
            stem = partial.name.removesuffix(".partial")
            failed = 1
            while partial.with_name(f"{stem}.failed-{failed}").exists():
                failed += 1
            partial.rename(partial.with_name(f"{stem}.failed-{failed}"))
        _atomic_write(out / "manifest.json", _json_bytes(_manifest(out, run_info)))
        raise
    _atomic_write(out / "populations.csv", _populations_csv(run_seeds, fits, mode))
    summary: dict[str, Any] = {"mode": mode, "seeds_done": len(fits), "decision_written": False}
    lost_populations = sorted(s for s, f in fits.items() if f["population_lost_generation"] is not None)
    if lost_populations:
        summary["populations_lost"] = len(lost_populations)
    # The readable gate is not computed here. Pilot mode writes only a
    # commitment of the withheld fit records; write_pilot_gate checks it and
    # then writes result.json.
    if mode == MODE_PILOT and fits:
        series = {
            seed: _series_from_rows(
                [
                    json.loads(line)
                    for line in _withheld_seed_path(out, seed).read_text(encoding="utf-8").splitlines()[:-1]
                ]
            )
            for seed in fits
        }
        commitment = write_withheld_commitment(out, fits, series, run_info, pilot_spec)
        summary["commitment"] = commitment["digest"]
        official = bool(official_overlap(list(run_seeds)))
        tip = None
        rel = None
        if official:
            if not commitments_remote:
                raise ConfigurationError(
                    "an official pilot must push the commitment to jr5/commitments at commit time."
                )
            if anchor is None:
                raise ConfigurationError("an official pilot needs an external commitment sidecar path.")
            repo = commitments_repo if commitments_repo is not None else base
            recorded = record_and_push(
                repo,
                block=commitments_block(run_info, pilot_spec),
                attempt=int(run_info["attempt"]),
                digest=commitment["digest"],
                pinned_code_sha=str(run_info["pinned_code_sha"]),
                remote=commitments_remote,
                branch=commitments_branch,
            )
            tip = recorded["commit"]
            rel = recorded["rel"]
            summary["commitments_tip"] = tip
            summary["commitments_rel"] = rel
        if anchor is not None:
            _write_anchor_sidecar(
                anchor,
                commitment["digest"],
                run=str(out),
                git_head=run_info.get("git_head"),
                attempt=run_info.get("attempt"),
                pinned_code_sha=run_info.get("pinned_code_sha"),
                block=list(commitments_block(run_info, pilot_spec)),
                commitments_tip=tip,
                commitments_rel=rel,
            )
            summary["anchor"] = str(Path(anchor))
        progress.write("committed", seeds=len(fits), digest=commitment["digest"], commitments_tip=tip)
    body_digest = _manifest(out, run_info)["body_digest"]
    progress.write("done", seeds_done=len(fits), body_digest=body_digest)
    # Written after the last progress line, so every listed sha256 is final.
    manifest = _manifest(out, run_info)
    if manifest["body_digest"] != body_digest:
        raise PilotInvariantError("output files changed while the manifest was written.")
    _atomic_write(out / "manifest.json", _json_bytes(manifest))
    summary["body_digest"] = manifest["body_digest"]
    return summary


# --------------------------------------------------------------------- CLI


def _design_from_json(path: str) -> PopulationDesign:
    raw = _mapping(json.loads(Path(path).read_text(encoding="utf-8")), "design")
    data = dict(raw)
    data["food_patches"] = tuple(tuple(int(v) for v in p) for p in data.get("food_patches", ()))
    data["founder_windows"] = tuple(str(w) for w in data.get("founder_windows", ()))
    try:
        return PopulationDesign(**data)
    except TypeError as exc:
        raise ConfigurationError(f"design file fields do not match PopulationDesign: {exc}") from exc


def _iter_seeds(text: str | None) -> Iterator[int]:
    if not text:
        return
    for part in text.split(","):
        part = part.strip()
        if "-" in part:
            first, last = part.split("-", 1)
            yield from range(int(first), int(last) + 1)
        elif part:
            yield int(part)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m codontrace.campaigns.jr5_realised_w_pilot", description=__doc__.splitlines()[0]
    )
    parser.add_argument("--out", required=True, help="output directory (never inside docs/prereg or claimgate/data)")
    parser.add_argument("--mode", choices=(MODE_PILOT, MODE_SMOKE), default=MODE_PILOT)
    parser.add_argument("--seeds", help="smoke: seeds, e.g. 20011,20012 or 20011-20013; pilot: a subset of the block")
    parser.add_argument("--host-n", type=int, help="smoke only")
    parser.add_argument("--horizon", type=int, help="smoke only")
    parser.add_argument("--design-json", help="smoke only: a PopulationDesign as JSON")
    parser.add_argument("--root", help="repository root (default: this checkout)")
    parser.add_argument("--anchor", help="external path for the commitment digest (required for an official pilot)")
    parser.add_argument("--rerun-after-fix", default=None, help="engine test id named in a DEVIATIONS defect entry")
    parser.add_argument(
        "--tester-approved-diagnosis", default=None, help="tester approval: 40-hex commit or path to a reviewable file"
    )
    parser.add_argument("--commitments-repo", default=None, help="git checkout that can fetch and push jr5/commitments")
    parser.add_argument("--commitments-remote", default=None, help="remote name that holds jr5/commitments")
    parser.add_argument("--commitments-branch", default=COMMITMENTS_BRANCH)
    parser.add_argument("--pinned-code-sha", default=None, help="40-hex sha the official commitment is bound to")
    parser.add_argument("--dry-run", action="store_true", help="print the configuration and checks, write nothing")
    args = parser.parse_args(argv)
    try:
        return _main(args)
    except ConfigurationError as exc:
        sys.stderr.write(f"refused: {exc}\n")
        return 2
    except Exception as exc:
        if args.mode == MODE_PILOT:
            try:
                private = Path(args.out) / PRIVATE_LOG_NAME
                private.parent.mkdir(parents=True, exist_ok=True)
                with private.open("a", encoding="utf-8") as pfh:
                    pfh.write(f"{type(exc).__name__}: {exc}\n{traceback.format_exc()}\n")
                    pfh.flush()
                    os.fsync(pfh.fileno())
            except OSError:
                pass
            sys.stderr.write(f"{type(exc).__name__}: see private.log\n")
            return 2
        raise


def _main(args: argparse.Namespace) -> int:
    spec = load_realised_w_pilot_spec(args.root)
    seeds = list(_iter_seeds(args.seeds)) or None
    design = _design_from_json(args.design_json) if args.design_json else None
    if args.dry_run:
        base = (Path(args.root) if args.root else Path(__file__).resolve().parents[3]).resolve()
        out = check_output_dir(args.out, base)
        if args.mode == MODE_PILOT:
            chosen = check_pilot_seeds(spec, seeds if seeds is not None else list(spec.seeds))
            shown = PILOT_POPULATION_DESIGN
        else:
            chosen = check_smoke_seeds(spec, seeds or [])
            shown = design
        _module, fit_sha = load_fit(spec, base)
        try:
            pin: str = verified_pilot_design_digest(base)[0]
        except ConfigurationError as exc:
            pin = f"refused: {exc}"
        sys.stdout.write(
            json.dumps(
                {
                    "mode": args.mode,
                    "out": str(out),
                    "seeds": [chosen[0], chosen[-1], len(chosen)],
                    "spec": spec.to_record(),
                    "design": None if shown is None else shown.to_record(),
                    "design_digest": None if shown is None else shown.digest(),
                    "fit_sha256": fit_sha,
                    "design_pin": pin,
                    "runnable": shown is not None and (args.mode == MODE_SMOKE or pin == shown.digest()),
                },
                indent=1,
                sort_keys=True,
            )
            + "\n"
        )
        return 0
    summary = run_pilot(
        args.out,
        mode=args.mode,
        seeds=seeds,
        design=design,
        host_n=args.host_n,
        horizon=args.horizon,
        root=args.root,
        spec=spec,
        anchor=args.anchor,
        rerun_after_fix=args.rerun_after_fix,
        tester_approved_diagnosis=args.tester_approved_diagnosis,
        commitments_repo=args.commitments_repo,
        commitments_remote=args.commitments_remote,
        commitments_branch=args.commitments_branch,
        pinned_code_sha=args.pinned_code_sha,
    )
    sys.stdout.write(json.dumps(summary, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
