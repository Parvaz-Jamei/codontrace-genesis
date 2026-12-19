"""Regression tests: the birth chamber closes at the end of a step under the v2 discrete census design.

Scientific basis and background. The v2 E1 check A3 (PREREG_V2 section 3) needs pairing success exactly 1:
with a male alive, every hermaphrodite and every asexual organism alive at the start of a step must bear.
Its stated basis is global mate search with no per-generation mate cap, so any hermaphrodite can pair with
any male. Models of obligately outcrossing populations with separate sires usually let each mother draw a
sire at random from the males of her generation, with replacement, so a male can sire more than once and no
mother is left unfertilised while a male lives. The engine's birth chamber instead pairs slots first come,
first served, and each organism enters it once per reproduction event (one event per lifetime in the
discrete design). When the last sexual arrival of a step is a mother and every male has already paired,
that mother finds no partner in her own generation. Under the old end-of-step handling her slot either
timed out (the step's A3 count is 1) or was kept and paired with the next generation's first arrival, so
a parent that had died at its max age bore in a later generation (the next step's A2 count is 1), which
breaks non-overlapping generations. A male slot kept the same way let a dead male sire in a later
generation, which no check counted.

The fix (``close_chamber_at_step_end``, on for every v2 discrete design and off everywhere else) closes the
chamber at the end of each step: a waiting mother draws a sire uniformly, from one RNGManager fork per
mother slot, among the compatible males that entered the chamber in that step, within the mate search
radius and only when no mate cap applies; every slot left is then removed, so the chamber is empty at each
generation boundary.

Post-run analysis (2026-12-13, Asia/Amman). Seed 31412 at N = 50 on the v2 design: with the close turned
off, step 2 counts one unpaired hermaphrodite (A3 = 1) and leaves its slot in the chamber, and step 3
counts that slot's mother as an off-brood bearer (A2 = 1), the same failure the v2 realised-w pilot
stopped on. With the close on, A1 to A3 are 0 in every step and the chamber is empty after every step.
The same pattern holds on unregistered diagnosis seeds outside every registered range at N = 200 (one
mother left alone in a few percent of steps before the fix, none after). The close adds no births beyond
the b offspring of a mother that the design already counts on, and runs the same way in every arm, so it
favours neither the asexual nor the sexual lineage.
"""

from __future__ import annotations

import dataclasses
from typing import Any

import pytest

from codontrace.campaigns import jr5_realised_w_pilot as P
from codontrace.campaigns import jr5_v2 as V2
from codontrace.errors import ConfigurationError
from codontrace.genesis.birth import SexualRecombinationConfig
from tests.test_jr5_realised_w_pilot import _registered_or_sealed, spec  # noqa: F401
from tests.test_jr5_v2_code import N, v2_design

LONE_MOTHER_SEED = 31412
GENERATIONS = 5


def _steps(spec: P.RealisedWPilotSpec, *, close: bool) -> tuple[list[dict[str, Any]], list[int]]:  # noqa: F811
    design = v2_design()
    arm = P.build_population(spec, design, LONE_MOTHER_SEED, N)
    if not close:
        configs = arm.runner.configs
        sexual = dataclasses.replace(configs.sexual_recombination, close_chamber_at_step_end=False)
        arm.runner.configs = dataclasses.replace(configs, sexual_recombination=sexual)
    steps: list[dict[str, Any]] = []
    left: list[int] = []
    for generation in range(1, GENERATIONS + 1):
        step = P._discrete_step(arm, generation, N, LONE_MOTHER_SEED, endowment_atp=design.birth_atp, design=design)
        steps.append(step)
        left.append(len(arm.runner.population.birth_chamber.waiting))
        if not arm.runner.population.organisms:
            break
    return steps, left


def test_lone_mother_seed_is_unregistered() -> None:
    """Basis: engine steps in tests run only on seeds no registered, sealed or v2 range holds.
    Expected: 31412 is outside them all."""

    assert not _registered_or_sealed(LONE_MOTHER_SEED)


def test_close_flag_is_opt_in_and_round_trips() -> None:
    """Basis: an engine option must leave every other payload byte-identical. Expected: off by default and
    absent from to_dict; on, it is written and read back; a non-bool value is refused."""

    off = SexualRecombinationConfig(enabled=True)
    assert off.close_chamber_at_step_end is False
    assert "close_chamber_at_step_end" not in off.to_dict()
    on = dataclasses.replace(off, close_chamber_at_step_end=True)
    assert on.to_dict()["close_chamber_at_step_end"] is True
    assert SexualRecombinationConfig.from_dict(on.to_dict()) == on
    with pytest.raises((ValueError, ConfigurationError)):
        SexualRecombinationConfig.from_dict({**on.to_dict(), "close_chamber_at_step_end": "yes"})


def test_only_v2_discrete_designs_close_the_chamber(spec: P.RealisedWPilotSpec) -> None:  # noqa: F811
    """Basis: the close belongs to the v2 non-overlapping-generation design only; v1 runs keep their
    engine. Expected: on for the v2 design, off for the pinned v1 design."""

    v2 = P.build_population(spec, v2_design(), LONE_MOTHER_SEED, N)
    assert v2.runner.configs.sexual_recombination.close_chamber_at_step_end is True
    base = P.PILOT_POPULATION_DESIGN
    assert base is not None
    v1 = P.build_population(spec, dataclasses.replace(base, world_size=19), LONE_MOTHER_SEED, N)
    assert v1.runner.configs.sexual_recombination.close_chamber_at_step_end is False


def test_lone_mother_fails_a3_then_a2_without_the_close(spec: P.RealisedWPilotSpec) -> None:  # noqa: F811
    """Basis: the failure this fix addresses must be reproduced, not assumed. Expected: with the close off,
    step 2 has A3 = 1 and one slot left in the chamber, and step 3 has A2 = 1 (the dead mother bore)."""

    steps, left = _steps(spec, close=False)
    assert steps[1]["a3_unpaired_eligible"] == 1
    assert left[1] == 1
    assert steps[2]["a2_mother_off_brood"] == 1


def test_every_eligible_mother_bears_within_its_generation(spec: P.RealisedWPilotSpec) -> None:  # noqa: F811
    """Basis: A3 (pairing success exactly 1) and non-overlapping generations. Expected: with the close on,
    A1 to A3 are 0 and the chamber is empty after every step, and a second run gives the same steps
    (the sire draw comes only from RNGManager forks)."""

    steps, left = _steps(spec, close=True)
    assert len(steps) == GENERATIONS
    for step in steps:
        checks = {key: step[key] for key in V2.AUXILIARY_CHECK_KEYS}
        assert checks == dict.fromkeys(V2.AUXILIARY_CHECK_KEYS, 0), checks
    assert left == [0] * GENERATIONS
    again, _ = _steps(spec, close=True)
    assert again == steps


def test_the_fixed_record_is_locked_under_attempt_4() -> None:
    """Basis: commitment anchors are add-only per (block, attempt); attempt 1 of block 14000-14999 names the
    record from before the chamber fix, attempt 2 the record from before the v2 attempt-binding fix and
    attempt 3 the record from before the engine-core settlement changes, so the current record needs its own
    key. Expected: the lock check reads attempt 4 of the reserved block. Post-run analysis: attempts 1 to 3 stay
    on the commitments branch as history; a lock check against any of them fails on the digest, so no v2 seed
    can run on an old record."""

    from codontrace.campaigns import jr5_v2_lock

    assert jr5_v2_lock.V2_LOCK_ATTEMPT == 4
    assert jr5_v2_lock.V2_LOCK_BLOCK == (14000, 14999)
