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
MAIN_3CA25FC = {
    "ecology.avirulent.s20011": "fd806018df51e03d6692b1d14d67ab93e1ffb427f085451ccf0cc581e3ab393c",
    "ecology.avirulent.s20013": "b083fd45371d1fc5bcd3995feb2b630152e051babb3ec4e4c095b9c86cad46b2",
    "ecology.fixed.s20011": "723a2c7b4afe1f97c41d46e4f8bb47de1f965e94eb3ef2f97636030022193f05",
    "ecology.fixed.s20013": "1850e2225e3ce3094f0f0e538c933a5acb4434ac6e91b2dc200fa501ee042754",
    "hp_world.s20011": "82dde276efb6173d801068dce0f552b4ac6b9d9163c448f522449da27e87c2c0",
    "hp_world.s20013": "30edd72c27304b9f356f24f99d9e8dd6795eee2d30ade1d4e758b7bee4fcb284",
    "jr5.discrete.sexes_on": "baad3c8f3be71c349705ac75a742bfcbe925476755b5bbe53d9ccfd8c6a1318c",
    "jr5.overlapping.sexes_on": "3926db8f194afbc919f5b0b82f4b5b246c6b06ed6e7bba52ad11a10aa9b30c4d",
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
