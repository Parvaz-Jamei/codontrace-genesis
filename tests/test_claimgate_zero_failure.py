"""Unit and parity tests for pure-stdlib zero-failure and detectability helpers."""

from __future__ import annotations

import itertools
import math
import random

import pytest

from codontrace.claimgate.zero_failure import (
    CusumResult,
    DetectabilityFrontierResult,
    DetectabilityPoint,
    McNemarResult,
    anytime_valid_zero_failure_upper,
    cusum_two_sided,
    effective_sample_size_ar1,
    effective_sample_size_cluster,
    evaluate_detectability_frontier,
    exact_mcnemar_test,
    exact_zero_numerator_upper,
    exact_zero_numerator_upper_eff,
    lag1_autocorr_marriott_pope,
    lag1_autocorrelation,
    rule_of_three_upper,
    wilks_zero_violation_content,
)


@pytest.mark.parametrize(
    ("n", "expected"),
    [
        (3, 0.63160),
        (10, 0.25887),
        (30, 0.09503),
        (40, 0.07216),
        (59, 0.04951),
        (60, 0.04870),
        (100, 0.02951),
    ],
)
def test_exact_zero_numerator_upper_reference_values(n: int, expected: float) -> None:
    assert exact_zero_numerator_upper(n, alpha=0.05) == pytest.approx(expected, abs=1e-5)


def test_zero_numerator_high_n_eff_and_rule_of_three() -> None:
    u_16 = exact_zero_numerator_upper(10**16, alpha=0.05)
    assert u_16 == pytest.approx(2.995732273553991e-16, rel=1e-9)
    u_17 = exact_zero_numerator_upper(10**17, alpha=0.05)
    assert u_17 > 0.0
    assert u_17 == pytest.approx(2.995732273553991e-17, rel=1e-9)

    assert exact_zero_numerator_upper_eff(20.5, alpha=0.05) == pytest.approx(
        -math.expm1(math.log(0.05) / 20.5), rel=1e-12
    )
    assert exact_zero_numerator_upper_eff(59.0, alpha=0.05) == pytest.approx(
        exact_zero_numerator_upper(59, alpha=0.05), rel=1e-12
    )
    for bad_neff in (0.0, 0.5, -3.0, float("nan"), float("inf")):
        with pytest.raises(ValueError):
            exact_zero_numerator_upper_eff(bad_neff)

    assert rule_of_three_upper(3) == pytest.approx(1.0)
    assert rule_of_three_upper(60) == pytest.approx(0.05)
    assert rule_of_three_upper(100) == pytest.approx(0.03)
    with pytest.raises(ValueError):
        exact_zero_numerator_upper(0)
    with pytest.raises(TypeError):
        exact_zero_numerator_upper(True)
    with pytest.raises(ValueError):
        exact_zero_numerator_upper(10, alpha=0.0)
    with pytest.raises(ValueError):
        exact_zero_numerator_upper(10, alpha=1.0)
    with pytest.raises(ValueError):
        rule_of_three_upper(0)


def test_anytime_valid_zero_failure_ville_and_wilks() -> None:
    for n in (1, 3, 10, 40, 100):
        u_av = anytime_valid_zero_failure_upper(n, alpha=0.05)
        expected = -math.expm1(math.log(0.05 / float(n + 1)) / float(n))
        assert u_av == pytest.approx(expected, rel=1e-12)
        assert u_av > exact_zero_numerator_upper(n, alpha=0.05)

    # Non-uniform prior Beta(2, 5): B(2, n+5)/B(2, 5) = 5*6 / ((n+5)*(n+6)).
    u_beta = anytime_valid_zero_failure_upper(20, alpha=0.05, prior_a=2.0, prior_b=5.0)
    expected_beta = -math.expm1((math.log(0.05) + math.log(30.0 / (25.0 * 26.0))) / 20.0)
    assert u_beta == pytest.approx(expected_beta, rel=1e-12)

    # Seeded Monte Carlo Ville maximal-inequality check: P(exists t <= 50 : u_t < p) <= alpha.
    rng = random.Random(20261227)
    alpha = 0.05
    horizon = 50
    bounds = [anytime_valid_zero_failure_upper(t, alpha=alpha) for t in range(1, horizon + 1)]
    n_paths = 10_000
    for true_p in (0.10, 0.15):
        violations = 0
        for _ in range(n_paths):
            for t in range(horizon):
                if rng.random() < true_p:
                    break
                if bounds[t] < true_p:
                    violations += 1
                    break
        assert (violations / float(n_paths)) <= alpha
    # Non-vacuous crossing check at p = 0.15 (crosses below 0.15 at t = 42).
    assert bounds[41] < 0.15
    assert bounds[40] >= 0.15

    with pytest.raises(ValueError):
        anytime_valid_zero_failure_upper(0)
    with pytest.raises(ValueError):
        anytime_valid_zero_failure_upper(10, prior_a=0.0)
    with pytest.raises(ValueError):
        anytime_valid_zero_failure_upper(10, prior_b=-1.0)

    assert wilks_zero_violation_content(59, 0.95) == pytest.approx(0.95049, abs=1e-5)
    assert wilks_zero_violation_content(59, 0.95) == pytest.approx(
        1.0 - exact_zero_numerator_upper(59, alpha=0.05), rel=1e-12
    )
    with pytest.raises(ValueError):
        wilks_zero_violation_content(10, 1.0)


def test_effective_sample_sizes_and_marriott_pope() -> None:
    assert effective_sample_size_ar1(40, 0.0) == pytest.approx(40.0)
    assert effective_sample_size_ar1(40, 0.5) == pytest.approx(40.0 * 0.5 / 1.5)
    assert effective_sample_size_ar1(40, -0.5) == pytest.approx(40.0)
    assert effective_sample_size_ar1(10, 0.99) == pytest.approx(1.0)
    for bad_rho in (-1.0, 1.0, 1.2, float("nan"), float("inf")):
        with pytest.raises(ValueError):
            effective_sample_size_ar1(20, bad_rho)

    assert effective_sample_size_cluster(3, 10, 0.0) == pytest.approx(30.0)
    assert effective_sample_size_cluster(3, 10, 0.2) == pytest.approx(30.0 / (1.0 + 9.0 * 0.2))
    assert effective_sample_size_cluster(3, 10, 1.0) == pytest.approx(3.0)
    with pytest.raises(ValueError):
        effective_sample_size_cluster(3, 10, -0.05)

    assert lag1_autocorrelation([]) == 0.0
    assert lag1_autocorrelation([1.0]) == 0.0
    assert lag1_autocorrelation([2.0, 2.0, 2.0, 2.0]) == 0.0

    short_ar1 = [1.0, 0.8, 0.6, 0.4, 0.2, 0.0, -0.2, -0.4]
    r1_biased = lag1_autocorrelation(short_ar1)
    r1_mp = lag1_autocorr_marriott_pope(short_ar1)
    expected_mp = max(-1.0 + 1e-9, min(1.0 - 1e-9, (8.0 * r1_biased + 1.0) / 5.0))
    assert r1_mp == pytest.approx(expected_mp, rel=1e-12)
    assert r1_mp > r1_biased
    with pytest.raises(ValueError):
        lag1_autocorr_marriott_pope([1.0, 2.0, 3.0])


def test_cusum_drift_vs_ar1_reset_and_period_steps() -> None:
    drift = [0.25 * (i + 1) for i in range(25)]
    res = cusum_two_sided(drift, sigma0=0.05, k=0.5, h=5.0, sigma0_floor=0.25, period_steps=60)
    assert isinstance(res, CusumResult)
    assert res.sigma0_effective == 0.25
    assert res.period_steps == 60
    assert res.reset_on_alarm is True
    assert res.first_alarm_index is not None
    inst_first = next(i for i, r in enumerate(drift) if abs(r) > 5.0)
    assert res.first_alarm_index < inst_first
    assert res.rho1 > 0.5
    assert res.linear_trend_warning is True
    assert res.linear_trend_r2 == pytest.approx(1.0, abs=1e-12)
    assert res.rho1_detrended == pytest.approx(0.0, abs=1e-12)
    assert res.ar1_warning is False
    assert res.episode_far_per_1000 == pytest.approx(res.far_per_1000)
    assert res.episode_far_per_1000 == pytest.approx(res.step_exceedance_per_1000)
    assert res.far_per_period == pytest.approx((len(res.episode_start_indices) / len(drift)) * 60.0)
    assert res.episode_far_per_period == pytest.approx(res.far_per_period)

    # Pure stationary AR(1) residuals flag ar1_warning without linear_trend_warning.
    rng_ar = random.Random(4242)
    ar1: list[float] = [0.0]
    for _ in range(399):
        ar1.append(0.75 * ar1[-1] + rng_ar.gauss(0.0, 0.5))
    res_ar = cusum_two_sided(ar1, sigma0=1.0, k=0.5, h=5.0, period_steps=288)
    assert res_ar.ar1_warning is True
    assert abs(res_ar.rho1_detrended) >= 0.5
    assert res_ar.linear_trend_warning is False

    # reset_on_alarm=False records 1 episode onset vs multiple step exceedances.
    res_no_reset = cusum_two_sided(drift, sigma0=0.25, k=0.5, h=5.0, reset_on_alarm=False)
    assert len(res_no_reset.episode_start_indices) == 1
    assert len(res_no_reset.alarm_indices) > 1
    assert res_no_reset.step_exceedance_per_1000 > res_no_reset.episode_far_per_1000

    # Seeded i.i.d. N(0, 1) matches nominal ARL_0 ~ 465-500 (FAR/1000 ~ 2.0-2.15).
    rng = random.Random(195405)
    iid = [rng.gauss(0.0, 1.0) for _ in range(40_000)]
    res_iid = cusum_two_sided(iid, sigma0=1.0, k=0.5, h=5.0, reset_on_alarm=True)
    assert 1.5 <= res_iid.episode_far_per_1000 <= 2.6
    assert res_iid.linear_trend_warning is False
    assert res_iid.ar1_warning is False

    # clean_mask excludes fault tail and yields nan when zero clean steps remain.
    mask = [True] * 2 + [False] * (len(drift) - 2)
    res_masked = cusum_two_sided(drift, sigma0=0.25, k=0.5, h=5.0, clean_mask=mask)
    assert res_masked.clean_step_count == 2
    assert res_masked.episode_far_per_1000 == 0.0
    res_empty = cusum_two_sided(drift, sigma0=0.25, k=0.5, h=5.0, clean_mask=[False] * len(drift))
    assert math.isnan(res_empty.episode_far_per_1000)
    assert math.isnan(res_empty.far_per_period)

    with pytest.raises(ValueError):
        cusum_two_sided([], sigma0=1.0)
    with pytest.raises(ValueError):
        cusum_two_sided([0.1, 0.2], sigma0=1.0, period_steps=0)
    with pytest.raises(TypeError):
        cusum_two_sided([0.1, 0.2], sigma0=1.0, reset_on_alarm=1)


def test_exact_mcnemar_test_small_and_large_discordant() -> None:
    r1 = exact_mcnemar_test(5, 10, 0, 5)
    assert isinstance(r1, McNemarResult)
    assert r1.p_value == pytest.approx(2.0 / 1024.0, rel=1e-12)
    assert r1.haldane_anscombe_applied is True
    assert r1.odds_ratio == pytest.approx(10.5 / 0.5)

    r2 = exact_mcnemar_test(10, 6, 3, 10)
    assert r2.haldane_anscombe_applied is False
    assert r2.odds_ratio == pytest.approx(2.0)
    assert 0.0 < r2.p_value <= 1.0

    r3 = exact_mcnemar_test(10, 0, 0, 10)
    assert r3.p_value == 1.0
    assert r3.haldane_anscombe_applied is True
    assert r3.odds_ratio == pytest.approx(1.0)

    r_sym = exact_mcnemar_test(0, 514, 515, 0)
    assert math.isfinite(r_sym.p_value)
    assert r_sym.p_value == pytest.approx(1.0, abs=1e-9)

    r_big = exact_mcnemar_test(0, 1000, 100, 0)
    n_disc = 1100
    ln_n = math.lgamma(n_disc + 1)
    n_ln2 = n_disc * math.log(2.0)
    log_terms = [ln_n - math.lgamma(i + 1) - math.lgamma(n_disc - i + 1) - n_ln2 for i in range(101)]
    lm = max(log_terms)
    expected_p = 2.0 * math.exp(lm + math.log(math.fsum(math.exp(lt - lm) for lt in log_terms)))
    assert math.isfinite(r_big.p_value)
    assert r_big.p_value > 0.0
    assert r_big.p_value == pytest.approx(expected_p, rel=1e-12)

    with pytest.raises(ValueError):
        exact_mcnemar_test(-1, 0, 0, 0)
    with pytest.raises(TypeError):
        exact_mcnemar_test(0, False, 0, 0)


def test_evaluate_detectability_frontier_generic_and_clamped() -> None:
    deltas = [-10.0, -5.0, -4.0, -3.5, -3.0, -2.0, 0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0]
    f = evaluate_detectability_frontier(deltas, tolerance=5.0, sigma=0.25, bias=-2.0, target_pod=0.90)
    assert isinstance(f, DetectabilityFrontierResult)
    assert all(isinstance(pt, DetectabilityPoint) for pt in f.points)
    assert tuple(pt.delta for pt in f.points) == f.deltas
    assert tuple(pt.pod for pt in f.points) == f.pod_at_delta
    assert f.target_pod == 0.90
    assert f.blind_band == pytest.approx((-3.0, 7.0))
    assert f.high_far_warning is False
    assert f.far_at_zero < 1e-12

    zero_idx = deltas.index(0.0)
    assert all(b >= a for a, b in itertools.pairwise(f.pod_at_delta[zero_idx + 2 :]))
    assert f.mdf_90 == 8.0
    assert f.mdf_90_pos == 8.0
    assert f.mdf_90_neg == -3.5

    fine = [7.0 + 0.01 * i for i in range(60)]
    f_fine = evaluate_detectability_frontier(fine, tolerance=5.0, sigma=0.25, bias=-2.0, target_pod=0.90)
    expected_mdf = (5.0 - (-2.0)) + 1.2815515655 * 0.25
    assert f_fine.mdf_90 == pytest.approx(expected_mdf, abs=0.02)

    # High FAR at delta=0 suppresses MDF reporting.
    f_high_far = evaluate_detectability_frontier(
        [-10.0, 0.0, 10.0], tolerance=5.0, sigma=0.25, bias=6.0, target_pod=0.90
    )
    assert f_high_far.high_far_warning is True
    assert f_high_far.far_at_zero >= 0.90
    assert f_high_far.mdf_90 is None
    assert f_high_far.mdf_90_pos is None
    assert f_high_far.mdf_90_neg is None

    # Upper-rail clamping masks positive shifts completely.
    f_upper = evaluate_detectability_frontier(
        [-10.0, -6.0, -5.0, 0.0, 6.0, 10.0],
        tolerance=5.0,
        sigma=0.25,
        bias=0.0,
        target_pod=0.90,
        baseline_value=100.0,
        clamp_bounds=(0.0, 100.0),
    )
    assert f_upper.mdf_90_pos is None
    assert f_upper.mdf_90 is None
    assert f_upper.mdf_90_neg == -6.0
    assert f_upper.pod_at_delta[-1] == 0.0

    # Lower-rail clamping masks negative shifts completely.
    f_lower = evaluate_detectability_frontier(
        [-10.0, -6.0, 0.0, 6.0, 10.0],
        tolerance=5.0,
        sigma=0.25,
        bias=0.0,
        target_pod=0.90,
        baseline_value=0.0,
        clamp_bounds=(0.0, 100.0),
    )
    assert f_lower.mdf_90_neg is None
    assert f_lower.mdf_90_pos == 6.0
    assert f_lower.pod_at_delta[0] == 0.0

    # Zero-noise limit matches sharp step threshold.
    f_det = evaluate_detectability_frontier([4.9, 5.0, 5.1], tolerance=5.0, sigma=0.0, bias=0.0)
    assert f_det.pod_at_delta == (0.0, 0.0, 1.0)
    assert f_det.mdf_90 == 5.1

    with pytest.raises(ValueError):
        evaluate_detectability_frontier([])
    with pytest.raises(ValueError):
        evaluate_detectability_frontier([1.0], tolerance=0.0)
    with pytest.raises(ValueError):
        evaluate_detectability_frontier([1.0], sigma=-0.1)
    with pytest.raises(ValueError):
        evaluate_detectability_frontier([1.0], target_pod=0.0)
    with pytest.raises(ValueError):
        evaluate_detectability_frontier([1.0], clamp_bounds=(0.0, 100.0))
    with pytest.raises(ValueError):
        evaluate_detectability_frontier([1.0], baseline_value=10.0, clamp_bounds=(100.0, 0.0))
    with pytest.raises(ValueError):
        evaluate_detectability_frontier([1.0], baseline_value=101.0, clamp_bounds=(0.0, 100.0))


def test_cusum_unmask_modes_and_gappy_rho1() -> None:
    # Default (reset_on_unmask=False) preserves pre-mask buildup so a persistent fault
    # straddling a masked window is detected without reset delay.
    persist_res = [1.0, 1.0, 1.0, 1.0, 1.0]
    persist_mask = [True, True, False, True, True]
    c_default = cusum_two_sided(persist_res, sigma0=0.5, k=0.5, h=5.0, sigma0_floor=0.25, clean_mask=persist_mask)
    assert c_default.alarm_indices == (3,)
    c_zero = cusum_two_sided(
        persist_res, sigma0=0.5, k=0.5, h=5.0, sigma0_floor=0.25, clean_mask=persist_mask, reset_on_unmask=True
    )
    assert c_zero.alarm_indices == ()
    assert c_zero.s_pos[3] == 1.5

    # freeze_while_masked=True preserves pre-mask clean buildup while ignoring masked spikes.
    spike_res = [1.0, 10.0, 1.0, 1.0]
    spike_mask = [True, False, True, True]
    c_freeze = cusum_two_sided(
        spike_res, sigma0=0.5, k=0.5, h=5.0, sigma0_floor=0.25, clean_mask=spike_mask, freeze_while_masked=True
    )
    assert c_freeze.s_pos[1] == 1.5
    assert c_freeze.s_pos[2] == 3.0
    assert c_freeze.alarm_indices == ()

    # Sub-threshold buildup during masked fault steps (0..1) resets on unmask when reset_on_unmask=True.
    res = [1.0, 0.25, 0.625, 0.0, 0.0, 0.0]
    mask = [False, False, True, True, True, True]
    c_reset = cusum_two_sided(res, sigma0=0.25, k=0.5, h=5.0, sigma0_floor=0.25, clean_mask=mask, reset_on_unmask=True)
    assert c_reset.s_pos[2] == 2.0
    assert c_reset.episode_far_per_1000 == 0.0
    assert c_reset.alarm_indices == ()

    c_carry = cusum_two_sided(res, sigma0=0.25, k=0.5, h=5.0, sigma0_floor=0.25, clean_mask=mask, reset_on_unmask=False)
    assert c_carry.s_pos[2] == 6.0
    assert c_carry.alarm_indices == (2,)
    assert c_carry.episode_far_per_1000 > 0.0

    # Non-contiguous clean indices (0, 2, 4, 6) have zero contiguous (i-1, i) pairs => rho1 is NaN.
    alt_res = [1.0, 0.0, -1.0, 0.0, 1.0, 0.0, -1.0]
    alt_mask = [True, False, True, False, True, False, True]
    c_gap = cusum_two_sided(alt_res, sigma0=1.0, k=0.5, h=5.0, sigma0_floor=0.25, clean_mask=alt_mask)
    assert math.isnan(c_gap.rho1)
    assert math.isnan(c_gap.rho1_detrended)
    assert c_gap.ar1_warning is False

    # Constant values over non-contiguous indices still yield NaN (not 0.0).
    const_res = [1.0, 9.0, 1.0, 9.0, 1.0]
    const_mask = [True, False, True, False, True]
    c_const_gap = cusum_two_sided(const_res, sigma0=1.0, k=0.5, h=5.0, sigma0_floor=0.25, clean_mask=const_mask)
    assert math.isnan(c_const_gap.rho1)
    assert math.isnan(c_const_gap.rho1_detrended)
    assert c_const_gap.ar1_warning is False

    # Gappy contiguous pairs do not suffer missing-pair denominator attenuation,
    # and clamp inside (-1, 1) so downstream effective_sample_size_ar1 never raises.
    pair_res = [1.0, 1.0, 0.0, -1.0, -1.0, 0.0, 1.0, 1.0, 0.0, -1.0, -1.0]
    pair_mask = [True, True, False, True, True, False, True, True, False, True, True]
    c_pairs = cusum_two_sided(pair_res, sigma0=1.0, k=0.5, h=5.0, sigma0_floor=0.25, clean_mask=pair_mask)
    assert math.isclose(c_pairs.rho1, 1.0 - 1e-9, abs_tol=1e-12)
    assert effective_sample_size_ar1(8, c_pairs.rho1) >= 1.0

    # OLS detrending over gappy clean indices uses true step indices (0, 1, 5, 6), not compressed ranks.
    lin_res = [1.0, 3.0, 99.0, 99.0, 99.0, 11.0, 13.0]
    lin_mask = [True, True, False, False, False, True, True]
    c_lin = cusum_two_sided(lin_res, sigma0=1.0, k=0.5, h=5.0, sigma0_floor=0.25, clean_mask=lin_mask)
    assert math.isclose(c_lin.linear_trend_slope, 2.0, abs_tol=1e-12)
    assert math.isclose(c_lin.linear_trend_r2, 1.0, abs_tol=1e-12)
    assert c_lin.linear_trend_warning is True
    assert c_lin.rho1_detrended == 0.0

    with pytest.raises(TypeError):
        cusum_two_sided([0.1, 0.2], sigma0=1.0, reset_on_unmask=1)
    with pytest.raises(TypeError):
        cusum_two_sided([0.1, 0.2], sigma0=1.0, freeze_while_masked=1)

