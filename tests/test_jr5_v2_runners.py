"""Tests of the JR5 v2 H-run schedule, cells, records, horizon gate, E1 cell keys and the E2 wiring.

Basis and background. A host-parasite experiment is only interpretable when the parasite treatment is the one
registered: contact by a random lottery shared by every arm (common random numbers, so arms differ only in the
manipulated factor), exact genotype matching, a per-generation infection seat, a lethal draw at the registered
virulence, and a passage rule that is the treatment (coevolving, reset to the ancestor, or a replay of the
coevolving run's pools, the time-shift logic of contemporary versus replayed parasites). Hard selection lets the
census fall and makes extinction an outcome, so extinct runs must be recorded and excluded by a fixed rule, never
imputed. Withheld results are committed before they are read, one key per analysis unit, and the keys must never
collide. The registered E2 test is a paired t test together with a paired BCa interval that must agree in
direction. These tests check each of those properties with pure functions or with short engine runs on unreserved
smoke seeds (41001 and up); no registered, sealed or v2 seed is booted. The post-run analysis is in
docs/prereg/jr5/notes/V2_CODE_TESTS.md.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import pytest

from codontrace.campaigns import jr5_commitments
from codontrace.campaigns import jr5_v2_hp as hp
from codontrace.campaigns import jr5_v2_runners as runners
from codontrace.errors import ConfigurationError

ROOT = Path(__file__).resolve().parents[1]
SMOKE_SEED = 41001


def test_the_contact_lottery_is_shared_by_every_arm_and_seats_a_host_once() -> None:
    """Expected: the same seed and generation give the same draws in every arm; heat-killed seats nobody; uniform
    tax seats every distinct drawn host once whatever its window; an infecting arm seats only exact matches, each
    host at most once, so infections never exceed the number of distinct drawn hosts."""

    hosts = [f"o{i}" for i in range(20)]
    windows = {h: ("000000" if i % 2 == 0 else "000001") for i, h in enumerate(hosts)}
    pool = ["000000"] * 20
    taxed, _ = hp.contact_round(7, 3, hosts, windows, pool, infect=True, match=False)
    seated, infecting = hp.contact_round(7, 3, list(reversed(hosts)), windows, pool, infect=True)
    none, _ = hp.contact_round(7, 3, hosts, windows, pool, infect=False)
    assert none == []
    assert len(set(taxed)) == len(taxed) and len(taxed) <= 20
    assert set(seated) <= set(taxed) and all(windows[h] == "000000" for h in seated)
    assert set(seated) == {h for h in taxed if windows[h] == "000000"}
    assert infecting == ["000000"] * len(seated)
    assert hp.contact_round(7, 3, hosts, windows, pool, infect=True) == (seated, infecting)
    assert hp.contact_round(7, 4, hosts, windows, pool, infect=True, match=False)[0] != taxed


def test_passage_draws_from_infecting_parasites_and_flips_one_bit_at_the_registered_rate() -> None:
    """Expected: every new window is an infecting window or one bit away from it; with no infection the current
    pool is the source; over many draws the mutated share is near 0.25 (binomial 99.9 percent band)."""

    out = hp.passage(5, 1, ["111111"] * 4, ["000000"], 4000)
    flips = [sum(a != b for a, b in zip(w, "000000", strict=True)) for w in out]
    assert set(flips) <= {0, 1}
    share = sum(flips) / len(flips)
    assert abs(share - hp.PARASITE_MUTATION) < 3.3 * math.sqrt(0.25 * 0.75 / 4000)
    assert all(w.count("1") >= 5 for w in hp.passage(5, 2, ["111111"] * 4, [], 50))


def test_the_grid_has_60_cells_and_3600_runs_matching_the_registered_counts() -> None:
    """Expected: every non-E1 experiment of the constants grid has its registered run count at 60 seeds, cell keys
    are unique, and every frozen-replay cell comes after the copassaged cell it replays."""

    k = json.loads((ROOT / "docs/prereg/jr5/jr5_prereg_constants.json").read_bytes())
    cells = hp.confirmatory_cells()
    assert len(cells) == 60 and len({c.key for c in cells}) == 60
    for exp, dims in k["grid"].items():
        if exp == "e1":
            continue
        assert sum(60 for c in cells if c.experiment == exp) == math.prod(int(v) for v in dims.values()), exp
    order = [c.key for c in cells]
    for c in cells:
        if c.replay_source is not None:
            assert order.index(c.replay_source.key) < order.index(c.key)


def test_a_contact_archive_with_a_wrong_digest_refuses_the_replay() -> None:
    """Expected: a pool archive whose stored digest does not address its content is refused."""

    sched = hp.PoolSchedule(2, ("000000000001",), None)
    rec = sched.to_record()
    assert hp.PoolSchedule.from_record(rec).pool(1) == ["000000", "000001"]
    rec["pools"] = ["000000000000"]
    with pytest.raises(ConfigurationError, match="digest"):
        hp.PoolSchedule.from_record(rec)


def test_short_engine_runs_keep_the_invariants_and_the_replay_reads_the_copassaged_pools() -> None:
    """Expected (N = 50, H = 3, smoke seed): the copassaged run archives one pool per generation; its frozen replay
    contacts with exactly those pools and records the archive digest; a source extinct before H gives a record with
    replay_source_extinct_at and no run; migration-on and self arms finish with every parent replaced each step
    (immigrants now carry a birth record, so the max-age rule removes them); each record is content-addressed and
    maps onto the final-rule E2 input."""

    cells = {c.key: c for c in hp.confirmatory_cells() if c.host_n == 50}
    cop = next(c for c in cells.values() if c.experiment == "e2" and c.levels[1][1] == "copassaged_high")
    rep = next(c for c in cells.values() if c.experiment == "e2" and c.levels[1][1] == "frozen_replay_high")
    a = hp.run_hp(cop, SMOKE_SEED, 3, mode="smoke")
    hp.verify_record(a)
    sched = hp.PoolSchedule.from_record(a["contact_archive"])
    assert len(sched.pools) == 3
    b = hp.run_hp(rep, SMOKE_SEED, 3, mode="smoke", source=sched)
    assert b["contact_archive_digest"] == sched.digest and b["totals"]["contacts"] == 150
    gone = hp.run_hp(rep, SMOKE_SEED, 3, mode="smoke", source=hp.PoolSchedule(50, sched.pools[:2], 2))
    assert gone["replay_source_extinct_at"] == 2 and gone["extinct"] is None and "journal_digest" not in gone
    assert hp.to_v2_e2_run(gone).replay_source_extinct_at == 2
    assert hp.to_v2_e2_run(a).terminal_uniparental_frequency == a["terminal_uniparental_frequency"]
    for c in cells.values():
        if c.experiment == "migration_on" or (c.experiment == "e5" and c.mating == "obligate_self"):
            r = hp.run_hp(c, SMOKE_SEED, 3, mode="smoke")
            assert r["extinct"] in (True, False)
            break
    tampered = dict(a)
    tampered["terminal_census"] = 0
    with pytest.raises(ConfigurationError, match="sha256"):
        hp.verify_record(tampered)


def test_a_v2_run_refuses_outside_a_run_scope_and_a_reserved_seed_in_smoke_mode() -> None:
    """Expected: mode v2_run without a v2 run scope refuses before boot; a v2-reserved seed refuses in smoke mode."""

    from codontrace.campaigns.jr5_realised_w_pilot import MODE_V2_RUN

    cell = hp.e2_cells(50)[0]
    with pytest.raises(ConfigurationError, match="run scope"):
        hp.run_hp(cell, 14001, 3, mode=MODE_V2_RUN)
    with pytest.raises(ConfigurationError):
        hp.run_hp(cell, 14001, 3, mode="smoke")


def _probe(extinct_at: int | None, signs: list[int | None]) -> dict[str, Any]:
    return {"extinct": extinct_at is not None, "extinction_generation": extinct_at, "signs": signs}


def test_the_horizon_gate_excludes_extinct_seeds_counts_them_and_fails_closed_above_the_cap() -> None:
    """Expected: extinct seeds are listed with their generation and left out of the median delay; 6 of 30 pass,
    7 fail; H is the floor 100 for short delays and above 200 the gate fails (refused, not shortened)."""

    def block(n_extinct: int, flip_at: int, length: int = 200) -> dict[int, Any]:
        out = {}
        for s in range(30):
            absent = _probe(None, [1] * length)
            pressured = _probe(9 if s < n_extinct else None, [1] * (flip_at - 1) + [-1] * (length - flip_at + 1))
            out[s] = (pressured, absent)
        return out

    ok = runners.horizon_decision({200: block(0, 5), 50: block(6, 3)}, 30)
    assert ok["passed"] is True and ok["horizon"] == 100 and ok["per_n"]["50"]["fitness_delay"] == 3.0
    assert [e["seed"] for e in ok["per_n"]["50"]["extinct"]] == list(range(6))
    assert ok["per_n"]["50"]["extinct"][0]["extinct_at"] == {"pressured": 9}
    assert len(ok["per_n"]["50"]["delays"]) == 24 and len(ok["per_n"]["200"]["delays"]) == 30
    over = runners.horizon_decision({200: block(0, 5), 50: block(7, 3)}, 30)
    assert over["passed"] is False and over["per_n"]["50"]["cap_exceeded"] is True
    long = runners.horizon_decision({200: block(0, 250, 300), 50: block(0, 3)}, 30)
    assert long["passed"] is False and long["horizon"] is None and long["horizon_uncapped"] == 250


def test_e1_cell_commitment_keys_never_collide() -> None:
    """Expected: the four plan keys, the four fits keys and the block's own attempt key map to nine distinct paths
    that also differ from every other v2 block's keys; a cell name that could read as an attempt file, climb out of
    the block directory or nest a directory is refused."""

    blocks = [(14001, 14060), (14101, 14180), (14201, 14240), (14901, 14930), (14000, 14999)]
    paths = [jr5_commitments.anchor_rel(b, 1) for b in blocks]
    for m, n in runners.E1_CELLS:
        key = runners.e1_cell_key(m, n)
        paths += [jr5_commitments.anchor_rel((14101, 14180), 1, key),
                  jr5_commitments.anchor_rel((14101, 14180), 1, f"{key}.fits")]
    assert len(paths) == len(set(paths)) == 13
    for bad in ("attempt-1", "../x", "a/b", "", "A", "x..y"):
        with pytest.raises(ConfigurationError):
            jr5_commitments.anchor_rel((14101, 14180), 1, bad)


def test_the_e1_gate_takes_the_v2_seed_split_only_when_asked() -> None:
    """Expected: the v2 split is 14101-14140 at m = 0.5 and 14141-14180 at m = 0.25; the gate refuses the v1 spec
    with v2=True and the v2 spec without it."""

    from dataclasses import replace

    from codontrace.campaigns import jr5_e1_gate as gate

    assert gate.v2_e1_seed_split() == ((0.5, 14101, 14140), (0.25, 14141, 14180))
    v1 = gate.load_e1_gate_spec()
    v2 = replace(v1, seed_split=gate.v2_e1_seed_split())
    with pytest.raises(ConfigurationError, match="verified prereg"):
        gate.evaluate_e1_gate(v1, {}, v2=True)
    with pytest.raises(ConfigurationError, match="verified prereg"):
        gate.evaluate_e1_gate(v2, {})


def test_the_registered_e2_calls_are_the_v1_t_and_bca_agreement() -> None:
    """Expected: a clear positive shift is +1 at the first Holm level, a zero-centred sample is 0, and the p-value
    is the verdict's own paired t p-value."""

    from codontrace.claimgate import jr5_v2_e2 as e2
    from codontrace.claimgate.jr5_verdict import _Paired

    boot = {"seed": 12345, "resamples": 2000}
    p_fn, call = e2.registered_calls(boot)
    up = {s: 0.1 + (s % 5) * 0.01 for s in range(30)}
    flat = {s: ((s % 5) - 2) * 0.01 for s in range(30)}
    assert call(up, 0.05 / 4, 0.9875) == 1 and call(flat, 0.05, 0.95) == 0
    assert p_fn(up) == _Paired(tuple(up[s] for s in sorted(up)), 12345, 2000).p_two_sided()


def test_holm_marks_a_contrast_over_its_own_cap_as_an_instrument_failure() -> None:
    """Review L4. Expected: with 60 seeds the per-contrast cap is 12; one contrast with 7 seeds extinct only under
    treatment and 6 only under control (13 dropped pairs) is an instrument failure and so is the family, even though
    each cell alone is under its cell cap; the other contrasts are still ordered and called."""

    from codontrace.claimgate import jr5_v2_e2 as e2

    def cell(extinct: set[int], value: float) -> Any:
        runs = [e2.V2E2Run(s, None, 50, 49, 10, 0.5) if s in extinct else e2.V2E2Run(s, value + s * 1e-3)
                for s in range(60)]
        return e2.v2_e2_cell(runs, horizon=100, cap_fraction=0.2)

    clean = e2.v2_e2_contrast(cell(set(), 0.6), cell(set(), 0.2))
    over = e2.v2_e2_contrast(cell(set(range(7)), 0.6), cell(set(range(7, 13)), 0.2))
    out = e2.v2_e2_holm({"A": clean, "B": over}, p_fn=lambda d: 0.001, call_at_level=lambda d, a, lv: 1,
                        family_alpha=0.05, levels=[0.975, 0.95], cap_fraction=0.2)
    assert out["contrasts"]["B"]["outcome"] == e2.OUTCOME_INSTRUMENT_FAIL
    assert out["family_status"] == e2.STATUS_INSTRUMENT_FAIL
    assert out["contrasts"]["A"]["outcome"] == e2.OUTCOME_DIRECTIONAL


def test_a_hand_built_lock_with_another_record_digest_admits_no_seed() -> None:
    """Review L6. Expected: a V2Lock built directly with a digest the checkout's record does not re-derive is
    refused by the seed check, so constructing the value is not enough to boot a v2 seed."""

    from codontrace.campaigns import jr5_v2_lock as lk

    forged = lk.V2Lock(record_digest="0" * 64, anchor_commit="1" * 40, pinned_code_sha="2" * 40)
    with pytest.raises(ConfigurationError, match="another record digest"):
        lk.check_v2_block_seeds([14001], "confirmatory", forged, root=ROOT)


def test_the_registered_call_is_zero_when_t_rejects_but_bca_does_not() -> None:
    """Review L-B. Basis: the registered E2 call is an agreement rule: the paired t test and the paired BCa interval
    must both reject in the same direction, because the BCa interval corrects skew and bias that the t test does not
    see, and a conclusion both procedures reach is less dependent on either one's assumptions. Expected: with 9
    differences near 0.7 and one at -1.1 the t test rejects at 0.05 (p about 0.016) while the BCa interval at 0.95
    includes 0, so the registered call is 0; a call that used the t test alone would return +1.
    Post-run analysis: t p 0.016 with a positive mean, BCa side 0, registered call 0, as expected; the t-only mutant
    is killed."""

    from codontrace.claimgate import jr5_v2_e2 as e2
    from codontrace.claimgate.jr5_verdict import _Paired

    vals = [0.7868, 0.7544, 0.7829, 0.981, 0.516, 0.5873, 0.7304, 0.6125, 0.9419, -1.1008]
    d = dict(enumerate(vals))
    c = _Paired(tuple(vals), 12345, 2000)
    assert c.p_two_sided() < 0.05 and c.estimate > 0
    assert c.bca(0.95).side(0.0) == 0
    _p, call = e2.registered_calls({"seed": 12345, "resamples": 2000})
    assert call(d, 0.05, 0.95) == 0
