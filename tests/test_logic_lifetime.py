"""Contract tests for the decision/feedback boundary and two separate backends."""

from __future__ import annotations

import ast
import json
from fractions import Fraction
from pathlib import Path

import pytest

from codontrace.experiments.logic_lifetime import circuit, distribution, study
from codontrace.experiments.logic_lifetime.__main__ import export
from codontrace.experiments.logic_lifetime.audit import inspect
from codontrace.experiments.logic_lifetime.learner import batch
from codontrace.experiments.logic_lifetime.protocol import ARMS, Plan, fees, split, winner
from codontrace.experiments.logic_lifetime.world import run_world
from codontrace.genesis.canonical import canonical_digest


def test_architecture():
    root = Path(circuit.__file__).parent
    for p in root.glob("*.py"):
        if p.name == "world.py":
            continue
        tree = ast.parse(p.read_text())
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                assert node.module not in (
                    "codontrace.engine_runtime",
                    "codontrace.genesis.population_runner",
                    "codontrace.atp_ledger",
                )
    assert tuple(circuit.predict.__annotations__) == ("program", "memory", "c", "d", "return")


def test_landscape():
    for goal, program in (("and", 40), ("or", 41)):
        assert circuit.score(program, 2, goal) == 1
        space = circuit.landscape()[goal]
        assert space["1"] == dict(best="5/6", perfect=0, programs=64)
        assert space["2"] == dict(best="1", perfect=1, programs=64)
        for g in range(512):
            w, p, priority = circuit.decode(f"{g:09b}")
            assert g == (w - 1) * 256 + p * 4 + priority


@pytest.mark.parametrize("seed", range(4))
def test_no_split_overlap_and_exact_online_oracle(seed):
    train, test = split(seed)
    assert set(train).isdisjoint(test) and set(train + test) == set(circuit.CASES)
    assert len(train) == len(test) == 8
    for goal in circuit.GOALS:
        assert sum(circuit.target(c, goal) for c in train) == sum(circuit.target(c, goal) for c in test)
        for w in (1, 2):
            for p in range(64):
                score, post = batch(train, w, 3, p, seed, goal, True)
                assert score == circuit.score(p, w, goal, train)
                assert post == circuit.improve(p, w, seed, goal, train)
                assert (post ^ p).bit_count() <= 1
                assert post == p or circuit.score(post, w, goal, train) > score
                assert batch(train, w, 1, p, seed, goal, False) == (score, p)


def test_pricing():
    p = Plan((1,), delay=3, bit_rate=2)
    a = fees(p, 1, "metered", "learn")
    b = fees(p, 2, "metered", "learn")
    assert b == dict(write=32, hold=96, gates=24, search=144)
    assert a == fees(p, 2, "flat", "sham")
    assert b == fees(p, 2, "metered", "sham")
    assert fees(p, 2, "metered", "fixed")["search"] == 0


@pytest.mark.parametrize(
    "kw",
    [
        dict(seeds=()),
        dict(seeds=(True,)),
        dict(seeds=(1, 1)),
        dict(delay=0),
        dict(bit_rate=False),
        dict(learning_rate_units=0),
        dict(ticks=1),
        dict(prize=0),
        dict(schedule="random"),
        dict(panel="external"),
    ],
)
def test_bad_plan(kw):
    with pytest.raises(ValueError):
        Plan(**{"seeds": (1,), **kw})


def test_plan_edit_rejected():
    saved = study.freeze(Plan((1,)))
    saved["config"]["ticks"] = 3
    with pytest.raises(ValueError):
        study.restore(saved)


def test_ties_and_empty():
    assert winner({}, "best", 1, 1) is None
    d = {"x": Fraction(1), "y": Fraction(1)}
    for seed in range(10):
        assert winner(d, "best", seed, 1) == winner(d, "lottery", seed, 1)


def test_unaffordable_batch_is_atomic():
    p = Plan((2,), ticks=2, delay=16, bit_rate=64, learning_rate_units=64)
    w = run_world(p, 2, split(2)[0], "metered", "learn", "best")
    for row in w["timeline"]:
        assert row["charged_units"] == row["granted_atp"] == 0
        assert all(e["entry"] is None and "post" not in e for e in row["events"].values())


@pytest.fixture(scope="module")
def demo():
    return study.run(Plan((2,), ticks=4, panel="native", schedule="switch"))


def test_balanced_design_and_prospective_rewards(demo):
    block = demo["blocks"][0]
    assert len(block["worlds"]) == len(ARMS) == 12
    assert len(demo["blocks"]) == 1
    assert demo["claim_ceiling"] == "runtime_observation"
    for price in ("metered", "flat"):
        worlds = block["worlds"]
        for reward in ("best", "lottery"):
            a, b = [worlds[f"{price}_{mode}_{reward}"]["timeline"] for mode in ("learn", "sham")]
            assert a[0]["recipient"] == b[0]["recipient"]
            assert a[0]["ledger_head"] == b[0]["ledger_head"]
            assert all(e["post"] == e["innate"] for row in b for e in row["events"].values() if e["entry"] is not None)
        assert [r["goal"] for r in a] == ["and", "and", "or", "or"]
        assert [r["ledger_head"] for r in a] == [r["ledger_head"] for r in b]
    for s in block["summary"].values():
        for row in s["price"]:
            if row:
                assert Fraction(row["change"]) == Fraction(row["selection"]) + Fraction(row["transmission"])


def test_newborn_starts_without_learned_state():
    p = Plan((23,), ticks=5)
    train, test = split(23)
    w = run_world(p, 23, train, "metered", "learn", "best")
    inspect(p, 23, train, test, "metered", "learn", "best", w)
    rows = w["timeline"]
    i, uid = next((i, u) for i, r in enumerate(rows[:-1]) for u in r["births"])
    e = rows[i + 1]["events"][uid]
    assert e["pre"] == e["innate"]
    e["pre"] ^= 1
    with pytest.raises(ValueError, match="crossed"):
        inspect(p, 23, train, test, "metered", "learn", "best", w)


def test_rehashed_edit_and_export(demo, tmp_path):
    export(demo, tmp_path / "table.csv")
    assert len((tmp_path / "table.csv").read_text().splitlines()) == 2
    with pytest.raises(FileExistsError):
        export(demo, tmp_path / "table.csv")
    altered = json.loads(json.dumps(demo))
    altered["blocks"][0]["summary"]["metered_learn_best"]["births"] += 1
    altered["digest"] = canonical_digest({k: v for k, v in altered.items() if k != "digest"})
    with pytest.raises(ValueError, match="replay"):
        study.verify(altered, demo["design"])


def test_frequency_operator():
    p = [1.0] + [0.0] * 511
    neutral = [1.0] * 512
    assert distribution.step(p, neutral, 0) == p
    child = distribution.step(p, neutral, 1)
    assert [i for i, x in enumerate(child) if x] == [1 << i for i in range(9)]
    assert sum(child) == pytest.approx(1)
    assert child[256] == pytest.approx(1 / 9)
    with pytest.raises(ValueError):
        distribution.step(p, [0.0] * 512, 0)


def test_analytic_model_has_no_inherited_solutions_without_mutation():
    d = distribution.simulate(Plan((1,), ticks=3), generations=4, mutation_permille=0)
    assert d["backend"] == "deterministic_frequency_model"
    for w in d["blocks"][0]["worlds"].values():
        assert sum(w["final_frequencies"]) == pytest.approx(1)
        assert all(h["perfect_mass"] == 0 for h in w["history"])


def test_evidence_after_replay(demo, tmp_path, monkeypatch):
    import sys

    from codontrace.experiments.logic_lifetime.__main__ import main

    plan, report, out = (tmp_path / name for name in ("plan.json", "report.json", "evidence.json"))
    plan.write_text(json.dumps(demo["design"]))
    report.write_text(json.dumps(demo))
    monkeypatch.setattr(sys, "argv", ["logic", "check", str(plan), str(report), "--evidence", str(out)])
    main()
    e = json.loads(out.read_text())
    assert e["report_digest"] == demo["digest"] and not e["native_action"]
    assert e["inference"] == "descriptive_only" and not e["learned_state_inherited"]
    for row in e["arms"].values():
        assert row["seeds_with_final_descendants"] + row["seeds_extinct"] + row["seeds_with_only_founders_at_end"] == 1
    for name, pair in e["contrasts"].items():
        assert pair["positive"] + pair["negative"] + pair["tied"] == 1
        assert pair["paired_innate_shift_mean"] == demo["estimates"][name + "_innate_shift_difference"]["mean"]
        assert pair["paired_innate_shift_n"] + pair["paired_innate_shift_missing"] == 1
    out.unlink()
    report.write_text(json.dumps({**demo, "digest": "broken"}))
    with pytest.raises(SystemExit):
        main()
    assert not out.exists()
