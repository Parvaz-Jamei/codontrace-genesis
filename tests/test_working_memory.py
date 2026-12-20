"""Finite-space oracles, scientific controls, engine integration and replay."""

import ast
import json
from fractions import Fraction
from pathlib import Path

import pytest

from codontrace.experiments.working_memory import analysis, design, study, task
from codontrace.genesis.canonical import canonical_digest


def test_task_has_no_engine_or_scoring_side_channel():
    tree = ast.parse(Path(task.__file__).read_text())
    assert all(n.module in ("__future__", "itertools") for n in ast.walk(tree) if isinstance(n, ast.ImportFrom))
    assert not any(isinstance(n, ast.Import) for n in ast.walk(tree))
    assert tuple(task.read.__annotations__) == ("code", "state", "index", "mask", "return")


def test_bound_and_controls():
    assert task.classical_bound() == 12
    assert task.evaluate("010101100", task.MESSAGES) == dict(intact=16, drop_left=12, drop_right=12, erase=8, sham=16)
    assert task.trait("010101100", 1, 1) == 12
    assert task.trait("010101100", 2, 12) == 16
    assert task.trait("010101101", 2, 1) == 8


@pytest.mark.parametrize("delay", [1, 2, 7])
def test_exhaustive_space(delay):
    assert task.rank_check(delay) == dict(unordered_pairs=130816, strict_reversals=128)
    assert {k: len(v) for k, v in design.strata(delay).items()} == {0: 4, 4: 16, 8: 472, 12: 16, 16: 4}
    for i in range(512):
        code = f"{i:09b}"
        assert task.trait(code, 1, delay) <= 12
        for message in task.MESSAGES:
            s = task.write(code, message, 1)
            assert s[1] == task.hold(code, s, 1, (1, 1))[1] == 0


def test_no_perfect_stratified_founder():
    for delay in (1, 2):
        plan = design.Plan((1,), delay)
        for seed in range(32):
            codes = design.founders(plan, seed)
            assert len(set(codes)) == 4
            assert sorted(task.trait(c, 2, delay) for c in codes) == [4, 8, 8, 12]


def test_winner_randomization_and_ties():
    for seed in range(16):
        scores = {"b": 4, "a": 16}
        assert design.allocate(scores, "best", seed, 2, 4) == {"a": 4, "b": 0}
        assert sum(design.allocate(scores, "lottery", seed, 2, 4).values()) == 4
        scores["b"] = 16
        assert design.allocate(scores, "best", seed, 2, 4) == design.allocate(scores, "lottery", seed, 2, 4)
        assert not any(design.allocate(scores, "none", seed, 2, 4).values())
        assert design.allocate({}, "best", seed, 2, 4) == {}


@pytest.mark.parametrize(
    "kw",
    [
        {"seeds": (1, 1)},
        {"seeds": (True,)},
        {"seeds": ()},
        {"seeds": [1]},
        {"episodes": False},
        {"delay": 0},
        {"panel": "trained"},
        {"noise_permille": 1001},
        {"prize": 1.5},
    ],
)
def test_bad_plan(kw):
    with pytest.raises(ValueError):
        design.Plan(**{"seeds": (1,), **kw})


@pytest.fixture(scope="module")
def result():
    return study.run(design.Plan((2,), episodes=2, panel="calibration"))


def test_ledger_and_lineage(result):
    block = result["blocks"][0]
    assert len(block["worlds"]) == 6
    for name, w in block["worlds"].items():
        s = block["summary"][name]
        assert s["births"] >= 1
        assert s["fees_atp"] == sum(r["fees"] for r in w["timeline"])
        assert s["subsidy_atp"] == (0 if w["policy"] == "none" else 8)
        assert s["above_one_bit_completions"] > 0 if w["width"] == 2 else s["above_one_bit_completions"] == 0
        for p in s["price_clean_two_bit"]:
            if p is not None:
                assert Fraction(p["selection"]) + Fraction(p["transmission"]) == Fraction(p["final"]) - Fraction(
                    p["initial"]
                )
        for uid in w["timeline"][1]["births"]:
            assert uid not in w["timeline"][2]["events"]
    for policy in ("none", "lottery"):
        left, right = [block["worlds"][f"{width}_{policy}"]["timeline"] for width in (1, 2)]
        assert [x["after"] for x in left] == [x["after"] for x in right]


def test_rehashed_fabrication_rejected(result):
    fake = json.loads(json.dumps(result))
    fake["blocks"][0]["summary"]["2_best"]["correct"]["intact"] += 1
    fake["digest"] = canonical_digest({k: v for k, v in fake.items() if k != "digest"})
    with pytest.raises(ValueError, match="replay mismatch"):
        study.verify(fake)


def test_tampered_receipt(result):
    data = json.loads(json.dumps(result["blocks"][0]["worlds"]["1_best"]))
    data["timeline"][0]["fees"] = 0
    with pytest.raises(ValueError, match="receipts"):
        analysis.summarize(design.Plan((2,), episodes=2, panel="calibration"), 2, data)


def test_complete_noise_flip():
    plan = design.Plan((2,), episodes=1, panel="calibration", noise_permille=1000)
    report = study.run(plan)
    trace = report["blocks"][0]["worlds"]["2_best"]["timeline"]
    assert trace[2]["events"]["org-2"]["hits"]["intact"] == 0
    assert trace[2]["events"]["org-3"]["hits"]["intact"] == 16


def test_rank_control_is_a_positive_manipulation(tmp_path):
    import csv

    from codontrace.experiments.working_memory.export import write_csv

    data = study.run(design.Plan((8,), panel="rank_control", episodes=1))
    path = tmp_path / "seeds.csv"
    write_csv(path, data)
    with path.open() as file:
        (row,) = list(csv.DictReader(file))
    assert row["first_payment_difference_tick"] == "2"
    assert row["first_ledger_difference_tick"] == "2"
    assert row["1_best_above_one_bit_completions"] == row["2_best_above_one_bit_completions"] == "0"
    with pytest.raises(FileExistsError):
        write_csv(path, data)
