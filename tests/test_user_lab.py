"""Public experiment API, independent controls and the human-facing boundary."""

import json
import threading
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from codontrace.console import server
from codontrace.lab import DEFAULTS, execute, observe, preview, replay
from codontrace.lab.design import digest, load
from codontrace.lab.runner import build, reduce_observations, summarize


def plan():
    return dict(
        version="genesis-lab-1",
        question="Sample user outcome",
        population=4,
        ticks=2,
        first_seed=8,
        repeats=1,
        metric="runtime",
        reducer="last",
        start=0,
        arms=[dict(name="A", **DEFAULTS, events=[])],
    )


@pytest.mark.parametrize(
    "changes",
    [
        dict(repeats=True),
        dict(first_seed=0),
        dict(ticks=0),
        dict(ticks=101),
        dict(start=3),
        dict(metric="unexpected"),
        dict(arms=[]),
        dict(script="code"),
        dict(question=" "),
        dict(reducer="at_least"),
        dict(reducer="change", start=2),
        dict(threshold=8),
    ],
)
def test_invalid_plan(changes):
    with pytest.raises(ValueError):
        preview(dict(plan(), **changes))


@pytest.mark.parametrize(
    "field,bad",
    [
        ("basal", True),
        ("mutation", float("inf")),
        ("cost", float("nan")),
        ("atp", 0),
        ("respawn", 1.01),
        ("share", 1),
        ("events", [dict(tick=1, x=6, y=0, amount=1)]),
        ("events", [dict(tick=1, x=1, y=0, amount=1)] * 2),
    ],
)
def test_invalid_groups(field, bad):
    p = plan()
    p["arms"][0][field] = bad
    with pytest.raises(ValueError):
        preview(p)


def test_seeds_and_summaries():
    p = plan()
    p["repeats"] = 3
    p["arms"].append(dict(p["arms"][0], name="B", cost=3))
    assert preview(p)["seeds"] == [8, 11, 14]
    assert preview(p)["changes"] == [["cost"]]
    assert summarize([3])["mcse"] is None
    assert summarize([1, 3])["mcse"] == pytest.approx(1)
    assert reduce_observations([1, 2, 3], "at_most", 2) == pytest.approx(2 / 3)
    assert reduce_observations([1, 2, 3], "at_least", 3) == pytest.approx(1 / 3)
    with pytest.raises(ValueError):
        load('{"x":1,"x":2}')


def test_engine_settings_and_observer_cleanup():
    p = plan()
    a = dict(p["arms"][0], atp=19, basal=0.25, mutation=0.02, share=0.33, cost=0.4, respawn=0.7)
    engine = build(p, a, 3)
    spec = engine.spec
    assert spec.initial_runtime_atp == 19
    assert spec.mutation_config.bit_flip_rate == spec.population_configs.mutation.bit_flip_rate == 0.02
    assert spec.population_configs.reproduction.offspring_atp_fraction == 0.33
    assert spec.reproduction_config.parent_atp_cost == 0.4
    assert spec.population_configs.metabolism.basal_runtime_atp_cost == 0.25
    assert spec.population_configs.runtime_resource_policy.respawn_rate == 0.7
    baseline = list(engine.generation_boundary_observers)

    def explode(e):
        if e.runner.population.generation:
            raise RuntimeError("interrupted")
        return {"custom": 0}

    with pytest.raises(RuntimeError, match="interrupted"):
        observe(engine, 1, explode)
    assert engine.generation_boundary_observers == baseline


def test_replay_real_user_intervention():
    p = plan()
    p["arms"][0]["events"] = [dict(tick=2, x=0, y=0, amount=7)]
    data = execute(p)
    r = data["rows"][0]
    assert r["inputs"][0]["generation_index"] == 1
    assert r["inputs"][0]["events"][0]["amount"] == 7
    assert [row["tick"] for row in r["series"]] == [0, 1, 2]
    assert data["summary"][0]["difference"] is None
    assert replay(json.loads(json.dumps(data))) == data
    data["rows"][0]["score"] += 1
    data.pop("report_hash")
    data["report_hash"] = digest(data)
    with pytest.raises(ValueError, match="replay mismatch"):
        replay(data)


def test_studio_assets_and_authorization(monkeypatch):
    root = Path(__file__).resolve().parents[1]
    for name in ("studio.html", "studio.js"):
        assert (root / "console/public" / name).read_bytes() == server.static_file("/" + name).read_bytes()
    assert "/studio.html" in server.static_file("/").read_text()
    monkeypatch.setenv("CODONTRACE_API_TOKEN", "test-only")
    with server.make_server("127.0.0.1", 0) as srv:
        thread = threading.Thread(target=srv.serve_forever, daemon=True)
        thread.start()
        try:
            url = f"http://127.0.0.1:{srv.server_port}/api/studio"
            for headers, code in [({}, 403), ({"Authorization": "Bearer test-only"}, 400)]:
                req = urllib.request.Request(url, data=b'{"action":"unknown"}', headers=headers)
                with pytest.raises(urllib.error.HTTPError) as err:
                    urllib.request.urlopen(req, timeout=5)
                assert err.value.code == code
        finally:
            srv.shutdown()
            thread.join(5)
