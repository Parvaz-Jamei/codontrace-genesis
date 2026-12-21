from itertools import product

import pytest

from codontrace.errors import ConfigurationError
from codontrace.experiments import delayed_xor as ref
from codontrace.experiments import population_xor as probe
from codontrace.genesis.canonical import canonical_digest


def test_read_all_controllers():
    for index in range(256):
        code = f"{index:08b}"
        initial = [int(code[a]) for a, b in probe.PAIRS]
        memory = [int(code[2 + s]) for s in initial]
        for mode, outputs in probe._read(code, memory).items():
            assert outputs == [ref.predict(code, a, b, 1, mode) for a, b in product((0, 1), repeat=2)]


def test_world_pair_and_recomputed_digest_tamper():
    result = probe.run(delay=1)
    paid = result["charged"]
    assert paid["costs_atp"] == {"WRITE": 0.5, "HOLD": 0.25, "READ": 0.5}
    assert result["free"]["total_atp"] == 0
    assert paid["timeline"][0]["events"][0]["entry"] == 0
    assert paid["completed"] == 4
    assert [paid["scores"][m]["accuracy_completed"] for m in ref.MODES] == [1, 0.5, 0, 1]
    assert paid["timeline"][0]["ledger_head"] != result["free"]["timeline"][0]["ledger_head"]
    paid["completed"] = 0
    result["digest"] = canonical_digest({k: v for k, v in result.items() if k != "digest"})
    with pytest.raises(ConfigurationError, match="replay differs"):
        probe.verify(result)


def test_no_funds_no_work():
    arm = probe._arm(1, ref.REFERENCE, 1, 4096)
    assert arm["completed"] == arm["total_atp"] == 0
    assert all(v["status"] == "unfunded" for v in arm["outcomes"].values())
    assert all(not row["events"] for row in arm["timeline"])
    assert arm["scores"]["intact"]["accuracy_completed"] is None


def test_search_uses_requested_record():
    search = dict(seed=42, budget=2, design="mixed", strategy="random")
    assert probe._resolve(ref.REFERENCE, search) == ref.run((42,), 2)["records"][1]["random"]["final"]


@pytest.mark.parametrize(
    "kw", [dict(scale=True), dict(seed=-1), dict(delay=False), dict(controller="01"), dict(search={})]
)
def test_bad_inputs(kw):
    with pytest.raises(ConfigurationError):
        probe.run(**kw)
