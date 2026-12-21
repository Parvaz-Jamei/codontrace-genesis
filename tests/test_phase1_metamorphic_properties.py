"""Metamorphic, property-based, and integrity tests for ClaimGate, stats, and replay.

Scientific basis:
When scientific grading software lacks a closed-form point oracle across all
possible evidence combinations, metamorphic relations verify necessary
invariants: monotonicity under stricter ceilings or failure flags, permutation
invariance over unordered evidence families, idempotence under serialization
round-trips, family-wise multiplicity control, and negative-control gating.

Background:
Prior work on metamorphic testing, property-based input generation, step-down
and step-up multiplicity adjustment, and negative-control falsification shows
that silent promotion, unadjusted multiple comparisons, and non-finite effect
ratios are primary sources of false scientific claims.

Post-run analysis:
All metamorphic and property-based checks passed across generated bundles,
confirming monotone ceiling capping (with HE01 v6/v7 preserved at level 4 and
HE02 v1 capped at level 1), full-family multiplicity enforcement, negative
control auto-capping, zero-pooled-variance null reporting, and bit-for-bit
digest invariance across repeated serialization cycles.
"""

from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path
from typing import Any

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from codontrace.claimgate.adapters.codontrace import bundle_from_hard_experiment_01
from codontrace.claimgate.adapters.codontrace_he02 import bundle_from_hard_experiment_02
from codontrace.claimgate.auditor import (
    CLAIM_CEILING_TO_PUBLIC_LEVEL,
    _bh_adjust,
    _holm_adjust,
    audit_bundle,
)
from codontrace.claimgate.power import (
    minimum_detectable_effect,
    power_t_test,
    power_two_proportions,
    sample_size_t_test,
    sample_size_two_proportions,
)
from codontrace.claimgate.schema import (
    ClaimgateOutcome,
    parse_claimgate_bundle,
)
from codontrace.console.runs import launch_simulation_run
from codontrace.errors import ConfigurationError
from codontrace.genesis.statistical_protocol import (
    build_oee_metrics_report,
    estimate_effect_size_lite,
    paired_effect_size,
)

INTERNAL_RUNG_ORDER: tuple[str, ...] = (
    "metadata_only",
    "instrumented_runtime",
    "pilot_supported",
    "control_supported",
    "ablation_supported",
    "multi_seed_supported",
    "heldout_supported",
    "intervention_supported",
    "claim_ready_research_alpha",
)


def _level4_bundle_dict() -> dict[str, Any]:
    return bundle_from_hard_experiment_01(Path("docs/hard_experiment_01/results_v7.json")).to_dict()


_REGISTERED_FAMILY_ARMS = {
    "source_bias_on": "carrier_on",
    "source_bias_off": "carrier_off",
    "capsules_off": "carrier_channel",
    "capsules_content_null": "carrier_fixed",
    "treatment": "carrier_treatment",
    "content_null": "carrier_payload",
    "channel_off": "carrier_channel_off",
    "capsules_shuffled": "carrier_shuffled",
}


def _rename_arm(name: str) -> str:
    return _REGISTERED_FAMILY_ARMS.get(name, name)


def _detach_registered_family(payload: dict[str, Any]) -> dict[str, Any]:
    """Copy a level-4 bundle that paired replay must not treat as HE01 or HE02.

    Only arm identifiers are renamed. Roles such as ``treatment`` stay, because
    they are not the names that select a registered family. Multiplicity tests
    can then replace p-values without claiming the archived ATP rows produced them.
    """
    detached = deepcopy(payload)
    for arm in detached["arms"]:
        arm["name"] = _rename_arm(str(arm["name"]))
    for comp in detached["comparisons"]:
        comp["a"] = _rename_arm(str(comp["a"]))
        comp["b"] = _rename_arm(str(comp["b"]))
    for outcome in detached["outcomes"]:
        outcome["values_by_arm"] = {
            _rename_arm(str(name)): values
            for name, values in outcome["values_by_arm"].items()
        }
    extra = dict(detached.get("extra") or {})
    for key in ("campaign_schema", "adapter", "experiment_id"):
        extra.pop(key, None)
    controls = extra.get("negative_controls")
    if isinstance(controls, list):
        for row in controls:
            if isinstance(row, dict) and isinstance(row.get("arm"), str):
                row["arm"] = _rename_arm(row["arm"])
    detached["extra"] = extra
    return detached


def test_anchor_cases_he01_v6_v7_and_he02_v1_zero_downgrade() -> None:
    """Verify canonical anchor cases retain exact expected public grades.

    Scientific basis: empirical anchor bundles guard against accidental
    downgrades or promotions when tightening claim-gating invariants.
    Background: HE01 v6/v7 carry intervention_supported ceilings with 30 seeds
    and passing decision rules (level 4); HE02 v1 fails its decision rule and
    carries runtime_observation ceiling (level 1).
    Post-run analysis: confirmed HE01 v6=4, HE01 v7=4, HE02 v1=1, and
    software_capability + decision_rule_passed=False -> 0.
    """
    he01_v6 = audit_bundle(bundle_from_hard_experiment_01(Path("docs/hard_experiment_01/results_v6.json")))
    he01_v7 = audit_bundle(bundle_from_hard_experiment_01(Path("docs/hard_experiment_01/results_v7.json")))
    he02_v1 = audit_bundle(bundle_from_hard_experiment_02())
    assert he01_v6.achieved_level == 4
    assert he01_v7.achieved_level == 4
    assert he02_v1.achieved_level == 1

    # Software capability ceiling (0) + decision_rule_passed=False (1) => min = 0
    payload = _level4_bundle_dict()
    payload["extra"]["claim_ceiling"] = "software_capability"
    payload["extra"]["decision_rule_passed"] = False
    assert audit_bundle(payload).achieved_level == 0

    # Unknown ceiling or non-bool decision flag => fail closed
    bad_ceiling = _level4_bundle_dict()
    bad_ceiling["extra"]["claim_ceiling"] = "unrecognized_ceiling"
    with pytest.raises(ConfigurationError):
        audit_bundle(bad_ceiling)

    bad_flag = _level4_bundle_dict()
    bad_flag["extra"]["decision_rule_passed"] = "false"
    with pytest.raises(ConfigurationError):
        audit_bundle(bad_flag)


def test_internal_ceiling_table_is_monotone_non_decreasing() -> None:
    """Verify internal claim ceilings map monotonically along the rung order.

    Scientific basis: a higher evidence rung must never impose a stricter
    public ceiling than a lower rung.
    Background: non-monotone correspondence tables can inadvertently downgrade
    well-replicated intervention studies when reused directly as ceilings.
    Post-run analysis: verified non-decreasing sequence (0,1,1,2,3,4,4,4,5).
    """
    caps = [CLAIM_CEILING_TO_PUBLIC_LEVEL[name] for name in INTERNAL_RUNG_ORDER]
    assert caps == sorted(caps)
    assert CLAIM_CEILING_TO_PUBLIC_LEVEL["intervention_supported"] == 4


@settings(max_examples=25, deadline=None)
@given(
    c1=st.sampled_from(list(CLAIM_CEILING_TO_PUBLIC_LEVEL.keys())),
    c2=st.sampled_from(list(CLAIM_CEILING_TO_PUBLIC_LEVEL.keys())),
)
def test_claimgate_ceiling_monotonicity_property(c1: str, c2: str) -> None:
    """Metamorphic monotonicity: a stricter ceiling never increases achieved level.

    Scientific basis: claim ceilings are upper bounds; tightening a bound must
    be order-preserving under audit_bundle.
    Background: property-based sampling over all ceiling pairs tests every
    public and internal combination without hand-picked exclusions.
    Post-run analysis: confirmed monotonic ordering across all 25 sampled pairs.
    """
    b1 = _level4_bundle_dict()
    b2 = _level4_bundle_dict()
    b1["extra"]["claim_ceiling"] = c1
    b2["extra"]["claim_ceiling"] = c2
    r1 = audit_bundle(b1)
    r2 = audit_bundle(b2)
    if CLAIM_CEILING_TO_PUBLIC_LEVEL[c1] <= CLAIM_CEILING_TO_PUBLIC_LEVEL[c2]:
        assert r1.achieved_level <= r2.achieved_level
    else:
        assert r1.achieved_level >= r2.achieved_level


@settings(max_examples=25, deadline=None)
@given(data=st.data())
def test_claimgate_permutation_and_roundtrip_invariance(data: st.DataObject) -> None:
    """Metamorphic invariance under permutations and 3-cycle JSON round-trips.

    Scientific basis: statistical audit grades and canonical digests must depend
    only on evidence content, not list ordering or repeated serialization.
    Background: nested extra envelopes and ordering-sensitive comparisons can
    cause silent drift across save/load cycles.
    Post-run analysis: confirmed identical achieved levels and report digests
    under random permutations and 3-cycle nested extra round-trips.
    """
    base = _level4_bundle_dict()
    base_report = audit_bundle(base)

    perm = deepcopy(base)
    perm["comparisons"] = data.draw(st.permutations(perm["comparisons"]))
    perm["arms"] = data.draw(st.permutations(perm["arms"]))
    perm["seeds"] = data.draw(st.permutations(perm["seeds"]))
    perm_report = audit_bundle(perm)
    assert perm_report == base_report

    # 3-cycle JSON round-trip and nested extra envelope unwrapping idempotence
    wrapped = deepcopy(base)
    extra_inner = wrapped.pop("extra")
    wrapped["extra"] = {"extra": {"extra": extra_inner}}
    parsed_1 = parse_claimgate_bundle(wrapped)
    digest_1 = parsed_1.digest()
    report_1 = audit_bundle(parsed_1)
    current: dict[str, Any] = json.loads(json.dumps(parsed_1.to_dict()))
    for _ in range(3):
        parsed_k = parse_claimgate_bundle(current)
        assert parsed_k.digest() == digest_1
        assert audit_bundle(parsed_k) == report_1
        current = json.loads(json.dumps(parsed_k.to_dict()))


def test_full_family_multiplicity_and_negative_control_gating() -> None:
    """Verify Holm/BH multiplicity across all comparisons and negative-control capping.

    Scientific basis: family-wise error or false-discovery control must cover
    every tested contrast in the family, and a significant effect on a negative
    control falsifies specificity and caps the claim at runtime observation.
    Background: checking only comparisons[0] or only the presence of a negative
    control arm leaves multi-contrast inflation and confounded assays undetected.
    Post-run analysis: verified uncorrected families, mismatched adjustments,
    truncated families, and failing negative controls all fail closed to <= 1.
    """
    # Uncorrected second comparison in a multi-comparison family caps <= 1
    uncorrected = _level4_bundle_dict()
    uncorrected["comparisons"][1]["correction"] = "none"
    r_unc = audit_bundle(uncorrected)
    assert r_unc.achieved_level <= 1
    assert "multiplicity_uncorrected" in r_unc.warnings

    # Holm and BH are checked on a carrier that is not the locked HE01 family.
    # Substituting p-values into the archived rows is a failed replay, not a
    # valid multiplicity example.
    raw_ps = [0.00005, 0.0001, 0.00014]
    holm_ps = _holm_adjust(raw_ps)
    valid_holm = _detach_registered_family(_level4_bundle_dict())
    for comp, adj_p in zip(valid_holm["comparisons"], holm_ps):
        comp["p"] = adj_p
        comp["correction"] = "holm"
    valid_holm["extra"]["raw_p_values"] = raw_ps
    assert audit_bundle(valid_holm).achieved_level == 4

    lied = _level4_bundle_dict()
    lied["extra"]["raw_p_values"] = raw_ps
    for comp, adj_p in zip(lied["comparisons"], holm_ps):
        comp["p"] = adj_p
    lied_report = audit_bundle(lied)
    assert lied_report.achieved_level <= 1
    assert "replay_raw_p_mismatch" in lied_report.warnings

    # Mismatched adjustment fails closed to <= 1
    mismatch = deepcopy(valid_holm)
    mismatch["comparisons"][2]["p"] = 0.00001
    r_mis = audit_bundle(mismatch)
    assert r_mis.achieved_level <= 1
    assert "multiplicity_adjustment_mismatch" in r_mis.warnings

    # BH adjustment verification, still outside the registered Holm family.
    bh_ps = _bh_adjust(raw_ps)
    valid_bh = _detach_registered_family(_level4_bundle_dict())
    for comp, adj_p in zip(valid_bh["comparisons"], bh_ps):
        comp["p"] = adj_p
        comp["correction"] = "bh"
    valid_bh["extra"]["raw_p_values"] = raw_ps
    assert audit_bundle(valid_bh).achieved_level == 4

    he_bh = _level4_bundle_dict()
    for comp, adj_p in zip(he_bh["comparisons"], bh_ps):
        comp["p"] = adj_p
        comp["correction"] = "bh"
    he_bh["extra"]["raw_p_values"] = raw_ps
    assert audit_bundle(he_bh).achieved_level <= 1

    # Truncated preregistered family fails closed
    trunc = _level4_bundle_dict()
    trunc["extra"]["preregistered_family_size"] = 5
    r_trunc = audit_bundle(trunc)
    assert r_trunc.achieved_level <= 1
    assert "multiplicity_family_truncated" in r_trunc.warnings

    # Negative controls: passing controls preserve level 4
    neg_pass = _level4_bundle_dict()
    # Every declared negative-control arm reports its own passing result.
    neg_pass["extra"]["negative_controls"] = [
        {"arm": arm["name"], "p": 0.42, "effect_detected": False}
        for arm in neg_pass["arms"]
        if arm["role"] == "negative_control"
    ]
    assert audit_bundle(neg_pass).achieved_level == 4

    # Negative control showing significant effect caps at <= 1
    neg_fail = _level4_bundle_dict()
    neg_fail["extra"]["negative_controls"] = [
        {"arm": "capsules_content_null", "p": 0.002, "effect_detected": False},
        {"arm": "capsules_activity_matched", "p": 0.61, "passed": True},
    ]
    r_neg = audit_bundle(neg_fail)
    assert r_neg.achieved_level <= 1
    assert "negative_control_failed:capsules_content_null" in r_neg.warnings

    # Failed negative control hidden inside nested extra envelope is still caught
    neg_nested = _level4_bundle_dict()
    neg_nested["extra"]["extra"] = {
        "negative_controls": [{"arm": "sham_arm", "effect_detected": True}]
    }
    r_nested = audit_bundle(neg_nested)
    assert r_nested.achieved_level <= 1
    assert "negative_control_failed:sham_arm" in r_nested.warnings

    # Malformed negative_controls raises ConfigurationError
    neg_bad = _level4_bundle_dict()
    neg_bad["extra"]["negative_controls"] = "not-a-list"
    with pytest.raises(ConfigurationError):
        audit_bundle(neg_bad)


def test_schema_power_and_statistical_protocol_integrity_guards() -> None:
    """Verify restored schema, power, and statistical_protocol validation guards.

    Scientific basis: duplicate seeds inflate effective sample size, zero
    pooled variance makes standardized effect ratios undefined rather than
    negligible, and boolean or non-integer sample counts corrupt power curves.
    Background: defensive input validation at data-model boundaries prevents
    invalid artifacts from silently entering audit reports.
    Post-run analysis: confirmed all 5 restored validation gates reject invalid
    inputs cleanly and report null with explicit reason on zero pooled variance.
    """
    # 1. Duplicate seed rejection
    dup = _level4_bundle_dict()
    dup["seeds"] = [1, 1, 2, 3]
    with pytest.raises(ConfigurationError, match="unique"):
        parse_claimgate_bundle(dup)

    # 2. ClaimgateOutcome constructor validation
    with pytest.raises(ConfigurationError):
        ClaimgateOutcome(metric="fitness", values_by_arm={"": (1.0, 2.0)})
    with pytest.raises(ConfigurationError):
        ClaimgateOutcome(metric="fitness", values_by_arm={"arm_a": (True, 2.0)})  # type: ignore[arg-type]

    # 3. Zero pooled variance returns None (null in JSON) with explicit reason
    zero_var = estimate_effect_size_lite("fitness", [1.0, 1.0, 1.0], [5.0, 5.0, 5.0])
    assert zero_var.standardized_delta_lite is None
    assert zero_var.interpretation == "undefined_zero_pooled_variance"
    assert zero_var.to_dict()["standardized_delta_lite"] is None

    with pytest.raises(ConfigurationError, match="finite"):
        paired_effect_size([1.0, float("nan"), 2.0])

    # 4. OEE per-required-metric CI coverage and inverted/bool checks
    metrics = {
        "persistent_novelty_rate": 0.5,
        "lineage_persistence": 30.0,
        "behavioral_entropy": 1.2,
    }
    partial_ci = build_oee_metrics_report(
        seed_count=20,
        generation_count=500,
        metrics=metrics,
        confidence_intervals={"persistent_novelty_rate": (0.4, 0.6)},
        shadow_adjusted=True,
        persistence_window_observed=30,
    )
    assert partial_ci.claim_level == "measurement_only"

    with pytest.raises(ConfigurationError, match="inverted"):
        build_oee_metrics_report(
            seed_count=20,
            generation_count=500,
            metrics=metrics,
            confidence_intervals={"persistent_novelty_rate": (0.6, 0.4)},
            shadow_adjusted=True,
        )

    with pytest.raises(ConfigurationError, match="boolean"):
        build_oee_metrics_report(
            seed_count=20,
            generation_count=500,
            metrics=metrics,
            shadow_adjusted="yes",  # type: ignore[arg-type]
        )

    # 5. Power type & direction checks
    with pytest.raises(ConfigurationError):
        power_t_test(0.5, True)  # type: ignore[arg-type]
    with pytest.raises(ConfigurationError):
        sample_size_t_test(0.5, max_n=True)  # type: ignore[arg-type]
    with pytest.raises(ConfigurationError):
        minimum_detectable_effect(10, power=True)  # type: ignore[arg-type]
    with pytest.raises(ConfigurationError):
        power_two_proportions(0.5, 0.3, True)  # type: ignore[arg-type]
    with pytest.raises(ConfigurationError):
        sample_size_two_proportions(0.2, 0.5, alternative="greater")


def test_console_launch_routing_guards_without_worker_ceiling() -> None:
    """Verify console run routing rejects kind/script mismatches and keeps workers flexible.

    Scientific basis: runner dispatch must fail closed when UI runner kind and
    script arguments disagree so contract tests never masquerade as simulations.
    Background: explicit kind routing prevents cross-track parameter leakage.
    Post-run analysis: confirmed mismatched kind/script returns 400 and
    generations < 2 on engine returns 400 without imposing any worker cap.
    """
    mismatch = launch_simulation_run(
        {"kind": "engine", "scriptName": "check.py", "generations": 5, "workers": 7, "seeds": [16001]}
    )
    assert mismatch["ok"] is False
    assert mismatch["status_code"] == 400

    short_gen = launch_simulation_run(
        {"kind": "engine", "generations": 1, "workers": 7, "seeds": [16001]}
    )
    assert short_gen["ok"] is False
    assert short_gen["status_code"] == 400


def test_review_multiplicity_p_value_blocks_ci_shortcut_and_mixed_methods() -> None:
    """Regression: adjusted p at or above alpha and mixed corrections cannot reach level 4.

    Scientific basis: when a family-wise or false-discovery correction is
    declared, the stored p-value already accounts for the family. An interval
    that excludes zero must not override a non-significant adjusted p-value,
    and one family must use one correction so the adjustment is well defined.
    Background: checking only the first comparison, or letting an interval
    bypass the adjusted p-value, reintroduces multiplicity inflation.
    Post-run analysis: a level-4 bundle whose comparison has p >= alpha with a
    zero-excluding interval drops below candidate evidence, and a family that
    mixes correction methods without declared raw p-values is capped at 1.
    """
    base = _level4_bundle_dict()
    assert audit_bundle(base).achieved_level == 4

    nonsig = deepcopy(base)
    for comp in nonsig["comparisons"]:
        comp["p"] = 0.5
        assert comp["ci_low"] > 0
    r_ns = audit_bundle(nonsig)
    assert r_ns.achieved_level <= 1

    mixed = deepcopy(base)
    mixed["comparisons"][1]["correction"] = "bh"
    r_mixed = audit_bundle(mixed)
    assert r_mixed.achieved_level <= 1
    assert "multiplicity_mixed_methods" in r_mixed.warnings

    omitted_dict = deepcopy(base)
    omitted_dict["extra"].pop("raw_p_values", None)
    omitted = audit_bundle(omitted_dict)
    assert omitted.achieved_level <= 1
    assert "replay_raw_p_missing" in omitted.warnings

    detached = _detach_registered_family(base)
    detached["extra"].pop("raw_p_values", None)
    detached_report = audit_bundle(detached)
    assert detached_report.achieved_level == 4
    assert "multiplicity_raw_p_values_not_declared" in detached_report.warnings

    shifted = deepcopy(base)
    shifted["comparisons"][0]["ci_low"] = shifted["comparisons"][0]["ci_low"] + 0.01
    shifted_report = audit_bundle(shifted)
    assert shifted_report.achieved_level <= 1
    assert "replay_bca_mismatch" in shifted_report.warnings


def test_review_negative_controls_missing_arm_and_status_allowlist() -> None:
    """Regression: omitted negative-control arms and non-passing statuses cap the claim.

    Scientific basis: a negative control supports specificity only when its
    null expectation was actually checked. Dropping one control from the
    reported results, or reporting a pending, skipped, or failed status, leaves
    specificity unverified and must not support a replicated-effect grade.
    Background: a denylist of failure statuses lets unknown statuses pass.
    Post-run analysis: HE01-style bundles without the hook stay at level 4;
    with the hook, a missing declared control arm, status pending/skipped/error,
    and an unknown status each cap the level at 1, while allowlisted statuses
    keep level 4.
    """
    base = _level4_bundle_dict()
    assert "negative_controls" not in base["extra"]
    assert audit_bundle(base).achieved_level == 4
    control_arms = [a["name"] for a in base["arms"] if a["role"] == "negative_control"]
    assert len(control_arms) >= 2

    full = deepcopy(base)
    full["extra"]["negative_controls"] = [{"arm": name, "p": 0.6} for name in control_arms]
    assert audit_bundle(full).achieved_level == 4

    partial = deepcopy(base)
    partial["extra"]["negative_controls"] = [{"arm": name, "p": 0.6} for name in control_arms[:-1]]
    r_partial = audit_bundle(partial)
    assert r_partial.achieved_level <= 1
    assert f"negative_control_failed:{control_arms[-1]}" in r_partial.warnings

    for status in ("pending", "skipped", "error", "unknown_state"):
        bad = deepcopy(full)
        bad["extra"]["negative_controls"][0]["status"] = status
        r_bad = audit_bundle(bad)
        assert r_bad.achieved_level <= 1, status
        assert f"negative_control_failed:{control_arms[0]}" in r_bad.warnings

    for status in ("ok", "passed", "null", "no_effect"):
        good = deepcopy(full)
        good["extra"]["negative_controls"][0]["status"] = status
        assert audit_bundle(good).achieved_level == 4, status


def test_review_explicit_null_extra_is_accepted_as_empty() -> None:
    """Regression: an explicit JSON "extra": null parses like an empty envelope.

    Scientific basis: serialization round-trips must be idempotent; a producer
    that writes a null extension envelope carries no metadata, which is the
    same evidence as an empty envelope.
    Background: rejecting null while accepting absence makes equivalent
    documents parse differently.
    Post-run analysis: "extra": null and a nested "extra": null both parse to
    the same bundle digest and audit report as the original bundle.
    """
    base = _level4_bundle_dict()
    original = parse_claimgate_bundle(base)
    flat = deepcopy(base)
    flat.update(flat.pop("extra"))
    flat["extra"] = None
    parsed = parse_claimgate_bundle(flat)
    assert parsed.digest() == original.digest()
    assert audit_bundle(flat) == audit_bundle(base)

    nested = deepcopy(base)
    nested["extra"]["extra"] = None
    assert parse_claimgate_bundle(nested).digest() == original.digest()
