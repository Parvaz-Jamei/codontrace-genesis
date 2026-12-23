"""Standalone ClaimGate auditor: CLAIMS.md §5 + §8, never loosened."""

from __future__ import annotations

import json
from pathlib import Path

from codontrace.claimgate import audit_bundle, parse_claimgate_bundle, public_level_name
from codontrace.genesis.claim_gate import (
    ClaimRequest,
    ScientificClaimGate,
    evaluate_strong_claim_ladder,
    public_level_for_internal,
)

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "claimgate"


def _load(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def test_public_ladder_names_match_claims_section_5() -> None:
    assert public_level_name(0) == "software_capability"
    assert public_level_name(1) == "runtime_observation"
    assert public_level_name(2) == "candidate_evidence"
    assert public_level_name(3) == "mechanism_support"
    assert public_level_name(4) == "replicated_effect"
    assert public_level_name(5) == "publication_grade"


def test_internal_nine_rungs_map_to_public_levels() -> None:
    assert public_level_for_internal("metadata_only") == 0
    assert public_level_for_internal("instrumented_runtime") == 1
    assert public_level_for_internal("pilot_supported") == 1
    assert public_level_for_internal("control_supported") == 2
    assert public_level_for_internal("ablation_supported") == 3
    assert public_level_for_internal("multi_seed_supported") == 4
    assert public_level_for_internal("heldout_supported") == 4
    assert public_level_for_internal("intervention_supported") == 3
    assert public_level_for_internal("claim_ready_research_alpha") == 5


def test_strong_claim_ladder_exposes_public_level_without_changing_digest() -> None:
    first = evaluate_strong_claim_ladder(
        "digital_evolution_claim",
        {"schema_version": True, "artifact_digest": True, "runtime_records": True},
    )
    second = evaluate_strong_claim_ladder(
        "digital_evolution_claim",
        {"runtime_records": True, "artifact_digest": True, "schema_version": True},
    )
    assert first.achieved_level == "instrumented_runtime"
    assert first.public_level == 1
    assert first.digest == second.digest
    assert "public_level" not in first.to_dict()


def test_software_only_bundle_stays_at_public_level_0() -> None:
    report = audit_bundle(_load("level0_software_only.json"))
    assert report.achieved_level == 0
    assert report.public_name == "software_capability"
    assert "seed_list" in report.missing_for_next
    assert report.digest == audit_bundle(_load("level0_software_only.json")).digest


def test_synthetic_difference_reaches_candidate_evidence_not_publication() -> None:
    report = audit_bundle(_load("level2_difference.json"))
    assert report.achieved_level == 2
    assert report.public_name == "candidate_evidence"
    assert "replay_audit" in report.missing_for_next
    assert "negative_control" in report.missing_for_next


def test_zero_effect_with_distinct_arm_values_is_not_assay_invalid() -> None:
    payload = _load("level2_difference.json")
    payload["comparisons"][0]["effect_size"] = 0.0
    payload["comparisons"][0]["ci_low"] = 0.0
    payload["comparisons"][0]["ci_high"] = 0.0
    payload["comparisons"][0]["p"] = 1.0
    report = audit_bundle(payload)
    assert report.achieved_level == 1
    assert report.public_name == "runtime_observation"
    assert "consistent_measured_difference" in report.missing_for_next
    assert "no_consistent_measured_difference" in report.warnings
    assert "assay_invalid_manipulation_not_realized" not in report.warnings
    assert "interpretable_null_is_valid_not_mechanism_support" not in report.warnings


def test_identical_outcomes_alone_do_not_diagnose_manipulation_failure() -> None:
    payload = _load("level2_difference.json")
    payload["outcomes"][0]["values_by_arm"] = {
        "on": [0.164375, 0.164375, 0.164375],
        "off": [0.164375, 0.164375, 0.164375],
    }
    payload["comparisons"][0]["effect_size"] = 0.0
    payload["comparisons"][0]["ci_low"] = 0.0
    payload["comparisons"][0]["ci_high"] = 0.0
    payload["comparisons"][0]["p"] = 1.0
    report = audit_bundle(payload)
    assert report.achieved_level == 1
    assert report.public_name == "runtime_observation"
    assert "consistent_measured_difference" in report.missing_for_next
    assert "assay_invalid_manipulation_not_realized" not in report.warnings
    assert "interpretable_null_is_valid_not_mechanism_support" not in report.warnings
    assert "no_consistent_measured_difference" in report.warnings


def test_level_4_requires_ci_and_at_least_16_seeds() -> None:
    payload = _load("level2_difference.json")
    payload["arms"].append({"name": "off_gate", "role": "mechanism_ablation", "n": 3})
    payload["arms"].append({"name": "shuffled", "role": "negative_control", "n": 3})
    payload["replay"] = {
        "verified": True,
        "digests": ["dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd"],
    }
    report = audit_bundle(payload)
    assert report.achieved_level == 3
    assert "seed_count_ge_16" in report.missing_for_next
    payload["seeds"] = list(range(16))
    payload["arms"][0]["n"] = 16
    # One recorded outcome per declared seed, so the level reflects the
    # seed count rather than an incomplete replicate set.
    base_rows = {k: list(v) for k, v in payload["outcomes"][0]["values_by_arm"].items()}
    payload["outcomes"][0]["values_by_arm"] = {
        k: [v[i % len(v)] for i in range(16)] for k, v in base_rows.items()
    }
    report = audit_bundle(payload)
    assert report.achieved_level == 4
    assert "archived_artifact_or_doi" in report.missing_for_next
    payload["doi"] = "10.5281/zenodo.20337435"
    report = audit_bundle(payload)
    assert report.achieved_level == 4
    payload["doi"] = "10.5281/zenodo.99999999"
    report = audit_bundle(payload)
    assert report.achieved_level == 5


def test_forbidden_aliases_stay_blocked_and_do_not_promote() -> None:
    gate = ScientificClaimGate()
    for label in (
        "collective_intelligence",
        "agi",
        "tokyo_type1_passed",
        "avida_replacement",
        "open_ended_intelligence",
    ):
        assert gate.decide(ClaimRequest(label, {})).allowed is False
    payload = _load("level2_difference.json")
    payload["tokyo_type1_passed"] = True
    report = audit_bundle(payload)
    assert report.achieved_level == 1
    assert any(item.startswith("forbidden_alias_present_no_promotion") for item in report.warnings)
    assert "metrics_do_not_auto_grant_oee_or_tokyo_type1" in report.warnings


def test_parse_roundtrip_is_deterministic() -> None:
    raw = _load("level2_difference.json")
    bundle = parse_claimgate_bundle(raw)
    again = parse_claimgate_bundle(bundle.to_dict())
    assert bundle.digest() == again.digest()
    assert audit_bundle(bundle).digest == audit_bundle(again).digest


def _synthetic_paired_bundle(
    *,
    n: int,
    test: str,
    p: float,
    raw_p_values: list[float] | None = None,
    second_comparison: bool = False,
) -> dict[str, object]:
    from hashlib import sha256
    from statistics import mean, stdev

    treat = [10.0 + 0.1 * i for i in range(n)]
    ctrl = [5.0 + 0.02 * i for i in range(n)]
    abl = [6.0 + 0.03 * i for i in range(n)]
    deltas = [a - b for a, b in zip(treat, abl, strict=True)]
    dz = mean(deltas) / stdev(deltas)
    comparisons: list[dict[str, object]] = [
        {
            "a": "treat",
            "b": "abl",
            "effect_size": dz,
            "ci_low": min(deltas),
            "ci_high": max(deltas),
            "p": p,
            "test": test,
            "correction": "holm",
        }
    ]
    if second_comparison:
        deltas2 = [a - b for a, b in zip(treat, ctrl, strict=True)]
        dz2 = mean(deltas2) / stdev(deltas2)
        comparisons.append(
            {
                "a": "treat",
                "b": "ctrl",
                "effect_size": dz2,
                "ci_low": min(deltas2),
                "ci_high": max(deltas2),
                "p": p,
                "test": test,
                "correction": "holm",
            }
        )
    extra: dict[str, object] = {}
    if raw_p_values is not None:
        extra["raw_p_values"] = raw_p_values
    return {
        "schema": "claimgate_bundle_v1",
        "software": {"name": "codontrace-test", "version": "0.1.0", "commit": "abc1234"},
        "seeds": list(range(1, n + 1)),
        "config_digest": sha256(b"cfg").hexdigest(),
        "arms": [
            {"name": "treat", "role": "treatment", "n": n},
            {"name": "abl", "role": "channel_off", "n": n},
            {"name": "ctrl", "role": "negative_control", "n": n},
        ],
        "outcomes": [
            {
                "metric": "score",
                "values_by_arm": {"treat": treat, "abl": abl, "ctrl": ctrl},
            }
        ],
        "comparisons": comparisons,
        "replay": {"verified": True, "digests": [sha256(b"replay").hexdigest()]},
        "artifacts": [{"path": "results.json", "sha256": sha256(b"artifact").hexdigest()}],
        "limitations": ["Synthetic regression bundle."],
        "extra": extra,
    }


def test_paired_t_approx_and_unrecognized_labels_are_capped_and_flagged() -> None:
    small_approx = audit_bundle(_synthetic_paired_bundle(n=5, test="paired_t_approx", p=0.01))
    assert small_approx.achieved_level == 1
    assert "approximate_or_unverified_test_label" in small_approx.warnings
    assert small_approx.missing_for_next == ("consistent_paired_evidence",)

    large_approx = audit_bundle(_synthetic_paired_bundle(n=30, test="paired_t_approx", p=0.001))
    assert large_approx.achieved_level == 1
    assert "approximate_or_unverified_test_label" in large_approx.warnings

    small_unrec = audit_bundle(_synthetic_paired_bundle(n=5, test="paired_custom_unverified", p=0.01))
    assert small_unrec.achieved_level == 1
    assert "approximate_or_unverified_test_label" in small_unrec.warnings

    large_unrec = audit_bundle(_synthetic_paired_bundle(n=30, test="paired_custom_unverified", p=0.001))
    assert large_unrec.achieved_level == 4
    assert "approximate_or_unverified_test_label" in large_unrec.warnings


def test_exact_sign_flip_floor_rejects_impossible_small_n_p_values() -> None:
    # For n=5, two-sided exact sign-flip floor is 2 / 2**5 = 0.0625.
    impossible_single = audit_bundle(
        _synthetic_paired_bundle(n=5, test="paired_sign_flip_bca", p=0.01)
    )
    assert impossible_single.achieved_level == 1
    assert "p_below_exact_sign_flip_floor" in impossible_single.warnings

    impossible_family = audit_bundle(
        _synthetic_paired_bundle(
            n=5,
            test="sign_flip",
            p=0.02,
            raw_p_values=[0.01, 0.02],
            second_comparison=True,
        )
    )
    assert impossible_family.achieved_level == 1
    assert "p_below_exact_sign_flip_floor" in impossible_family.warnings

    # Exact boundary p = 2 / 2**5 = 0.0625 is feasible (not flagged as below floor).
    exact_floor = audit_bundle(
        _synthetic_paired_bundle(n=5, test="paired_sign_flip_bca", p=0.0625)
    )
    assert "p_below_exact_sign_flip_floor" not in exact_floor.warnings

    # Valid n=30 paired_sign_flip_bca bundle still achieves Grade 4.
    valid_30 = audit_bundle(
        _synthetic_paired_bundle(n=30, test="paired_sign_flip_bca", p=0.001)
    )
    assert valid_30.achieved_level == 4
    assert "approximate_or_unverified_test_label" not in valid_30.warnings
    assert "p_below_exact_sign_flip_floor" not in valid_30.warnings
