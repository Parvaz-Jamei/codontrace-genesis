"""Independent checks for the optional lineage and recall panel."""

import csv
from collections import Counter
from itertools import permutations

import pytest

from codontrace.experiments.lineage_recall.__main__ import export
from codontrace.experiments.lineage_recall.analysis import census, summarize
from codontrace.experiments.lineage_recall.diagnostic import diagnostic
from codontrace.experiments.lineage_recall.memory import bind, deck, logic_hits, retrieve
from codontrace.experiments.lineage_recall.protocol import Plan, offer
from codontrace.experiments.lineage_recall.study import freeze, restore, run, verify
from codontrace.genesis.canonical import canonical_digest


@pytest.mark.parametrize(
    "kwargs",
    [
        dict(seeds=()),
        dict(seeds=(True,)),
        dict(seeds=(2, 2)),
        dict(seeds=(-1,)),
        dict(ticks=9),
        dict(masked=15, flipped=2),
        dict(food=True),
        dict(prize=-1),
    ],
)
def test_bad_plan(kwargs):
    with pytest.raises(ValueError):
        Plan(**{"seeds": (1,), **kwargs})


def test_budget_and_lock():
    p = Plan((1,))
    for name in ("steady", "pulse0", "pulse1", "pulse2", "withdraw"):
        assert sum(offer(p, name, t) for t in range(24)) == (216 if name == "withdraw" else 432)
    assert offer(p, "native", 0) is None
    d = freeze(p)
    assert restore(d) == p
    d["config"]["food"] = 19
    with pytest.raises(ValueError):
        restore(d)


def test_censoring_and_extinction():
    rows = [
        dict(tick=0, after=["a", "b", "c"], births={"c": "a"}),
        dict(tick=1, after=["c", "d"], births={"d": "c"}),
        dict(tick=2, after=["c", "d"], births={}),
        dict(tick=3, after=["c", "d"], births={}),
    ]
    founders = {"a": "x", "b": "y"}
    s = census(founders, rows, 4)
    assert s["right_censored"] and s["extinction_time"] is None
    assert s["path"][0]["effective_founders"] == 9 / 5
    assert s["mean_founder_lineage_lifetime"] == 3
    assert s["eligible_three_tick"] == s["survived_three_tick"] == 1
    assert s["deep_occupancy"] == 0.75 and s["first_grandchild"] == 2
    with pytest.raises(ValueError, match="truncated"):
        census(founders, rows, 6)
    rows.append(dict(tick=4, after=[], births={}))
    s = census(founders, rows, 6)
    assert s["extinction_time"] == 5 and s["child_survival_three"] == 0.5
    assert s["deep_occupancy"] == 0.5 and s["final_depth"] is None
    rows[-1].update(after=["a"], births={"a": "d"})
    with pytest.raises(ValueError, match="reused"):
        census(founders, rows, 6)


def test_cue_corruption_and_decision():
    d = deck(Plan((7,)), 7, 0)
    assert d == deck(Plan((7,), prize=2), 7, 0)
    for k, q in zip(d.keys, d.partial, strict=True):
        assert q.count(0) == 6 and sum(a * b == -1 for a, b in zip(k, q, strict=True)) == 1
    assert retrieve(((2,) * 8,) * 4, (1,) * 16) is None
    assert retrieve(bind(d.keys, d.labels, 16), (0,) * 16) is None
    for i in range(4):
        assert logic_hits(i, i) == 16 and logic_hits(i, None) == 0
        assert all(logic_hits(i, j) < 16 for j in range(4) if j != i)


def test_exact_null_against_direct_enumeration():
    d = deck(Plan((3,)), 3, 1)
    expected = Counter()
    for labels in set(permutations(d.labels)):
        matrix = bind(d.keys, labels, 8)
        expected[sum(retrieve(matrix, q) == y for q, y in zip(d.partial, d.labels, strict=True))] += 1
    r = diagnostic(d, 8)
    assert sum(expected.values()) == r["assignments"] == 2520
    assert r["partial_hit_histogram"] == {str(i): expected[i] for i in range(9)}


def test_panel_and_rehashed_tamper(tmp_path):
    p = Plan((2,), ticks=6)
    result = run(p)
    block = result["blocks"][0]
    s = block["summary"]
    assert s["steady_off"]["memory_fees"] == 0
    assert s["steady_bound"]["memory_fees"] == s["steady_permuted"]["memory_fees"] > 0
    assert result["estimates"]["steady_binding_depth"]["mean"] == 0
    assert s["steady_bound"]["births"] > 0
    dest = tmp_path / "panel.csv"
    export(result, dest)
    with dest.open() as f:
        assert len(list(csv.DictReader(f))) == 18
    with pytest.raises(FileExistsError):
        export(result, dest)
    world = block["worlds"]["steady_bound"]
    world["timeline"][0]["cost_units"] += 1
    with pytest.raises(ValueError, match="fee"):
        summarize(p, "steady", "bound", world)
    result.pop("digest")
    result["digest"] = canonical_digest(result)
    with pytest.raises(ValueError, match="replay mismatch"):
        verify(result, freeze(p))


def test_visible_distance():
    from scripts.lineage_lures import strata

    rows = list(strata(Plan((7,), masked=0, flipped=0)))
    assert sum(r["pairs"] for r in rows) == 128
    assert sum(r["pairs"] for r in rows if r["width"] == 16 and r["distance"] == 3) == 64
    for r in rows:
        if r["distance"] == 0:
            assert r["hit_and_reject"] == 0 and r["target_hits"] == r["lure_source_label"]
