"""Regression cases for statistical replay, family integrity and the independent XOR assay."""
from __future__ import annotations

import json
from itertools import product
from pathlib import Path

import pytest

from codontrace.claimgate.__main__ import main
from codontrace.claimgate.adapters.codontrace import bundle_from_hard_experiment_01
from codontrace.claimgate.adapters.codontrace_he02 import bundle_from_hard_experiment_02
from codontrace.claimgate.auditor import audit_bundle
from codontrace.claimgate.challenge import challenge
from codontrace.claimgate.paired_replay import _replay, replay_family
from codontrace.errors import ConfigurationError
from codontrace.experiments.delayed_xor import HELD_OUT, REFERENCE, TRAIN, evaluate, predict, run

DOCS = Path(__file__).resolve().parents[1] / "docs"
LOCK = DOCS / "hard_experiment_01/results_v7.json"
SIGNAL = DOCS / "hard_experiment_02/results_v1.json"


@pytest.mark.parametrize("d", [(1., 2., -1.), (1., 0., -3., 1.), (1., 2., 4., 8.)])
def test_exhaustive_probability_against_enumeration(d):
    sums = [abs(sum(x*y for x,y in zip(d, signs, strict=True)))
            for signs in product((-1, 1), repeat=len(d))]
    p, method, count, floor, bounds = _replay(d, False)
    assert p == sum(s >= abs(sum(d)) for s in sums) / len(sums)
    assert method == "exhaustive" and count == len(sums) and floor is None and bounds is None


def test_challenge():
    result = challenge(bundle_from_hard_experiment_01(LOCK))
    assert result["passed"] and len(result["cases"]) == 10
    assert result["population_error_rate_estimated"] is False
    cases = {c["case"]: c for c in result["cases"]}
    assert "replay_raw_p_mismatch" in cases["coherent_false_p"]["errors"]
    assert "replay_holm_mismatch" in cases["coherent_false_p"]["errors"]
    assert "replay_bca_mismatch" in cases["same_sign_ci"]["errors"]
    assert cases["reverse_family"]["level"] == cases["unchanged"]["level"] == 4


def test_failed_information_control_stays_rejected():
    b = bundle_from_hard_experiment_02(SIGNAL)
    assert replay_family(b)["status"] == "consistent"
    assert audit_bundle(b).achieved_level == 1
    data = b.to_dict()
    data["extra"]["decision_rule_passed"] = True
    assert "replay_information_control_failed" in audit_bundle(data).warnings


def test_report_replays_and_identifies_monte_carlo_resolution(capsys):
    assert main(["verify-he","--experiment","he01",str(LOCK)]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["replay"]["status"] == "consistent"
    for row in report["replay"]["comparisons"]:
        assert row["at_floor"] and row["patterns"] == 20000
        assert row["resolution_floor"] == 1/20001
        assert row["p_holm"] == pytest.approx(3/20001)


def test_cli_rejects_changed_interval(capsys, tmp_path):
    data = json.loads(LOCK.read_text())
    data["paired_contrasts"][0]["ci_low"] *= .95
    temp = tmp_path / "edited.json"
    temp.write_text(json.dumps(data))
    assert main(["verify-he","--experiment","he01",str(temp)]) == 1
    report = json.loads(capsys.readouterr().out)
    assert report["audit"]["achieved_level"] == 1


def test_reference_controls():
    assert evaluate(REFERENCE,HELD_OUT)["accuracy"] == 1
    assert evaluate(REFERENCE,HELD_OUT,"invert")["accuracy"] == 0
    assert evaluate(REFERENCE,HELD_OUT,"sham") == evaluate(REFERENCE,HELD_OUT)
    assert all(not set(train).intersection(HELD_OUT) for train in TRAIN.values())


def test_complete_landscape_and_erase_negative_control():
    for i in range(256):
        assert evaluate(f"{i:08b}",HELD_OUT,"erase")["accuracy"] == .5
    assert run((1,), 1)["landscape"] == {
        "odd_only": {"train_perfect":4, "transfer_perfect":2},
        "mixed": {"train_perfect":2, "transfer_perfect":2},
    }


def test_paired_search_reproducibility_and_budget():
    r = run((7,13),16)
    assert r == run((7,13),16)
    assert r["claim_ceiling"] == "runtime_observation"
    for row in r["records"]:
        assert row["mutation"]["founder"] == row["random"]["founder"]
        for strategy in ("mutation","random"):
            item = row[strategy]
            assert len(item["history"]) == 16
            assert item["train"] == max(t["train"] for t in item["history"])
            assert item["held_out"]["sham"] == item["held_out"]["intact"]


@pytest.mark.parametrize("bad", [True, -1, 0, 129, 1.5])
def test_invalid_delay(bad):
    with pytest.raises(ConfigurationError):
        predict(REFERENCE,1,0,bad)


@pytest.mark.parametrize("seeds", [(), (5,5), (False,), (-1,)])
def test_invalid_seeds(seeds):
    with pytest.raises(ConfigurationError):
        run(seeds)


def test_sensitivity_never_replaces_primary(capsys):
    assert main(["verify-he","--experiment","he02",str(SIGNAL),"--exact-sensitivity"]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["audit"]["achieved_level"] == 1
    assert report["sensitivity"]["contributes_to_claim"] is False
    assert report["sensitivity"]["sign_patterns"] == 2**30
    assert report["sensitivity"]["comparisons"][-1]["p_raw"] == pytest.approx(0.36572265625)
    assert report["replay"]["comparisons"][-1]["p_raw"] == pytest.approx(0.365731713414)


def test_xor_check_recomputes_even_if_digest_is_replaced(tmp_path, monkeypatch, capsys):
    import sys

    from codontrace.experiments.delayed_xor import main as xor_main
    from codontrace.genesis.canonical import canonical_digest

    path = tmp_path / "report.json"
    html = tmp_path / "inspect.html"
    data = run((7,),8)
    path.write_text(json.dumps(data))
    monkeypatch.setattr(sys,"argv",["xor","--check",str(path),"--html",str(html)])
    xor_main()
    assert data == json.loads(capsys.readouterr().out)
    assert data["digest"] in html.read_text()
    data["records"][0]["mutation"]["train"] = 42
    data.pop("digest")
    data["digest"] = canonical_digest(data)
    path.write_text(json.dumps(data))
    monkeypatch.setattr(sys,"argv",["xor","--check",str(path)])
    with pytest.raises(SystemExit):
        xor_main()
    assert "replay disagrees" in capsys.readouterr().err
