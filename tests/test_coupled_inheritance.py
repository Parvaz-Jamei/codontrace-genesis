"""Experimental controls, replay and limits of instrument evidence."""

from io import StringIO
from pathlib import Path

import pytest

from codontrace.experiments.adaptive_foraging.coupled import ARMS, Gate, cohort, gamete
from codontrace.experiments.adaptive_foraging.protocol import Adult, Body, Brain, Plan
from codontrace.experiments.adaptive_foraging.world import run_world
from codontrace.lab.bench import analog, meter
from codontrace.lab.inheritance import run, verify

P = Plan((901,), generations=5, size=12, mutation=0)
PLAN = dict(
    version="inheritance-1",
    population=6,
    generations=3,
    seeds=[1, 2],
    habitat="alternating",
    noise=100,
    mutation=80,
    harvest=9,
    fee=1,
    trace=True,
)
A = Adult(1, 1, Brain(0, 8, 8, 60), Body())


@pytest.mark.parametrize("env", ["stable", "reversal"])
def test_decision_is_live(env):
    old = run_world(P, 901, env, "learn")
    new = cohort(P, 901, env, "learn")
    assert old["totals"] == new["totals"]
    assert [r["actions"] for r in new["rows"]] == [r["action_digest"] for r in old["history"]]
    disabled = cohort(P, 901, env, "learn", tables=0)
    assert disabled["rows"][0]["actions"] != new["rows"][0]["actions"]
    assert disabled["food_per_slot"] != new["food_per_slot"]


def test_window_and_transfer():
    c = Gate(A, "learn")
    c.history.extend([(1, 3, 1), (12, 1, 0), (13, 1, 1), (15, 0, 1), (19, 2, 1)])
    assert c.learned() == ((2, 1), (0, 1))
    w = gamete(A, c.learned(), "writeback", [1, 0, 3, 2])
    s = gamete(A, c.learned(), "shuffled_edits", [1, 0, 3, 2])
    assert (A.brain.policy, w.brain.policy, s.brain.policy) == (0, 5, 10)
    assert w.body == s.body == A.body
    child = Gate(A, "carry", c.learned())
    assert child.decide(0, 2).recalled and not child.decide(8, 2).recalled
    assert not child.history and not child.learned()


@pytest.mark.parametrize("arm", ARMS)
def test_newborn(arm):
    result = cohort(P, 901, "stable", arm, trace=True)
    births = result["ancestry"]
    assert births and len(births) == sum(x["children"] for x in result["rows"])
    assert all(x["before_mutation"] == x["inherited"] for x in births)
    assert any(x["prior"] for x in births) == (arm in ("carry", "scrambled"))
    assert any(x["old"] != x["inherited"] for x in births) == (arm in ("writeback", "shuffled_edits"))
    if arm == "writeback":
        for x in births:
            for cue, v in x["observed"]:
                assert (x["inherited"] >> cue) & 1 == v


def test_paired_replay():
    report = run(PLAN)
    assert verify(report) == report
    for block in report["blocks"]:
        assert len({r["rows"][0]["environment"] for r in block.values()}) == 1
        assert len({r["rows"][0]["charges"] for r in block.values()}) == 1
    report["blocks"][0]["learn"]["final"] += 1
    with pytest.raises(ValueError, match="replay"):
        verify(report)


def test_no_food():
    r = run(dict(PLAN, harvest=0, generations=10, seeds=[2]))
    assert all(
        x["extinction"] and x["food_per_slot"] == 0 and x["innate_initial_rule"] is None
        for x in r["blocks"][0].values()
    )
    assert all(x["mcse"] is None for x in r["comparisons"])


@pytest.mark.parametrize(
    "bad",
    [
        dict(trace=1),
        dict(population=True),
        dict(habitat="bad"),
        dict(seeds=[1, 1]),
        dict(population=96, generations=1000),
    ],
)
def test_bad_plan(bad):
    with pytest.raises(ValueError):
        run({**PLAN, **bad})


CSV = "time_s,voltage_V,current_A\n"


def test_joules():
    result = meter(StringIO(CSV + "0,5,0.1\n1,5,0.1\n2,5,0.1"), "synthetic", 1)
    assert result["energy_J"] == 1 and not result["calibration_verified"]
    assert meter(StringIO(CSV + "0,0,1\n0.25,4,1\n1,2,1"), "synthetic", 1)["energy_J"] == 2.75


@pytest.mark.parametrize("row", ["0,1,1", "1,nan,1", "1,5,-1", "2,1,1", "1,inf,1", "1,true,1", "1,1e308,1e308", "1,5"])
def test_bad_sample(row):
    with pytest.raises(ValueError):
        meter(StringIO(CSV + "0,0,0\n" + row), "synthetic", 1)


def test_bad_board():
    with pytest.raises(ValueError, match="decision mismatch"):
        analog(lambda s: "READY 6 8 8 60 30440" if s == "R" else "S 0 0 D 0 3 0 0 2 3")


@pytest.mark.parametrize("suffix", ["html", "js"])
def test_panel_assets(suffix):
    root = Path(__file__).resolve().parents[1]
    name = f"inheritance.{suffix}"
    assert (root / "console/public" / name).read_bytes() == (root / "src/codontrace/console/static" / name).read_bytes()


def test_sketch_with_synthetic_adc(tmp_path):
    import shutil
    import subprocess

    compiler = shutil.which("g++")
    if not compiler:
        pytest.skip("host sketch check requires g++")
    root = Path(__file__).resolve().parents[1]
    mock = root / "tests/decision_probe/mock"
    exe = tmp_path / "probe"
    subprocess.run(
        [
            compiler,
            "-std=c++11",
            "-Wall",
            "-Wextra",
            "-Werror",
            "-pedantic",
            "-I",
            str(mock),
            "-I",
            str(root / "firmware/esp32/DecisionProbe"),
            str(mock / "sketch.cpp"),
            "-o",
            str(exe),
        ],
        check=True,
    )
    with subprocess.Popen([str(exe)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) as proc:

        def exchange(request):
            proc.stdin.write(request + "\n")
            proc.stdin.flush()
            return proc.stdout.readline().strip()

        result = analog(exchange)
        assert result["covered_bins"] == [0, 1, 2, 3] and not result["sensor_validated"]
        assert [x["cue"] for x in result["samples"][:8]] == [0, 0, 1, 1, 2, 2, 3, 3]
        assert exchange("S20") == "ERR"
        assert exchange("R").startswith("READY ")
        assert exchange("A00").startswith("D 0 ")
