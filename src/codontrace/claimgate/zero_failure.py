"""Pure-stdlib zero-failure bounds, CUSUM, exact McNemar, and detectability helpers.

Author: parvaz-jamie

Domain-agnostic statistical diagnostics extracted without external dependencies
or engine imports. All routines operate in arbitrary consistent units.

Verified references:
- Clopper, C. J., & Pearson, E. S. (1934). The use of confidence or fiducial
  limits illustrated in the case of the binomial. Biometrika 26(4):404-413.
  DOI: 10.1093/biomet/26.4.404.
- Hanley, J. A., & Lippman-Hand, A. (1983). If nothing goes wrong, is
  everything all right? Interpreting zero numerators. JAMA 249(13):1743-1745.
  DOI: 10.1001/jama.1983.03330370053031.
- Bayley, G. V., & Hammersley, J. M. (1946). The 'effective' number of
  independent observations in an autocorrelated time series. Supplement to the
  Journal of the Royal Statistical Society 8(2):184-197.
  DOI: 10.2307/2983560.
- Marriott, F. H. C., & Pope, J. A. (1954). Bias in the estimation of
  autocorrelations. Biometrika 41(3-4):390-402.
  DOI: 10.1093/biomet/41.3-4.390.
- Kendall, M. G. (1954). Note on bias in the estimation of autocorrelation.
  Biometrika 41(3-4):403-404.
- Kish, L. (1965). Survey Sampling. New York: John Wiley & Sons.
  ISBN: 978-0-471-48900-9.
- Wilks, S. S. (1941). Determination of sample sizes for setting tolerance
  limits. The Annals of Mathematical Statistics 12(1):91-96.
  DOI: 10.1214/aoms/1177731788.
- Howard, S. R., Ramdas, A., McAuliffe, J. D., & Sekhon, J. S. (2021).
  Time-uniform, nonparametric, nonasymptotic confidence sequences. The Annals
  of Statistics 49(2):1055-1080. DOI: 10.1214/20-AOS1991.
- Page, E. S. (1954). Continuous inspection schemes. Biometrika 41(1-2):100-115.
  DOI: 10.1093/biomet/41.1-2.100.
- Johnson, R. A., & Bagshaw, M. (1974). The effect of serial correlation on the
  performance of cusum tests. Technometrics 16(1):103-112.
  DOI: 10.1080/00401706.1974.10489155.
- McNemar, Q. (1947). Note on the sampling error of the difference between
  correlated proportions or percentages. Psychometrika 12(2):153-157.
  DOI: 10.1007/BF02295996.
- Haldane, J. B. S. (1956). The estimation and significance of the logarithm of
  a ratio of frequencies. Annals of Human Genetics 20:309-311.
- Anscombe, F. J. (1956). On estimating binomial response relations.
  Biometrika 43:461-464.
- U.S. Department of Defense (2009). MIL-HDBK-1823A: Nondestructive Evaluation
  System Reliability Assessment; Berens, A. P. (1989). NDE Reliability Data
  Analysis. ASM Handbook, Vol. 17, ASM International, pp. 689-701.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

__all__ = [
    "CusumResult",
    "DetectabilityFrontierResult",
    "DetectabilityPoint",
    "McNemarResult",
    "anytime_valid_zero_failure_upper",
    "cusum_two_sided",
    "effective_sample_size_ar1",
    "effective_sample_size_cluster",
    "evaluate_detectability_frontier",
    "exact_mcnemar_test",
    "exact_zero_numerator_upper",
    "exact_zero_numerator_upper_eff",
    "lag1_autocorr_marriott_pope",
    "lag1_autocorrelation",
    "rule_of_three_upper",
    "wilks_zero_violation_content",
]

_SQRT2 = math.sqrt(2.0)
_LN2 = math.log(2.0)


def _require_strict_int(value: int, name: str, *, min_value: int | None = None) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{name} must be a strict int, got {value!r} ({type(value).__name__})")
    if min_value is not None and value < min_value:
        raise ValueError(f"{name} must be >= {min_value}, got {value}")
    return value


def _require_finite_float(value: float, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be numeric, got {value!r} ({type(value).__name__})")
    out = float(value)
    if not math.isfinite(out):
        raise ValueError(f"{name} must be finite, got {value!r}")
    return out


def _norm_cdf(x: float) -> float:
    return 0.5 * math.erfc(-x / _SQRT2)


def exact_zero_numerator_upper(n: int, alpha: float = 0.05) -> float:
    """Exact one-sided Clopper-Pearson upper bound on failure probability for ``0/n``.

    Uses ``-expm1(log(alpha) / n)`` for full floating-point precision through
    ``n >= 1e17`` without catastrophic cancellation. Valid under i.i.d.
    Bernoulli trials; for serially correlated or clustered runs, use
    ``exact_zero_numerator_upper_eff`` as a heuristic sensitivity bound or
    evaluate at the independent session/cluster level.
    """
    n_i = _require_strict_int(n, "n", min_value=1)
    alpha_f = _require_finite_float(alpha, "alpha")
    if not (0.0 < alpha_f < 1.0):
        raise ValueError(f"alpha must lie strictly in (0, 1), got {alpha_f}")
    return -math.expm1(math.log(alpha_f) / float(n_i))


def exact_zero_numerator_upper_eff(n_eff: float, alpha: float = 0.05) -> float:
    """Clopper-Pearson ``0/n_eff`` upper bound using a finite effective sample size.

    Evaluates ``-expm1(log(alpha) / n_eff)`` for finite ``n_eff >= 1.0``. This
    is a sensitivity approximation substituting heuristic ``n_eff`` (e.g.,
    Bayley-Hammersley or Kish) into the exact i.i.d. formula, NOT an exact
    finite-sample tail guarantee for correlated binary sequences.
    """
    n_f = _require_finite_float(n_eff, "n_eff")
    if n_f < 1.0:
        raise ValueError(f"n_eff must be >= 1.0, got {n_f}")
    alpha_f = _require_finite_float(alpha, "alpha")
    if not (0.0 < alpha_f < 1.0):
        raise ValueError(f"alpha must lie strictly in (0, 1), got {alpha_f}")
    return -math.expm1(math.log(alpha_f) / n_f)


def rule_of_three_upper(n: int) -> float:
    """Hanley & Lippman-Hand (1983) Rule-of-Three approximation ``3 / n``.

    Approximates the one-sided ``95%`` upper confidence bound for ``0/n`` i.i.d.
    trials. Overstates/diverges for small ``n`` (e.g., ``3/3 = 1.0`` vs exact
    ``0.63160``, and exceeds ``1.0`` for ``n < 3``) and assumes independence.
    """
    n_i = _require_strict_int(n, "n", min_value=1)
    return 3.0 / float(n_i)


def anytime_valid_zero_failure_upper(
    n: int,
    alpha: float = 0.05,
    prior_a: float = 1.0,
    prior_b: float = 1.0,
) -> float:
    """Anytime-valid Beta-binomial mixture martingale upper bound for ``0/n``.

    Under ``X_1, ..., X_n ~ i.i.d. Bernoulli(p)`` and a ``Beta(a, b)`` mixing
    distribution, ``M_n(p) = B(X + a, n - X + b) / (B(a, b) * p^X * (1 - p)^(n - X))``
    is a nonnegative martingale with ``E_p[M_n(p)] = 1`` for every ``p in (0, 1)``.
    By Ville's maximal inequality (Howard, Ramdas, McAuliffe, & Sekhon, 2021),
    ``P_p(exists t >= 1 : M_t(p) >= 1 / alpha) <= alpha``. Observing ``X = 0``
    yields the exact closed-form anytime-valid upper confidence sequence bound:

        ``u_n = -expm1((log(alpha) + log(B(a, n + b) / B(a, b))) / n)``.

    For the uniform prior ``Beta(1, 1)``, ``B(1, n + 1) / B(1, 1) = 1 / (n + 1)``,
    giving ``u_n = 1 - (alpha / (n + 1))^(1 / n)``, which holds uniformly across
    optional stopping times and is strictly wider than fixed-``N``
    Clopper-Pearson ``1 - alpha^(1 / n)``.
    """
    n_i = _require_strict_int(n, "n", min_value=1)
    alpha_f = _require_finite_float(alpha, "alpha")
    if not (0.0 < alpha_f < 1.0):
        raise ValueError(f"alpha must lie strictly in (0, 1), got {alpha_f}")
    a_f = _require_finite_float(prior_a, "prior_a")
    b_f = _require_finite_float(prior_b, "prior_b")
    if a_f <= 0.0:
        raise ValueError(f"prior_a must be > 0, got {a_f}")
    if b_f <= 0.0:
        raise ValueError(f"prior_b must be > 0, got {b_f}")
    log_beta_ratio = (
        math.lgamma(float(n_i) + b_f)
        + math.lgamma(a_f + b_f)
        - math.lgamma(b_f)
        - math.lgamma(float(n_i) + a_f + b_f)
    )
    return -math.expm1((math.log(alpha_f) + log_beta_ratio) / float(n_i))


def wilks_zero_violation_content(n: int, confidence: float = 0.95) -> float:
    """Distribution-free one-sided Wilks (1941) population content for ``0/n``.

    Returns the lower bound ``p = (1 - confidence)**(1 / n)`` on the population
    proportion falling at or below the maximum of ``n`` i.i.d. continuous
    observations at the specified confidence level. Satisfies
    ``wilks_zero_violation_content(n, 1 - alpha) == 1 - exact_zero_numerator_upper(n, alpha)``.
    """
    n_i = _require_strict_int(n, "n", min_value=1)
    conf_f = _require_finite_float(confidence, "confidence")
    if not (0.0 < conf_f < 1.0):
        raise ValueError(f"confidence must lie strictly in (0, 1), got {conf_f}")
    return math.exp(math.log(1.0 - conf_f) / float(n_i))


def effective_sample_size_ar1(n: int, rho1: float) -> float:
    """Stationary AR(1) effective sample size heuristic (Bayley & Hammersley, 1946).

    Computes ``n * (1 - rho1) / (1 + rho1)`` clamped to ``[1.0, float(n)]`` so
    negative lag-1 autocorrelation cannot artificially inflate ``n_eff`` past
    the actual number of observed steps. Rejects ``|rho1| >= 1.0``.

    Note: this is an asymptotic mean-variance heuristic for continuous
    stationary ``AR(1)`` processes, NOT an exact tail bound for binary ``0/N``
    zero-numerator failure-rate inference. For short series (small ``n``), pair
    with ``lag1_autocorr_marriott_pope`` because sample ``r_1`` is biased
    downward.
    """
    n_i = _require_strict_int(n, "n", min_value=1)
    r = _require_finite_float(rho1, "rho1")
    if abs(r) >= 1.0:
        raise ValueError(f"rho1 must satisfy |rho1| < 1.0 for stationarity, got {r}")
    raw = float(n_i) * (1.0 - r) / (1.0 + r)
    return max(1.0, min(float(n_i), raw))


def effective_sample_size_cluster(n_clusters: int, cluster_size: int, icc: float) -> float:
    """Kish exchangeable-cluster effective sample size ``N / (1 + (m - 1) * icc)``."""
    k_c = _require_strict_int(n_clusters, "n_clusters", min_value=1)
    m_c = _require_strict_int(cluster_size, "cluster_size", min_value=1)
    rho = _require_finite_float(icc, "icc")
    if not (0.0 <= rho <= 1.0):
        raise ValueError(f"icc must lie in [0, 1], got {rho}")
    n_total = float(k_c * m_c)
    deff = 1.0 + float(m_c - 1) * rho
    return n_total / deff


def lag1_autocorrelation(values: Sequence[float]) -> float:
    """Sample lag-1 autocorrelation; returns ``0.0`` for ``len < 2`` or zero variance."""
    cleaned = [_require_finite_float(v, f"values[{i}]") for i, v in enumerate(values)]
    n = len(cleaned)
    if n < 2:
        return 0.0
    mean = math.fsum(cleaned) / float(n)
    denom = math.fsum((x - mean) ** 2 for x in cleaned)
    if denom == 0.0:
        return 0.0
    numer = math.fsum((cleaned[i] - mean) * (cleaned[i - 1] - mean) for i in range(1, n))
    return numer / denom


def lag1_autocorr_marriott_pope(values: Sequence[float]) -> float:
    """Bias-corrected lag-1 autocorrelation (Marriott & Pope, 1954; Kendall, 1954).

    Inverts the leading ``O(n^-1)`` stationary ``AR(1)`` sample-mean bias
    approximation ``E[r_1] ~ rho - (1 + 3 * rho) / n`` to yield
    ``r1_mp = (n * r1 + 1) / (n - 3)`` for ``n >= 4``, clamped strictly to
    ``(-1 + 1e-9, 1 - 1e-9)`` for stationarity-safe downstream use.

    Note: for small samples (``n = 4..8``), the factor ``(n / (n - 3))^2``
    inflates variance by ``2.56x..16x`` and frequently saturates at the
    stationarity clamp (collapsing ``N_eff`` to ``1.0``); prefer ``n >= 15-20``
    for reliable bias-corrected ``rho_1`` estimates.
    """
    cleaned = [_require_finite_float(v, f"values[{i}]") for i, v in enumerate(values)]
    n = len(cleaned)
    if n < 4:
        raise ValueError(f"values must have length >= 4 for Marriott-Pope bias correction, got {n}")
    r1 = lag1_autocorrelation(cleaned)
    r1_mp = (float(n) * r1 + 1.0) / float(n - 3)
    bound = 1.0 - 1e-9
    return max(-bound, min(bound, r1_mp))


@dataclass(frozen=True, slots=True)
class CusumResult:
    """Trajectory, episode FAR, trend, and autocorrelation diagnostics for CUSUM."""

    s_pos: tuple[float, ...]
    s_neg: tuple[float, ...]
    alarm_indices: tuple[int, ...]
    episode_start_indices: tuple[int, ...]
    first_alarm_index: int | None
    far_per_1000: float
    far_per_period: float
    episode_far_per_1000: float
    episode_far_per_period: float
    step_exceedance_per_1000: float
    period_steps: int
    clean_step_count: int
    reset_on_alarm: bool
    rho1: float
    rho1_detrended: float
    ar1_warning: bool
    linear_trend_slope: float
    linear_trend_r2: float
    linear_trend_warning: bool
    sigma0_effective: float
    k: float
    h: float


def cusum_two_sided(
    residuals: Sequence[float],
    sigma0: float,
    k: float = 0.5,
    h: float = 5.0,
    sigma0_floor: float = 0.25,
    *,
    reset_on_alarm: bool = True,
    reset_on_unmask: bool = False,
    freeze_while_masked: bool = False,
    clean_mask: Sequence[bool] | None = None,
    period_steps: int = 288,
) -> CusumResult:
    """Two-sided tabular CUSUM (Page, 1954) with reset/episode FAR and trend split.

    Nominal i.i.d. ``N(0, 1)`` reference values with ``reset_on_alarm=True``
    are ``ARL_0 ~ 465-500`` for ``(k=0.5, h=5.0)`` (``far_per_1000 ~ 2.0-2.15``)
    and ``ARL_0 ~ 168`` for ``(k=0.5, h=4.0)``. When ``reset_on_alarm=True``,
    ``S_t^+`` and ``S_t^-`` are logged prior to reset and then zeroed after
    each threshold crossing; when ``False``, trajectories accumulate continuously
    while ``episode_start_indices`` tracks distinct alarm-episode onsets.

    ``period_steps`` scales the episode false-alarm rate to ``far_per_period`` /
    ``episode_far_per_period`` (default ``288``, corresponding to one 24-hour
    window at 5-minute intervals).

    When ``clean_mask`` is supplied, ``episode_far_per_1000``,
    ``episode_far_per_period``, ``step_exceedance_per_1000``, ``rho1``, and the
    trend/AR(1) diagnostics are evaluated strictly over clean steps (returning
    ``nan`` for FAR rates if zero clean steps remain, and ``nan`` for ``rho1``
    if ``n_clean >= 2`` with zero contiguous clean pairs). By default
    (``reset_on_unmask=False, freeze_while_masked=False``), ``S_t^+``/``S_t^-``
    accumulate continuously across masked steps so persistent faults straddling
    a mask are not delayed; ``alarm_indices``, ``episode_start_indices``, and
    ``first_alarm_index`` still include masked steps unless
    ``freeze_while_masked=True`` skips updating the accumulator during masked
    intervals (preserving pre-mask clean buildup while ignoring masked spikes).
    Setting ``reset_on_unmask=True`` zeroes ``S_t^+``/``S_t^-`` on
    ``False -> True`` transitions of ``clean_mask``; combining
    ``freeze_while_masked=True`` with ``reset_on_unmask=True`` both skips
    masked-step updates and discards pre-mask buildup upon unmasking. On gappy
    clean series, lag-1 autocorrelation uses the missing-pair ratio
    ``c1 / c0`` (Parzen, 1963; Dunsmuir & Robinson, 1981), which is not
    guaranteed positive-definite on finite samples and is clamped to
    ``[-(1 - 1e-9), 1 - 1e-9]``. Deterministic linear drift
    is separated from serial correlation via OLS linear detrending over true
    step indices of the clean series: ``linear_trend_warning`` flags
    ``R^2 >= 0.5`` with total span
    ``|slope| * (clean_indices[-1] - clean_indices[0]) >= 0.5 * sigma0_effective``,
    while ``ar1_warning`` tests ``math.isfinite(rho1_detrended) and abs(rho1_detrended) >= 0.1``
    (Johnson & Bagshaw, 1974).
    """
    res = [_require_finite_float(r, f"residuals[{i}]") for i, r in enumerate(residuals)]
    if not res:
        raise ValueError("residuals must be non-empty")
    sig0 = _require_finite_float(sigma0, "sigma0")
    if sig0 < 0.0:
        raise ValueError(f"sigma0 must be >= 0, got {sig0}")
    sig_floor = _require_finite_float(sigma0_floor, "sigma0_floor")
    if sig_floor <= 0.0:
        raise ValueError(f"sigma0_floor must be > 0, got {sig_floor}")
    k_f = _require_finite_float(k, "k")
    if k_f < 0.0:
        raise ValueError(f"k must be >= 0, got {k_f}")
    h_f = _require_finite_float(h, "h")
    if h_f <= 0.0:
        raise ValueError(f"h must be > 0, got {h_f}")
    p_steps = _require_strict_int(period_steps, "period_steps", min_value=1)
    if not isinstance(reset_on_alarm, bool):
        raise TypeError(f"reset_on_alarm must be a strict bool, got {reset_on_alarm!r}")
    if not isinstance(reset_on_unmask, bool):
        raise TypeError(f"reset_on_unmask must be a strict bool, got {reset_on_unmask!r}")
    if not isinstance(freeze_while_masked, bool):
        raise TypeError(f"freeze_while_masked must be a strict bool, got {freeze_while_masked!r}")

    if clean_mask is None:
        clean_indices = list(range(len(res)))
    else:
        if len(clean_mask) != len(res):
            raise ValueError(
                f"clean_mask length ({len(clean_mask)}) must match residuals length ({len(res)})"
            )
        for i, flag in enumerate(clean_mask):
            if not isinstance(flag, bool):
                raise TypeError(
                    f"clean_mask[{i}] must be a strict bool, got {flag!r} ({type(flag).__name__})"
                )
        clean_indices = [i for i, flag in enumerate(clean_mask) if flag]

    sigma_eff = max(sig0, sig_floor)
    s_pos_list: list[float] = []
    s_neg_list: list[float] = []
    alarms: list[int] = []
    episode_starts: list[int] = []
    s_p = 0.0
    s_n = 0.0
    in_alarm_prev = False
    prev_clean = True
    for idx, r in enumerate(res):
        is_clean = True if clean_mask is None else clean_mask[idx]
        if reset_on_unmask and is_clean and not prev_clean:
            s_p = 0.0
            s_n = 0.0
            in_alarm_prev = False
        if freeze_while_masked and not is_clean:
            s_pos_list.append(s_p)
            s_neg_list.append(s_n)
            prev_clean = is_clean
            continue
        z = r / sigma_eff
        s_p = max(0.0, s_p + z - k_f)
        s_n = max(0.0, s_n - z - k_f)
        s_pos_list.append(s_p)
        s_neg_list.append(s_n)
        if max(s_p, s_n) > h_f:
            alarms.append(idx)
            if reset_on_alarm:
                episode_starts.append(idx)
                s_p = 0.0
                s_n = 0.0
                in_alarm_prev = False
            else:
                if not in_alarm_prev:
                    episode_starts.append(idx)
                in_alarm_prev = True
        else:
            in_alarm_prev = False
        prev_clean = is_clean

    clean_set = set(clean_indices)
    n_clean = len(clean_indices)
    if n_clean > 0:
        clean_alarms = sum(1 for i in alarms if i in clean_set)
        clean_episodes = sum(1 for i in episode_starts if i in clean_set)
        n_c_f = float(n_clean)
        step_exc_1000 = (float(clean_alarms) / n_c_f) * 1000.0
        ep_far_1000 = (float(clean_episodes) / n_c_f) * 1000.0
        ep_far_period = (float(clean_episodes) / n_c_f) * float(p_steps)
    else:
        step_exc_1000 = math.nan
        ep_far_1000 = math.nan
        ep_far_period = math.nan

    def _contiguous_rho1(idx_seq: Sequence[int], vals: Sequence[float]) -> float:
        n_v = len(vals)
        if n_v < 2:
            return 0.0
        mean_v = math.fsum(vals) / float(n_v)
        denom_v = math.fsum((v - mean_v) ** 2 for v in vals)
        pairs = [
            (vals[pos] - mean_v) * (vals[pos - 1] - mean_v)
            for pos in range(1, n_v)
            if idx_seq[pos] == idx_seq[pos - 1] + 1
        ]
        if not pairs:
            return math.nan
        if denom_v == 0.0:
            return 0.0
        if len(pairs) == n_v - 1:
            return math.fsum(pairs) / denom_v
        c1 = math.fsum(pairs) / float(len(pairs))
        c0 = denom_v / float(n_v)
        return max(-1.0 + 1e-9, min(1.0 - 1e-9, c1 / c0))

    clean_vals = [res[i] for i in clean_indices]
    rho1_raw = _contiguous_rho1(clean_indices, clean_vals)
    slope = 0.0
    r2 = 0.0
    rho1_det = rho1_raw
    linear_warn = False
    if n_clean >= 3:
        t_mean = math.fsum(float(i) for i in clean_indices) / float(n_clean)
        y_mean = math.fsum(clean_vals) / float(n_clean)
        s_tt = math.fsum((float(i) - t_mean) ** 2 for i in clean_indices)
        s_ty = math.fsum(
            (float(i) - t_mean) * (y - y_mean) for i, y in zip(clean_indices, clean_vals, strict=True)
        )
        s_yy = math.fsum((y - y_mean) ** 2 for y in clean_vals)
        if s_tt > 0.0 and s_yy > 0.0:
            slope = s_ty / s_tt
            intercept = y_mean - slope * t_mean
            detrended = [
                y - (intercept + slope * float(i)) for i, y in zip(clean_indices, clean_vals, strict=True)
            ]
            ss_res = math.fsum(d * d for d in detrended)
            r2 = max(0.0, min(1.0, 1.0 - (ss_res / s_yy)))
            if ss_res <= 1e-24 * max(1.0, s_yy):
                has_contig = any(
                    clean_indices[pos] == clean_indices[pos - 1] + 1
                    for pos in range(1, n_clean)
                )
                rho1_det = 0.0 if has_contig else math.nan
            else:
                rho1_det = _contiguous_rho1(clean_indices, detrended)
            span = float(clean_indices[-1] - clean_indices[0])
            linear_warn = (r2 >= 0.5) and (abs(slope) * span >= 0.5 * sigma_eff)

    return CusumResult(
        s_pos=tuple(s_pos_list),
        s_neg=tuple(s_neg_list),
        alarm_indices=tuple(alarms),
        episode_start_indices=tuple(episode_starts),
        first_alarm_index=alarms[0] if alarms else None,
        far_per_1000=ep_far_1000,
        far_per_period=ep_far_period,
        episode_far_per_1000=ep_far_1000,
        episode_far_per_period=ep_far_period,
        step_exceedance_per_1000=step_exc_1000,
        period_steps=p_steps,
        clean_step_count=n_clean,
        reset_on_alarm=reset_on_alarm,
        rho1=rho1_raw,
        rho1_detrended=rho1_det,
        ar1_warning=math.isfinite(rho1_det) and abs(rho1_det) >= 0.1,
        linear_trend_slope=slope,
        linear_trend_r2=r2,
        linear_trend_warning=linear_warn,
        sigma0_effective=sigma_eff,
        k=k_f,
        h=h_f,
    )


@dataclass(frozen=True, slots=True)
class McNemarResult:
    """Exact two-sided binomial McNemar test result."""

    a: int
    b: int
    c: int
    d: int
    p_value: float
    odds_ratio: float
    haldane_anscombe_applied: bool


def exact_mcnemar_test(a: int, b: int, c: int, d: int) -> McNemarResult:
    """Exact two-sided binomial McNemar test (1947) on paired ``2x2`` counts.

    Evaluates exact binomial tail probabilities in log space using
    ``math.lgamma`` and log-sum-exp so arbitrarily large discordant totals
    (including ``b + c >= 1029``) never raise ``OverflowError`` and remain
    strictly finite. Applies the Haldane-Anscombe ``+0.5`` continuity
    correction (Haldane, 1956; Anscombe, 1956) to the paired odds ratio ONLY
    when ``b == 0`` or ``c == 0`` (yielding ``OR = 1.0`` by convention when
    ``b == c == 0``). The exact binomial p-value always remains uncorrected.
    """
    a_i = _require_strict_int(a, "a", min_value=0)
    b_i = _require_strict_int(b, "b", min_value=0)
    c_i = _require_strict_int(c, "c", min_value=0)
    d_i = _require_strict_int(d, "d", min_value=0)

    n_disc = b_i + c_i
    if n_disc == 0:
        p_val = 1.0
    else:
        m = min(b_i, c_i)
        ln_n_fact = math.lgamma(float(n_disc) + 1.0)
        n_ln2 = float(n_disc) * _LN2
        log_terms = [
            ln_n_fact - math.lgamma(float(i) + 1.0) - math.lgamma(float(n_disc - i) + 1.0) - n_ln2
            for i in range(m + 1)
        ]
        log_max = max(log_terms)
        log_tail = log_max + math.log(math.fsum(math.exp(lt - log_max) for lt in log_terms))
        p_val = 1.0 if log_tail >= -_LN2 else math.exp(_LN2 + log_tail)

    if b_i == 0 or c_i == 0:
        odds_ratio = (float(b_i) + 0.5) / (float(c_i) + 0.5)
        corrected = True
    else:
        odds_ratio = float(b_i) / float(c_i)
        corrected = False

    return McNemarResult(
        a=a_i,
        b=b_i,
        c=c_i,
        d=d_i,
        p_value=p_val,
        odds_ratio=odds_ratio,
        haldane_anscombe_applied=corrected,
    )


@dataclass(frozen=True, slots=True)
class DetectabilityPoint:
    """Single evaluated perturbation magnitude and its analytical POD."""

    delta: float
    pod: float


@dataclass(frozen=True, slots=True)
class DetectabilityFrontierResult:
    """Unit-generic analytical Gaussian POD(delta) detectability frontier."""

    points: tuple[DetectabilityPoint, ...]
    deltas: tuple[float, ...]
    pod_at_delta: tuple[float, ...]
    far_at_zero: float
    high_far_warning: bool
    mdf_90: float | None
    mdf_90_pos: float | None
    mdf_90_neg: float | None
    blind_band: tuple[float, float]
    target_pod: float


def evaluate_detectability_frontier(
    deltas: Sequence[float],
    tolerance: float = 5.0,
    sigma: float = 0.25,
    bias: float = 0.0,
    target_pod: float = 0.90,
    *,
    baseline_value: float | None = None,
    clamp_bounds: tuple[float, float] | None = None,
) -> DetectabilityFrontierResult:
    """Evaluate analytical Gaussian ``POD(delta)`` across shift magnitudes.

    Operates in arbitrary consistent units. For unclipped observations,
    ``Y = bias + delta + eps`` with ``eps ~ N(0, sigma**2)`` triggers an alarm
    when ``|Y| > tolerance``. When ``baseline_value`` and
    ``clamp_bounds = (lo, hi)`` are supplied, ``baseline_value + Y`` is clipped
    to ``[lo, hi]`` and alarms when ``|Y_clamped - baseline_value| > tolerance``.

    ``mdf_90`` (alias of ``mdf_90_pos``) and ``mdf_90_neg`` report directional
    **plug-in ``a_90``** point estimates (NOT confidence-bounded ``a_90/95``
    limits as defined in ``MIL-HDBK-1823A``): the smallest evaluated
    ``delta > 0`` and largest evaluated ``delta < 0`` achieving
    ``POD(delta) >= target_pod``. When ``far_at_zero = POD(0.0) >= target_pod``,
    ``high_far_warning`` is set to ``True`` and all MDF fields return ``None``.
    """
    ds = tuple(_require_finite_float(d, f"deltas[{i}]") for i, d in enumerate(deltas))
    if not ds:
        raise ValueError("deltas must be non-empty")
    tol = _require_finite_float(tolerance, "tolerance")
    if tol <= 0.0:
        raise ValueError(f"tolerance must be > 0, got {tol}")
    sig = _require_finite_float(sigma, "sigma")
    if sig < 0.0:
        raise ValueError(f"sigma must be >= 0, got {sig}")
    bias_f = _require_finite_float(bias, "bias")
    tgt = _require_finite_float(target_pod, "target_pod")
    if not (0.0 < tgt <= 1.0):
        raise ValueError(f"target_pod must lie in (0, 1], got {tgt}")

    bounds: tuple[float, float] | None = None
    base_val: float | None = None
    if clamp_bounds is not None:
        if baseline_value is None:
            raise ValueError("baseline_value must be provided when clamp_bounds is set")
        if len(clamp_bounds) != 2:
            raise ValueError("clamp_bounds must be a (lo, hi) pair")
        lo = _require_finite_float(clamp_bounds[0], "clamp_bounds[0]")
        hi = _require_finite_float(clamp_bounds[1], "clamp_bounds[1]")
        if lo >= hi:
            raise ValueError(f"clamp_bounds must satisfy lo < hi, got ({lo}, {hi})")
        base_val = _require_finite_float(baseline_value, "baseline_value")
        if not (lo <= base_val <= hi):
            raise ValueError(
                f"baseline_value ({base_val}) must lie within clamp_bounds ({lo}, {hi})"
            )
        bounds = (lo, hi)
    elif baseline_value is not None:
        base_val = _require_finite_float(baseline_value, "baseline_value")

    def _pod_single(delta: float) -> float:
        mu = bias_f + delta
        if bounds is not None and base_val is not None:
            lo_b, hi_b = bounds
            upper_thresh = base_val + tol
            lower_thresh = base_val - tol
            mu_y = base_val + mu
            if sig == 0.0:
                y_clamped = max(lo_b, min(hi_b, mu_y))
                return 1.0 if abs(y_clamped - base_val) > tol else 0.0
            if upper_thresh >= hi_b:
                p_upper = 0.0
            elif upper_thresh < lo_b:
                p_upper = 1.0
            else:
                p_upper = _norm_cdf((mu_y - upper_thresh) / sig)
            if lower_thresh <= lo_b:
                p_lower = 0.0
            elif lower_thresh > hi_b:
                p_lower = 1.0
            else:
                p_lower = _norm_cdf((lower_thresh - mu_y) / sig)
            return max(0.0, min(1.0, p_upper + p_lower))

        if sig == 0.0:
            return 1.0 if abs(mu) > tol else 0.0
        p_upper = _norm_cdf((mu - tol) / sig)
        p_lower = _norm_cdf((-tol - mu) / sig)
        return max(0.0, min(1.0, p_upper + p_lower))

    far_at_zero = _pod_single(0.0)
    high_far_warning = far_at_zero >= tgt
    pods = tuple(_pod_single(d) for d in ds)
    points = tuple(DetectabilityPoint(delta=d, pod=p) for d, p in zip(ds, pods, strict=True))

    if high_far_warning:
        mdf_pos: float | None = None
        mdf_neg: float | None = None
    else:
        pos_candidates = [pt.delta for pt in points if pt.delta > 0.0 and pt.pod >= tgt]
        neg_candidates = [pt.delta for pt in points if pt.delta < 0.0 and pt.pod >= tgt]
        mdf_pos = min(pos_candidates) if pos_candidates else None
        mdf_neg = max(neg_candidates) if neg_candidates else None

    return DetectabilityFrontierResult(
        points=points,
        deltas=ds,
        pod_at_delta=pods,
        far_at_zero=far_at_zero,
        high_far_warning=high_far_warning,
        mdf_90=mdf_pos,
        mdf_90_pos=mdf_pos,
        mdf_90_neg=mdf_neg,
        blind_band=(-tol - bias_f, tol - bias_f),
        target_pod=tgt,
    )
