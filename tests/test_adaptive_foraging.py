"""Cross-check the optional evolutionary ecology without any external simulator."""

from __future__ import annotations

import csv
from dataclasses import replace
from itertools import product
from math import isclose

import pytest

from codontrace.experiments.adaptive_foraging.__main__ import export
from codontrace.experiments.adaptive_foraging.ecology import breed, census, initialize, live
from codontrace.experiments.adaptive_foraging.habitat import Lane, Trial, schedule, target
from codontrace.experiments.adaptive_foraging.measurement import Calibration, garden
from codontrace.experiments.adaptive_foraging.policy import STAY, Controller
from codontrace.experiments.adaptive_foraging.protocol import (
    ARMS,
    Adult,
    Body,
    Brain,
    Plan,
    founders,
    inherit,
    mutation_draws,
)
from codontrace.experiments.adaptive_foraging.study import freeze, restore, run, seal, uncertainty, verify
from codontrace.experiments.adaptive_foraging.world import run_world


@pytest.mark.parametrize(
    "kwargs",
    [
        dict(seeds=()),
        dict(seeds=(True,)),
        dict(seeds=(1, 1)),
        dict(fee=True),
        dict(size=7),
        dict(noise=501),
        dict(generations=-1),
        dict(mutation=1001),
        dict(metabolic_mutation=0.1),
    ],
)
def test_invalid(kwargs):
    with pytest.raises(ValueError):
        Plan(**{"seeds": (0,), **kwargs})


def test_separated_mutation():
    p = Plan((0,), mutation=1000, metabolic_mutation=1000)
    a = founders(p, 0)[0]
    for locus in range(10):
        draw = (0, locus, 0)
        x = inherit(a, 20, draw, p, False)
        assert x.body != a.body and x.brain != a.brain and x.root == a.root
        assert inherit(a, 20, draw, replace(p, mutation=0), False).brain == a.brain
        assert inherit(a, 20, draw, replace(p, metabolic_mutation=0), False).brain == x.brain
        assert inherit(a, 20, draw, p, True) == replace(a, uid=20)
    assert mutation_draws(p, 0, 2) == mutation_draws(replace(p, mutation=0), 0, 2)
    assert all(census(founders(p, 0), goal)["innate"] == 0.5 for goal in (6, 9))


def test_clean_newborn_and_confidence():
    b = Brain(0, 4, 3, 60)
    c = Controller(b, "learn")
    c.update(0, 0, 0, False)
    assert c.decide(1, 0).action == STAY
    c.update(1, 0, STAY, True)
    assert len(c.history) == 1
    assert c.decide(3, 0).action == STAY and c.decide(4, 0).action == 0
    c.update(2, 0, 0, False)
    assert c.decide(3, 0).action == 1
    assert Controller(b, "learn").decide(3, 0).action == 0
    for i in range(8):
        c.update(i + 5, 1, 1, True)
    assert len(c.history) == 4 and c.decide(13, 0).action == 0


def test_local_patch_and_no_future_leak():
    p = Plan((0,))
    lane = Lane.stock(1, Body(), p)
    assert lane.visit(0) == 0 and lane.right == 9 and lane.position == 0
    with pytest.raises(ValueError):
        lane.visit(1)
    actor = Adult(0, 0, Brain(0, 8, 20, 50), Body())
    miss = Trial(0, 1, 0)
    hit = Trial(0, 0, 0)
    assert live(actor, p, "learn", [miss]).actions == live(actor, p, "learn", [hit]).actions == "L"
    a = live(actor, p, "learn", [miss] * 5)
    b = live(actor, p, "sham", [miss] * 5)
    assert a.actions == "LLRRR" and b.actions == "LLLLL" and a.food == 27 and b.food == 0
    assert a.energy - b.energy == 27 and a.memory == b.memory
    assert live(actor, p, "fixed", [miss]).memory == 0


def test_cues_reversal():
    p = Plan((3,))
    x, y = [schedule(p, 3, 4, w) for w in ("stable", "reversal")]
    assert x[:10] == y[:10]
    assert all(a.occupied != b.occupied and a.cue == b.cue for a, b in zip(x[10:], y[10:], strict=True))
    assert sorted(t.cue for t in x) == sorted(t.scrambled for t in x) == sorted(list(range(4)) * 5)


def test_brier_manual():
    a = Adult(0, 0, Brain(0, 8, 20, 60), Body())
    life = live(a, Plan((0,)), "learn", [Trial(0, 1, 0)] * 2)
    cal = Calibration()
    cal.record(life)
    r = cal.summary()
    assert r["coverage"] == 0.5 and r["risk"] == r["withheld_risk"] == 1
    assert r["brier"] == pytest.approx(((2 / 3) ** 2 + 0.25) / 2)
    assert sum(b["n"] for b in r["reliability"]) == 2


def test_starvation_is_terminal():
    r = run_world(Plan((7,), harvest=0, generations=15), 7, "stable", "learn")
    assert len(r["history"]) == 1
    assert r["summary"]["extinction"] == 1 and r["summary"]["optimal_mass"] == 0
    assert r["garden"]["reset"] is None and r["summary"]["final_slots"] is None
    assert r["totals"]["sources_in"] == r["totals"]["sinks_out"] == "1152"


def test_birth_funding_and_fail_closed():
    p = Plan((3,), size=6)
    pop = founders(p, 3)
    lives = [live(a, p, "fixed", []) for a in pop]
    book = initialize(pop)
    new, r = breed(pop, lives, p, 3, 1, book, False)
    assert len(new) == r["tickets"] == 6 and book.totals()["sources_in"] == 384
    assert {row[1] for row in r["births"]} == set(range(6))
    from codontrace.atp_ledger import ATPConservationError

    with pytest.raises(ATPConservationError):
        breed(pop, [replace(life, energy=65) for life in lives], p, 3, 1, initialize(pop), False)


def test_genealogy_and_price_identity():
    p = Plan((4,), generations=7, mutation=400, metabolic_mutation=200)
    w = run_world(p, 4, "stable", "learn", trace=True)
    before = census(founders(p, 4), target(4))
    ids = {a.uid: a.root for a in founders(p, 4)}
    for row, raw in zip(w["history"], w["trace"]["records"], strict=True):
        assert len(raw["births"]) == row["n"]
        for uid, parent, root, *_ in raw["births"]:
            assert ids[parent] == root and uid not in ids
        ids = {r[0]: r[2] for r in raw["births"]}
        for k, (selection, mutation) in row["change"].items():
            delta = row[k] - before[k] if k != "fast" else row[k] / row["n"] - before[k] / before["n"]
            assert isclose(delta, selection + mutation, abs_tol=1e-12)
        before = row
    assert w["garden"]["reset"] == w["summary"]["final_innate"]


def test_no_mutation_and_garden():
    p = Plan((3,), generations=8, mutation=0)
    w = run_world(p, 3, "stable", "learn")
    assert w["summary"]["first_optimal"] is None
    assert all(r["innate"] in (0.5, None) for r in w["history"])
    for policy, slots in product(range(16), (1, 4, 8)):
        a = Adult(0, 0, Brain(policy, slots, 20, 50), Body())
        assert garden([a], 6, "sham")["gain"] == 0


def test_replay_and_seed_unit(tmp_path):
    p = Plan((1, 2), size=6, generations=2)
    d = freeze(p)
    assert restore(d) == p
    bad = freeze(p)
    bad["config"]["fee"] = True
    with pytest.raises(ValueError):
        restore(bad)
    report = run(p)
    verify(d, report)
    assert report["estimates"][d["primary"]]["n"] == 2
    export(report, tmp_path / "audit.csv")
    with (tmp_path / "audit.csv").open() as f:
        assert len(list(csv.DictReader(f))) == 4 * len(ARMS)
    with pytest.raises(FileExistsError):
        export(report, tmp_path / "audit.csv")
    report["blocks"][0]["worlds"]["stable.learn"]["history"][0]["n"] += 1
    report.pop("digest")
    with pytest.raises(ValueError, match="replay"):
        verify(d, seal(report))


def test_ties_and_sign():
    assert uncertainty([0.0, 0.0])["two_sided_sign_p"] is None
    assert uncertainty([1.0] * 6 + [0.0])["two_sided_sign_p"] == 2 / 64


def test_full_factorial_probes():
    from codontrace.experiments.adaptive_foraging.probes import assay

    rows = assay(Plan((7,), noise=0))["rows"]
    assert len(rows) == 3**3 * 4 * 2
    for positive, negative in zip(rows[::2], rows[1::2], strict=True):
        assert positive["n"] == 64
        assert positive["coverage"] == negative["coverage"]
        assert positive["latent_accuracy"] + negative["latent_accuracy"] == 1
        assert positive["correct_actions"] + negative["correct_actions"] == positive["coverage"]
        if positive["delay"] >= positive["window"]:
            assert positive["memory_reads"] == 0 and positive["latent_accuracy"] == 0.5


def test_long_window_reversal_and_memory_ablation():
    a = Adult(0, 0, Brain(0, 8, 20, 50), Body())
    trials = [Trial(0, 1, 0)] * 4 + [Trial(0, 0, 0)] * 4
    p = Plan((0,))
    longer = live(a, p, "long", trials)
    shorter = live(a, p, "short", trials)
    assert longer.actions != shorter.actions
    assert shorter.food > longer.food and longer.memory > shorter.memory


def test_followup_decomposition():
    from codontrace.experiments.adaptive_foraging.followup import execute

    d = execute(Plan((4, 5), generations=4, size=6))
    summary = d["summary"]
    for key in ("optimal_mass", "occupancy", "early"):
        assert summary["learn-sham"][key]["mean"] == pytest.approx(
            summary["learn-forced"][key]["mean"] + summary["forced-sham"][key]["mean"]
        )


def test_pricing_negative_control():
    p = Plan((0,), generations=4, fee=0)
    x, y = [run_world(p, 0, "stable", mode) for mode in ("sham", "fixed")]
    assert x["history"] == y["history"] and x["calibration"] == y["calibration"]


def test_strict_report_input(tmp_path):
    from codontrace.experiments.adaptive_foraging.io import read_report, write_report

    dest = tmp_path / "input.json"
    dest.write_text('{"seed": 1, "seed": 2}')
    with pytest.raises(ValueError, match="duplicate key"):
        read_report(dest)
    dest.write_text("[]")
    with pytest.raises(ValueError, match="expected a foraging"):
        read_report(dest)
    with pytest.raises(FileExistsError):
        write_report(dest, {})
    with pytest.raises(ValueError):
        write_report(tmp_path / "invalid.json", {"x": float("inf")})
