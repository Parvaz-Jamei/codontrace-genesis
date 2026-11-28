"""Default-off digests for the JR5 discrete-census options (brood, lifetime cap, re-endowment, kill).

``default_off_digests()`` runs fixed engine procedures that never name the
new options and returns one sha256 per procedure. The same function, run on
the main tree before the options existed, gives the pinned values in
tests/test_jr5_census_default_off.py. ``explicit=True`` passes every option
at its default value instead (brood_size 1, cap None, kill_probability None,
endowment_atp None), which must give the same digests.

Only the smoke seed of the runner tests (20011) and 20013 are used, both outside
every registered and sealed block. The digests cover lineage, organism
state (the engine's own organism summary included) and the world ATP
ledger; no asexual share, count series or w is read or returned.
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
from typing import Any

__all__ = ["default_off_digests"]


def _sha(payload: Any) -> str:
    text = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=repr)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _arm_digest(arm: Any) -> str:
    from codontrace.genesis.population import _organism_summary

    runner = arm.runner
    population = runner.population
    organisms = [
        (o.id, o.genome.to_compact(), float(o.atp_state.runtime_available).hex(), o.mating_type, o.asexual_lineage)
        for o in population.organisms
    ]
    summaries = [_organism_summary(o) for o in population.organisms]
    lineage = [dataclasses.asdict(r) for r in population.lineage]
    ledger = runner.atp_ledger
    ledger_part = None if ledger is None else (ledger.state_digest(), ledger.head)
    return _sha(
        {
            "generation": int(population.generation),
            "organisms": organisms,
            "summaries": summaries,
            "lineage": lineage,
            "ledger": ledger_part,
        }
    )


def _with_explicit_reproduction(arm: Any) -> None:
    configs = arm.runner.configs
    reproduction = dataclasses.replace(configs.reproduction, brood_size=1, max_reproduction_events_per_lifetime=None)
    arm.runner.configs = dataclasses.replace(configs, reproduction=reproduction)


def default_off_digests(root: Any, *, explicit: bool = False) -> dict[str, str]:
    """sha256 per procedure; see the module docstring."""

    from codontrace.campaigns import jr5_realised_w_pilot as P
    from codontrace.genesis.closed_loop_hp_arm01 import ARM_AVIRULENT, ARM_FIXED, LifeLoopEcologyArm
    from codontrace.genesis.host_parasite_world import HostParasiteProfile, HostParasiteWorld
    from tests.test_jr5_realised_w_pilot import (
        SMOKE_N,
        SMOKE_SEED,
        _registered_or_sealed,
        discrete_design,
        smoke_design,
    )

    seeds = (SMOKE_SEED, SMOKE_SEED + 2)
    if any(_registered_or_sealed(seed) for seed in seeds):
        raise RuntimeError("default-off digests may not run a registered or sealed seed.")
    spec = P.load_realised_w_pilot_spec(root)
    out: dict[str, str] = {}

    # JR5 discrete census, sexes on (section 4 config): three generations.
    arm = P.build_population(spec, discrete_design(), SMOKE_SEED, SMOKE_N)
    if explicit:
        _with_explicit_reproduction(arm)
    for generation in (1, 2, 3):
        if explicit:
            P._discrete_step(arm, generation, SMOKE_N, SMOKE_SEED, endowment_atp=None)
        else:
            P._discrete_step(arm, generation, SMOKE_N, SMOKE_SEED)
    out["jr5.discrete.sexes_on"] = _arm_digest(arm)

    # JR5 overlapping generations, sexes on: three engine steps.
    arm = P.build_population(spec, smoke_design(), SMOKE_SEED, SMOKE_N)
    if explicit:
        _with_explicit_reproduction(arm)
    arm.run_generations(3)
    out["jr5.overlapping.sexes_on"] = _arm_digest(arm)

    # Ecology arms on their own defaults (sexes off): the steal path decides lethality.
    for name, arm_name in (("ecology.fixed", ARM_FIXED), ("ecology.avirulent", ARM_AVIRULENT)):
        for seed in seeds:
            arm = (
                LifeLoopEcologyArm.boot(arm=arm_name, seed=seed, kill_probability=None)
                if explicit
                else LifeLoopEcologyArm.boot(arm=arm_name, seed=seed)
            )
            if explicit:
                _with_explicit_reproduction(arm)
            arm.run_generations(3)
            out[f"{name}.s{seed}"] = _arm_digest(arm)

    # Host-parasite world (sexes off, no runner options).
    for seed in seeds:
        world = HostParasiteWorld(HostParasiteProfile(profile_id=f"jr5_default_off_{seed}", seed=seed))
        summary = world.run(60)
        out[f"hp_world.s{seed}"] = _sha(
            {"world": summary["world_digest"], "balances": {a: float(v).hex() for a, v in world.balances.items()}}
        )
    return out
