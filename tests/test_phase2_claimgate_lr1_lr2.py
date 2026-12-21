"""Phase 2 ClaimGate L-R1 and L-R2 strict v2 enforcement and property tests.

Scientific basis:
- Family-wise error and false-discovery multiplicity adjustments are verifiable
  only when the full family of unadjusted p-values is preserved alongside the
  adjusted p-values. Requiring raw p-values on new schema v2 bundles prevents
  unverifiable post-hoc p-value claims while retaining backward compatibility
  for archived v1 bundles.
- Negative controls establish experimental specificity only when every declared
  negative-control arm is evaluated and confirmed null against its reference.
  Requiring complete arm coverage on schema v2 bundles closes selective
  reporting and omitted-control loopholes while preserving archived v1 anchors.
- Metamorphic and property-based checks verify monotonicity under tightening
  constraints, invariance under order permutations, and exact serialization
  round-trips across randomized parameter families.

Post-run analysis: a passing suite confirms strict schema v2 raw-p-value and
negative-control completeness enforcement alongside v1 compatibility and
metamorphic invariance; any failure indicates a ClaimGate audit or schema
validation regression.
"""

from __future__ import annotations

from copy import deepcopy
from pathlib import Path
from typing import Any

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from codontrace.claimgate.adapters.codontrace import bundle_from_hard_experiment_01
from codontrace.claimgate.adapters.codontrace_he02 import bundle_from_hard_experiment_02
from codontrace.claimgate.auditor import (
    _adjust_family,
    audit_bundle,
)
from codontrace.claimgate.schema import (
    SCHEMA_VERSION,
    SCHEMA_VERSION_V2,
    parse_claimgate_bundle,
)
from codontrace.errors import ConfigurationError

HE01_V6 = Path("docs/hard_experiment_01/results_v6.json")
HE01_V7 = Path("docs/hard_experiment_01/results_v7.json")


def _v2_level4_bundle_dict() -> dict[str, Any]:
    """Construct a valid claimgate_bundle_v2 fixture that achieves level 4."""
    payload = bundle_from_hard_experiment_01(HE01_V7).to_dict()
    payload["schema"] = SCHEMA_VERSION_V2
    extra = dict(payload.get("extra") or {})
    neg_arms = [
        str(arm["name"])
        for arm in payload["arms"]
        if isinstance(arm, dict) and arm.get("role") == "negative_control"
    ]
    extra["negative_controls"] = [
        {"arm": name, "status": "ok", "p": 0.65, "effect_detected": False}
        for name in neg_arms
    ]
    payload["extra"] = extra
    return payload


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
    """A level-4 carrier that is not selected by HE01 or HE02 paired replay."""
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


def test_anchors_preserve_grades_and_adapters_populate_raw_p_values() -> None:
    """Adapters emit raw_p_values and archived v1 anchors stay invariant.

    Scientific basis: archived study records carry raw and adjusted p-values in
    their paired contrast tables. Propagating raw_p_values into the bundle
    allows exact family-wise recomputation without altering archived grades.
    """
    b_v6 = bundle_from_hard_experiment_01(HE01_V6)
    b_v7 = bundle_from_hard_experiment_01(HE01_V7)
    b_he02 = bundle_from_hard_experiment_02()

    for bundle in (b_v6, b_v7, b_he02):
        assert bundle.schema == SCHEMA_VERSION
        assert bundle.extra is not None
        raw_ps = bundle.extra.get("raw_p_values")
        assert isinstance(raw_ps, list)
        assert len(raw_ps) == len(bundle.comparisons)

    rep_v6 = audit_bundle(b_v6)
    rep_v7 = audit_bundle(b_v7)
    rep_he02 = audit_bundle(b_he02)

    assert rep_v6.achieved_level == 4
    assert rep_v7.achieved_level == 4
    assert rep_he02.achieved_level == 1
    assert "multiplicity_raw_p_values_not_declared" not in rep_v6.warnings
    assert "multiplicity_raw_p_values_not_declared" not in rep_v7.warnings
    assert "multiplicity_raw_p_values_not_declared" not in rep_he02.warnings


def test_schema_v2_round_trip_and_unknown_schema_rejected() -> None:
    """Schema v2 round-trips deterministically; unknown schema versions fail closed.

    Scientific basis: evidence bundles must serialize and parse idempotently so
    identical evidence always maps to identical digests and audit grades, while
    unrecognized schema tags fail closed to prevent silent rule bypass.
    """
    raw = _v2_level4_bundle_dict()
    parsed = parse_claimgate_bundle(raw)
    assert parsed.schema == SCHEMA_VERSION_V2
    rep_direct = audit_bundle(raw)
    rep_roundtrip = audit_bundle(parse_claimgate_bundle(parsed.to_dict()))
    assert rep_direct.achieved_level == 4
    assert rep_roundtrip == rep_direct
    assert parsed.digest() == parse_claimgate_bundle(parsed.to_dict()).digest()

    bad = deepcopy(raw)
    bad["schema"] = "claimgate_bundle_v99"
    with pytest.raises(ConfigurationError):
        parse_claimgate_bundle(bad)


def test_lr1_v2_requires_raw_p_values_when_family_ge_2() -> None:
    """Schema v2 caps level <= 1 when raw_p_values is missing for m >= 2.

    Scientific basis: when two or more contrasts form a statistical family,
    verifying family-wise or false-discovery control requires the raw p-value
    vector. Omitting it on a v2 bundle prevents verification and caps the grade.
    """
    base = _v2_level4_bundle_dict()
    assert audit_bundle(base).achieved_level == 4

    missing_raw = deepcopy(base)
    missing_raw["extra"].pop("raw_p_values", None)
    rep = audit_bundle(missing_raw)
    assert rep.achieved_level <= 1
    assert "multiplicity_raw_p_values_required" in rep.warnings
    assert "multiplicity_raw_p_values" in rep.missing_for_next

    # A registered HE family without its raw p-values cannot be replayed.
    legacy = deepcopy(missing_raw)
    legacy["schema"] = SCHEMA_VERSION
    rep_legacy = audit_bundle(legacy)
    assert rep_legacy.achieved_level <= 1
    assert "replay_raw_p_missing" in rep_legacy.warnings

    # Bundles outside the registered families keep the v1 warning-only rule.
    detached = _detach_registered_family(legacy)
    rep_detached = audit_bundle(detached)
    assert rep_detached.achieved_level == 4
    assert "multiplicity_raw_p_values_not_declared" in rep_detached.warnings


def test_lr2_v2_requires_complete_negative_control_coverage() -> None:
    """Schema v2 caps level <= 1 when negative_controls is absent, partial, or failing.

    Scientific basis: specificity of a treatment effect requires verifying that
    every declared negative-control arm exhibits no target effect. Missing the
    control report, omitting any control arm, reporting a non-passing status,
    or observing a significant control p-value must prevent replicated grades.
    """
    base = _v2_level4_bundle_dict()
    neg_arms = [
        str(arm["name"])
        for arm in base["arms"]
        if arm["role"] == "negative_control"
    ]
    assert len(neg_arms) >= 2
    assert audit_bundle(base).achieved_level == 4

    # Completely absent negative_controls key on v2.
    absent = deepcopy(base)
    absent["extra"].pop("negative_controls", None)
    rep_absent = audit_bundle(absent)
    assert rep_absent.achieved_level <= 1
    assert "negative_control_passed" in rep_absent.missing_for_next
    for arm_name in neg_arms:
        assert f"negative_control_missing:{arm_name}" in rep_absent.warnings

    # Legacy v1 without negative_controls preserves archived level 4.
    legacy_absent = deepcopy(absent)
    legacy_absent["schema"] = SCHEMA_VERSION
    assert audit_bundle(legacy_absent).achieved_level == 4

    # Partial coverage (missing 1 of k arms) on v2.
    partial = deepcopy(base)
    partial["extra"]["negative_controls"] = partial["extra"]["negative_controls"][:-1]
    rep_partial = audit_bundle(partial)
    assert rep_partial.achieved_level <= 1
    assert f"negative_control_failed:{neg_arms[-1]}" in rep_partial.warnings

    # Non-allowlisted status on v2.
    bad_status = deepcopy(base)
    bad_status["extra"]["negative_controls"][0]["status"] = "pending"
    rep_status = audit_bundle(bad_status)
    assert rep_status.achieved_level <= 1
    assert f"negative_control_failed:{neg_arms[0]}" in rep_status.warnings

    # Significant negative-control p-value on v2.
    bad_p = deepcopy(base)
    bad_p["extra"]["negative_controls"][0]["p"] = 0.01
    rep_p = audit_bundle(bad_p)
    assert rep_p.achieved_level <= 1
    assert f"negative_control_failed:{neg_arms[0]}" in rep_p.warnings


@settings(max_examples=40, deadline=None)
@given(
    method=st.sampled_from(["holm", "bh", "bonferroni"]),
    raw_ps=st.lists(
        st.floats(min_value=1e-6, max_value=0.005, allow_nan=False, allow_infinity=False),
        min_size=2,
        max_size=5,
    ),
    perturb_idx=st.integers(min_value=0, max_value=4),
)
def test_property_lr1_v2_multiplicity_recomputation_and_monotonicity(
    method: str,
    raw_ps: list[float],
    perturb_idx: int,
) -> None:
    """Property: exact v2 multiplicity recomputation passes; omission or mismatch caps <= 1.

    Scientific basis: across arbitrary family sizes and supported multiplicity
    methods, exact adjusted p-values derived from the raw family preserve
    eligibility, whereas removing raw p-values or perturbing any adjusted
    p-value beyond numerical tolerance monotonically lowers the grade to <= 1.
    """
    base = _detach_registered_family(_v2_level4_bundle_dict())
    template = dict(base["comparisons"][0])
    adjusted = _adjust_family(method, raw_ps)
    comps: list[dict[str, Any]] = []
    for adj_p in adjusted:
        comp = dict(template)
        comp["p"] = adj_p
        comp["correction"] = method
        comps.append(comp)
    base["comparisons"] = comps
    base["extra"]["raw_p_values"] = list(raw_ps)

    rep_valid = audit_bundle(base)
    assert rep_valid.achieved_level == 4

    # Monotonicity under omitting raw_p_values on v2.
    omitted = deepcopy(base)
    omitted["extra"].pop("raw_p_values", None)
    rep_omitted = audit_bundle(omitted)
    assert rep_omitted.achieved_level <= rep_valid.achieved_level
    assert rep_omitted.achieved_level <= 1
    assert "multiplicity_raw_p_values_required" in rep_omitted.warnings

    # Monotonicity under adjusted-p mismatch on v2.
    mismatched = deepcopy(base)
    idx = perturb_idx % len(raw_ps)
    orig = float(mismatched["comparisons"][idx]["p"])
    mismatched["comparisons"][idx]["p"] = min(1.0, orig + 0.01) if orig < 0.9 else max(0.0, orig - 0.01)
    rep_mismatch = audit_bundle(mismatched)
    assert rep_mismatch.achieved_level <= rep_valid.achieved_level
    assert rep_mismatch.achieved_level <= 1
    assert "multiplicity_adjustment_mismatch" in rep_mismatch.warnings


@settings(max_examples=40, deadline=None)
@given(
    pass_ps=st.lists(
        st.floats(min_value=0.051, max_value=1.0, allow_nan=False, allow_infinity=False),
        min_size=3,
        max_size=3,
    ),
    fail_idx=st.integers(min_value=0, max_value=2),
    fail_p=st.floats(min_value=0.0, max_value=0.049, allow_nan=False, allow_infinity=False),
    drop_mask=st.integers(min_value=1, max_value=7),
)
def test_property_lr2_v2_negative_control_monotonicity_and_permutation(
    pass_ps: list[float],
    fail_idx: int,
    fail_p: float,
    drop_mask: int,
) -> None:
    """Property: complete passing controls hold level 4; any omission or failure caps <= 1.

    Scientific basis: audit outcomes must be invariant to arm and record
    ordering, and monotonically non-increasing whenever any negative control
    is omitted or exhibits a statistically significant effect.
    """
    base = _v2_level4_bundle_dict()
    neg_arms = [
        str(arm["name"])
        for arm in base["arms"]
        if arm["role"] == "negative_control"
    ]
    assert len(neg_arms) == 3

    base["extra"]["negative_controls"] = [
        {"arm": name, "status": "null", "p": p_val, "effect_detected": False}
        for name, p_val in zip(neg_arms, pass_ps, strict=True)
    ]
    rep_full = audit_bundle(base)
    assert rep_full.achieved_level == 4

    # Permutation invariance over arms, comparisons + raw_p_values, and negative_controls.
    permuted = deepcopy(base)
    permuted["arms"] = list(reversed(permuted["arms"]))
    permuted["comparisons"] = list(reversed(permuted["comparisons"]))
    permuted["extra"]["raw_p_values"] = list(reversed(permuted["extra"]["raw_p_values"]))
    permuted["extra"]["negative_controls"] = list(
        reversed(permuted["extra"]["negative_controls"])
    )
    rep_perm = audit_bundle(permuted)
    assert rep_perm == rep_full

    # Flipping any single negative control to p < alpha caps <= 1.
    failed = deepcopy(base)
    failed["extra"]["negative_controls"][fail_idx]["p"] = fail_p
    rep_failed = audit_bundle(failed)
    assert rep_failed.achieved_level <= rep_full.achieved_level
    assert rep_failed.achieved_level <= 1
    assert f"negative_control_failed:{neg_arms[fail_idx]}" in rep_failed.warnings

    # Dropping any non-empty subset of negative controls caps <= 1 (or removes key -> missing).
    kept = [
        entry
        for bit, entry in enumerate(base["extra"]["negative_controls"])
        if not (drop_mask & (1 << bit))
    ]
    dropped = deepcopy(base)
    if kept:
        dropped["extra"]["negative_controls"] = kept
    else:
        dropped["extra"].pop("negative_controls", None)
    rep_dropped = audit_bundle(dropped)
    assert rep_dropped.achieved_level <= rep_full.achieved_level
    assert rep_dropped.achieved_level <= 1
