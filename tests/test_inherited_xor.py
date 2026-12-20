from fractions import Fraction

import pytest

from codontrace.errors import ConfigurationError
from codontrace.experiments import inherited_xor as assay
from codontrace.genesis.canonical import canonical_digest


def test_landscape():
    scan = assay.landscape(1)
    assert scan["hit_counts"] == {"0": 8, "1": 32, "2": 432, "3": 32, "4": 8}
    assert scan["perfect_at_both"] == 4
    assert 0 < scan["neutral_directed_edges"] < scan["directed_edges"]


def test_price_separates_selection_from_transmission():
    plus, minus = "010101100", "010110010"
    before = {"a": plus, "b": minus}
    values = assay.price(before, {"a": plus, "c": minus}, {"a": "a", "c": "a"}, 1)
    assert values == dict(initial="1/2", final="1/2", selection="1/2", transmission="-1/2", change="0")
    assert assay.price(before, {}, {}, 1) is None
    with pytest.raises(ConfigurationError):
        assay.price(before, {"c": plus}, {"c": "missing"}, 1)


def test_birth_reset_and_reward_controls():
    report = assay.run(seed=2, panel="calibration", episodes=2)
    arms = report["arms"]
    paid = arms["contingent"]
    assert paid["variable_reward_opportunities"] > 0
    assert paid["reward_atp"] == paid["correct"] > 0
    assert arms["no_reward"]["reward_atp"] == 0
    birth = paid["trace"][1]["births"][0]
    child = birth["child"]
    assert birth["changed_loci"] == [2]
    assert child not in paid["trace"][2]["events"]
    event = paid["trace"][3]["events"][child]
    assert event["code"] == birth["genome"][:8]
    assert event["state"] == [int(event["code"][a]) for a, _ in assay.PAIRS]
    for name, arm in arms.items():
        assert arm["founders"] == paid["founders"]
        for row in arm["trace"]:
            p = row["price"]
            if p is not None:
                assert Fraction(p["selection"]) + Fraction(p["transmission"]) == Fraction(p["change"])
            if name == "permuted_reward" and row["phase"] == "READ":
                events = [e for e in row["events"].values() if "earned" in e]
                assert sorted(e["credited"] for e in events) == sorted(e["earned"] for e in events)


def test_rehashed_fabrication_rejected():
    report = assay.run(seed=2, episodes=1)
    report["arms"]["contingent"]["correct"] += 1
    report["digest"] = canonical_digest({k: v for k, v in report.items() if k != "digest"})
    with pytest.raises(ConfigurationError, match="replay"):
        assay.verify(report)


@pytest.mark.parametrize(
    "kw", [dict(seed=True), dict(delay=0), dict(episodes=33), dict(panel="unknown"), dict(bonus=0.5)]
)
def test_bad_input(kw):
    with pytest.raises(ConfigurationError):
        assay.run(**kw)
