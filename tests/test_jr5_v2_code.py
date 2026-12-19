"""JR5 PREREG v2 code, default off: reserved seed block, v2 founder and boot check, record on the run path,
run-time checks A1-A3, host migration and the v2 E2 exclusion path.

Every engine step here runs on seed 31411, outside every registered block, every sealed range, the v2 block
14000-14999, the v1 diagnosis probes (20001-20020, 20101, 20501-20502) and the engine-test seeds >= 40000
(checked by test_probe_seed_is_unregistered). The census and asexual series of these runs are never read: the
tests check instrument invariants, ids, genomes and ATP only, never w.

Background of each test group (prior practice and published work) and the analysis of the results after the
runs: docs/prereg/jr5/notes/V2_CODE_TESTS.md.
"""

from __future__ import annotations

import dataclasses
import json
import math
import shutil
from pathlib import Path
from typing import Any

import pytest

from codontrace.campaigns import jr5_realised_w_pilot as P
from codontrace.campaigns import jr5_v2 as V2
from codontrace.claimgate import jr5_v2_e2 as E2
from codontrace.errors import ConfigurationError
from tests.test_jr5_realised_w_pilot import _registered_or_sealed, no_engine_boot_on_registered_seeds, spec  # noqa: F401

ROOT = Path(__file__).resolve().parents[1]
V2_TEXT = ROOT / "docs" / "prereg" / "jr5" / "PREREG_V2.md"
V2_CONSTANTS = ROOT / "docs" / "prereg" / "jr5" / "jr5_prereg_v2_constants.json"
PROBE_SEED = 31411
N = 50
V1_PILOT_DIGEST = "jr5_e1_population_design:bd493d5bf37018c08613cfa843c1cc76f2755327266c4c869e558acb87059ae0"


def v2_design(**changes: Any) -> P.PopulationDesign:
    """The pinned v1 pilot design with the v2 founder; world 19 at N = 50 (ceil(sqrt(7 x 50)), PREREG_V2 gap 1)."""

    base = P.PILOT_POPULATION_DESIGN
    assert base is not None
    return dataclasses.replace(base, **{"founder_program": V2.V2_FOUNDER_PROGRAM, "world_size": 19, **changes})


def _tape(program: str) -> str:
    return program + "001" + "000000"


def _organism(oid: str, program: str) -> Any:
    from codontrace.genesis.organism import GenesisOrganism

    return GenesisOrganism.from_bits(oid, _tape(program), initial_runtime_atp=48.0)


def test_probe_seed_is_unregistered() -> None:
    """Basis: every engine step in this file must run on a seed no registered, sealed or v2 range holds.
    Expected: 31411 is outside the v1 blocks and sealed ranges (from the constants), outside 14000-14999,
    the v1 probes and the >= 40000 engine-test seeds."""

    assert not _registered_or_sealed(PROBE_SEED)
    assert not V2.in_v2_reserved_range(PROBE_SEED)
    assert not any(lo <= PROBE_SEED <= hi for lo, hi in ((20001, 20020), (20101, 20101), (20501, 20502)))
    assert PROBE_SEED < 40000


# ------------------------------------------------------------------ F1


@pytest.mark.parametrize("seed", [14000, 14001, 14060, 14101, 14201, 14240, 14901, 14930, 14999])
def test_every_jr5_boot_path_refuses_every_v2_block_seed(spec: P.RealisedWPilotSpec, seed: int) -> None:  # noqa: F811
    """Basis: PREREG_V2 sections 5 and 8: no v2 seed runs before the v2 lock and a reviewed v2 runner, and
    the reservation must be in code, not in the text only (the v1 log records a reserved-seed run by an early
    helper, 2026-11-28). Expected: smoke mode, pilot mode (even with a pilot block that contains the seed), the
    boot guard in both modes and build_population all raise for both ends of 14000-14999 and for the first and
    last seed of every v2 block; 4c310fd accepted 14001, 14201 and 14901 here."""

    with pytest.raises(ConfigurationError, match="14000-14999"):
        P.check_smoke_seeds(spec, [seed])
    inside = dataclasses.replace(spec, seed_block=(seed, seed), populations=1)
    with pytest.raises(ConfigurationError, match="14000-14999"):
        P.check_pilot_seeds(inside, [seed])
    for mode in (P.MODE_SMOKE, P.MODE_PILOT):
        with pytest.raises(ConfigurationError, match="14000-14999"):
            P._guard_boot(inside, mode, seed)
    design = P.PILOT_POPULATION_DESIGN
    assert design is not None
    with pytest.raises(ConfigurationError, match="14000-14999"):
        P.build_population(spec, design, seed, N)


@pytest.mark.parametrize("seed", [13999, 15000])
def test_seeds_just_outside_the_v2_block_are_not_v2_seeds(seed: int) -> None:
    """Basis: the reservation is exactly 14000-14999 (PREREG_V2 section 5). Expected: 13999 and 15000 are
    not v2 seeds (13999 stays refused as a v1 registered seed by the other guards)."""

    assert not V2.in_v2_reserved_range(seed)
    V2.refuse_v2_reserved_seed(seed)


def test_reserved_range_constant_matches_the_prereg_v2_table_and_constants() -> None:
    """Basis: the tester asked for a module constant pinned to the PREREG_V2 seed table, since the v1
    constants are locked. Expected: the constant is the v2 range, its four blocks are the four table rows
    and the four blocks of jr5_prereg_v2_constants.json, and every block lies inside the range."""

    import re

    rows = re.findall(r"^\| ([^|]+?) \| `(\d+)\u2013(\d+)` \|", V2_TEXT.read_text(encoding="utf-8"), re.M)
    table = {name.strip(): (int(lo), int(hi)) for name, lo, hi in rows}
    assert V2.V2_RESERVED_SEED_RANGE == (14000, 14999)
    assert sorted(table.values()) == sorted(V2.V2_SEED_BLOCKS.values())
    data = json.loads(V2_CONSTANTS.read_text(encoding="utf-8"))
    seeds = data["seeds"]
    assert tuple(seeds["reserved_range"]) == V2.V2_RESERVED_SEED_RANGE
    for name, block in V2.V2_SEED_BLOCKS.items():
        assert tuple(seeds[f"{name}_block"]) == block
        assert V2.V2_RESERVED_SEED_RANGE[0] <= block[0] <= block[1] <= V2.V2_RESERVED_SEED_RANGE[1]
    assert data["founder"]["program"] == V2.V2_FOUNDER_PROGRAM


# ------------------------------------------------------------------ P1


def test_v2_boot_check_accepts_the_v2_founder_and_refuses_each_broken_condition() -> None:
    """Basis: EC-3 (notes/NOTE.md:325) and PREREG_V2 section 2: homozygous over codon pairs (0, 1) and
    (2, 3), one prefix across founders, COPY_SELF among the two executed tokens. Expected: the v2 founder
    passes; the v1 founder 101 111 000 100 000 fails at pair 0; 111 111 000 100 000 fails at pair (2, 3);
    the self-interleaved 101 101 111 111 000 is homozygous but executes no COPY_SELF; two homozygous
    founders with different prefixes fail the same-prefix condition."""

    width = len(V2.V2_FOUNDER_PROGRAM)
    V2.check_founder_homozygous_prefixes([_organism(f"h{i}", V2.V2_FOUNDER_PROGRAM) for i in range(3)], width)
    cases = {
        "101111000100000": "heterozygous",
        "111111000100000": "heterozygous",
        "101101111111000": "executes no COPY_SELF",
    }
    for program, message in cases.items():
        with pytest.raises(ConfigurationError, match=message):
            V2.check_founder_homozygous_prefixes([_organism("h0", program)], width)
    with pytest.raises(ConfigurationError, match="differ in their coding prefix"):
        V2.check_founder_homozygous_prefixes(
            [_organism("h0", V2.V2_FOUNDER_PROGRAM), _organism("h1", "111111100100000")], width
        )


def test_v1_designs_and_the_boot_default_are_unchanged() -> None:
    """Basis: the v2 fields are opt-in and left out of the design record at their defaults, and the boot
    argument defaults to FOUNDER_PROGRAM, so every v1 digest and sealed replay holds. Expected: the pinned
    v1 pilot design digest bd493d5b... (DEVIATIONS 2026-11-28), no v2 key in its record, and a founder tape
    built with founder_program None equal to one built without the argument."""

    from codontrace.genesis.closed_loop_hp_arm01 import FOUNDER_PROGRAM
    from codontrace.genesis.closed_loop_hp_arm01 import _tape as tape

    design = P.PILOT_POPULATION_DESIGN
    assert design is not None
    assert design.digest() == V1_PILOT_DIGEST
    assert "founder_program" not in design.to_record() and "migrants_per_generation" not in design.to_record()
    assert tape("001", "000000") == tape("001", "000000", FOUNDER_PROGRAM) == FOUNDER_PROGRAM + "001000000"
    assert v2_design().digest() != V1_PILOT_DIGEST
    with pytest.raises(ConfigurationError):
        tape("001", "000000", "1111")


def test_v2_design_boots_homozygous_founders_that_meet_ec3(spec: P.RealisedWPilotSpec) -> None:  # noqa: F811
    """Basis: the strict EC-3 check of tests/test_jr5_ec3_homozygous_founder.py fails for all 50 v1
    founders; with the v2 founder program set in the design it must pass. Expected: 50 founders, every one
    carrying 111111000000000 before its locus and window, and zero EC-3 violations."""

    from tests.test_jr5_ec3_homozygous_founder import ec3_violations

    arm = P.build_population(spec, v2_design(), PROBE_SEED, N)
    bits = [str(o.genome.to_compact()) for o in arm.runner.population.organisms]
    assert len(bits) == N and all(b.startswith(V2.V2_FOUNDER_PROGRAM) for b in bits)
    assert ec3_violations(bits, len(V2.V2_FOUNDER_PROGRAM)) == []


def test_build_population_runs_the_v2_boot_check_for_a_v2_design(spec: P.RealisedWPilotSpec) -> None:  # noqa: F811
    """Basis: the v1 boot check only asks that founders share one coding prefix, which a heterozygous
    founder passes; a v2 design must run the v2 check instead (PREREG_V2 section 2). Expected: a v2 design
    whose founder program is the heterozygous v1 program 101 111 000 100 000 is refused at build time with
    the EC-3 heterozygosity message, though every founder shares that prefix."""

    with pytest.raises(ConfigurationError, match="heterozygous"):
        P.build_population(spec, v2_design(founder_program="101111000100000"), PROBE_SEED, N)


# ------------------------------------------------------------------ P2


def test_v2_record_is_verified_on_the_run_path(
    spec: P.RealisedWPilotSpec,  # noqa: F811
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Basis: PREREG_V2 section 8: a v2 design boots only after PREREG_V2.record.json re-hashes from disk to
    the pinned digest. Expected: the real checkout verifies to the pin; a copy with one hashed file changed
    is refused and names it; a copy without the record is refused; and build_population with a v2 design
    refuses before any boot when the pin differs."""

    from codontrace.campaigns import jr5_v2_pin

    assert V2.verify_v2_record(ROOT) == jr5_v2_pin.V2_RECORD_DIGEST
    record = json.loads((ROOT / V2.V2_RECORD_RELPATH).read_text(encoding="utf-8"))
    for path, _sha in record["manifest"]["files"]:
        (tmp_path / path).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / path, tmp_path / path)
    shutil.copyfile(ROOT / V2.V2_RECORD_RELPATH, tmp_path / V2.V2_RECORD_RELPATH)  # bytes, no newline translation
    assert V2.verify_v2_record(tmp_path) == jr5_v2_pin.V2_RECORD_DIGEST
    target = tmp_path / "docs/prereg/jr5/notes/NOTE.md"
    target.write_bytes(target.read_bytes() + b"\nedited\n")
    with pytest.raises(ConfigurationError, match="notes/NOTE.md"):
        V2.verify_v2_record(tmp_path)
    (tmp_path / V2.V2_RECORD_RELPATH).unlink()
    with pytest.raises(ConfigurationError, match="not readable"):
        V2.verify_v2_record(tmp_path)
    booted: list[int] = []
    from codontrace.genesis import closed_loop_hp_arm01 as arm_module

    monkeypatch.setattr(arm_module.LifeLoopEcologyArm, "boot", lambda *a, **k: booted.append(1))
    monkeypatch.setattr(jr5_v2_pin, "V2_RECORD_DIGEST", "f" * 64)
    with pytest.raises(ConfigurationError, match="pinned digest"):
        P.build_population(spec, v2_design(), PROBE_SEED, N)
    assert booted == []


# ------------------------------------------------------------------ P3


def test_v2_founder_executes_copy_self_twice_and_every_mother_bears_exactly_six(
    spec: P.RealisedWPilotSpec,  # noqa: F811
) -> None:
    """Basis: PREREG_V2 sections 2 and 3: a discrete-census life executes tokens 0 and 1; under the v2
    founder both are COPY_SELF and EAT_LUMEN is never executed; the first makes the one reproduction event
    of brood b = 6 and the lifetime cap refuses the second; founders start at birth_atp 48. Expected: every
    founder's executed actions are [COPY_SELF, COPY_SELF] at 48 ATP; after one step every bearer bore
    exactly 6, every non-male founder bore (pairing success 1, with males present at m = 0.5 and N = 50),
    no male bore, and births = 6 x mothers."""

    from codontrace.genesis.population import mating_type_of

    design = v2_design()
    arm = P.build_population(spec, design, PROBE_SEED, N)
    founders = arm.runner.population.organisms
    assert all(V2.executed_actions(o) == ["COPY_SELF", "COPY_SELF"] for o in founders)
    assert all(o.atp_state.runtime_available == 48.0 for o in founders)
    sexual = arm.runner.configs.effective_sexual_config
    types = {o.id: mating_type_of(arm.runner.population, o.id, seed=PROBE_SEED + 1, sexual=sexual) for o in founders}
    assert "male" in types.values()
    known = {o.id for o in founders}
    arm.run_generations(1)
    born = [r for r in arm.runner.population.lineage if r.organism_id not in known]
    per_mother: dict[str, int] = {}
    for r in born:
        assert r.parent_id is not None
        per_mother[r.parent_id] = per_mother.get(r.parent_id, 0) + 1
    assert set(per_mother.values()) == {design.brood_size} == {6}
    assert set(per_mother) == {oid for oid, kind in types.items() if kind != "male"}
    assert len(born) == 6 * len(per_mother)


# ------------------------------------------------------------------ P4


def test_auxiliary_check_counts_count_each_violation() -> None:
    """Basis: the exact predicates A1-A3 of PREREG_V2 section 3. Expected: a clean step gives 0, 0, 0; a
    non-male recruit without COPY_SELF counts for A1; a brood of 5, a male bearer and a bearer born in the
    step count for A2; an unpaired hermaphrodite with a male present counts for A3, but not without a male
    (then only asexual organisms are eligible), and an asexual organism that bore nothing always counts."""

    start = {"a": "asexual", "h": "hermaphrodite", "m": "male"}
    clean = dict(
        start_types=start,
        births_per_mother={"a": 6, "h": 6},
        recruit_types={"r1": "hermaphrodite", "r2": "male"},
        recruit_actions={"r1": ["COPY_SELF", "COPY_SELF"], "r2": []},
        brood_size=6,
    )
    assert V2.auxiliary_check_counts(**clean) == dict.fromkeys(V2.AUXILIARY_CHECK_KEYS, 0)
    a1 = {**clean, "recruit_actions": {"r1": ["EAT_LUMEN", "EAT_LUMEN"], "r2": []}}
    assert V2.auxiliary_check_counts(**a1)["a1_fertile_recruit_without_copy_self"] == 1
    a2 = {**clean, "births_per_mother": {"a": 5, "h": 6, "m": 6, "new": 6}}
    assert V2.auxiliary_check_counts(**a2)["a2_mother_off_brood"] == 3
    a3 = {**clean, "births_per_mother": {"a": 6}}
    assert V2.auxiliary_check_counts(**a3)["a3_unpaired_eligible"] == 1
    no_male = {**a3, "start_types": {"a": "asexual", "h": "hermaphrodite"}}
    assert V2.auxiliary_check_counts(**no_male)["a3_unpaired_eligible"] == 0
    lazy = {**clean, "births_per_mother": {"h": 6}}
    assert V2.auxiliary_check_counts(**lazy)["a3_unpaired_eligible"] == 1


def test_v2_run_records_and_checks_a1_a3_every_generation(spec: P.RealisedWPilotSpec) -> None:  # noqa: F811
    """Basis: A1-A3 are run-time checks that stop the run (PREREG_V2 section 3). Expected: a blinded smoke
    run of 3 generations on the v2 design names all three checks as passed in every generation after the
    founders; when the recruits are made to execute no COPY_SELF, the same run stops with an A1 invariant error
    that withholds the details (blind run)."""

    fit_module, _sha = P.load_fit(spec, ROOT)
    checked: list[list[str]] = []
    P._run_seed(spec, v2_design(), PROBE_SEED, N, 3, fit_module, lambda _r, c: checked.append(c), P.MODE_SMOKE)
    assert len(checked) == 4
    assert all(set(V2.AUXILIARY_CHECK_KEYS) <= set(c) for c in checked[1:])

    def sterile(org: Any, executed: int = V2.EXECUTED_TOKENS) -> list[str]:
        return []

    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(P, "executed_actions", sterile)
        with pytest.raises(P.PilotInvariantError, match=r"a1_fertile_recruit_without_copy_self .*withheld"):
            P._run_seed(spec, v2_design(), PROBE_SEED, N, 3, fit_module, lambda _r, _c: None, P.MODE_SMOKE)


# ------------------------------------------------------------- migration


def test_migration_is_off_by_default_and_needs_a_v2_design() -> None:
    """Basis: OD-V2-1 is default off; v1 rows and digests must not change. Expected: the v1 design has
    migrants 0; a v1 discrete step record has no migration key; M > 0 is refused without a v2 founder
    program, a negative M is refused, and M >= N is refused at build time."""

    design = P.PILOT_POPULATION_DESIGN
    assert design is not None and design.migrants_per_generation == 0
    with pytest.raises(ConfigurationError, match="v2 design"):
        dataclasses.replace(design, migrants_per_generation=1)
    with pytest.raises(ConfigurationError, match="non-negative"):
        v2_design(migrants_per_generation=-1)
    assert "migrants_per_generation" in v2_design(migrants_per_generation=1).to_record()


def test_migration_off_keeps_the_v1_step_record_keys(spec: P.RealisedWPilotSpec) -> None:  # noqa: F811
    """Basis: default off must leave the v1 step record unchanged. Expected: a v1 discrete step on the
    pinned design gives exactly the five v1 keys (births, parents_survived, newborns_removed,
    capacity_refusals, thinned)."""

    design = P.PILOT_POPULATION_DESIGN
    assert design is not None
    arm = P.build_population(spec, design, PROBE_SEED, N)
    step = P._discrete_step(arm, 1, N, PROBE_SEED, endowment_atp=design.birth_atp)
    assert set(step) == {"births", "parents_survived", "newborns_removed", "capacity_refusals", "thinned"}


def test_one_host_immigrant_per_generation_from_the_frozen_founder_pool(spec: P.RealisedWPilotSpec) -> None:  # noqa: F811
    """Basis: OD-V2-1 option A: after the census, M = 1 immigrant per generation, drawn uniformly with
    replacement from the frozen founder pool by RNGManager(seed, "jr5-migration").fork("g<g>/i<k>"), runtime
    ATP birth_atp 48 credited from source:jr5_migration, one journal row each. Expected over 2 generations:
    census exactly N (N - 1 recruits plus 1 immigrant), immigrant ids m1-0 and m2-0 carrying the genome and
    asexual flag of pool member randrange(50) of their fork, a world-ledger source total of 2 x 48 = 96, a
    closed ledger, and an identical journal digest when the run is repeated (replay)."""

    from codontrace.rng import RNGManager

    design = v2_design(migrants_per_generation=1)
    digests = []
    for _ in range(2):
        arm = P.build_population(spec, design, PROBE_SEED, N)
        pool = V2.frozen_founder_pool(arm.runner.population.organisms)
        run: list[str] = []
        for g in (1, 2):
            step = P._discrete_step(arm, g, N, PROBE_SEED, endowment_atp=48.0, design=design, pool=pool)
            organisms = {o.id: o for o in arm.runner.population.organisms}
            assert len(organisms) == N and step["immigrants"] == 1
            (row,) = step["migration"]
            index = RNGManager(seed=PROBE_SEED).fork("jr5-migration").fork(f"g{g}/i0").randrange(N)
            assert row["immigrant"] == f"m{g}-0" and row["pool_index"] == index
            immigrant = organisms[f"m{g}-0"]
            assert str(immigrant.genome.to_compact()) == pool[index][0]
            assert immigrant.asexual_lineage is pool[index][1]
            assert immigrant.atp_state.runtime_available == 48.0
            run.append(step["migration_digest"])
        ledger = arm.runner.atp_ledger
        assert abs(float(ledger.balance(V2.MIGRATION_SOURCE))) == pytest.approx(96.0)
        assert P._ledger_residual(arm) == 0.0
        digests.append(run)
    assert digests[0] == digests[1]


def test_an_extinct_population_receives_no_immigrant(spec: P.RealisedWPilotSpec) -> None:  # noqa: F811
    """Basis: census 0 is absorbing for E5 (PREREG_V2 gap 7), and migration must not rescue it. Expected:
    apply_host_migration on an empty population returns no journal row and adds no organism."""

    design = v2_design(migrants_per_generation=1)
    arm = P.build_population(spec, design, PROBE_SEED, N)
    pool = V2.frozen_founder_pool(arm.runner.population.organisms)
    arm.runner.population = dataclasses.replace(arm.runner.population, organisms=())
    assert V2.apply_host_migration(arm, pool, 1, PROBE_SEED, 1, birth_atp=48.0) == []
    assert arm.runner.population.organisms == ()


def test_check_row_refuses_a_census_or_journal_that_does_not_match_the_immigrants(
    spec: P.RealisedWPilotSpec,  # noqa: F811
) -> None:
    """Basis: with M immigrants the census is min(births, N - M) + M and the journal has one row per
    immigrant. Expected: a consistent row passes census_is_thinned_offspring and migration_journal; one
    immigrant too many in the census, or a journal one row short, raises."""

    design = v2_design(migrants_per_generation=1)
    arm = P.build_population(spec, design, PROBE_SEED, N)
    pool = V2.frozen_founder_pool(arm.runner.population.organisms)
    founders_row = P.census_row(arm, 0, set(), len(arm.runner.population.organisms[0].genome.to_compact()), PROBE_SEED)
    step = P._discrete_step(arm, 1, N, PROBE_SEED, endowment_atp=48.0, design=design, pool=pool)
    row = P.census_row(arm, 1, set(), founders_row["genome_length_founders"], PROBE_SEED, births=step["births"])
    row.update(step)
    soft_k = design.soft_k(N)
    names = P.check_row(row, founders_row, spec, soft_k, host_n=N, blinded=True)
    assert {"census_is_thinned_offspring", "migration_journal"} <= set(names)
    with pytest.raises(P.PilotInvariantError, match="census_is_thinned_offspring"):
        P.check_row({**row, "immigrants": 2}, founders_row, spec, soft_k, host_n=N, blinded=True)
    with pytest.raises(P.PilotInvariantError, match="migration_journal"):
        P.check_row({**row, "migration": []}, founders_row, spec, soft_k, host_n=N, blinded=True)


def test_migration_constants_match_the_code_and_the_record_check() -> None:
    """Basis: OD-V2-1 values live in jr5_prereg_v2_constants.json and the adapter compares a run record's
    migration block with them. Expected: M = 1, host side, frozen founder pool, after census and before
    contact, no immigration into an extinct population, namespace and ATP source equal to the code; a
    matching record passes; another M, a missing key or immigrants_total != M x generations with a census
    are refused."""

    constants = E2.load_v2_constants(ROOT)
    block = constants["migration_on"]
    assert (block["migrants_per_generation"], block["side"], block["source"]) == (1, "host", "frozen_founder_pool")
    assert block["timing"] == "after_census_before_contact" and block["into_extinct"] is False
    assert block["rng_namespace"] == V2.MIGRATION_NAMESPACE and block["atp_source"] == V2.MIGRATION_SOURCE
    good_block = {k: block[k] for k in ("side", "migrants_per_generation", "source", "timing", "into_extinct")}
    good = {"migration": good_block, "immigrants_total": 100, "generations_with_census": 100}
    E2.check_migration_record(good, constants)
    bad_m = {**good, "migration": {**good_block, "migrants_per_generation": 2}}
    missing = {**good, "migration": {k: v for k, v in good_block.items() if k != "timing"}}
    short = {**good, "immigrants_total": 99}
    for record in (bad_m, missing, short):
        with pytest.raises(ConfigurationError):
            E2.check_migration_record(record, constants)


# --------------------------------------------------------- E2 exclusion


def test_exclusion_cap_is_the_v1_fraction_exactly() -> None:
    """Basis: the v1 cap is 20% of a cell (8 of 40, PREREG.md:38; constants gate_e1.exclusion_cap_fraction
    0.2), applied to E2 cells of 60 seeds under OD-V2-2. Expected: floor(0.2 x 40) = 8, floor(0.2 x 60) = 12,
    floor(0.2 x 59) = 11, and the constant is the v1 value."""

    v1 = json.loads((ROOT / "docs/prereg/jr5/jr5_prereg_constants.json").read_text(encoding="utf-8"))
    cap = v1["gate_e1"]["exclusion_cap_fraction"]
    assert cap == 0.2 and v1["gate_e1"]["on_exceed_exclusion_cap"] == "instrument_fail"
    assert [E2.exclusion_cap(n, cap) for n in (40, 60, 59)] == [8, 12, 11]


def _cell(n: int, extinct: set[int], freq: float, horizon: int = 100) -> E2.V2E2Cell:
    runs = [
        E2.V2E2Run(s, None, 50, 49, 10, 0.5) if s in extinct else E2.V2E2Run(s, freq) for s in range(14001, 14001 + n)
    ]
    return E2.v2_e2_cell(runs, horizon=horizon, cap_fraction=0.2)


def test_extinct_seeds_are_excluded_counted_and_capped() -> None:
    """Basis: OD-V2-2 (provisional): an extinct seed is an exclusion counted toward the 20% cap; above the
    cap the cell is an instrument failure. Expected: 12 extinct of 60 is ok with 48 kept; 13 extinct of 60
    is an instrument failure; the extinct seeds are listed."""

    ok = _cell(60, set(range(14001, 14013)), 0.3)
    assert ok.status == E2.STATUS_OK and len(ok.kept) == 48 and len(ok.extinct_seeds) == 12 and ok.cap == 12
    fail = _cell(60, set(range(14001, 14014)), 0.3)
    assert fail.status == E2.STATUS_INSTRUMENT_FAIL and len(fail.extinct_seeds) == 13


def test_contrast_pairs_survivors_and_reports_the_0_1_sensitivity_pair() -> None:
    """Basis: OD-V2-2: the paired contrast uses the seeds that survived in both arms; the sensitivity pair
    scores every extinct seed 0 and then 1. Cell of 4 seeds, treatment frequency 0.6 with seed 14001
    extinct, control 0.2 with seed 14002 extinct. Expected: pairs 14003 and 14004 with difference 0.4,
    dropped 14001 and 14002; extinct-as-0 gives -0.2, 0.6, 0.4, 0.4; extinct-as-1 gives 1 - 0.2 = 0.8, 0.6 - 1 = -0.4, 0.4,
    0.4; status ok (cap floor(0.8) = 0 would fail a cell of 4, so the cap is checked on a cell of 10)."""

    t = E2.V2E2Cell("ok", (14001, 14002, 14003, 14004), {14002: 0.6, 14003: 0.6, 14004: 0.6}, (14001,), 0)
    c = E2.V2E2Cell("ok", (14001, 14002, 14003, 14004), {14001: 0.2, 14003: 0.2, 14004: 0.2}, (14002,), 0)
    out = E2.v2_e2_contrast(t, c)
    assert out["paired"] == pytest.approx({14003: 0.4, 14004: 0.4})
    assert out["pairs_dropped"] == [14001, 14002]
    assert out["report_same_score"]["extinct_as_0"] == pytest.approx({14001: -0.2, 14002: 0.6, 14003: 0.4, 14004: 0.4})
    assert out["report_same_score"]["extinct_as_1"] == pytest.approx({14001: 0.8, 14002: -0.4, 14003: 0.4, 14004: 0.4})
    assert out["bounds"]["bound_low"] == pytest.approx({14001: -0.2, 14002: -0.4, 14003: 0.4, 14004: 0.4})
    assert out["bounds"]["bound_high"] == pytest.approx({14001: 0.8, 14002: 0.6, 14003: 0.4, 14004: 0.4})
    assert out["status"] == "ok"
    assert _cell(10, {14001, 14002, 14003}, 0.5).status == E2.STATUS_INSTRUMENT_FAIL  # 3 > floor(2.0)
    e5 = E2.e5_extinction_contrast(_cell(10, {14001, 14002}, 0.5), _cell(10, {14001}, 0.5))
    assert e5["difference"] == pytest.approx(0.1)


def test_v2_e2_run_validation_and_the_v1_verdict_is_untouched() -> None:
    """Basis: a v2 E2 run has exactly one of a finite frequency in [0, 1] and an extinction generation
    1..H; the v1 verdict keeps its own rule (finite frequency for every run) and does not import the v2
    path. Expected: both-or-neither, NaN, 1.5, generation 0 and generation H + 1 are refused; the v1
    verdict module names no v2 module."""

    for bad in ((None, None), (0.5, 3), (math.nan, None), (1.5, None), (None, 0)):
        with pytest.raises(ConfigurationError):
            E2.V2E2Run(14001, *bad)
    with pytest.raises(ConfigurationError, match="after H"):
        E2.v2_e2_cell([E2.V2E2Run(14001, None, 101, 100, 7, 0.5)], horizon=100, cap_fraction=0.2)
    source = (ROOT / "src/codontrace/claimgate/jr5_verdict.py").read_text(encoding="utf-8")
    assert "jr5_v2" not in source


# ----------------------------------------------------- E2 decision rule (N1)


def _mean_call(diffs: Any) -> int:
    """Test double for the registered E2 test: rejects in the sign of the mean when |mean| > 0.1."""

    values = list(diffs.values())
    mean = sum(values) / len(values)
    # 1e-12 absorbs float summation error, so a mean of exactly -0.1 by hand stays a non-rejection.
    return 0 if abs(mean) <= 0.1 + 1e-12 else (1 if mean > 0 else -1)


def _cells(n: int, t_extinct: set[int], c_extinct: set[int], t_freq: float, c_freq: float) -> Any:
    def cell(extinct: set[int], freq: float) -> E2.V2E2Cell:
        runs = [
            E2.V2E2Run(s, None, 50, 49, 10, 0.5) if s in extinct else E2.V2E2Run(s, freq)
            for s in range(14001, 14001 + n)
        ]
        return E2.v2_e2_cell(runs, horizon=100, cap_fraction=0.2)

    return cell(t_extinct, t_freq), cell(c_extinct, c_freq)


def test_contrast_cap_applies_to_the_pairs_a_contrast_drops() -> None:
    """Basis: review of ae35fc0, N1 repro: 12 extinct seeds in each cell, a different set in each, keep both cells
    inside their own cap (12 of 60) but drop 24 of 60 pairs (40%) from the paired contrast. Background: an exclusion
    cap decided in advance bounds how much of the planned sample a conclusion may lose; applying it per cell only
    lets the union of two cells' exclusions exceed it. Expected: both cells ok, 24 pairs dropped, contrast cap
    floor(0.2 x 60) = 12, outcome instrument failure; with the two sets equal (12 dropped) the cap holds."""

    t, c = _cells(60, set(range(14001, 14013)), set(range(14013, 14025)), 0.6, 0.2)
    assert t.status == c.status == E2.STATUS_OK
    decision = E2.v2_e2_decision(E2.v2_e2_contrast(t, c), _mean_call, cap_fraction=0.2)
    assert (decision["pairs_dropped"], decision["contrast_cap"]) == (24, 12)
    assert decision["outcome"] == E2.OUTCOME_INSTRUMENT_FAIL and decision["direction"] == 0
    t, c = _cells(60, set(range(14001, 14013)), set(range(14001, 14013)), 0.6, 0.2)
    assert E2.v2_e2_decision(E2.v2_e2_contrast(t, c), _mean_call, cap_fraction=0.2)["outcome"] == "directional"


def test_directional_result_needs_survivor_pairs_and_both_bounds_to_agree() -> None:
    """Basis: decision rule of PREREG_V2 section 4, gap 8: a directional E2 result counts only when the survivor
    pairs and both worst-case bounds reject in the same direction. With extinctions in one cell only, the bounds
    equal the same-score pair of the 2026-12-05 draft, so the numbers below are unchanged. Background: sensitivity analysis for
    outcomes missing not at random keeps a conclusion only if it survives the worst-case bounds (score the missing
    outcomes at each extreme). Expected, with a test double that rejects when |mean difference| > 0.1:
    agreeing case, treatment 0.6, control 0.2, 3 treatment seeds extinct of 60: paired +0.4, extinct-as-0 mean
    (57 x 0.4 + 3 x (-0.2)) / 60 = 0.37, extinct-as-1 (57 x 0.4 + 3 x 0.8) / 60 = 0.42, all +1 -> directional +1.
    Disagreeing case, treatment 0.35, control 0.2, 10 treatment seeds extinct: paired +0.15 (+1), extinct-as-0
    (50 x 0.15 + 10 x (-0.2)) / 60 = 0.0917 (0), extinct-as-1 (7.5 + 8) / 60 = 0.258 (+1) -> inconclusive.
    Mirror of the agreeing case (treatment 0.2, control 0.6, 3 control seeds extinct): directional -1. A null case
    (equal frequencies) is not significant."""

    t, c = _cells(60, {14001, 14002, 14003}, set(), 0.6, 0.2)
    agree = E2.v2_e2_decision(E2.v2_e2_contrast(t, c), _mean_call, cap_fraction=0.2)
    assert agree["calls"] == {"paired": 1, "bound_low": 1, "bound_high": 1}
    assert (agree["outcome"], agree["direction"]) == (E2.OUTCOME_DIRECTIONAL, 1)
    t, c = _cells(60, set(range(14001, 14011)), set(), 0.35, 0.2)
    split = E2.v2_e2_decision(E2.v2_e2_contrast(t, c), _mean_call, cap_fraction=0.2)
    assert split["calls"] == {"paired": 1, "bound_low": 0, "bound_high": 1}
    assert (split["outcome"], split["direction"]) == (E2.OUTCOME_INCONCLUSIVE, 0)
    t, c = _cells(60, set(), {14001, 14002, 14003}, 0.2, 0.6)
    mirror = E2.v2_e2_decision(E2.v2_e2_contrast(t, c), _mean_call, cap_fraction=0.2)
    assert (mirror["outcome"], mirror["direction"]) == (E2.OUTCOME_DIRECTIONAL, -1)
    t, c = _cells(60, set(), set(), 0.3, 0.3)
    assert E2.v2_e2_decision(E2.v2_e2_contrast(t, c), _mean_call, cap_fraction=0.2)["outcome"] == "not_significant"
    with pytest.raises(ConfigurationError):
        E2.v2_e2_decision(E2.v2_e2_contrast(t, c), lambda _d: 2, cap_fraction=0.2)


def test_instrument_failure_in_the_control_cell_only_fails_the_contrast() -> None:
    """Basis: review of ae35fc0, N4: a contrast must fail when either cell is an instrument failure; a check on the
    treatment cell only would let a failed control through. Expected: control with 13 extinct of 60 (above the cap
    of 12), treatment with none: the control cell fails, the contrast status and the decision are instrument
    failures, though the treatment cell is ok."""

    t, c = _cells(60, set(), set(range(14001, 14014)), 0.6, 0.2)
    assert t.status == E2.STATUS_OK and c.status == E2.STATUS_INSTRUMENT_FAIL
    contrast = E2.v2_e2_contrast(t, c)
    assert contrast["status"] == E2.STATUS_INSTRUMENT_FAIL
    assert E2.v2_e2_decision(contrast, _mean_call, cap_fraction=0.2)["outcome"] == E2.OUTCOME_INSTRUMENT_FAIL


_UNWRAPPED_BOOT = __import__(
    "codontrace.genesis.closed_loop_hp_arm01", fromlist=["LifeLoopEcologyArm"]
).LifeLoopEcologyArm.boot  # captured at import, before the autouse safety net wraps it


def test_engine_boot_refuses_a_v2_seed_with_a_non_default_founder_unless_the_lock_was_checked(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Basis: review of ae35fc0, N2: a helper calling the engine directly could boot the v2 founder on a v2 seed,
    outside the JR5 runner and its seed guards. Background: defence in depth puts the reservation at the lowest
    layer that can enforce it, without making that layer depend on the layer above (the engine keeps its own
    constant). Expected: the engine constant equals the v2 range; LifeLoopEcologyArm.boot with the v2 founder on
    14000, 14501 and 14999 is refused before any organism is built; 13999 and 15000 are not refused by this check
    here (the JR5 guards refuse it). The step after the check is stubbed before any call and the unwrapped boot is
    used under that stub, so no engine run happens on any seed, refused or not."""

    from codontrace.genesis import closed_loop_hp_arm01 as arm_module

    assert arm_module.JR5_V2_RESERVED_SEEDS == V2.V2_RESERVED_SEED_RANGE
    boot = _UNWRAPPED_BOOT

    class Stop(Exception):
        pass

    def stop(*_a: Any, **_k: Any) -> Any:
        raise Stop

    monkeypatch.setattr(arm_module, "ecology_arm_to_passage", stop)
    for seed in (14000, 14501, 14999):
        with pytest.raises(ConfigurationError, match="reserved by JR5 PREREG v2"):
            boot(arm="avirulent", seed=seed, founder_program=V2.V2_FOUNDER_PROGRAM)
    for seed in (13999, 15000):
        with pytest.raises(Stop):
            boot(arm="avirulent", seed=seed, founder_program=V2.V2_FOUNDER_PROGRAM)
    with pytest.raises(Stop):
        boot(arm="avirulent", seed=14001)
    with pytest.raises(Stop):
        boot(arm="avirulent", seed=14001, founder_program=V2.V2_FOUNDER_PROGRAM, jr5_v2_lock_checked=True)


def test_default_engine_path_digests_on_an_unsealed_seed_are_pinned() -> None:
    """Basis: review of ae35fc0, N7: the v2 change adds a founder-program branch to the life-loop ecology arm; the
    default path (no founder program) must build the same tape and the same ATP history as before. The reviewer's
    heads and hp digests boot sealed seeds, so this pin uses the unsealed seed 31411 instead. Background: a
    regression pin compares a byte-exact digest of a deterministic history before and after a change; only values
    without floats are hashed (journals hold integer and exact-fraction amounts), so the pin is the same on every
    supported Python. Expected, computed from main 846a9e3 (before any v2 engine change) and equal on this branch,
    on Python 3.11 and 3.13: the host-parasite world (profile "c", seed 31411, 60 steps) journal digest
    20654ddf72903e97 (first 16 hex of sha256 over the sorted-key JSON lines), and the ATP ledger head of
    LifeLoopEcologyArm.boot(arm="copassaged", seed=31411) after 3 generations
    6ba91d1dc2e1c72b51b3b5ced64ef71d49199a77a8e99950a974ed2b8dfe951d (births settle via CLEARING while organisms and ATP stay bit-for-bit identical)."""

    import hashlib

    from codontrace.genesis.closed_loop_hp_arm01 import LifeLoopEcologyArm
    from codontrace.genesis.host_parasite_world import HostParasiteProfile, HostParasiteWorld

    world = HostParasiteWorld(HostParasiteProfile(profile_id="c", seed=31411))
    world.run(60)
    lines = "\n".join(json.dumps(r, sort_keys=True) for r in world.atp_ledger.journal_records())
    assert hashlib.sha256(lines.encode()).hexdigest()[:16] == "20654ddf72903e97"
    arm = LifeLoopEcologyArm.boot(arm="copassaged", seed=31411)
    arm.run_generations(3)
    assert arm.runner.atp_ledger is not None
    # Births now route through CLEARING via settle_generation; organisms and runtime ATP are bit-for-bit unchanged.
    assert arm.runner.atp_ledger.head == "6ba91d1dc2e1c72b51b3b5ced64ef71d49199a77a8e99950a974ed2b8dfe951d"


# ------------------------------------------- E2 rule: strata, worst-case bounds, intersection-union Holm
# Background shared by the tests below: each seed runs in both cells of a contrast, so survival to H is observed in
# both and each seed sits in one observed stratum (S11, S01, S10, S00). The survivor effect over S11 is then
# identified without extra assumptions. A conclusion about the whole seed vector is kept only if it holds at the
# sharp worst-case completions of the missing outcomes of a bounded variable (each missing value at the end of
# [0, 1] least favourable to the claimed direction), and a claim that needs several tests to reject together is an
# intersection-union test whose p-value is the largest of its parts. Post-run analysis: notes/V2_CODE_TESTS.md.


def _run(seed: int, state: Any) -> E2.V2E2Run:
    if state == "x":
        return E2.V2E2Run(seed, None, 40, 39, 7, 0.5)
    if state == "r":
        return E2.V2E2Run(seed, None, replay_source_extinct_at=30)
    return E2.V2E2Run(seed, float(state))


def _pair(t: dict[int, Any], c: dict[int, Any]) -> Any:
    tc = E2.v2_e2_cell([_run(s, v) for s, v in sorted(t.items())], horizon=100, cap_fraction=0.2)
    cc = E2.v2_e2_cell([_run(s, v) for s, v in sorted(c.items())], horizon=100, cap_fraction=0.2)
    return tc, cc


def _mean(diffs: Any) -> float:
    return sum(diffs.values()) / len(diffs)


def test_same_score_pair_is_not_a_worst_case_bound_when_both_cells_lose_seeds() -> None:
    """Basis: sharp worst-case bounds of a bounded outcome; this pins the defect of the 2026-12-05 rule. Data: 60
    seeds, 50 survivor pairs at 0.2 (treatment) and 0.4 (control), 5 seeds extinct in the treatment only, 5 in the
    control only. Expected: same-score pair -0.183 and -0.183 (both reject with the |mean| > 0.1 double, so the old
    rule called -1), bound_low -0.267, bound_high -0.100 (no rejection), outcome inconclusive."""

    t = {s: 0.2 for s in range(14001, 14061)}
    c = {s: 0.4 for s in range(14001, 14061)}
    for s in range(14051, 14056):
        t[s] = "x"
    for s in range(14056, 14061):
        c[s] = "x"
    out = E2.v2_e2_contrast(*_pair(t, c))
    same = out["report_same_score"]
    assert _mean(same["extinct_as_0"]) == pytest.approx(-11 / 60)
    assert _mean(same["extinct_as_1"]) == pytest.approx(-11 / 60)
    assert _mean(out["bounds"]["bound_low"]) == pytest.approx(-16 / 60)
    assert _mean(out["bounds"]["bound_high"]) == pytest.approx(-0.1)
    d = E2.v2_e2_decision(out, _mean_call, cap_fraction=0.2)
    assert d["calls"] == {"paired": -1, "bound_low": -1, "bound_high": 0}
    assert (d["outcome"], d["direction"]) == (E2.OUTCOME_INCONCLUSIVE, 0)


def test_bounds_equal_the_primary_analysis_without_discordant_extinction() -> None:
    """Basis: with no differential survival the identification region collapses to the point estimand, and S00
    seeds have no outcome in either cell. Data: 60 seeds, 11 extinct in both cells, none discordant. Expected:
    bound_low = bound_high = paired as maps over 49 seeds; the 11 are in pairs_dropped; the contrast cap is
    floor(0.2 x 60) = 12 from the full seed count (not floor(0.2 x 49) = 9), so the contrast is not a failure."""

    t = {s: (0.6 if s > 14011 else "x") for s in range(14001, 14061)}
    c = {s: (0.2 if s > 14011 else "x") for s in range(14001, 14061)}
    out = E2.v2_e2_contrast(*_pair(t, c))
    assert out["bounds"]["bound_low"] == out["bounds"]["bound_high"] == out["paired"]
    assert len(out["paired"]) == 49 and out["pairs_dropped"] == list(range(14001, 14012))
    d = E2.v2_e2_decision(out, _mean_call, cap_fraction=0.2)
    assert (d["contrast_cap"], d["pairs_dropped"], d["outcome"]) == (12, 11, E2.OUTCOME_DIRECTIONAL)


def test_rule_is_antisymmetric_in_treatment_and_control() -> None:
    """Basis: a rule that cannot favour either direction must be equivariant under relabelling. Data: hand-built
    cells with all four strata and a replay exclusion, over several frequency pairs. Expected: swapping the cells
    negates every difference, swaps bound_low and bound_high, and flips the direction of every outcome."""

    for tv, cv in ((0.7, 0.2), (0.3, 0.5), (0.45, 0.4)):
        t = {s: tv for s in range(14001, 14061)}
        c = {s: cv for s in range(14001, 14061)}
        t.update({14001: "x", 14002: "x", 14003: "r"})
        c.update({14004: "x", 14005: "x", 14003: "x"})
        tc, cc = _pair(t, c)
        fwd, rev = E2.v2_e2_contrast(tc, cc), E2.v2_e2_contrast(cc, tc)
        assert rev["paired"] == {s: -v for s, v in fwd["paired"].items()}
        assert rev["bounds"]["bound_low"] == {s: -v for s, v in fwd["bounds"]["bound_high"].items()}
        assert rev["bounds"]["bound_high"] == {s: -v for s, v in fwd["bounds"]["bound_low"].items()}
        a = E2.v2_e2_decision(fwd, _mean_call, cap_fraction=0.2)
        z = E2.v2_e2_decision(rev, _mean_call, cap_fraction=0.2)
        assert a["outcome"] == z["outcome"] and a["direction"] == -z["direction"]


def test_strata_partition_the_seed_vector() -> None:
    """Basis: principal strata partition the units. Data: seeds in every stratum, with a frozen-replay exclusion
    counted as missing in its cell. Expected: S11, S01, S10, S00 disjoint, their union the seed vector, and
    pairs_dropped = S01 + S10 + S00; the replay seed sits in S01 and is listed as a replay exclusion."""

    t = {s: 0.5 for s in range(14001, 14011)}
    c = {s: 0.5 for s in range(14001, 14011)}
    t.update({14001: "x", 14002: "r", 14004: "x"})
    c.update({14003: "x", 14004: "x"})
    out = E2.v2_e2_contrast(*_pair(t, c))
    st = out["strata"]
    assert st == {"s11": list(range(14005, 14011)), "s01": [14001, 14002], "s10": [14003], "s00": [14004]}
    allseeds = [s for k in ("s11", "s01", "s10", "s00") for s in st[k]]
    assert sorted(allseeds) == list(range(14001, 14011)) and len(set(allseeds)) == len(allseeds)
    assert out["pairs_dropped"] == sorted(st["s01"] + st["s10"] + st["s00"])
    assert out["replay_excluded"] == {"treatment": [14002], "control": []}


def test_holm_orders_contrasts_by_the_intersection_union_p() -> None:
    """Basis: the intersection-union p is the largest of its parts, and the Holm step-down stops at the first
    contrast that is not rejected. Data (p double: (1 - 10 |mean|) / 100; call double: rejects in the sign of the
    mean when p < alpha): B all means 0.07; A primary 0.09, bounds 0.03; C primary 0.095, bounds -0.025; D all 0.02.
    Primary-p order C, A, B, D; intersection-union order B, A, C, D. Expected: steps follow B, A, C, D with alpha
    0.05/4, 0.05/3, 0.05/2; B and A directional, C inconclusive (signs disagree), so D is not significant although
    it would reject at 0.05 if tested."""

    def contrast(primary: float, bound: float) -> dict[str, Any]:
        seeds = list(range(14001, 14011))
        return {
            "status": "ok",
            "strata": {"s11": seeds, "s01": [], "s10": [], "s00": []},
            "pairs_dropped": [],
            "paired": {s: primary for s in seeds},
            "bounds": {"bound_low": {s: bound for s in seeds}, "bound_high": {s: bound for s in seeds}},
        }

    def p_fn(d: Any) -> float:
        return max(0.0, 1 - 10 * abs(_mean(d))) / 100

    def call(d: Any, alpha: float, level: float) -> int:
        m = _mean(d)
        return (1 if m > 0 else -1 if m < 0 else 0) if p_fn(d) < alpha else 0

    fam = {
        "A": contrast(0.09, 0.03),
        "B": contrast(0.07, 0.07),
        "C": contrast(0.095, -0.025),
        "D": contrast(0.02, 0.02),
    }
    out = E2.v2_e2_holm(
        fam, p_fn=p_fn, call_at_level=call, family_alpha=0.05, levels=[0.9875, 0.983, 0.975, 0.95], cap_fraction=0.2
    )
    assert out["order"] == ["B", "A", "C", "D"]
    r = out["contrasts"]
    assert r["B"]["outcome"] == r["A"]["outcome"] == E2.OUTCOME_DIRECTIONAL
    assert r["A"]["alpha"] == pytest.approx(0.05 / 3)
    assert r["C"]["outcome"] == E2.OUTCOME_INCONCLUSIVE
    assert r["D"]["outcome"] == E2.OUTCOME_NOT_SIGNIFICANT and "calls" not in r["D"]
    assert out["family_status"] == "ok"


def test_extinction_discordance_exact_mcnemar() -> None:
    """Basis: the exact conditional test of paired binary outcomes, two-sided. Expected: (S01, S10) = (6, 0) gives
    p = 2 x 0.5^6 = 0.03125; (3, 3) gives 1.0; none discordant gives 1.0."""

    def d(n01: int, n10: int) -> float:
        st = {"s11": [], "s01": list(range(n01)), "s10": list(range(n10)), "s00": []}
        return float(E2.extinction_discordance({"strata": st})["p"])

    assert d(6, 0) == pytest.approx(0.03125) and d(0, 6) == pytest.approx(0.03125)
    assert d(3, 3) == 1.0 and d(0, 0) == 1.0


def test_tipping_point_grid_contains_both_bounds_and_the_same_score_pair() -> None:
    """Basis: tipping-point displays report where a conclusion changes over the possible missing values. Data: the
    counter-example of the first test (no S00). Expected: 25 grid cells; corners (0, 1) and (1, 0) equal the
    bound_low and bound_high calls, and (0, 0) and (1, 1) equal the same-score calls."""

    t = {s: 0.2 for s in range(14001, 14061)}
    c = {s: 0.4 for s in range(14001, 14061)}
    for s in range(14051, 14056):
        t[s] = "x"
    for s in range(14056, 14061):
        c[s] = "x"
    out = E2.v2_e2_contrast(*_pair(t, c))
    grid = E2.tipping_point_grid(out, _mean_call)
    assert len(grid) == 25
    assert grid[(0.0, 1.0)] == _mean_call(out["bounds"]["bound_low"])
    assert grid[(1.0, 0.0)] == _mean_call(out["bounds"]["bound_high"])
    assert grid[(0.0, 0.0)] == _mean_call(out["report_same_score"]["extinct_as_0"])
    assert grid[(1.0, 1.0)] == _mean_call(out["report_same_score"]["extinct_as_1"])


def test_v2_e2_run_last_census_validation() -> None:
    """Basis: while-alive values are recorded for interpretation only, and the record check keeps them well formed;
    the frozen-replay rule makes a replay seed without its source a structural exclusion. Expected: last-census
    fields required exactly for extinct runs, generation in [0, extinction generation), size >= 1, frequency in
    [0, 1]; a replay exclusion has no frequency, no extinction and no census, counts toward the cell cap, and a
    source extinction after H is refused."""

    E2.V2E2Run(14001, None, 40, 39, 7, 0.5)
    for bad in (
        (None, 40),
        (None, 40, 40, 7, 0.5),
        (None, 40, 39, 0, 0.5),
        (None, 40, 39, 7, 1.5),
        (0.5, None, 3, 7, 0.5),
    ):
        with pytest.raises(ConfigurationError):
            E2.V2E2Run(14001, *bad)
    with pytest.raises(ConfigurationError):
        E2.V2E2Run(14001, 0.5, replay_source_extinct_at=30)
    runs = [E2.V2E2Run(s, None, replay_source_extinct_at=30) for s in range(14001, 14014)]
    runs += [E2.V2E2Run(s, 0.4) for s in range(14014, 14061)]
    cell = E2.v2_e2_cell(runs, horizon=100, cap_fraction=0.2)
    assert cell.status == E2.STATUS_INSTRUMENT_FAIL and len(cell.replay_excluded_seeds) == 13
    with pytest.raises(ConfigurationError, match="after H"):
        E2.v2_e2_cell([E2.V2E2Run(14001, None, replay_source_extinct_at=101)], horizon=100, cap_fraction=0.2)
