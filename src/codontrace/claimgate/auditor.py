"""Simulator-agnostic ClaimGate auditor.

Rules are CLAIMS.md §5 + §8. Forbidden aliases are never loosened.
Measurement neighbors (MODES, the Tokyo Type 1 procedure, ASME V&V 40)
do not grant a claim pass. Manipulation failure requires
independent evidence. Equal outcomes alone do not establish it.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from statistics import mean, stdev
from typing import Any

from codontrace._types import JsonValue
from codontrace.claimgate.ladder import (
    PUBLIC_CLAIM_LEVEL_NAMES,
    public_level_name,
    require_public_level,
)
from codontrace.claimgate.paired_replay import replay_family
from codontrace.claimgate.power import minimum_detectable_effect, power_t_test
from codontrace.claimgate.schema import (
    SCHEMA_VERSION_V2,
    SOFTWARE_PACKAGE_DOI,
    ClaimgateBundle,
    ClaimgateComparison,
    parse_claimgate_bundle,
)
from codontrace.errors import ConfigurationError
from codontrace.genesis.canonical import canonical_digest, is_real_evidence_digest
from codontrace.genesis.claim_gate import (
    ClaimRequest,
    ScientificClaimGate,
    default_claim_gate_policy,
    normalize_claim_label,
)
from codontrace.genesis.statistical_protocol import validate_statistical_claim_inputs

ALPHA = 0.05
LEVEL4_MIN_SEEDS = 16

# Monotone upper-bound ceiling cap for `extra["claim_ceiling"]` (NOT the label-
# only correspondence table in `codontrace.genesis.claim_gate.INTERNAL_TO_PUBLIC_LEVEL`).
# See `docs/CLAIM_LADDER_MAP.md`. Public names map to 0–5; internal rung names
# map non-decreasingly along the internal order (0, 1, 1, 2, 3, 4, 4, 4, 5) so
# `intervention_supported` permits bundles with n >= 16 and a valid CI (e.g.
# HE01 `results_v7.json`) to retain Grade 4, whereas `INTERNAL_TO_PUBLIC_LEVEL`
# maps the label alone to public level 3 (mechanism support).
CLAIM_CEILING_TO_PUBLIC_LEVEL: dict[str, int] = {
    "software_capability": 0,
    "runtime_observation": 1,
    "candidate_evidence": 2,
    "mechanism_support": 3,
    "replicated_effect": 4,
    "publication_grade": 5,
    "metadata_only": 0,
    "instrumented_runtime": 1,
    "pilot_supported": 1,
    "control_supported": 2,
    "ablation_supported": 3,
    "multi_seed_supported": 4,
    "heldout_supported": 4,
    "intervention_supported": 4,
    "claim_ready_research_alpha": 5,
}
NEGATIVE_CONTROL_PASS_STATUSES: frozenset[str] = frozenset(
    {"ok", "pass", "passed", "null", "no_effect", "equivalent"}
)


SUPPORTED_MULTIPLICITY_CORRECTIONS: frozenset[str] = frozenset(
    {
        "holm",
        "holm_bonferroni",
        "bh",
        "benjamini_hochberg",
        "fdr_bh",
        "bonferroni",
    }
)
_SUPPORTED_PAIRED_TESTS: frozenset[str] = frozenset(
    {"paired", "paired_t", "paired_t_test", "sign_flip", "paired_sign_flip_bca"}
)
_EXACT_SIGN_FLIP_TESTS: frozenset[str] = frozenset({"sign_flip", "paired_sign_flip_bca"})
_SIGN_FLIP_FLOOR_MAX_N = 20


def _holm_adjust(raw_p_values: Sequence[float]) -> list[float]:
    """Holm step-down adjusted p-values for a family of m tests."""
    m = len(raw_p_values)
    order = sorted(range(m), key=lambda idx: raw_p_values[idx])
    adjusted = [0.0] * m
    running_max = 0.0
    for rank, idx in enumerate(order):
        scaled = min(1.0, (m - rank) * raw_p_values[idx])
        running_max = max(running_max, scaled)
        adjusted[idx] = running_max
    return adjusted


def _bh_adjust(raw_p_values: Sequence[float]) -> list[float]:
    """Step-up false-discovery-rate adjusted p-values for a family of m tests."""
    m = len(raw_p_values)
    order = sorted(range(m), key=lambda idx: raw_p_values[idx])
    adjusted = [0.0] * m
    running_min = 1.0
    for rev_pos in range(m - 1, -1, -1):
        idx = order[rev_pos]
        rank = rev_pos + 1
        scaled = min(1.0, (m / rank) * raw_p_values[idx])
        running_min = min(running_min, scaled)
        adjusted[idx] = running_min
    return adjusted


def _bonferroni_adjust(raw_p_values: Sequence[float]) -> list[float]:
    m = len(raw_p_values)
    return [min(1.0, m * p) for p in raw_p_values]


def _adjust_family(method: str, raw_p_values: Sequence[float]) -> list[float]:
    key = method.strip().lower()
    if key in {"holm", "holm_bonferroni"}:
        return _holm_adjust(raw_p_values)
    if key in {"bh", "benjamini_hochberg", "fdr_bh"}:
        return _bh_adjust(raw_p_values)
    if key == "bonferroni":
        return _bonferroni_adjust(raw_p_values)
    raise ConfigurationError(f"unsupported multiplicity correction: {method!r}")


def _negative_control_failures(
    extra: Mapping[str, Any], bundle: ClaimgateBundle | None = None
) -> list[str]:
    """Return failed negative-control arm names; raise ConfigurationError if malformed."""
    raw = extra.get("negative_controls")
    if raw is None:
        return []
    entries: list[tuple[str, Mapping[str, Any]]] = []
    if isinstance(raw, Mapping):
        if not raw:
            raise ConfigurationError("negative_controls mapping must not be empty.")
        for arm_name, item in raw.items():
            if not isinstance(arm_name, str) or not arm_name.strip():
                raise ConfigurationError("negative_controls arm key must be a non-empty string.")
            if not isinstance(item, Mapping):
                raise ConfigurationError(f"negative_controls[{arm_name}] must be a mapping.")
            entries.append((arm_name.strip(), item))
    elif isinstance(raw, Sequence) and not isinstance(raw, (str, bytes)):
        if not raw:
            raise ConfigurationError("negative_controls list must not be empty.")
        for idx, item in enumerate(raw):
            if not isinstance(item, Mapping):
                raise ConfigurationError(f"negative_controls[{idx}] must be a mapping.")
            arm_raw = item.get("arm") or item.get("name")
            if not isinstance(arm_raw, str) or not arm_raw.strip():
                raise ConfigurationError(f"negative_controls[{idx}] requires a non-empty arm name.")
            entries.append((arm_raw.strip(), item))
    else:
        raise ConfigurationError("negative_controls must be a non-empty list or mapping.")

    failed: list[str] = []
    for arm_name, item in entries:
        alpha_raw = item.get("alpha", ALPHA)
        if isinstance(alpha_raw, bool) or not isinstance(alpha_raw, (int, float)) or not math.isfinite(float(alpha_raw)) or not 0.0 < float(alpha_raw) < 1.0:
            raise ConfigurationError(f"negative_controls[{arm_name}].alpha must be in (0, 1).")
        ctrl_alpha = float(alpha_raw)

        control_failed = False
        has_result = False

        if "effect_detected" in item:
            has_result = True
            if type(item["effect_detected"]) is not bool:
                raise ConfigurationError(f"negative_controls[{arm_name}].effect_detected must be boolean.")
            if item["effect_detected"] is True:
                control_failed = True

        for pass_key in ("passed", "null_passed", "equivalence_passed"):
            if pass_key in item:
                has_result = True
                if type(item[pass_key]) is not bool:
                    raise ConfigurationError(f"negative_controls[{arm_name}].{pass_key} must be boolean.")
                if item[pass_key] is False:
                    control_failed = True

        if "status" in item:
            has_result = True
            status_val = item["status"]
            if not isinstance(status_val, str) or not status_val.strip():
                raise ConfigurationError(f"negative_controls[{arm_name}].status must be a non-empty string.")
            if status_val.strip().lower() not in NEGATIVE_CONTROL_PASS_STATUSES:
                control_failed = True

        for p_key in ("p", "p_value"):
            if p_key in item:
                has_result = True
                p_val = item[p_key]
                if p_val is None:
                    control_failed = True
                elif isinstance(p_val, bool) or not isinstance(p_val, (int, float)):
                    raise ConfigurationError(f"negative_controls[{arm_name}].{p_key} must be numeric or null.")
                else:
                    pf = float(p_val)
                    if not math.isfinite(pf) or not 0.0 <= pf <= 1.0 or pf < ctrl_alpha:
                        control_failed = True

        if "ci_low" in item or "ci_high" in item:
            has_result = True
            low = item.get("ci_low")
            high = item.get("ci_high")
            if low is None or high is None:
                control_failed = True
            elif isinstance(low, bool) or isinstance(high, bool) or not isinstance(low, (int, float)) or not isinstance(high, (int, float)):
                raise ConfigurationError(f"negative_controls[{arm_name}] CI bounds must be numeric.")
            else:
                lf, hf = float(low), float(high)
                if not math.isfinite(lf) or not math.isfinite(hf) or lf >= hf or _ci_excludes_zero(lf, hf):
                    control_failed = True

        if not has_result:
            control_failed = True

        if control_failed:
            failed.append(arm_name)
    # Every declared negative-control arm needs its own reported result.
    if bundle is not None:
        reported = {arm_name for arm_name, _ in entries}
        for arm in bundle.arms:
            if arm.role == "negative_control" and arm.name not in reported and arm.name not in failed:
                failed.append(arm.name)
    return failed


NEXT_REQUIREMENTS: dict[int, tuple[str, ...]] = {
    0: (
        "software_version",
        "recorded_source_or_artifact",
        "seed_list",
        "config_digest",
        "artifact_manifest",
        "runtime_records",
    ),
    1: (
        "treatment_and_control",
        "paired_comparison",
        "consistent_measured_difference",
    ),
    2: (
        "ablation_or_intervention",
        "negative_control",
        "replay_audit",
        "effect_direction",
        "artifact_completeness",
    ),
    3: (
        "confidence_interval",
        "seed_count_ge_16",
    ),
    4: (
        "archived_artifact_or_doi",
        "documented_limitations",
        "statistical_and_ablation_evidence",
    ),
    5: (),
}


@dataclass(frozen=True, slots=True)
class ClaimAuditReport:
    """Public 0–5 ClaimGate grade for one evidence bundle."""

    achieved_level: int
    missing_for_next: tuple[str, ...]
    warnings: tuple[str, ...]
    digest: str = ""
    public_name: str = ""
    schema_version: str = "claim_audit_report_v1"

    def __post_init__(self) -> None:
        level = require_public_level(self.achieved_level)
        object.__setattr__(self, "achieved_level", level)
        object.__setattr__(self, "public_name", public_level_name(level))
        object.__setattr__(
            self,
            "missing_for_next",
            tuple(sorted(str(item) for item in self.missing_for_next)),
        )
        object.__setattr__(
            self, "warnings", tuple(sorted(str(item) for item in self.warnings))
        )
        computed = canonical_digest(self._payload())
        if self.digest and self.digest != computed:
            raise ConfigurationError("ClaimAuditReport digest mismatch.")
        object.__setattr__(self, "digest", computed)

    def _payload(self) -> dict[str, JsonValue]:
        return {
            "schema_version": self.schema_version,
            "achieved_level": self.achieved_level,
            "public_name": self.public_name,
            "missing_for_next": list(self.missing_for_next),
            "warnings": list(self.warnings),
        }

    def to_dict(self) -> dict[str, JsonValue]:
        return {**self._payload(), "digest": self.digest}


def _roles(bundle: ClaimgateBundle) -> set[str]:
    return {arm.role for arm in bundle.arms}


def _has_runtime_records(bundle: ClaimgateBundle) -> bool:
    return any(values for outcome in bundle.outcomes for values in outcome.values_by_arm.values())


def _has_artifact_manifest(bundle: ClaimgateBundle) -> bool:
    return any(
        item.path and is_real_evidence_digest(item.sha256) for item in bundle.artifacts
    )


def _has_source_record(bundle: ClaimgateBundle) -> bool:
    if bundle.software.commit.strip() or bundle.software.name.strip():
        return True
    return _has_artifact_manifest(bundle)


def _ci_excludes_zero(low: float | None, high: float | None) -> bool:
    if low is None or high is None:
        return False
    if low >= high:
        # A zero-width interval is not uncertainty information; it must not be
        # readable as evidence of a difference.
        return False
    return low > 0.0 or high < 0.0


def _comparison_has_difference(item: ClaimgateComparison) -> bool:
    if item.effect_size is None:
        return False
    if item.effect_size == 0.0:
        return False
    # A reported p-value (adjusted when a correction is declared) at or above
    # alpha is not evidence of a difference, even if the interval excludes zero.
    if item.p is not None and not item.p < ALPHA:
        return False
    if item.ci_low is not None and item.ci_high is not None:
        return _ci_excludes_zero(item.ci_low, item.ci_high)
    if item.p is not None:
        return True
    # No interval and no p-value: fail closed. An effect size alone is not
    # evidence of a difference.
    return False


def _has_consistent_difference(bundle: ClaimgateBundle) -> bool:
    return any(_comparison_has_difference(item) for item in bundle.comparisons)


def _assay_invalid(bundle: ClaimgateBundle) -> bool:
    # Outcome equality alone cannot establish failure of a manipulation.
    return (bundle.extra or {}).get("assay_invalid") is True


def _is_below_sign_flip_floor(p_val: float, k: int) -> bool:
    """Return True if ``p_val`` is below the exact two-sided sign-flip floor ``2 / 2**k``.

    Uses ``math.frexp`` so the comparison never overflows or underflows for large
    ``k`` and tolerates 1-ULP rounding at the exact power-of-two boundary.
    """
    if not math.isfinite(p_val) or p_val <= 0.0:
        return True
    if k <= 0:
        return p_val < 1.0 - 1e-15
    mant, exp = math.frexp(p_val)
    return exp < 1 - k or (exp == 1 - k and mant < 1.0 - 1e-12)


def _nonzero_paired_delta_count(
    bundle: ClaimgateBundle,
    comp: ClaimgateComparison,
) -> int | None:
    """Count nonzero finite paired deltas for ``comp``, or return None if unavailable."""
    n = len(bundle.seeds)
    if n <= 0:
        return None
    metric = (bundle.extra or {}).get("primary_outcome")
    matches = [
        out
        for out in bundle.outcomes
        if (metric is None or out.metric == metric)
        and comp.a in out.values_by_arm
        and comp.b in out.values_by_arm
    ]
    if len(matches) != 1:
        return None
    values = matches[0].values_by_arm
    left = values[comp.a]
    right = values[comp.b]
    if len(left) != n or len(right) != n:
        return None
    nonzero = 0
    for a_val, b_val in zip(left, right, strict=True):
        if (
            isinstance(a_val, bool)
            or isinstance(b_val, bool)
            or not isinstance(a_val, (int, float))
            or not isinstance(b_val, (int, float))
        ):
            return None
        try:
            delta = float(a_val) - float(b_val)
        except OverflowError:
            return None
        if not math.isfinite(delta):
            return None
        if delta != 0.0:
            nonzero += 1
    return nonzero


def _test_label_and_floor_findings(
    bundle: ClaimgateBundle,
    *,
    registered_family: bool,
) -> tuple[list[str], bool]:
    """Check comparison test labels and exact two-sided sign-flip p-value floors.

    Returns ``(warnings, cap_at_level_1)``. Empty labels are left to legacy
    checks. Labels containing ``"approx"`` always cap at level 1; other
    unrecognized non-empty labels (outside verified JR5 projections) emit a
    warning and cap at level 1 when the discrete sign-flip floor ``2 / 2**n``
    cannot fall below ``ALPHA`` (``n <= 5``). For exact sign-flip labels at any
    ``n``, declared raw p-values and reported ``comp.p`` values (including
    adjusted p-values, since Holm/Bonferroni/BH satisfy ``p_adj >= p_raw``) are
    checked against ``2 / 2**k``, where ``k`` is the count of nonzero paired
    deltas (falling back to ``k = n`` with warning
    ``"paired_deltas_unavailable_using_seed_count"`` when paired outcomes are
    unavailable).
    """
    warnings: list[str] = []
    cap_level_1 = False
    n = len(bundle.seeds)
    m = len(bundle.comparisons)
    extra = bundle.extra or {}
    raw_ps = extra.get("raw_p_values")
    has_raw_seq = (
        isinstance(raw_ps, Sequence)
        and not isinstance(raw_ps, (str, bytes))
        and len(raw_ps) == m
    )
    small_exact_n = n <= 0 or (n <= _SIGN_FLIP_FLOOR_MAX_N and (2.0 / (2**n)) >= ALPHA)

    for idx, comp in enumerate(bundle.comparisons):
        label = comp.test.strip().lower()
        if not label:
            continue
        if label not in _SUPPORTED_PAIRED_TESTS and not (
            registered_family and label == "paired_t_two_sided"
        ):
            warnings.append("approximate_or_unverified_test_label")
            if "approx" in label or small_exact_n:
                cap_level_1 = True
            continue
        if label in _EXACT_SIGN_FLIP_TESTS:
            candidates: list[float] = []
            nonfinite_candidate = False
            if has_raw_seq:
                raw_val = raw_ps[idx]  # type: ignore[index]
                if not isinstance(raw_val, bool) and isinstance(raw_val, (int, float)):
                    try:
                        candidates.append(float(raw_val))
                    except OverflowError:
                        nonfinite_candidate = True
            if comp.p is not None:
                try:
                    candidates.append(float(comp.p))
                except OverflowError:
                    nonfinite_candidate = True
            if not candidates and not nonfinite_candidate:
                continue
            k = _nonzero_paired_delta_count(bundle, comp)
            if k is None:
                k = n
                warnings.append("paired_deltas_unavailable_using_seed_count")
            if nonfinite_candidate or any(_is_below_sign_flip_floor(p_val, k) for p_val in candidates):
                warnings.append("p_below_exact_sign_flip_floor")
                cap_level_1 = True

    return sorted(set(warnings)), cap_level_1


def _comparison_errors(bundle: ClaimgateBundle) -> list[str]:
    """Check additive paired contrasts. Legacy bundles have positional pairs only."""
    errors: set[str] = set()
    metric = (bundle.extra or {}).get("primary_outcome")
    arms = {arm.name for arm in bundle.arms}
    for item in bundle.comparisons:
        if item.a == item.b or not {item.a, item.b} <= arms:
            errors.add("invalid_contrast_arms")
            continue
        if item.test.strip().lower() not in _SUPPORTED_PAIRED_TESTS:
            continue
        matches = [
            out for out in bundle.outcomes
            if (metric is None or out.metric == metric)
            and item.a in out.values_by_arm and item.b in out.values_by_arm
        ]
        if len(matches) != 1:
            errors.add("missing_or_ambiguous_primary_outcome")
            continue
        values = matches[0].values_by_arm
        left, right = values[item.a], values[item.b]
        if len(left) != len(bundle.seeds) or len(right) != len(bundle.seeds) or not left:
            errors.add("unpaired_primary_rows")
            continue
        deltas = [a - b for a, b in zip(left, right, strict=True)]
        if not all(math.isfinite(x) for x in deltas):
            errors.add("nonfinite_paired_delta")
            continue
        delta = mean(deltas)
        effect = item.effect_size
        lo, hi = item.ci_low, item.ci_high
        if (lo is None) != (hi is None) or (lo is not None and hi is not None and lo > hi):
            errors.add("invalid_paired_interval")
        if effect is None or effect == 0:
            continue
        if delta == 0 or (effect > 0) != (delta > 0):
            errors.add("effect_direction_disagrees_with_rows")
        if lo is not None and hi is not None and ((hi < 0 < effect) or (effect < 0 < lo)):
            errors.add("interval_direction_disagrees_with_effect")
        # This adapter convention reports standardized dz but CI in original units.
        if item.test.lower() == "paired_sign_flip_bca":
            try:
                sd = stdev(deltas) if len(deltas) > 1 else 0.0
                if not sd or not math.isclose(effect, delta / sd, rel_tol=1e-7, abs_tol=1e-9):
                    errors.add("paired_dz_mismatch")
            except OverflowError:
                errors.add("paired_dz_mismatch")
    return sorted(errors)


def _has_confidence_interval(bundle: ClaimgateBundle) -> bool:
    # A missing bound, a zero-width point, or an inverted interval is not a
    # confidence interval. It must not unlock replicated or publication grades.
    return any(
        item.ci_low is not None and item.ci_high is not None and item.ci_low < item.ci_high
        for item in bundle.comparisons
    )


def _pseudoreplicated(bundle: ClaimgateBundle) -> bool:
    """More than one outcome row per seed on a contrasted arm.

    Ecology calls this simple pseudoreplication: subsamples
    are not replicates. They do not add seeds and they do not carry an interval.
    """

    n_seeds = len(bundle.seeds)
    if n_seeds < 1:
        return False
    contrasted = {name for item in bundle.comparisons for name in (item.a, item.b)}
    for outcome in bundle.outcomes:
        for name, values in outcome.values_by_arm.items():
            if name in contrasted and len(values) > n_seeds:
                return True
    return False


def _incomplete_seed_rows(bundle: ClaimgateBundle) -> bool:
    """Fewer outcome rows than declared seeds on a contrasted arm.

    Each declared seed is one experimental unit. When a contrasted arm records
    fewer rows than there are seeds, some seeds have no recorded outcome, so the
    comparison rests on an incomplete replicate set and cannot support the
    top replicated-effect level.
    """

    n_seeds = len(bundle.seeds)
    if n_seeds < 1:
        return False
    contrasted = {name for item in bundle.comparisons for name in (item.a, item.b)}
    for outcome in bundle.outcomes:
        for name, values in outcome.values_by_arm.items():
            if name in contrasted and len(values) < n_seeds:
                return True
    return False


def _has_paired_comparison(bundle: ClaimgateBundle) -> bool:
    names = {arm.name for arm in bundle.arms}
    return any(
        item.a in names and item.b in names and item.a != item.b
        for item in bundle.comparisons
    )


def _normalized_doi(value: str | None) -> str:
    if not value:
        return ""
    text = value.strip().lower()
    for prefix in ("https://doi.org/", "http://doi.org/", "doi:"):
        if text.startswith(prefix):
            text = text[len(prefix) :]
    return text


def _has_archived_doi(bundle: ClaimgateBundle) -> bool:
    doi = _normalized_doi(bundle.doi)
    if doi and doi != SOFTWARE_PACKAGE_DOI:
        return True
    for item in bundle.artifacts:
        path = item.path.strip().lower()
        archived_path = (
            "doi.org/" in path or "zenodo.org/records/" in path or path.startswith("doi:")
        )
        if archived_path and SOFTWARE_PACKAGE_DOI not in path:
            return True
    extra = bundle.extra or {}
    archived = extra.get("archived")
    extra_doi = extra.get("archive_doi") or extra.get("experiment_doi")
    extra_ok = (
        archived is True
        and isinstance(extra_doi, str)
        and _normalized_doi(extra_doi) not in {"", SOFTWARE_PACKAGE_DOI}
    )
    return extra_ok


def _bundle_flags(bundle: ClaimgateBundle) -> dict[str, bool]:
    extra = bundle.extra or {}
    flags: dict[str, bool] = {}
    for key, value in extra.items():
        if isinstance(value, bool):
            flags[str(key)] = value
    for name in (
        "tokyo_type1_passed",
        "tokyo_type_1_passed",
        "collective_intelligence",
        "agi",
        "avida_replacement",
        "intelligence",
    ):
        if extra.get(name) is True:
            flags[name] = True
    return flags


def _forbidden_hits(bundle: ClaimgateBundle) -> tuple[str, ...]:
    policy = default_claim_gate_policy()
    forbidden = set(policy.forbidden_aliases)
    # Bare intelligence is rejected as unknown by the gate, and Red Queen is
    # blocked on the host–parasite profile. Either flag still must not ride
    # along on an otherwise supported bundle.
    forbidden.update({"intelligence", "red_queen_proved"})
    hits: set[str] = set()
    extra = bundle.extra or {}
    for key, value in extra.items():
        label = normalize_claim_label(str(key))
        if label in forbidden and value is True:
            hits.add(label)
        if isinstance(value, str) and normalize_claim_label(value) in forbidden:
            hits.add(normalize_claim_label(value))
    requested = extra.get("requested_claim")
    if isinstance(requested, str) and normalize_claim_label(requested) in forbidden:
        hits.add(normalize_claim_label(requested))
    # Red Queen is refused by default, not banned: the flag rides along only
    # when the auditor itself recomputes the JR5 verdict from the raw records
    # the bundle carries, finds (a) to (e) true, and checks that the verdict is
    # bound to this bundle. No caller can supply the check.
    if "red_queen_proved" in hits and "jr5_verdict" in extra and "jr5_evidence" in extra:
        from codontrace.claimgate.jr5_verdict import red_queen_exemption_holds

        if red_queen_exemption_holds(bundle):
            hits.discard("red_queen_proved")
    return tuple(sorted(hits))


def _neighbor_warnings(bundle: ClaimgateBundle) -> list[str]:
    warnings = [
        "asme_vv40_is_context_of_use_not_a_numeric_score",
        "modes_and_channon_tokyo_type1_are_measurement_neighbors_not_a_pass",
        "claimgate_rules_not_loosened",
    ]
    extra = bundle.extra or {}
    if extra.get("tokyo_type1_passed") is True or extra.get("oee_passed") is True:
        warnings.append("metrics_do_not_auto_grant_oee_or_tokyo_type1")
    if extra.get("assay_failed") is True:
        warnings.append("assay_failed_keeps_runtime_observation")
    if _assay_invalid(bundle):
        warnings.append("assay_invalid_manipulation_not_realized")
    elif bundle.comparisons and not _has_consistent_difference(bundle):
        warnings.append("no_consistent_measured_difference")
    if extra.get("adapter") == "avida_skeleton":
        warnings.append("avida_adapter_is_a_skeleton_not_full_support")
    if extra.get("adapter") == "mabe2_skeleton":
        warnings.append("mabe2_adapter_is_a_skeleton_not_full_support")
    if _pseudoreplicated(bundle):
        warnings.append("pseudoreplicated_rows_do_not_carry_the_interval")
    if _incomplete_seed_rows(bundle):
        warnings.append("incomplete_seed_rows_on_contrasted_arm")
    return warnings


def _satisfied_flags(bundle: ClaimgateBundle) -> dict[str, bool]:
    roles = _roles(bundle)
    has_treatment = "treatment" in roles
    has_control = bool(roles & {"mechanism_ablation", "channel_off", "negative_control"})
    has_ablation = bool(roles & {"mechanism_ablation", "channel_off"})
    has_negative = "negative_control" in roles
    difference = _has_consistent_difference(bundle)
    pseudo = _pseudoreplicated(bundle)
    return {
        "software_version": bool(bundle.software.version.strip()),
        "recorded_source_or_artifact": _has_source_record(bundle),
        "seed_list": bool(bundle.seeds),
        "config_digest": is_real_evidence_digest(bundle.config_digest),
        "artifact_manifest": _has_artifact_manifest(bundle),
        "runtime_records": _has_runtime_records(bundle),
        "treatment_and_control": has_treatment and has_control,
        "paired_comparison": _has_paired_comparison(bundle),
        "consistent_measured_difference": difference,
        "ablation_or_intervention": has_ablation,
        "negative_control": has_negative,
        "replay_audit": bundle.replay.verified and bool(bundle.replay.digests),
        "effect_direction": difference,
        "artifact_completeness": _has_artifact_manifest(bundle) and bool(bundle.limitations),
        "confidence_interval": _has_confidence_interval(bundle) and not pseudo,
        "seed_count_ge_16": len(bundle.seeds) >= LEVEL4_MIN_SEEDS and not pseudo,
        "archived_artifact_or_doi": _has_archived_doi(bundle),
        "documented_limitations": bool(bundle.limitations),
        "statistical_and_ablation_evidence": difference
        and has_ablation
        and _has_confidence_interval(bundle),
    }


TARGET_POWER = 0.8


def _power_findings(bundle: ClaimgateBundle) -> tuple[bool | None, list[str]]:
    """A-priori power for a declared effect size (top-level ``power_analysis``).

    Returns ``(adequate, warnings)``; ``adequate`` is None when nothing is
    declared, so undeclared bundles are graded exactly as before. The replicate
    count is the number of seeds (paired design across arms) or, for
    ``two_sample``, the seed count per arm. Observed effects are never used,
    since post-hoc power only restates the p-value.
    """
    extra = bundle.extra or {}
    spec = extra.get("power_analysis")
    if spec is None:
        return None, []
    if not isinstance(spec, Mapping):
        return False, ["power_analysis_malformed"]
    try:
        if any(isinstance(spec.get(key), bool) for key in ("effect_size", "alpha", "target_power")):
            return False, ["power_analysis_malformed"]
        d = float(spec["effect_size"])  # type: ignore[arg-type]
        alpha = float(spec.get("alpha", ALPHA))  # type: ignore[arg-type]
        target = float(spec.get("target_power", TARGET_POWER))  # type: ignore[arg-type]
        kind = str(spec.get("test", "paired"))
        alternative = str(spec.get("alternative", "two-sided"))
        n = len(bundle.seeds)
        power = power_t_test(d, n, alpha=alpha, kind=kind, alternative=alternative)
        mde = minimum_detectable_effect(n, power=target, alpha=alpha, kind=kind, alternative=alternative)
    except (KeyError, TypeError, ValueError, ConfigurationError) as exc:
        return False, [f"power_analysis_invalid:{type(exc).__name__}"]
    note = (
        f"power_analysis:test={kind},effect_size={d:g},n={n},alpha={alpha:g},"
        f"power={power:.3f},target={target:g},min_detectable_effect={mde:.3f}"
    )
    if power + 1e-12 < target:
        return False, [note, "underpowered_for_declared_effect"]
    return True, [note]


def _achieved_level(flags: Mapping[str, bool]) -> int:
    if not all(flags[name] for name in NEXT_REQUIREMENTS[0]):
        return 0
    if not all(flags[name] for name in NEXT_REQUIREMENTS[1]):
        return 1
    if not all(flags[name] for name in NEXT_REQUIREMENTS[2]):
        return 2
    if not all(flags[name] for name in NEXT_REQUIREMENTS[3]):
        return 3
    if not all(flags[name] for name in NEXT_REQUIREMENTS[4]):
        return 4
    return 5


def _assert_forbidden_still_blocked() -> None:
    gate = ScientificClaimGate()
    for label in (
        "collective_intelligence",
        "intelligence",
        "agi",
        "tokyo_type1_passed",
        "avida_replacement",
        "open_ended_intelligence",
    ):
        if gate.decide(ClaimRequest(label, {})).allowed:
            raise ConfigurationError(f"{label} must remain blocked.")


def _jr5_registered_family_verified(bundle: ClaimgateBundle) -> bool:
    """True when the bundle body is the verified projection of JR5 run records.

    A JR5 bundle lists its four E2 contrasts as unadjusted display comparisons
    (``correction`` ``none``). The registered step-down over that family is
    applied by the JR5 verdict, which is recomputed here from the addressed
    run records the bundle carries. The display label is therefore not an
    uncorrected claim family, but only when the verdict record equals the
    recomputed verdict and every projected field of the bundle equals the
    projection rebuilt from those records. The outcome itself (proved or not)
    is not consulted. Any missing, mismatched, or unverifiable record returns
    False, so every other bundle keeps the full-family multiplicity check.
    """

    extra = bundle.extra or {}
    record = extra.get("jr5_verdict")
    evidence = extra.get("jr5_evidence")
    if not isinstance(record, Mapping) or not isinstance(evidence, Mapping):
        return False
    try:
        from codontrace.claimgate.jr5_verdict import (
            Jr5Evidence,
            jr5_bundle_fields,
            verify_jr5_verdict,
        )

        ev = Jr5Evidence.from_dict(evidence)
        verify_jr5_verdict(record, ev)
        expected = jr5_bundle_fields(ev)
        actual = bundle.to_dict()
        return bool(expected) and all(actual.get(key) == value for key, value in expected.items())
    except (
        ConfigurationError,
        ImportError,
        OSError,
        KeyError,
        TypeError,
        ValueError,
        ZeroDivisionError,
        OverflowError,
    ):
        return False


def audit_bundle(bundle: Mapping[str, Any] | ClaimgateBundle) -> ClaimAuditReport:
    """Grade a claimgate_bundle_v1. Deterministic. Rules = CLAIMS.md §5 + §8."""

    parsed = parse_claimgate_bundle(bundle)
    _assert_forbidden_still_blocked()
    strict_v2 = parsed.schema == SCHEMA_VERSION_V2
    extra = parsed.extra or {}
    for field in ("assay_failed", "assay_invalid", "decision_rule_passed", "falsification_rules_passed"):
        if extra.get(field) is not None and type(extra[field]) is not bool:
            raise ConfigurationError(f"{field} must be boolean.")

    flags = _satisfied_flags(parsed)
    rejected = any(extra.get(key) is False for key in ("decision_rule_passed", "falsification_rules_passed"))
    if extra.get("assay_failed") is True or _assay_invalid(parsed):
        flags["consistent_measured_difference"] = False
        flags["effect_direction"] = False
        flags["statistical_and_ablation_evidence"] = False
    hits = _forbidden_hits(parsed)
    if hits:
        flags["consistent_measured_difference"] = False
        flags["effect_direction"] = False
        flags["statistical_and_ablation_evidence"] = False
    level = _achieved_level(flags)
    missing = tuple(name for name in NEXT_REQUIREMENTS[level] if not flags.get(name, False))
    warnings = _neighbor_warnings(parsed)

    adequate, power_notes = _power_findings(parsed)
    warnings.extend(power_notes)
    if adequate is False:
        # A declared design that cannot detect its own target effect does not
        # reach "replicated effect", whatever the seed count.
        if level >= 4:
            level = 3
            missing = ("adequate_power",)
        elif level == 3:
            missing = (*missing, "adequate_power")

    # Full-family statistical input validation and multiplicity checks across ALL comparisons.
    stat_input_failed = False
    for comp in parsed.comparisons:
        ok, reason = validate_statistical_claim_inputs(
            p_value=comp.p,
            effect_size=comp.effect_size,
            confidence_interval=(
                None
                if comp.ci_low is None or comp.ci_high is None
                else (comp.ci_low, comp.ci_high)
            ),
            replay_artifact_digest=parsed.replay.digests[0] if parsed.replay.digests else None,
            protocol_digest=parsed.config_digest,
            claim_gate_decision_digest=None,
        )
        if not ok and reason in {
            "non_finite_effect_size",
            "non_finite_confidence_interval",
            "invalid_confidence_interval",
            "p_value_out_of_range",
        }:
            warnings.append(f"statistical_input_{reason}")
            stat_input_failed = True
    if stat_input_failed and level >= 4:
        level = 3
        missing = tuple(sorted({*missing, "valid_statistical_inputs"}))

    m = len(parsed.comparisons)
    prereg_m = extra.get("preregistered_family_size")
    if prereg_m is not None:
        if type(prereg_m) is not int or prereg_m < 1:
            raise ConfigurationError("preregistered_family_size must be a positive integer.")
        if m < prereg_m:
            warnings.append("multiplicity_family_truncated")
            if level > 1:
                level = 1
                missing = tuple(sorted({*missing, "multiplicity_family_complete"}))

    registered_family = m >= 2 and _jr5_registered_family_verified(parsed)
    if registered_family:
        # Display comparisons of a verified JR5 projection; the registered
        # family adjustment is recomputed by the JR5 verdict itself.
        warnings.append("multiplicity_registered_verdict_family")
    elif m >= 2:
        methods = [comp.correction.strip().lower() for comp in parsed.comparisons]
        if any(method not in SUPPORTED_MULTIPLICITY_CORRECTIONS for method in methods):
            warnings.append("multiplicity_uncorrected")
            if level > 1:
                level = 1
                missing = tuple(sorted({*missing, "multiplicity_correction"}))
        elif any(comp.p is None or not math.isfinite(comp.p) or not 0.0 <= comp.p <= 1.0 for comp in parsed.comparisons):
            warnings.append("multiplicity_invalid_p")
            if level > 1:
                level = 1
                missing = tuple(sorted({*missing, "multiplicity_valid_p"}))
        elif len(set(methods)) != 1:
            warnings.append("multiplicity_mixed_methods")
            if level > 1:
                level = 1
                missing = tuple(sorted({*missing, "multiplicity_correction"}))
        else:
            raw_ps = extra.get("raw_p_values")
            if raw_ps is None:
                if strict_v2:
                    warnings.append("multiplicity_raw_p_values_required")
                    if level > 1:
                        level = 1
                        missing = tuple(sorted({*missing, "multiplicity_raw_p_values"}))
                    elif level == 1:
                        missing = tuple(sorted({*missing, "multiplicity_raw_p_values"}))
                else:
                    # Legacy v1 archived bundles store adjusted p-values without
                    # raw inputs. Record the omission while checking correction
                    # validity, single-method consistency, and family size above.
                    warnings.append("multiplicity_raw_p_values_not_declared")
            else:
                if not isinstance(raw_ps, Sequence) or isinstance(raw_ps, (str, bytes)) or len(raw_ps) != m:
                    raise ConfigurationError("raw_p_values must be a sequence matching comparisons length.")
                raw_floats: list[float] = []
                for idx_p, val in enumerate(raw_ps):
                    if isinstance(val, bool) or not isinstance(val, (int, float)) or not math.isfinite(float(val)) or not 0.0 <= float(val) <= 1.0:
                        raise ConfigurationError(f"raw_p_values[{idx_p}] must be a finite float in [0, 1].")
                    raw_floats.append(float(val))
                expected_adj = _adjust_family(methods[0], raw_floats)
                if any(
                    abs(float(comp.p) - exp) > 1e-9  # type: ignore[arg-type]
                    for comp, exp in zip(parsed.comparisons, expected_adj, strict=True)
                ):
                    warnings.append("multiplicity_adjustment_mismatch")
                    if level > 1:
                        level = 1
                        missing = tuple(sorted({*missing, "multiplicity_correction"}))

    test_label_warnings, test_label_cap = _test_label_and_floor_findings(
        parsed, registered_family=registered_family
    )
    if test_label_warnings:
        warnings.extend(test_label_warnings)
    if test_label_cap and level > 1:
        level = 1
        missing = ("consistent_paired_evidence",)

    # Negative-control result checks: strict arm coverage on v2, backward-compatible on v1.
    if strict_v2 and extra.get("negative_controls") is None:
        declared_neg_arms = [
            arm.name for arm in parsed.arms if arm.role == "negative_control"
        ]
        if declared_neg_arms:
            for arm_name in declared_neg_arms:
                warnings.append(f"negative_control_missing:{arm_name}")
            if level > 1:
                level = 1
                missing = tuple(sorted({*missing, "negative_control_passed"}))
            elif level == 1:
                missing = tuple(sorted({*missing, "negative_control_passed"}))
    else:
        failed_neg_controls = _negative_control_failures(extra, parsed)
        if failed_neg_controls:
            for arm_name in failed_neg_controls:
                warnings.append(f"negative_control_failed:{arm_name}")
            if level > 1:
                level = 1
                missing = tuple(sorted({*missing, "negative_control_passed"}))
            elif level == 1:
                missing = tuple(sorted({*missing, "negative_control_passed"}))

    # JR5 lists the union of seeds across experiments. Only accept per-arm
    # denominators after verifying the registered projection from its raw records.
    if registered_family and "incomplete_seed_rows_on_contrasted_arm" in warnings:
        sizes = {arm.name: arm.n for arm in parsed.arms}
        paired = all(
            sizes[c.a] == sizes[c.b] == len(parsed.outcomes[0].values_by_arm[c.a])
            == len(parsed.outcomes[0].values_by_arm[c.b]) and sizes[c.a] >= LEVEL4_MIN_SEEDS
            for c in parsed.comparisons
        )
        if paired:
            warnings.remove("incomplete_seed_rows_on_contrasted_arm")
    if "incomplete_seed_rows_on_contrasted_arm" in warnings and level >= 4:
        level = 3
        missing = ("complete_seed_rows",)
        warnings.append("incomplete_seed_rows_cap_level_3")

    # A failed manipulation has no interpretable effect direction.
    errors = [] if _assay_invalid(parsed) else _comparison_errors(parsed)
    if not _assay_invalid(parsed):
        errors.extend(replay_family(parsed)["errors"])
    if errors:
        warnings.extend(errors)
        if level > 1:
            level = 1
            missing = ("consistent_paired_evidence",)

    if strict_v2 and extra.get("decision_rule_passed") is None:
        # Schema v2 bundles carry the preregistered decision verdict. Dropping
        # it must not grade better than declaring a failed verdict.
        warnings.append("decision_rule_not_declared")
        if level > 1:
            level = 1
            missing = ("decision_rule_passed",)
        elif level == 1:
            missing = tuple(sorted({*missing, "decision_rule_passed"}))

    if rejected:
        warnings.append("decision_rule_failed")
        if level > 1:
            level = 1
            missing = ("decision_rule_passed",)
        elif level == 1:
            missing = tuple(sorted({*missing, "decision_rule_passed"}))

    # Monotone claim_ceiling cap: may restrict, never promote.
    ceiling = extra.get("claim_ceiling")
    if ceiling is not None:
        if not isinstance(ceiling, str) or ceiling not in CLAIM_CEILING_TO_PUBLIC_LEVEL:
            raise ConfigurationError(f"claim_ceiling must be a recognized level name: {ceiling!r}")
        cap = CLAIM_CEILING_TO_PUBLIC_LEVEL[ceiling]
        if level > cap:
            level = cap
            missing = ("claim_ceiling",)
            warnings.append(f"claim_ceiling_applied:{ceiling}")

    if hits:
        warnings.append("forbidden_alias_present_no_promotion:" + ",".join(hits))
    if extra.get("oee_metrics") or extra.get("tokyo_type1_metrics"):
        warnings.append("metrics_do_not_auto_grant_oee_or_tokyo_type1")

    report = ClaimAuditReport(
        achieved_level=level,
        missing_for_next=missing,
        warnings=tuple(warnings),
    )
    if report.public_name not in PUBLIC_CLAIM_LEVEL_NAMES:
        raise ConfigurationError("auditor produced an unknown public level name.")
    return report


