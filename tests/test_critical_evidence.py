"""Regression tests for measurement invariance and paired evidence auditing."""
import json
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace as NS

import pytest

from codontrace.claimgate.adapters.codontrace import bundle_from_hard_experiment_01
from codontrace.claimgate.adapters.codontrace_he02 import bundle_from_hard_experiment_02
from codontrace.claimgate.auditor import audit_bundle
from codontrace.claimgate.ladder_packs import pack_reference
from codontrace.errors import ConfigurationError
from codontrace.genesis import hard_experiment_02 as he2
from codontrace.genesis import hard_experiment_03 as he3

ROOT = Path(__file__).resolve().parents[1]
HE02 = ROOT / "docs/hard_experiment_02/results_v1.json"


@pytest.mark.parametrize("schema", ["claimgate_bundle_v1", "claimgate_bundle_v2"])
@pytest.mark.parametrize("change", ["effect", "interval", "swap", "short", "missing"])
def test_paired_contradictions(schema, change):
    b = pack_reference().to_dict()
    b["schema"] = schema
    b.setdefault("extra", {}).update(decision_rule_passed=True, negative_controls=[
        dict(arm="content_null", status="ok", p=0.65, effect_detected=False)
    ])
    assert audit_bundle(b).achieved_level == 4
    c = b["comparisons"][0]
    v = b["outcomes"][0]["values_by_arm"]
    a, z = c["a"], c["b"]
    if change == "effect":
        c["effect_size"] *= -1
    elif change == "interval":
        c["ci_low"], c["ci_high"] = -c["ci_high"], -c["ci_low"]
    elif change == "swap":
        v[a], v[z] = v[z], v[a]
    elif change == "missing":
        del v[a]
    else:
        v[a], v[z] = v[a][:2], v[z][:2]
    assert audit_bundle(b).achieved_level <= 1


def test_recompute_he01_standardized_effect():
    b = bundle_from_hard_experiment_01(ROOT / "docs/hard_experiment_01/results_v7.json")
    assert audit_bundle(b).achieved_level == 4
    c = replace(b.comparisons[0], effect_size=42.)
    r = audit_bundle(replace(b, comparisons=(c, *b.comparisons[1:])))
    assert r.achieved_level <= 1 and "paired_dz_mismatch" in r.warnings


def test_no_cross_campaign_summary_and_no_fitness_substitution():
    data = json.loads(HE02.read_text())
    b = bundle_from_hard_experiment_02(data)
    for name, vector in b.outcomes[0].values_by_arm.items():
        assert vector == tuple(r[name]["receiver_mean_terminal_runtime_atp"] for r in data["seed_records"])
    data["schema_version"] = "hard_experiment_02_v2"
    for row in data["paired_contrasts"]:
        row.update(dz=None, p_raw=None, p_holm=None)
    assert all(c.effect_size is None for c in bundle_from_hard_experiment_02(data).comparisons)


@pytest.mark.parametrize("error", ["repeat", "swap", "arm", "bool"])
def test_seed_alignment(error):
    data = json.loads(HE02.read_text())
    rec = data["seed_records"][0]
    if error == "swap":
        data["seed_records"].reverse()
    elif error == "arm":
        rec["treatment"]["seed"] += 1
    elif error == "repeat":
        data["seeds"][1] = data["seeds"][0]
    else:
        data["seeds"][0] = True
    with pytest.raises(ConfigurationError):
        bundle_from_hard_experiment_02(data)


def test_missing_receiver_never_uses_fitness(monkeypatch):
    result = NS(ticks=())
    spec = NS(metadata={}, digest=lambda: "a"*64)
    monkeypatch.setattr(he2, "build_hard_experiment_02_spec", lambda **kwargs: spec)
    monkeypatch.setattr(he2, "GenesisEngine", NS(from_spec=lambda s: NS(run_ticks=lambda: result)))
    monkeypatch.setattr(he2, "_mean_last_tick_fitness", lambda r: 0.75)
    record = he2._run_arm(seed=5, arm="treatment", tick_count=1, population=4)
    assert record.receiver_mean_terminal_runtime_atp is None
    assert record.terminal_mean_fitness == 0.75
    assert "missing_terminal_receiver_atp" in record.assay_failures
    assert record.payload_patch_mi is None


def test_mi_zero_missing_and_failed_are_distinct(monkeypatch):
    assert he2._extract_payload_patch_mi(NS(ticks=())) is None
    result = NS(ticks=[NS(generation_result=NS(food_patch_signal_records=[object()]))])
    monkeypatch.setattr(he2, "payload_patch_mutual_information", lambda _: 0.)
    assert he2._extract_payload_patch_mi(result) == 0.
    monkeypatch.setattr(he2, "payload_patch_mutual_information", lambda _: float("nan"))
    with pytest.raises(ConfigurationError):
        he2._extract_payload_patch_mi(result)


def test_task_sampling_independent_of_cost_recording():
    def event(agent, action):
        return NS(agent_id=agent, action=action)
    events = [event(0,"EAT_LUMEN"), event(1,"EMIT_NEXUS"), event(0,"EMIT_NEXUS"), event(0,"EAT_LUMEN")]
    generations = [NS(traces=[NS(events=events[:2])]), NS(traces=[NS(events=events[2:])])]
    result = NS(ticks=[NS(generation_result=x) for x in generations])
    samples = he3._extract_task_samples(result,he3._task_switch_for_arm("channel_off"))
    assert len(samples) == 4 and he3._behavioral_switches(samples) == 2
    generations[1].task_switch_cost_records = [object()] * 6
    assert he3._extract_task_samples(result,he3._task_switch_for_arm("cost_high")) == samples


def test_terminal_atp_only_last_tick():
    def tick(*values):
        return NS(generation_result=NS(organism_records=[NS(runtime_atp_after=v) for v in values]))
    assert he3._mean_terminal_runtime_atp(NS(ticks=[tick(99), tick(2, 4)])) == 3.
    assert he3._mean_terminal_runtime_atp(NS(ticks=[tick(99), tick()])) is None


@pytest.mark.parametrize("runner", [he2.run_hard_experiment_02, he3.run_hard_experiment_03])
@pytest.mark.parametrize("params", [{"seeds": ()}, {"seeds": (1, 1)}, {"seeds": (True,)},
                                    {"tick_count": 1.1}, {"population": True}])
def test_reject_invalid_units_before_simulation(runner, params):
    with pytest.raises(ConfigurationError):
        runner(**params)


def test_isolation_uses_terminal_survivor_genome(monkeypatch):
    def tick(oid, bits):
        organism = NS(id=oid, genome_bits=bits)
        return NS(generation_result=NS(population=NS(organisms=[organism])))
    group = NS(ticks=[tick("gone", "010"), tick("survivor", "101111000")])
    seen = []

    def build(spec):
        seen.append(spec.genome_bits)
        return NS(run_ticks=lambda: NS(ticks=[]))

    monkeypatch.setattr(he3, "GenesisEngine", NS(from_spec=build))
    assert he3._solo_scores_for_isolation(seed=11, tick_count=2, group_result=group) == {}
    assert seen == [("101111000",)]
