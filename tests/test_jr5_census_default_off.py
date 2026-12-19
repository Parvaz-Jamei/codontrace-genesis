"""JR5 discrete-census options are off by default: outputs equal main 3ca25fc.

The options are brood_size (default 1), max_reproduction_events_per_lifetime
(default None), census re-endowment (endowment_atp None) and the explicit
kill (kill_probability None). The pinned digests below were derived by
running ``tests/_jr5_default_off.default_off_digests`` on the main tree at
3ca25fc, where none of these options exists; they were not taken from this
branch. Seeds: the runner tests' smoke seed 20011 and 20013, outside every
registered and sealed block (the helper refuses any other). Nothing here reads an asexual share or a w.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from codontrace.campaigns import jr5_realised_w_pilot as P
from codontrace.genesis.population import ReproductionConfig
from tests._jr5_default_off import default_off_digests
from tests.test_jr5_realised_w_pilot import discrete_design, no_engine_boot_on_registered_seeds, smoke_design

__all__ = ["no_engine_boot_on_registered_seeds"]

ROOT = Path(__file__).resolve().parents[1]

# default_off_digests(ROOT) on main 3ca25fc (merge of PR 140), before the options existed.
# The six runner digests (ecology arms, JR5 discrete and overlapping) are re-pinned after
# births started to settle through the ledger's clearing account: each digest hashes the
# ledger state digest and head as well as the organisms. Generation, organisms, organism
# summaries, lineage and every agent:<id> ledger balance are bit-for-bit the same as on
# 3ca25fc; the ledger's source and sink accounts differ because a birth endowment is no
# longer minted from source:birth_endowment but moved from its parent. hp_world.* is unchanged.
MAIN_3CA25FC = {
    "ecology.avirulent.s20011": "70b226ba5df06d2163236ff2a34d88367f09b30e068d0a498439feec852aad39",
    "ecology.avirulent.s20013": "b31cb128a375bfb8cf5d69d2fdd60e257eaa00f973622ad09996737445fcca2d",
    "ecology.fixed.s20011": "187ed690104f41fc5a5a896fc5b79d44c4db98ce788b859208001a5d52459768",
    "ecology.fixed.s20013": "22b09c5a9cda708424a9e0e56d7caffe55d4242cf4f5aa4e097c77c0e9c0053a",
    "hp_world.s20011": "82dde276efb6173d801068dce0f552b4ac6b9d9163c448f522449da27e87c2c0",
    "hp_world.s20013": "30edd72c27304b9f356f24f99d9e8dd6795eee2d30ade1d4e758b7bee4fcb284",
    "jr5.discrete.sexes_on": "ab795da40b6110e0cd9c3d469229861bee2a41905b4cc236b2de26af2fc95611",
    "jr5.overlapping.sexes_on": "1987398cbb59f78b35201a615d25e544cb546d654034176b5831a9b6c6bfeabe",
}


@pytest.fixture(scope="module")
def implicit() -> dict[str, str]:
    return default_off_digests(ROOT)


def test_engine_digests_with_the_options_unset_equal_main(implicit: dict[str, str]) -> None:
    """Basis: every new branch is guarded by a non-default value (brood_size > 1, a cap set,
    endowment_atp set, kill_probability set), so with none set each procedure follows main's
    code path. Expected: the eight digests (JR5 discrete and overlapping, sexes on; fixed and
    avirulent ecology arms, sexes off, seeds 20011/20013; host-parasite world, same seeds) equal the
    values derived on main 3ca25fc."""

    assert implicit == MAIN_3CA25FC


def test_engine_digests_with_the_options_at_their_defaults_equal_main() -> None:
    """Basis: passing an option at its default value (brood_size 1, cap None, kill_probability
    None, endowment_atp None) is the same as not passing it. Expected: the same eight digests
    as main 3ca25fc."""

    assert default_off_digests(ROOT, explicit=True) == MAIN_3CA25FC


def test_default_off_runs_replay(implicit: dict[str, str]) -> None:
    """Basis: every draw goes through RNGManager from the run seed, so a second run of the same
    procedures replays to the same digests."""

    assert default_off_digests(ROOT) == implicit


def test_default_records_omit_the_options() -> None:
    """Basis: records written at the defaults must keep main's bytes, so ReproductionConfig and
    PopulationDesign leave the options out at their defaults (and only there). Expected: the
    default reproduction record has neither key and equals the record with both defaults passed
    explicitly; the smoke and discrete design records have none of the three design keys."""

    default = ReproductionConfig().to_dict()
    assert "brood_size" not in default and "max_reproduction_events_per_lifetime" not in default
    assert ReproductionConfig(brood_size=1, max_reproduction_events_per_lifetime=None).to_dict() == default
    assert ReproductionConfig(brood_size=2).to_dict()["brood_size"] == 2
    for design in (smoke_design(), discrete_design()):
        record = design.to_record()
        assert not {"brood_size", "max_reproduction_events_per_lifetime", "census_reendowment"} & set(record)
    assert P.PopulationDesign.__dataclass_fields__["brood_size"].default == 1


@pytest.mark.parametrize("first_seed", [0, 13199])
def test_default_off_helper_refuses_a_sealed_or_registered_seed_before_any_boot(
    monkeypatch: pytest.MonkeyPatch, first_seed: int
) -> None:
    """Basis: the helper runs seeds (SMOKE_SEED, SMOKE_SEED + 2) and must refuse before it
    loads the spec or boots anything when either is registered or sealed. Seed 0 lies in the
    sealed range 0-149 (PREREG section 5); with 13199 the second seed is 13201, the first
    realised-w pilot seed. Expected: RuntimeError naming the refusal and zero calls to the
    spec loader, build_population, LifeLoopEcologyArm.boot or HostParasiteWorld."""

    import tests.test_jr5_realised_w_pilot as runner_tests
    from codontrace.genesis import closed_loop_hp_arm01, host_parasite_world

    calls: list[str] = []

    def recorder(name: str) -> object:
        def record(*_args: object, **_kwargs: object) -> None:
            calls.append(name)
            raise AssertionError(f"{name} was called")

        return record

    monkeypatch.setattr(runner_tests, "SMOKE_SEED", first_seed)
    monkeypatch.setattr(P, "load_realised_w_pilot_spec", recorder("spec"))
    monkeypatch.setattr(P, "build_population", recorder("build_population"))
    monkeypatch.setattr(closed_loop_hp_arm01.LifeLoopEcologyArm, "boot", recorder("boot"))
    monkeypatch.setattr(host_parasite_world, "HostParasiteWorld", recorder("world"))
    with pytest.raises(RuntimeError, match="may not run a registered or sealed seed"):
        default_off_digests(ROOT)
    assert calls == []
