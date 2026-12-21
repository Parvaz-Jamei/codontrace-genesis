import itertools
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from codontrace.experiments.frontiers import activity as a
from codontrace.experiments.frontiers import composition as c
from codontrace.experiments.frontiers.__main__ import design, study
from codontrace.experiments.frontiers.ambiguity import diagnose
from codontrace.experiments.frontiers.benchmark import compare, series


def test_identification():
    assert sorted(c.TRAIN + c.SWAP + c.UNSEEN) == list(itertools.product(range(4), repeat=2))
    hist = c.exhaustive()["error_histogram"]
    assert sum(hist) == 65536 and hist[0] == 1
    assert c.train_vector(30440) == c.TARGET
    assert c.metrics(30440, c.TRIPLE)["correct"] == 1024
    rows = diagnose()["rows"]
    assert rows[-1]["next_query"] is None
    assert rows[0]["next_query"]["guaranteed_eliminations"] == 32768
    for r in rows:
        for s in rows:
            if r["mask"] & s["mask"] == r["mask"]:
                assert 1 <= s["consistent"] <= r["consistent"]


def test_behavior_and_descent():
    assert a.behavior(()) == a.behavior((0,))
    assert a.support(a.behavior((13, 14, 15, 16, 17))) == 6
    assert a.persistence((4, 1, 2), 4, 3) == (4, 1, 3)
    assert a.persistence((4, 1, 2), 5, 3) == (5, 3, 1)
    frozen = a.run(6, "frozen", 20, 10)
    assert frozen["eligible"] == 0 and not frozen["persistent_masks"]
    for mode in a.MODES:
        run = a.run(6, mode, 20, 10)
        assert len(run["persistent_masks"]) <= run["eligible"]


@pytest.mark.parametrize("seeds", [[True], [], [3, 3], [0]])
def test_seeds(seeds):
    with pytest.raises(ValueError):
        design(seeds, 10, 5)


def test_sealed():
    p = design([12], 5, 6)
    assert study(p) == study(p)
    p["size"] = 10
    with pytest.raises(ValueError):
        study(p)


def test_benchmark():
    for clock, values in [([1, 1], [0, 0]), ([0, 2], [True, 0]), ([0, 2], [0, float("inf")]), ([0, 1], [1, 1])]:
        with pytest.raises(ValueError):
            series(clock, values, 2)
    x = dict(**series([0, 2], [1, 2], 2), metric="n")
    assert compare([[x, x]])["identical"] == 1
    with pytest.raises(ValueError):
        compare([[x, dict(x, binary="changed")]])


@pytest.mark.skipif(not shutil.which("g++"), reason="needs C++11")
def test_controller(tmp_path):
    root = Path(__file__).resolve().parents[1]
    exe = tmp_path / "probe"
    result = tmp_path / "check.json"
    subprocess.run(
        ["g++", "-std=c++11", "-I", "firmware/esp32/DecisionProbe", "tests/decision_probe/host.cpp", "-o", str(exe)],
        cwd=root,
        check=True,
    )
    subprocess.run(
        [sys.executable, "scripts/decision_probe.py", "--host", str(exe), "--out", str(result)], cwd=root, check=True
    )
    evidence = json.loads(result.read_text())
    assert evidence["passed"] and evidence["vectors"] >= 2764 and not evidence["sensor_validated"]


def test_restricted_fit():
    for mask, rows in ((5, 0xFF00FF), (10, 0xFF00FF00)):
        r = c.evolve(3, "selection", 10, 8, blocks=mask)
        assert r["curve"][-1] == ((c.train_vector(r["word"]) ^ c.TARGET) & rows).bit_count()
        assert sum(((c.train_vector(w) ^ c.TARGET) & rows) == 0 for w in range(65536)) == 4
