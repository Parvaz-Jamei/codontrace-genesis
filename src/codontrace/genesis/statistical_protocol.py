"""Statistical protocol scaffolds for GENESIS evidence records.

Dependency-free audit scaffolds. Inferential helpers here compute
descriptive p-values, intervals, and corrections. They do not run
experiments, write reports, or prove scientific claims.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from fractions import Fraction
from typing import Literal, cast

from codontrace._numeric import finite_float
from codontrace._types import JsonValue
from codontrace.errors import ConfigurationError
from codontrace.genesis.causal_validation import _regularized_incomplete_beta, student_t_quantile
from codontrace.rng import RNGManager


@dataclass(frozen=True, slots=True)
class StatisticalProtocolConfig:
    """Minimal pre-registered descriptive protocol configuration."""

    min_seeds: int = 5
    paired_by_seed: bool = True
    report_effect_size: bool = True
    require_pre_registered_metrics: bool = False
    metric_names: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if self.min_seeds <= 0:
            msg = "StatisticalProtocolConfig.min_seeds must be > 0."
            raise ConfigurationError(msg)
        if self.require_pre_registered_metrics and not self.metric_names:
            msg = "metric_names must be provided when pre-registered metrics are required."
            raise ConfigurationError(msg)
        if len(set(self.metric_names)) != len(self.metric_names):
            msg = "metric_names must be unique."
            raise ConfigurationError(msg)

    def to_dict(self) -> dict[str, JsonValue]:
        return {
            "min_seeds": self.min_seeds,
            "paired_by_seed": self.paired_by_seed,
            "report_effect_size": self.report_effect_size,
            "require_pre_registered_metrics": self.require_pre_registered_metrics,
            "metric_names": list(self.metric_names),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, JsonValue]) -> StatisticalProtocolConfig:
        return cls(
            min_seeds=_int(data, "min_seeds", 5),
            paired_by_seed=_bool(data, "paired_by_seed", True),
            report_effect_size=_bool(data, "report_effect_size", True),
            require_pre_registered_metrics=_bool(data, "require_pre_registered_metrics", False),
            metric_names=_str_tuple(data, "metric_names"),
        )

    def digest(self) -> str:
        return _digest(self.to_dict())


@dataclass(frozen=True, slots=True)
class EffectSizeResult:
    """Descriptive standardized delta; not a significance test."""

    metric_name: str
    baseline_mean: float
    treatment_mean: float
    mean_delta: float
    standardized_delta_lite: float | None
    sample_count: int
    interpretation: str

    def to_dict(self) -> dict[str, JsonValue]:
        return {
            "metric_name": self.metric_name,
            "baseline_mean": self.baseline_mean,
            "treatment_mean": self.treatment_mean,
            "mean_delta": self.mean_delta,
            "standardized_delta_lite": self.standardized_delta_lite,
            "sample_count": self.sample_count,
            "interpretation": self.interpretation,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, JsonValue]) -> EffectSizeResult:
        return cls(
            metric_name=_str(data, "metric_name"),
            baseline_mean=_float(data, "baseline_mean", 0.0),
            treatment_mean=_float(data, "treatment_mean", 0.0),
            mean_delta=_float(data, "mean_delta", 0.0),
            standardized_delta_lite=(
                None
                if data.get("standardized_delta_lite") is None
                else _float(data, "standardized_delta_lite", 0.0)
            ),
            sample_count=_int(data, "sample_count", 0),
            interpretation=_str(data, "interpretation"),
        )

    def digest(self) -> str:
        return _digest(self.to_dict())


def estimate_effect_size_lite(
    metric_name: str,
    baseline_values: Sequence[float],
    treatment_values: Sequence[float],
) -> EffectSizeResult:
    """Compute a small descriptive effect-size proxy without p-values."""

    if not isinstance(metric_name, str) or not metric_name.strip():
        raise ConfigurationError("metric_name must be a non-empty string.")
    if not baseline_values or not treatment_values:
        msg = "baseline_values and treatment_values must not be empty."
        raise ConfigurationError(msg)
    if any(
        isinstance(value, bool) or not isinstance(value, int | float) for value in baseline_values
    ):
        msg = "baseline_values must be numeric."
        raise ConfigurationError(msg)
    if any(
        isinstance(value, bool) or not isinstance(value, int | float) for value in treatment_values
    ):
        msg = "treatment_values must be numeric."
        raise ConfigurationError(msg)
    baseline = [float(value) for value in baseline_values]
    treatment = [float(value) for value in treatment_values]
    if not all(map(math.isfinite, baseline)) or not all(map(math.isfinite, treatment)):
        raise ConfigurationError("effect size inputs must be finite.")
    baseline_mean = sum(baseline) / len(baseline)
    treatment_mean = sum(treatment) / len(treatment)
    mean_delta = treatment_mean - baseline_mean
    pooled = _pooled_std(baseline, treatment)
    if not all(map(math.isfinite, (baseline_mean, treatment_mean, mean_delta, pooled))):
        raise ConfigurationError("effect size statistics must be finite.")
    standardized: float | None
    if pooled == 0.0:
        standardized = None
        interpretation = "undefined_zero_pooled_variance"
    else:
        standardized = mean_delta / pooled
        if not math.isfinite(standardized):
            raise ConfigurationError("effect size statistics must be finite.")
        magnitude = abs(standardized)
        if magnitude < 0.2:
            interpretation = "negligible_descriptive_effect"
        elif magnitude < 0.5:
            interpretation = "small_descriptive_effect"
        elif magnitude < 0.8:
            interpretation = "medium_descriptive_effect"
        else:
            interpretation = "large_descriptive_effect"
    return EffectSizeResult(
        metric_name=metric_name,
        baseline_mean=round(baseline_mean, 10),
        treatment_mean=round(treatment_mean, 10),
        mean_delta=round(mean_delta, 10),
        standardized_delta_lite=None if standardized is None else round(standardized, 10),
        sample_count=min(len(baseline), len(treatment)),
        interpretation=interpretation,
    )


def paired_effect_size(deltas: Sequence[float]) -> float:
    """Cohen's dz = mean(Δ) / s_Δ using the sample SD (ddof=1).

    Zero variance with a non-zero mean is undefined (not a zero effect).
    """

    if any(isinstance(value, bool) or not isinstance(value, int | float) for value in deltas):
        msg = "deltas must be numeric."
        raise ConfigurationError(msg)
    values = [float(value) for value in deltas]
    if not all(map(math.isfinite, values)):
        raise ConfigurationError("deltas must be finite.")
    if len(values) < 2:
        msg = "paired_effect_size requires at least two deltas."
        raise ConfigurationError(msg)
    mean_delta = sum(values) / len(values)
    sample_sd = math.sqrt(sum((value - mean_delta) ** 2 for value in values) / (len(values) - 1))
    if sample_sd == 0.0:
        if mean_delta == 0.0:
            return 0.0
        raise ConfigurationError(
            "paired_effect_size is undefined when s_delta is 0 and mean(delta) is not 0."
        )
    return mean_delta / sample_sd


def _sample_sum_of_squares(values: Sequence[float]) -> float:
    mean = sum(values) / len(values)
    return sum((value - mean) ** 2 for value in values)


def _pooled_std(a: Sequence[float], b: Sequence[float]) -> float:
    """Classical pooled SD: sqrt(((n1-1)s1² + (n2-1)s2²) / (n1+n2-2))."""

    n1 = len(a)
    n2 = len(b)
    degrees = n1 + n2 - 2
    if n1 < 1 or n2 < 1 or degrees <= 0:
        return 0.0
    return math.sqrt((_sample_sum_of_squares(a) + _sample_sum_of_squares(b)) / degrees)


def _digest(payload: Mapping[str, JsonValue]) -> str:
    from codontrace.genesis.canonical import canonical_digest

    return canonical_digest(payload)


def _str(data: Mapping[str, JsonValue], key: str, default: str | None = None) -> str:
    value = data.get(key, default)
    if not isinstance(value, str):
        msg = f"{key} must be a string."
        raise ConfigurationError(msg)
    return value


def _bool(data: Mapping[str, JsonValue], key: str, default: bool) -> bool:
    value = data.get(key, default)
    if not isinstance(value, bool):
        msg = f"{key} must be a boolean."
        raise ConfigurationError(msg)
    return value


def _int(data: Mapping[str, JsonValue], key: str, default: int) -> int:
    value = data.get(key, default)
    if isinstance(value, bool) or not isinstance(value, int):
        msg = f"{key} must be an integer."
        raise ConfigurationError(msg)
    return value


def _float(data: Mapping[str, JsonValue], key: str, default: float) -> float:
    value = data.get(key, default)
    if isinstance(value, bool) or not isinstance(value, int | float):
        msg = f"{key} must be numeric."
        raise ConfigurationError(msg)
    return float(value)


def _str_tuple(data: Mapping[str, JsonValue], key: str) -> tuple[str, ...]:
    raw = data.get(key, [])
    if not isinstance(raw, list) or not all(isinstance(item, str) for item in raw):
        msg = f"{key} must be a list of strings."
        raise ConfigurationError(msg)
    return tuple(str(item) for item in raw)


# --- Strong Library Phase 2/3 statistical/OEE policy objects ---
def choose_paired_test(
    policy: StatisticalTestPolicy, *, paired: bool, independent: bool = False
) -> str:
    if paired:
        if policy.test_name in {"mann_whitney", "mannwhitneyu"}:
            raise ConfigurationError(
                "Mann-Whitney is for independent groups, not paired seed deltas."
            )
        return policy.test_name
    if independent:
        return "mann_whitney" if policy.test_name == "mann_whitney" else policy.test_name
    return policy.fallback_test_name


@dataclass(frozen=True, slots=True)
class OEEClaimThresholds:
    min_seed_count_research_grade: int = 30
    min_generation_count: int = 1000
    burn_in_fraction: float = 0.20
    min_persistence_window_generations: int = 10
    require_shadow_run: bool = True
    require_confidence_intervals: bool = True
    required_metrics: tuple[str, ...] = (
        "archive_coverage_slope",
        "persistent_novelty_rate",
        "lineage_persistence",
        "behavior_entropy",
    )

    def to_dict(self) -> dict[str, JsonValue]:
        return {
            "min_seed_count_research_grade": self.min_seed_count_research_grade,
            "min_generation_count": self.min_generation_count,
            "burn_in_fraction": self.burn_in_fraction,
            "min_persistence_window_generations": self.min_persistence_window_generations,
            "require_shadow_run": self.require_shadow_run,
            "require_confidence_intervals": self.require_confidence_intervals,
            "required_metrics": list(self.required_metrics),
        }

    def digest(self) -> str:
        return _digest(self.to_dict())


def _validate_oee(
    metrics: Sequence[tuple[str, float]] | Mapping[str, float],
    intervals: Sequence[tuple[str, tuple[float, float]]] | Mapping[str, tuple[float, float]],
    counts: tuple[int, ...],
    novelty: float,
    shadow_adjusted: bool,
    diversity_collapse_flag: bool,
) -> None:
    for count in counts:
        if type(count) is not int or count < 0:
            raise ConfigurationError("OEE counts must be non-negative integers.")
    if not isinstance(shadow_adjusted, bool) or not isinstance(diversity_collapse_flag, bool):
        raise ConfigurationError("OEE flags must be boolean.")
    metric_items = list(metrics.items()) if isinstance(metrics, Mapping) else list(metrics)
    metric_names: set[str] = set()
    for key, value in metric_items:
        if not isinstance(key, str) or not key.strip():
            raise ConfigurationError("metric name must be a non-empty string.")
        finite_float(key, value)
        metric_names.add(key)
    interval_items = list(intervals.items()) if isinstance(intervals, Mapping) else list(intervals)
    for key, pair in interval_items:
        if not isinstance(key, str) or not key.strip() or key not in metric_names:
            raise ConfigurationError("expected an interval for a reported metric.")
        if not isinstance(pair, (tuple, list)) or len(pair) != 2:
            raise ConfigurationError("invalid confidence interval.")
        low = finite_float(key, pair[0])
        high = finite_float(key, pair[1])
        if low is None or high is None:
            raise ConfigurationError(f"confidence interval bounds for {key} must be finite.")
        if low > high:
            raise ConfigurationError(f"inverted confidence interval for {key}.")
    finite_float("shadow_adjusted_novelty", novelty)


@dataclass(frozen=True, slots=True)
class OEEMetricsReport:
    protocol_version: str
    seed_count: int
    generation_count: int
    burn_in: int
    metrics: tuple[tuple[str, float], ...]
    confidence_intervals: tuple[tuple[str, tuple[float, float]], ...]
    shadow_adjusted: bool
    threshold_digest: str
    claim_level: str
    persistence_window_observed: int = 0
    stagnation_window: int = 0
    diversity_collapse_flag: bool = False
    shadow_adjusted_novelty: float = 0.0
    digest: str = ""

    def __post_init__(self) -> None:
        _validate_oee(
            self.metrics,
            self.confidence_intervals,
            (
                self.seed_count,
                self.generation_count,
                self.burn_in,
                self.persistence_window_observed,
                self.stagnation_window,
            ),
            self.shadow_adjusted_novelty,
            self.shadow_adjusted,
            self.diversity_collapse_flag,
        )
        if self.claim_level == "proved_open_endedness":
            raise ConfigurationError("OEEMetricsReport must never claim proof of open-endedness.")
        computed = _digest(self._payload())
        if self.digest and self.digest != computed:
            raise ConfigurationError("OEEMetricsReport digest mismatch.")
        object.__setattr__(self, "digest", computed)

    @property
    def persistence_window_t(self) -> int:
        """Explicit persistence / coalescence window used for measurement."""

        return self.persistence_window_observed

    def _payload(self) -> dict[str, JsonValue]:
        return {
            "protocol_version": self.protocol_version,
            "seed_count": self.seed_count,
            "generation_count": self.generation_count,
            "burn_in": self.burn_in,
            "metrics": [[k, v] for k, v in self.metrics],
            "confidence_intervals": [[k, [v[0], v[1]]] for k, v in self.confidence_intervals],
            "shadow_adjusted": self.shadow_adjusted,
            "threshold_digest": self.threshold_digest,
            "claim_level": self.claim_level,
            "persistence_window_observed": self.persistence_window_observed,
            "stagnation_window": self.stagnation_window,
            "diversity_collapse_flag": self.diversity_collapse_flag,
            "shadow_adjusted_novelty": self.shadow_adjusted_novelty,
        }

    def to_dict(self) -> dict[str, JsonValue]:
        return {**self._payload(), "digest": self.digest}


def build_oee_metrics_report(
    seed_count: int,
    generation_count: int,
    metrics: Mapping[str, float],
    *,
    confidence_intervals: Mapping[str, tuple[float, float]] | None = None,
    shadow_adjusted: bool = False,
    thresholds: OEEClaimThresholds | None = None,
    persistence_window_observed: int | None = None,
    stagnation_window: int = 0,
    diversity_collapse_flag: bool = False,
    shadow_adjusted_novelty: float | None = None,
) -> OEEMetricsReport:
    _validate_oee(
        metrics,
        confidence_intervals or {},
        (
            seed_count,
            generation_count,
            stagnation_window,
            0 if persistence_window_observed is None else persistence_window_observed,
        ),
        0.0 if shadow_adjusted_novelty is None else shadow_adjusted_novelty,
        shadow_adjusted,
        diversity_collapse_flag,
    )
    th = thresholds or OEEClaimThresholds()
    burn_in = int(generation_count * th.burn_in_fraction)
    missing = [name for name in th.required_metrics if name not in metrics]
    has_ci = not th.require_confidence_intervals or all(
        name in (confidence_intervals or {}) for name in th.required_metrics
    )
    observed_persistence = (
        persistence_window_observed
        if persistence_window_observed is not None
        else int(metrics.get("lineage_persistence", 0.0))
    )
    adjusted_novelty = (
        shadow_adjusted_novelty
        if shadow_adjusted_novelty is not None
        else float(metrics.get("persistent_novelty_rate", 0.0))
    )
    if (
        seed_count >= th.min_seed_count_research_grade
        and generation_count >= th.min_generation_count
        and shadow_adjusted
        and has_ci
        and not missing
        and observed_persistence >= th.min_persistence_window_generations
        and not diversity_collapse_flag
    ):
        level = "oee_candidate"
    elif metrics:
        level = "measurement_only"
    else:
        level = "insufficient"
    return OEEMetricsReport(
        protocol_version="oee_metrics_v1",
        seed_count=seed_count,
        generation_count=generation_count,
        burn_in=burn_in,
        metrics=tuple(sorted((str(k), float(v)) for k, v in metrics.items())),
        confidence_intervals=tuple(
            sorted(
                (str(k), (float(v[0]), float(v[1])))
                for k, v in (confidence_intervals or {}).items()
            )
        ),
        shadow_adjusted=shadow_adjusted,
        threshold_digest=th.digest(),
        claim_level=level,
        persistence_window_observed=observed_persistence,
        stagnation_window=stagnation_window,
        diversity_collapse_flag=diversity_collapse_flag,
        shadow_adjusted_novelty=float(adjusted_novelty),
    )

from codontrace.genesis.canonical import canonical_digest as _phase3_digest


@dataclass(frozen=True, slots=True)
class PreregisteredMetric:
    metric_name: str
    objective: str
    direction: str = "maximize"
    schema_version: str = "preregistered_metric_v1"
    def __post_init__(self) -> None:
        if not self.metric_name or not self.objective:
            raise ConfigurationError("PreregisteredMetric requires name and objective")
        if self.direction not in {"maximize", "minimize", "two_sided"}:
            raise ConfigurationError("invalid metric direction")
    def to_dict(self) -> dict[str, JsonValue]:
        return {"schema_version": self.schema_version, "metric_name": self.metric_name, "objective": self.objective, "direction": self.direction}
    def digest(self) -> str:
        return _phase3_digest(self.to_dict())

@dataclass(frozen=True, slots=True)
class SeedSweepPlan:
    seeds: tuple[int, ...]
    paired: bool = True
    min_seeds: int = 2
    schema_version: str = "seed_sweep_plan_v1"
    def __post_init__(self) -> None:
        object.__setattr__(self, "seeds", tuple(int(s) for s in self.seeds))
        if len(self.seeds) < self.min_seeds or len(self.seeds) != len(set(self.seeds)):
            raise ConfigurationError("SeedSweepPlan requires enough unique seeds")
    def to_dict(self) -> dict[str, JsonValue]:
        return {"schema_version": self.schema_version, "seeds": list(self.seeds), "paired": self.paired, "min_seeds": self.min_seeds}
    def digest(self) -> str:
        return _phase3_digest(self.to_dict())

@dataclass(frozen=True, slots=True)
class MultipleComparisonAudit:
    metric_count: int
    correction_policy: str = "holm_or_bh_required"
    warning: str = "multiple_metric_family_audit_present"
    schema_version: str = "multiple_comparison_audit_v1"
    def __post_init__(self) -> None:
        if self.metric_count < 1:
            raise ConfigurationError("metric_count must be positive")
    def to_dict(self) -> dict[str, JsonValue]:
        return {"schema_version": self.schema_version, "metric_count": self.metric_count, "correction_policy": self.correction_policy, "warning": self.warning}
    def digest(self) -> str:
        return _phase3_digest(self.to_dict())

@dataclass(frozen=True, slots=True)
class DowngradeRule:
    reason: str
    applies_when: str
    target_level: str
    schema_version: str = "downgrade_rule_v1"
    def to_dict(self) -> dict[str, JsonValue]:
        return {"schema_version": self.schema_version, "reason": self.reason, "applies_when": self.applies_when, "target_level": self.target_level}
    def digest(self) -> str:
        return _phase3_digest(self.to_dict())

# Phase 3 P0/P1 strict statistical validation contracts.
from codontrace.genesis.canonical import (
    canonical_digest as _strict_stat_digest,
)
from codontrace.genesis.canonical import (
    is_real_evidence_digest as _strict_stat_is_real_digest,
)
from codontrace.genesis.canonical import (
    require_finite_float as _strict_stat_finite,
)
from codontrace.genesis.canonical import (
    require_real_evidence_digest as _strict_stat_require_real_digest,
)


@dataclass(frozen=True, slots=True)
class StatisticalTestPolicy:
    """Seed-count tiers for descriptive vs research-grade language.

    n=12 is ``exploratory_only`` (smoke / exploratory). Research-grade
    language requires ``n >= min_research_grade_n`` (default 30).
    """

    paired: bool = True
    ci_method: str = "bca_bootstrap"
    test_name: str = "paired_permutation"
    fallback_test_name: str = "deterministic_summary"
    min_descriptive_n: int = 2
    min_exploratory_n: int = 8
    min_benchmark_preliminary_n: int = 16
    min_research_grade_n: int = 30

    def __post_init__(self) -> None:
        thresholds = (
            int(self.min_descriptive_n),
            int(self.min_exploratory_n),
            int(self.min_benchmark_preliminary_n),
            int(self.min_research_grade_n),
        )
        if thresholds[0] <= 0 or thresholds != tuple(sorted(thresholds)):
            raise ConfigurationError("statistical thresholds must be positive and monotonic")

    def tier_for_n(self, n: int) -> str:
        if n < self.min_descriptive_n:
            return "too_few_seeds"
        if n < self.min_exploratory_n:
            return "descriptive_only"
        if n < self.min_benchmark_preliminary_n:
            return "exploratory_only"
        if n < self.min_research_grade_n:
            return "preliminary_benchmark"
        return "research_grade_benchmark_candidate"

    def to_dict(self) -> dict[str, JsonValue]:
        return {
            "paired": self.paired,
            "ci_method": self.ci_method,
            "test_name": self.test_name,
            "fallback_test_name": self.fallback_test_name,
            "min_descriptive_n": self.min_descriptive_n,
            "min_exploratory_n": self.min_exploratory_n,
            "min_benchmark_preliminary_n": self.min_benchmark_preliminary_n,
            "min_research_grade_n": self.min_research_grade_n,
        }

    def digest(self) -> str:
        return _strict_stat_digest(self.to_dict())


def validate_statistical_claim_inputs(
    *,
    p_value: float | None,
    effect_size: float | None,
    confidence_interval: tuple[float, float] | None,
    replay_artifact_digest: str | None,
    protocol_digest: str | None,
    claim_gate_decision_digest: str | None,
) -> tuple[bool, str]:
    if effect_size is None:
        return False, "missing_effect_size"
    try:
        _strict_stat_finite("effect_size", effect_size)
    except ConfigurationError:
        return False, "non_finite_effect_size"
    if confidence_interval is None:
        return False, "missing_confidence_interval"
    try:
        ci_low = _strict_stat_finite("ci_low", confidence_interval[0])
        ci_high = _strict_stat_finite("ci_high", confidence_interval[1])
    except (ConfigurationError, IndexError, TypeError):
        return False, "non_finite_confidence_interval"
    if ci_low > ci_high:
        return False, "invalid_confidence_interval"
    if p_value is not None:
        try:
            p = _strict_stat_finite("p_value", p_value)
        except ConfigurationError:
            return False, "non_finite_p_value"
        if not 0.0 <= p <= 1.0:
            return False, "p_value_out_of_range"
    if not _strict_stat_is_real_digest(replay_artifact_digest):
        return False, "missing_replay_artifact"
    if not _strict_stat_is_real_digest(protocol_digest):
        return False, "missing_protocol_digest"
    if not _strict_stat_is_real_digest(claim_gate_decision_digest):
        return False, "missing_claim_gate_decision"
    return True, "claim_inputs_complete"


@dataclass(frozen=True, slots=True)
class PairedComparisonResult:
    metric: PreregisteredMetric
    baseline_values_digest: str
    treatment_values_digest: str
    paired_seed_digest: str
    effect_size: float
    sample_count: int
    ci_low: float
    ci_high: float
    schema_version: str = "paired_comparison_result_v2"

    def __post_init__(self) -> None:
        object.__setattr__(self, "effect_size", _strict_stat_finite("effect_size", self.effect_size))
        object.__setattr__(self, "ci_low", _strict_stat_finite("ci_low", self.ci_low))
        object.__setattr__(self, "ci_high", _strict_stat_finite("ci_high", self.ci_high))
        if self.sample_count <= 0:
            raise ConfigurationError("sample_count must be positive")
        if self.ci_low > self.ci_high:
            raise ConfigurationError("invalid_confidence_interval")
        _strict_stat_require_real_digest("baseline_values_digest", self.baseline_values_digest)
        _strict_stat_require_real_digest("treatment_values_digest", self.treatment_values_digest)
        _strict_stat_require_real_digest("paired_seed_digest", self.paired_seed_digest)

    @property
    def claim_downgraded(self) -> bool:
        return self.ci_low <= 0.0 <= self.ci_high

    def to_dict(self) -> dict[str, JsonValue]:
        return {
            "schema_version": self.schema_version,
            "metric": self.metric.to_dict(),
            "baseline_values_digest": self.baseline_values_digest,
            "treatment_values_digest": self.treatment_values_digest,
            "paired_seed_digest": self.paired_seed_digest,
            "effect_size": self.effect_size,
            "sample_count": self.sample_count,
            "ci_low": self.ci_low,
            "ci_high": self.ci_high,
            "claim_downgraded": self.claim_downgraded,
        }

    def digest(self) -> str:
        return _strict_stat_digest(self.to_dict())


_DEFAULT_INFERENTIAL_SEED = 20260911
_MONTE_CARLO_SIGN_FLIPS = 20000
_EXACT_SIGN_FLIP_MAX_N = 20
_MEET_IN_THE_MIDDLE_MAX_N = 40
_SIGN_FLIP_ABS_EPS = 1e-15
_SIGN_FLIP_REL_EPS = 1e-12


@dataclass(frozen=True, slots=True)
class SignFlipPermutationDetail:
    """How a sign-flip p-value was produced. Does not unlock a claim."""

    p: float
    n: int
    method: str
    n_patterns: int
    censored_floor: bool
    floor: float | None

    def to_dict(self) -> dict[str, JsonValue]:
        return {
            "p": self.p,
            "n": self.n,
            "method": self.method,
            "n_patterns": self.n_patterns,
            "censored_floor": self.censored_floor,
            "floor": self.floor,
        }


def _require_numeric_sequence(name: str, values: Sequence[float]) -> list[float]:
    if any(isinstance(value, bool) or not isinstance(value, int | float) for value in values):
        raise ConfigurationError(f"{name} must be numeric.")
    return [float(value) for value in values]


def _norm_cdf(value: float) -> float:
    return 0.5 * (1.0 + math.erf(value / math.sqrt(2.0)))


def _norm_ppf(probability: float) -> float:
    """Acklam rational approximation to the standard-normal quantile."""

    if probability <= 0.0:
        return float("-inf")
    if probability >= 1.0:
        return float("inf")
    a = (
        -3.969683028665376e01,
        2.209460984245205e02,
        -2.759285104469687e02,
        1.383577518672690e02,
        -3.066479806614716e01,
        2.506628277459239e00,
    )
    b = (
        -5.447609879822406e01,
        1.615858368580409e02,
        -1.556989798598866e02,
        6.680131188771972e01,
        -1.328068155288572e01,
    )
    c = (
        -7.784894002430293e-03,
        -3.223964580411365e-01,
        -2.400758277161838e00,
        -2.549732539343734e00,
        4.374664141464968e00,
        2.938163982698783e00,
    )
    d = (
        7.784695709041462e-03,
        3.224671290700398e-01,
        2.445134137142996e00,
        3.754408661907416e00,
    )
    plow = 0.02425
    phigh = 1.0 - plow
    if probability < plow:
        q = math.sqrt(-2.0 * math.log(probability))
        return (((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / (
            (((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1.0
        )
    if probability > phigh:
        q = math.sqrt(-2.0 * math.log(1.0 - probability))
        return -(((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / (
            (((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1.0
        )
    q = probability - 0.5
    r = q * q
    return (
        (((((a[0] * r + a[1]) * r + a[2]) * r + a[3]) * r + a[4]) * r + a[5])
        * q
        / (((((b[0] * r + b[1]) * r + b[2]) * r + b[3]) * r + b[4]) * r + 1.0)
    )


def _mean_of(values: Sequence[float]) -> float:
    return sum(values) / len(values)


def _sign_flip_match_eps(observed: float) -> float:
    """Absolute+relative slack so split sums still match the all-sign pattern."""

    return _SIGN_FLIP_ABS_EPS + _SIGN_FLIP_REL_EPS * max(1.0, abs(observed))


def exact_sign_flip_permutation_p(
    deltas: Sequence[float],
    *,
    seed: int = _DEFAULT_INFERENTIAL_SEED,
) -> float:
    """Two-sided sign-flip permutation p-value for paired deltas.

    Exhaustive over all 2^n sign patterns when n≤20. Larger n uses a
    20000-draw Monte Carlo with a fixed seed. Monte Carlo p-values use
    (1 + extreme) / (1 + draws) so a finite draw cannot report p=0.
    This is a measurement, not a claim unlock.
    """

    values = _require_numeric_sequence("deltas", deltas)
    if not values:
        raise ConfigurationError("exact_sign_flip_permutation_p requires at least one delta.")
    observed = abs(sum(values))
    n = len(values)
    if n <= _EXACT_SIGN_FLIP_MAX_N:
        return _exhaustive_sign_flip_count(values, observed) / float(1 << n)
    return _monte_carlo_sign_flip_p(values, observed, seed)


def _monte_carlo_sign_flip_p(values: Sequence[float], observed: float, seed: int) -> float:
    rng = RNGManager(seed=int(seed), namespace="sign_flip_permutation")
    count = 0
    for _ in range(_MONTE_CARLO_SIGN_FLIPS):
        total = 0.0
        for value in values:
            total += value if rng.randrange(2) == 0 else -value
        if abs(total) + _sign_flip_match_eps(observed) >= observed:
            count += 1
    return (1 + count) / (1 + _MONTE_CARLO_SIGN_FLIPS)


def _exhaustive_sign_flip_count(values: Sequence[float], observed: float) -> int:
    count = 0
    n = len(values)
    for mask in range(1 << n):
        total = 0.0
        for index, value in enumerate(values):
            total += value if (mask >> index) & 1 else -value
        if abs(total) + _sign_flip_match_eps(observed) >= observed:
            count += 1
    return count


def _signed_sums(values: Sequence[float]) -> list[float]:
    n = len(values)
    out = [0.0] * (1 << n)
    for mask in range(1 << n):
        total = 0.0
        for index, value in enumerate(values):
            total += value if (mask >> index) & 1 else -value
        out[mask] = total
    return out


def meet_in_the_middle_sign_flip_p(deltas: Sequence[float]) -> float:
    """Exact two-sided sign-flip p for n≤40 via split enumeration.

    Default ``exact_sign_flip_permutation_p`` is unchanged (exhaustive n≤20,
    Monte Carlo otherwise) so published campaign pins stay stable.
    """

    values = _require_numeric_sequence("deltas", deltas)
    if not values:
        raise ConfigurationError("meet_in_the_middle_sign_flip_p requires at least one delta.")
    n = len(values)
    if n > _MEET_IN_THE_MIDDLE_MAX_N:
        raise ConfigurationError(
            f"meet_in_the_middle_sign_flip_p supports n<= {_MEET_IN_THE_MIDDLE_MAX_N}, got {n}."
        )
    observed = abs(sum(values))
    return _meet_in_the_middle_count(values, observed) / float(1 << n)


def _meet_in_the_middle_count(values: Sequence[float], observed: float) -> int:
    n = len(values)
    if n <= 1:
        return _exhaustive_sign_flip_count(values, observed)
    n1 = n // 2
    left = _signed_sums(values[:n1])
    right = sorted(_signed_sums(values[n1:]))
    threshold = observed - _sign_flip_match_eps(observed)
    if threshold <= 0.0:
        return 1 << n
    lo_bound = -threshold
    hi_bound = threshold
    count = 0
    m = len(right)
    for left_sum in left:
        # |L+R| >= observed - eps  <=>  R >= hi_bound-L  or  R <= lo_bound-L
        hi_start = _bisect_left(right, hi_bound - left_sum)
        lo_end = _bisect_right(right, lo_bound - left_sum)
        count += (m - hi_start) + lo_end
    return count


def _bisect_left(sorted_values: Sequence[float], target: float) -> int:
    low = 0
    high = len(sorted_values)
    while low < high:
        mid = (low + high) // 2
        if sorted_values[mid] < target:
            low = mid + 1
        else:
            high = mid
    return low


def _bisect_right(sorted_values: Sequence[float], target: float) -> int:
    low = 0
    high = len(sorted_values)
    while low < high:
        mid = (low + high) // 2
        if sorted_values[mid] <= target:
            low = mid + 1
        else:
            high = mid
    return low


def sign_flip_permutation_detail(
    deltas: Sequence[float],
    *,
    seed: int = _DEFAULT_INFERENTIAL_SEED,
    method: Literal["auto", "exhaustive", "meet_in_the_middle", "monte_carlo"] = "auto",
) -> SignFlipPermutationDetail:
    """Report p together with the method. Auto matches ``exact_sign_flip_permutation_p``."""

    values = _require_numeric_sequence("deltas", deltas)
    if not values:
        raise ConfigurationError("sign_flip_permutation_detail requires at least one delta.")
    n = len(values)
    observed = abs(sum(values))
    resolved = method
    if method == "auto":
        resolved = "exhaustive" if n <= _EXACT_SIGN_FLIP_MAX_N else "monte_carlo"
    if resolved == "exhaustive":
        if n > _EXACT_SIGN_FLIP_MAX_N:
            raise ConfigurationError("exhaustive sign-flip is limited to n<=20.")
        count = _exhaustive_sign_flip_count(values, observed)
        return SignFlipPermutationDetail(
            p=count / float(1 << n),
            n=n,
            method="exhaustive",
            n_patterns=1 << n,
            censored_floor=False,
            floor=None,
        )
    if resolved == "meet_in_the_middle":
        p_value = meet_in_the_middle_sign_flip_p(values)
        return SignFlipPermutationDetail(
            p=p_value,
            n=n,
            method="meet_in_the_middle",
            n_patterns=1 << n,
            censored_floor=False,
            floor=None,
        )
    if resolved != "monte_carlo":
        raise ConfigurationError(
            'sign_flip method must be "auto", "exhaustive", "meet_in_the_middle", or "monte_carlo".'
        )
    p_value = _monte_carlo_sign_flip_p(values, observed, seed)
    floor = 1.0 / (1 + _MONTE_CARLO_SIGN_FLIPS)
    return SignFlipPermutationDetail(
        p=p_value,
        n=n,
        method="monte_carlo",
        n_patterns=_MONTE_CARLO_SIGN_FLIPS,
        censored_floor=True,
        floor=floor,
    )


def _percentile(sorted_values: Sequence[float], quantile: float) -> float:
    if not sorted_values:
        return 0.0
    if quantile <= 0.0:
        return sorted_values[0]
    if quantile >= 1.0:
        return sorted_values[-1]
    position = quantile * (len(sorted_values) - 1)
    low = int(math.floor(position))
    high = int(math.ceil(position))
    if low == high:
        return sorted_values[low]
    fraction = position - low
    return sorted_values[low] * (1.0 - fraction) + sorted_values[high] * fraction


def _bca_mean(values: Sequence[float]) -> float:
    # A one-ulp change can move tied resamples across the strict bias cutoff.
    # Use the same accurate reduction for observed, bootstrap and jackknife means.
    return math.fsum(values) / len(values)


def _bootstrap_means(
    values: Sequence[float],
    *,
    resamples: int,
    seed: int,
    bca: bool,
) -> list[float]:
    average = _bca_mean if bca else _mean_of
    rng = RNGManager(seed=int(seed), namespace="bootstrap_paired")
    n = len(values)
    means: list[float] = []
    for _ in range(resamples):
        draw = [values[rng.randrange(n)] for _ in range(n)]
        means.append(average(draw))
    return means


def _bca_acceleration(values: Sequence[float]) -> float:
    n = len(values)
    if n < 2:
        return 0.0
    total = _bca_mean(values) * n
    jack = [(total - values[index]) / (n - 1) for index in range(n)]
    center = _bca_mean(jack)
    cubed = math.fsum((center - item) ** 3 for item in jack)
    squared = math.fsum((center - item) ** 2 for item in jack)
    if squared <= 0.0:
        return 0.0
    return cast(float, cubed / (6.0 * (squared**1.5)))


def bootstrap_ci_paired(
    deltas: Sequence[float],
    *,
    method: Literal["bca", "percentile", "studentized"] = "bca",
    resamples: int = 10000,
    seed: int = _DEFAULT_INFERENTIAL_SEED,
    confidence: float = 0.95,
) -> tuple[float, float]:
    """Paired-delta CI for the mean.

    BCa uses math.fsum and the original strict less-than bias convention.
    The RNG, interpolation and confidence level retain the campaign protocol.
    ``studentized`` is the percentile-t bootstrap (opt-in).
    """

    values = _require_numeric_sequence("deltas", deltas)
    if not values:
        raise ConfigurationError("bootstrap_ci_paired requires at least one delta.")
    if not all(math.isfinite(value) for value in values):
        raise ConfigurationError("bootstrap deltas must be finite.")
    if method not in {"bca", "percentile", "studentized"}:
        raise ConfigurationError(
            'bootstrap_ci_paired method must be "bca", "percentile", or "studentized".'
        )
    if resamples < 1:
        raise ConfigurationError("resamples must be >= 1.")
    if not 0.0 < confidence < 1.0:
        raise ConfigurationError("confidence must be in (0, 1).")
    theta = _bca_mean(values) if method == "bca" else _mean_of(values)
    if len(values) == 1:
        return (theta, theta)
    if method == "studentized":
        return _studentized_bootstrap_ci(
            values, resamples=resamples, seed=seed, confidence=confidence
        )
    boots = sorted(_bootstrap_means(values, resamples=resamples, seed=seed, bca=method == "bca"))
    alpha = (1.0 - confidence) / 2.0
    if method == "percentile":
        return (_percentile(boots, alpha), _percentile(boots, 1.0 - alpha))
    less = sum(1 for item in boots if item < theta)
    proportion = less / len(boots)
    if proportion <= 0.0 or proportion >= 1.0:
        return (_percentile(boots, alpha), _percentile(boots, 1.0 - alpha))
    z0 = _norm_ppf(proportion)
    acceleration = _bca_acceleration(values)

    def _adjusted(tail: float) -> float:
        z_tail = _norm_ppf(tail)
        denom = 1.0 - acceleration * (z0 + z_tail)
        if denom == 0.0:
            return tail
        return _norm_cdf(z0 + (z0 + z_tail) / denom)

    low_q = min(max(_adjusted(alpha), 0.0), 1.0)
    high_q = min(max(_adjusted(1.0 - alpha), 0.0), 1.0)
    if low_q > high_q:
        low_q, high_q = high_q, low_q
    return (_percentile(boots, low_q), _percentile(boots, high_q))


def _sample_mean_se(values: Sequence[float]) -> tuple[float, float]:
    n = len(values)
    theta = _mean_of(values)
    if n < 2:
        return theta, 0.0
    variance = sum((item - theta) ** 2 for item in values) / (n - 1)
    if variance <= 0.0:
        return theta, 0.0
    return theta, math.sqrt(variance / n)


def _studentized_bootstrap_ci(
    values: Sequence[float],
    *,
    resamples: int,
    seed: int,
    confidence: float,
) -> tuple[float, float]:
    theta, se = _sample_mean_se(values)
    if se <= 0.0:
        return (theta, theta)
    rng = RNGManager(seed=int(seed), namespace="bootstrap_studentized")
    n = len(values)
    t_star: list[float] = []
    for _ in range(resamples):
        draw = [values[rng.randrange(n)] for _ in range(n)]
        _mean_star, se_star = _sample_mean_se(draw)
        if se_star <= 0.0:
            continue
        t_star.append((_mean_star - theta) / se_star)
    if len(t_star) < 2:
        return (theta, theta)
    t_star.sort()
    alpha = (1.0 - confidence) / 2.0
    t_lo = _percentile(t_star, alpha)
    t_hi = _percentile(t_star, 1.0 - alpha)
    low = theta - t_hi * se
    high = theta - t_lo * se
    if low > high:
        low, high = high, low
    return (low, high)


def holm_correction(p_values: Sequence[float]) -> tuple[float, ...]:
    """Holm step-down adjusted p-values, returned in the original order."""

    values = _require_numeric_sequence("p_values", p_values)
    if any(value < 0.0 or value > 1.0 for value in values):
        raise ConfigurationError("p_values must lie in [0, 1].")
    count = len(values)
    if count == 0:
        return ()
    order = sorted(range(count), key=lambda index: (values[index], index))
    adjusted = [0.0] * count
    running = 0.0
    for rank, index in enumerate(order):
        running = min(1.0, max(running, (count - rank) * values[index]))
        adjusted[index] = running
    return tuple(adjusted)



# --- Equivalence testing: two one-sided t tests (TOST) ---
# Equivalence is the alternative hypothesis here. The null is that the mean
# lies at or beyond a preregistered bound; it is rejected only when both
# one-sided tests reject at alpha. The p-value of the procedure is the larger
# of the two one-sided p-values, and the decision is identical to the
# (1 - 2 alpha) t interval lying strictly inside the bounds. Bounds may be
# asymmetric, which is the case for ratio margins taken to the log scale.
# Each one-sided test runs at alpha, not alpha / 2: the two nulls are
# disjoint, so at most one of them can be true.
def student_t_sf(t: float, df: int) -> float:
    """Upper tail P(T > t) of Student's t with ``df`` degrees of freedom.

    Uses P(|T| > |t|) = I_x(df/2, 1/2) with x = df / (df + t^2), the same
    incomplete-beta identity behind ``student_t_quantile``.

    Accuracy: the result is not correctly rounded. Against a 60-digit
    incomplete-beta reference, the smallest float t with
    ``student_t_sf(t, df) < 0.05`` lies 102.3 ulp below (df 38) to 73.4 ulp
    above (df 39) the exact 0.95 quantile at df 31 to 39, the E1 gate's dfs
    (df 37: 22.9 below, df 35: 29.6 below). ``one_sample_tost`` decides with
    this rule, so in a band |dt| * se wide around a bound (at most about
    2.3e-14 * se; 2 to 3 ulp of a mean near log 1.8 at se 0.012) its
    decision can differ from the exact one, in either direction depending
    on df. That band is the registered rule's accuracy limit; the verdict
    adapter takes the same decision, so the two copies never split there.
    Over df 1 to 59 the largest departure is 237.9 ulp. In a scan that puts
    samples on the band on purpose (n = 32 to 40, the centre stepped one
    float at a time across the m = 0.5 lower bound, 400 samples per df),
    25 of 3,600 decisions differ from the exact TOST: 20 equivalent by this
    rule only (df 31 to 38) and 5 not equivalent by this rule only (df 39),
    the direction following the sign of the threshold error. The band is
    set by se, not by the mean: at most about 2.3e-14 * se at the E1 dfs
    and about 5.3e-14 * se over df 1 to 59 (df 52). A correctly rounded
    comparison of the tail with alpha near the threshold would close it,
    but would change gate outputs inside the band, so it is not part of
    the registered rule.
    """

    if isinstance(df, bool) or not isinstance(df, int) or df < 1:
        raise ConfigurationError("df must be an integer >= 1")
    value = float(t)
    if math.isnan(value):
        raise ConfigurationError("t must not be NaN")
    if math.isinf(value):
        return 0.0 if value > 0 else 1.0
    tail = 0.5 * _regularized_incomplete_beta(df / 2.0, 0.5, df / (df + value * value))
    return tail if value > 0.0 else 1.0 - tail


def _sqrt_of_fraction(value: Fraction) -> float:
    """Correctly rounded float square root of a non-negative Fraction.

    The integer square root of the scaled value is rounded to odd (its last
    bit records whether the root was inexact), with more than twice the float
    precision, so the final int / int division rounds once and correctly.
    This is the construction the standard library statistics module uses
    for its float sqrt of a fraction. A root beyond the float range is inf.
    """

    num, den = value.numerator, value.denominator
    if num == 0:
        return 0.0
    q = (num.bit_length() - den.bit_length() - _SQRT_BITS) // 2
    if q >= 0:
        root = math.isqrt(num // (den << 2 * q))
        root |= root * root * (den << 2 * q) != num
        try:
            return float(root << q)
        except OverflowError:
            # Beyond the float range (a t from a subnormal spread): the IEEE
            # result of the rounding is inf, which encode_tost_statistic and
            # student_t_sf already handle.
            return math.inf
    root = math.isqrt((num << -2 * q) // den)
    root |= root * root * den != num << -2 * q
    return root / (1 << -q)


_SQRT_BITS = 2 * 53 + 3


def _signed_sqrt_ratio(numerator: Fraction, variance_of_mean: Fraction) -> float:
    """numerator / sqrt(variance_of_mean) from exact inputs, rounded once at the square root.

    Zero spread follows the module's zero-spread rule: 0 when the numerator
    is 0, else an infinity of the numerator's sign.
    """

    if numerator == 0:
        return 0.0
    if variance_of_mean == 0:
        return math.copysign(math.inf, numerator)
    return math.copysign(_sqrt_of_fraction(numerator * numerator / variance_of_mean), numerator)


@dataclass(frozen=True, slots=True)
class _Moments:
    """Sample mean and SD, plus the exact moments when the float ones are not accurate.

    ``exact_mean`` and ``exact_variance`` are None when the two-pass float
    moments hold to working precision; then ``mean`` and ``sd`` are those
    float values. Otherwise they are the exact rational mean and sample
    variance of the float values, and ``mean`` and ``sd`` are their correctly
    rounded floats.
    """

    data: list[float]
    mean: float
    sd: float
    df: int
    exact_mean: Fraction | None = None
    exact_variance: Fraction | None = None


def _mean_sd_df(values: Sequence[float]) -> _Moments:
    data = _require_numeric_sequence("values", values)
    if any(not math.isfinite(item) for item in data):
        raise ConfigurationError("values must be finite.")
    n = len(data)
    if n < 2:
        raise ConfigurationError("a one-sample t procedure needs at least 2 values.")
    first = data[0]
    if all(item == first for item in data):
        # An exactly constant sample has mean ``first`` and spread exactly 0.
        # fsum(data) / n need not round back to ``first`` (n * first is
        # rounded, then divided), which would leave a spurious one-ulp spread
        # and a finite t of sqrt(n - 1) for a sample sitting on a bound.
        return _Moments(data, first, 0.0, n - 1)
    try:
        mean = math.fsum(data) / n
        squares = math.fsum((item - mean) * (item - mean) for item in data)
    except OverflowError as exc:
        raise ConfigurationError("values are too large for a finite mean and variance.") from exc
    variance = squares / (n - 1)
    if not (math.isfinite(mean) and math.isfinite(variance)):
        raise ConfigurationError("values are too large for a finite mean and variance.")
    # Two-pass check: the exact sum of squares about the float mean exceeds
    # the one about the exact mean by (sum(x) - n * mean)^2 / n. When that
    # term is below the rounding of the float sum of squares, the float mean
    # and SD are kept unchanged. Otherwise the float mean is too coarse for
    # the spread (a sample a few ulps wide), and the moments are taken
    # exactly: t and the interval then use the exact mean, not its rounding.
    exact = [Fraction(item) for item in data]
    total = sum(exact, Fraction(0))
    residual = total - n * Fraction(mean)
    if squares > 0.0 and float(Fraction(squares) - residual * residual / n) == squares:
        return _Moments(data, mean, math.sqrt(variance), n - 1)
    exact_mean = total / n
    exact_variance = sum(((item - exact_mean) ** 2 for item in exact), Fraction(0)) / (n - 1)
    return _Moments(data, float(exact_mean), _sqrt_of_fraction(exact_variance), n - 1, exact_mean, exact_variance)


def _shifted(moments: _Moments, offset: float, bound: float | None = None) -> float:
    """Interval end mean + offset.

    The end is mean + offset rounded to the nearest float, except when that
    rounding would move it across or onto a bound a strict comparison is made
    against. With exact moments the end is computed exactly and rounded
    toward the mean, which keeps every strict comparison with a float bound
    equal to the comparison with the exact end. When the exact interval holds
    no float, the two rounded ends cross (low end above high end); each still
    compares with any float bound exactly as its exact value. With float
    moments the nearest float is kept unless it lands on ``bound`` while the
    unrounded end lies strictly inside; then the end is the adjacent float on
    the inside, so the strict interval rule at ``bound`` is exact.
    """

    centre = moments.mean if moments.exact_mean is None else moments.exact_mean
    end = Fraction(centre) + Fraction(offset)
    rounded = moments.mean + offset if moments.exact_mean is None else float(end)
    if moments.exact_mean is None and rounded != bound:
        return rounded
    if offset < 0.0 and Fraction(rounded) < end:
        return math.nextafter(rounded, math.inf)
    if offset > 0.0 and Fraction(rounded) > end:
        return math.nextafter(rounded, -math.inf)
    return rounded


def _check_alpha(alpha: float) -> float:
    value = float(alpha)
    if not math.isfinite(value) or not 0.0 < value < 0.5:
        raise ConfigurationError("alpha must lie in (0, 0.5).")
    return value


def ratio_scale_end(log_value: float) -> float:
    """exp of a log-scale interval end, for the ratio-scale report columns.

    ``math.exp`` raises OverflowError above about 709.78. Such an end has
    no float on the ratio scale, so it is refused with ConfigurationError
    (fail-closed, the repo's refusal contract) rather than reported as inf,
    which canonical JSON records cannot hold. The E1 gate and the verdict
    adapter both call this function, so they refuse the same samples with
    the same message.
    """

    try:
        return math.exp(float(log_value))
    except OverflowError as exc:
        raise ConfigurationError("log interval end is too large for the ratio scale.") from exc


def one_sample_t_interval(values: Sequence[float], confidence: float) -> tuple[float, float]:
    """Two-sided Student t interval for the mean at ``confidence``."""

    level = float(confidence)
    if not math.isfinite(level) or not 0.0 < level < 1.0:
        raise ConfigurationError("confidence must lie in (0, 1).")
    moments = _mean_sd_df(values)
    half = student_t_quantile(moments.df, 0.5 + level / 2.0) * moments.sd / math.sqrt(len(moments.data))
    return (_shifted(moments, -half), _shifted(moments, half))



def encode_tost_statistic(value: float) -> JsonValue:
    """Canonical JSON form of a one-sample TOST t statistic.

    Finite values stay as JSON numbers. Zero sample spread makes
    (mean - bound) / se infinite for a bound the common value is not on;
    that is a real TOST decision input (both one-sided tests reduce to
    whether the common value lies strictly inside the bounds), not a
    payload error. Infinity is
    written as the tagged form ``{"$float": "inf"}`` or
    ``{"$float": "-inf"}`` so a gate record can be content-addressed
    without inventing a finite t.
    """

    number = float(value)
    if math.isfinite(number):
        return number
    if math.isinf(number):
        return {"$float": "inf" if number > 0.0 else "-inf"}
    raise ConfigurationError("TOST t statistic must not be NaN.")


@dataclass(frozen=True, slots=True)
class OneSampleTOSTResult:
    """Both one-sided tests of a one-sample TOST, with the matching interval."""

    n: int
    df: int
    mean: float
    sd: float
    standard_error: float
    lower_bound: float
    upper_bound: float
    alpha: float
    t_lower: float
    t_upper: float
    p_lower: float
    p_upper: float
    ci_low: float
    ci_high: float

    @property
    def p_value(self) -> float:
        """TOST p-value: the larger of the two one-sided p-values."""

        return max(self.p_lower, self.p_upper)

    @property
    def equivalent(self) -> bool:
        return self.p_lower < self.alpha and self.p_upper < self.alpha

    @property
    def ci_level(self) -> float:
        return 1.0 - 2.0 * self.alpha

    def to_record(self) -> dict[str, JsonValue]:
        return {
            "test": "one_sample_tost",
            "n": self.n,
            "df": self.df,
            "mean": self.mean,
            "sd": self.sd,
            "standard_error": self.standard_error,
            "lower_bound": self.lower_bound,
            "upper_bound": self.upper_bound,
            "alpha": self.alpha,
            "t_lower": encode_tost_statistic(self.t_lower),
            "t_upper": encode_tost_statistic(self.t_upper),
            "p_lower": self.p_lower,
            "p_upper": self.p_upper,
            "p_value": self.p_value,
            "ci_level": self.ci_level,
            "ci_low": self.ci_low,
            "ci_high": self.ci_high,
            "equivalent": self.equivalent,
        }


def one_sample_tost(
    values: Sequence[float],
    lower_bound: float,
    upper_bound: float,
    *,
    alpha: float = 0.05,
) -> OneSampleTOSTResult:
    """Two one-sided t tests that the mean lies inside (lower_bound, upper_bound).

    H0 lower: mean <= lower_bound, tested with t_lower = (mean - lower) / se.
    H0 upper: mean >= upper_bound, tested with t_upper = (mean - upper) / se.
    Equivalence is declared when both one-sided p-values are below ``alpha``.
    With zero spread (an exactly constant sample) the t statistic of a side
    is infinite when the common value differs from that bound, and 0 when it
    equals the bound (0/0 taken as t = 0 and p = 1/2, which does not reject).
    The decision therefore reduces to whether the common value lies strictly
    inside the bounds. For a sample only a few ulps wide the float mean is
    too coarse for the spread; the moments are then exact (see
    ``_mean_sd_df``) and each t is rounded once from the exact mean minus the
    bound. scipy 1.18.1 ``ttest_1samp(x, v)`` follows its float mean in both
    cases: for a constant sample it returns a NaN statistic and p-value only
    when that mean rounds back to the common value (``[1.0] * 3``) and a
    finite t otherwise (``[v] * 7`` with v = 0.5877866649021191 gives
    t = sqrt(6), two-sided p = 0.0498); for ``[v] * 6 + [nextafter(v, inf)]``
    it gives t = sqrt(7), two-sided p = 0.0382, where the exact t is 1.

    Reporting limit: on the exact path the half-width is the rounded
    standard error times the quantile. When var / n is below the smallest
    subnormal the standard error rounds to 0.0 and the reported 90%
    interval collapses to the rounded mean (``[0.0, 5e-324]`` gives
    ``ci_low == ci_high == 0.0`` while the 95% interval of
    ``one_sample_t_interval`` is ``(-4e-323, 4.4e-323)``). The decision is
    unaffected: it is taken from t, which is rounded once from the exact
    moments. No log-ratio sample reaches this range.
    """

    a = _check_alpha(alpha)
    low = float(lower_bound)
    high = float(upper_bound)
    if not (math.isfinite(low) and math.isfinite(high)) or not low < high:
        raise ConfigurationError("bounds must be finite with lower_bound < upper_bound.")
    moments = _mean_sd_df(values)
    data, mean, sd, df = moments.data, moments.mean, moments.sd, moments.df
    if moments.exact_mean is not None and moments.exact_variance is not None:
        # Exact moments: each t is rounded once from exact (mean - bound) and
        # exact var / n, so a spread of a few ulps keeps its true t.
        variance_of_mean = moments.exact_variance / len(data)
        se = _sqrt_of_fraction(variance_of_mean)
        t_lower = _signed_sqrt_ratio(moments.exact_mean - Fraction(low), variance_of_mean)
        t_upper = _signed_sqrt_ratio(moments.exact_mean - Fraction(high), variance_of_mean)
        half = student_t_quantile(df, 1.0 - a) * se
    else:
        se = sd / math.sqrt(len(data))
        if se > 0.0:
            t_lower = (mean - low) / se
            t_upper = (mean - high) / se
            half = student_t_quantile(df, 1.0 - a) * se
        else:
            t_lower = math.copysign(math.inf, mean - low) if mean != low else 0.0
            t_upper = math.copysign(math.inf, mean - high) if mean != high else 0.0
            half = 0.0
    p_lower = student_t_sf(t_lower, df)
    # P(T < t_upper) taken as the upper tail at -t_upper: no 1 - x cancellation.
    p_upper = student_t_sf(-t_upper, df)
    return OneSampleTOSTResult(
        n=len(data),
        df=df,
        mean=mean,
        sd=sd,
        standard_error=se,
        lower_bound=low,
        upper_bound=high,
        alpha=a,
        t_lower=t_lower,
        t_upper=t_upper,
        p_lower=p_lower,
        p_upper=p_upper,
        ci_low=_shifted(moments, -half, low),
        ci_high=_shifted(moments, half, high),
    )

