"""JR5 phase 1: the prereg record matches its files and the seed blocks are clean."""

from __future__ import annotations

import hashlib
import json
import math
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from codontrace.claimgate.adapters.host_parasite import assert_claim_allowed
from codontrace.claimgate.domain import HOST_PARASITE
from codontrace.errors import ConfigurationError
from codontrace.preregistration import PreregistrationRecord
from codontrace.preregistration.manifest import hash_plan

ROOT = Path(__file__).resolve().parents[1]
PREREG_DIR = ROOT / "docs" / "prereg" / "jr5"


def _constants() -> dict[str, Any]:
    data: dict[str, Any] = json.loads((PREREG_DIR / "jr5_prereg_constants.json").read_text(encoding="utf-8"))
    return data


def _record() -> PreregistrationRecord:
    return PreregistrationRecord.from_json((PREREG_DIR / "record.json").read_text(encoding="utf-8"))


def _block(pair: list[int]) -> set[int]:
    lo, hi = pair
    assert lo <= hi
    return set(range(lo, hi + 1))


def test_record_matches_files() -> None:
    rec = _record()
    paths = [p for p, _ in rec.manifest.files]
    fresh = hash_plan(paths, root=ROOT, title=rec.manifest.title)
    assert fresh.files == rec.manifest.files
    assert fresh.digest == rec.manifest.digest


def test_record_covers_constants_and_docs() -> None:
    paths = {p for p, _ in _record().manifest.files}
    for name in (
        "PREREG.md",
        "MATING_TYPES_DESIGN_NOTE.md",
        "SUMMARY_SHA256_NOTE.md",
        "REFERENCES.md",
        "RED_QUEEN_CLAIM_PATH.md",
        "jr5_prereg_constants.json",
        "DEVIATIONS.md",
        "scripts/e1_power_sim.py",
    ):
        assert f"docs/prereg/jr5/{name}" in paths


def test_constants_well_formed() -> None:
    c = _constants()
    assert c["schema"] == "codontrace_jr5_prereg_constants_v1"
    assert len(c["base_commit"]) == 40
    assert set(c["typed_outcomes"]) == {
        "rq_consistent",
        "load_consistent",
        "diversity_without_rqd",
        "none",
        "inconclusive",
        "instrument_fail",
    }
    gated = c["gated_claim_flags"]["red_queen_proved"]
    assert gated["default"] is False
    assert len(gated["conditions"]) == 5
    assert (ROOT / gated["doc"]).is_file()
    assert c["host_n"]["primary"] == 200
    assert c["host_n"]["sensitivity"] == 50
    assert c["multiplicity"]["method"] == "holm"


def test_gate_bounds_follow_margin() -> None:
    gate = _constants()["gate_e1"]
    margin = gate["relative_margin"]
    assert gate["alpha"] == 0.05
    assert math.isclose(gate["ci_level"], 1 - 2 * gate["alpha"])
    for s in gate["sex_ratios"]:
        theory = 1.0 / (1.0 - s)
        assert math.isclose(gate["theoretical_cost"][str(s)], theory)
        lo, hi = gate["equivalence_bounds"][str(s)]
        assert math.isclose(lo, (1 - margin) * theory)
        assert math.isclose(hi, (1 + margin) * theory)
        assert lo > gate["must_exclude"]


def test_seed_blocks_do_not_touch_sealed() -> None:
    seeds = _constants()["seeds"]
    sealed: set[int] = set()
    for pair in seeds["sealed_ranges"]:
        sealed |= _block(pair)
    blocks = [
        _block(seeds[k])
        for k in ("confirmatory_block", "e1_calibration_block", "pilot_block", "realised_w_pilot_block")
    ]
    for block in blocks:
        assert not block & sealed
        assert min(block) >= 13001
    for i, a in enumerate(blocks):
        for b in blocks[i + 1 :]:
            assert not a & b


@pytest.mark.parametrize(
    "sealed",
    [
        0,
        101,
        508,
        701,
        708,
        1000,
        1009,
        8000,
        9001,
        9201,
        9224,
        9901,
        9922,
        9120,
        9601,
        9712,
        9807,
        10001,
        10576,
        11001,
        11384,
        12001,
        12240,
    ],
)
def test_known_sealed_seeds_listed(sealed: int) -> None:
    ranges = _constants()["seeds"]["sealed_ranges"]
    assert any(lo <= sealed <= hi for lo, hi in ranges)


def test_seed_counts_cover_design() -> None:
    c = _constants()
    conf = _block(c["seeds"]["confirmatory_block"])
    assert len(conf) >= c["e2"]["seeds_per_cell"]
    calib = _block(c["seeds"]["e1_calibration_block"])
    assert len(calib) >= c["gate_e1"]["populations_per_cell"] * len(c["gate_e1"]["sex_ratios"])


CLAIM_PATH_SHA256 = "1886fca4d04bc1c7f67118999a8c100532e3f0393b47fc9fdea29c11c7a960e8"
RANGE_RE = re.compile(r"`(\d+)\s*(?:\u2013|-|\u2026|\.\.\.)\s*(\d+)`")


def _prereg_text() -> str:
    return (PREREG_DIR / "PREREG.md").read_text(encoding="utf-8")


def _doc_seed_blocks(path: Path) -> list[tuple[int, int]]:
    """Backticked ranges on table rows and on lines that mention seeds."""
    out: list[tuple[int, int]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not (line.lstrip().startswith("|") or "seed" in line.lower()):
            continue
        for lo, hi in RANGE_RE.findall(line):
            out.append((int(lo), int(hi)))
    return out


def test_public_profile_blocks_red_queen_proved_without_jr5_verdict() -> None:
    """The host_parasite profile gate refuses the flag when no verified JR5 verdict is given.

    Basis: RED_QUEEN_CLAIM_PATH.md, gate 1. blocked_claims keeps the flag and
    assert_claim_allowed takes no verdict, so a caller without one always
    raises. This is the fail-closed default, not a permanent ban: the claim
    path is assert_jr5_red_queen_claim_allowed with a verdict where (a) to (e)
    hold (tests/test_jr5_phase2c_verdict_adapter.py).
    """
    assert "red_queen_proved" in HOST_PARASITE.blocked_claims
    with pytest.raises(ConfigurationError):
        assert_claim_allowed("red_queen_proved")


def test_prereg_seed_tables_do_not_overlap_across_preregs() -> None:
    docs = sorted((ROOT / "docs").rglob("*PREREG*.md"))
    blocks = {d.relative_to(ROOT).as_posix(): _doc_seed_blocks(d) for d in docs}
    assert set(blocks["docs/campaigns/rq_redesign_20260928/PREREG_V2.md"]) >= {
        (9001, 9096),
        (9101, 9120),
        (10001, 10576),
        (11001, 11384),
        (12001, 12240),
    }
    seeds = _constants()["seeds"]
    jr5 = {
        tuple(seeds[k]) for k in ("confirmatory_block", "e1_calibration_block", "pilot_block", "realised_w_pilot_block")
    }
    assert set(blocks["docs/prereg/jr5/PREREG.md"]) == jr5
    assert any(n.startswith("docs/handoff/") and "_PREREG_" in n for n in blocks)
    assert any(n.startswith("docs/HARD_EXPERIMENT_0") and "_PREREG" in n for n in blocks)
    names = sorted(blocks)
    for i, a in enumerate(names):
        for b in names[i + 1 :]:
            # A *_FA.md file beside its source is the same preregistration, not a second seed allocation.
            pa, pb = Path(a), Path(b)
            stems = {pa.stem, pb.stem}
            if pa.parent == pb.parent and any(s.endswith("_FA") and s[:-3] in stems for s in stems):
                continue
            for lo1, hi1 in blocks[a]:
                for lo2, hi2 in blocks[b]:
                    assert hi1 < lo2 or hi2 < lo1, (a, (lo1, hi1), b, (lo2, hi2))


def test_runs_total_rebuilds_from_grid() -> None:
    c = _constants()
    grid = c["grid"]
    total = sum(math.prod(cell.values()) for cell in grid.values())
    assert total == c["budget"]["runs_total"] == 3760
    assert math.prod(grid["e1"].values()) == c["budget"]["runs_e1"]
    alt = c["alternative_arms"]
    assert grid["mutation_load"]["seeds"] == alt["mutation_load"]["seeds_per_cell"]
    assert grid["mutation_load"]["mutation"] == len(alt["mutation_load"]["host_mutation_grid"])
    for name in ("uniform_tax", "recombination_off", "migration_on", "sex_ratio_0.25", "mutation_load"):
        assert grid[name]["host_n"] == len(alt[name]["host_n"])
    assert grid["e2"]["parasite_arms"] == len(c["parasite_arms"])
    long_runs = total - c["budget"]["runs_e1"]
    assert c["budget"]["runs_h100_N200"] + c["budget"]["runs_h100_N50"] == long_runs
    spg = c["timing_basis"]["seconds_per_generation"]
    h = c["horizon"]["floor"]
    gens = sum(c["gate_e1"]["generations"].values()) * grid["e1"]["seeds"]
    secs = c["budget"]["runs_h100_N200"] * h * spg["200"] + c["budget"]["runs_h100_N50"] * h * spg["50"]
    secs += gens * (spg["200"] + spg["50"])
    assert math.isclose(c["budget"]["cpu_hours_estimate"], secs / 3600, abs_tol=0.05)


def test_e1_horizon_keeps_p_below_cap_at_upper_bound() -> None:
    gate = _constants()["gate_e1"]
    p0 = gate["founder_uniparental_frequency"]
    cap = gate["horizon_max_expected_p"]
    for s in gate["sex_ratios"]:
        t = gate["generations"][str(s)]
        hi = gate["equivalence_bounds"][str(s)][1]

        def p_at(g: int, hi: float = hi) -> float:
            return 1.0 / (1.0 + math.exp(-(math.log(p0 / (1 - p0)) + g * math.log(hi))))

        assert p_at(t) < cap <= p_at(t + 1)
    lo, hi = gate["log_margin"]["low"], gate["log_margin"]["high"]
    assert math.isclose(lo, math.log(1 - gate["relative_margin"]))
    assert math.isclose(hi, math.log(1 + gate["relative_margin"]))
    assert gate["must_exclude_ci_level"] == 0.95
    assert gate["founder"] == "all_female_asexual"


def test_prereg_text_matches_json() -> None:
    c = _constants()
    text = _prereg_text()
    gate = c["gate_e1"]
    for s in gate["sex_ratios"]:
        lo, hi = gate["equivalence_bounds"][str(s)]
        assert f"inside [{lo:g}, {round(hi, 4):g}]" in text
        assert f"T = {gate['generations'][str(s)]}" in text
    assert f"TOST at alpha {gate['alpha']:g}" in text
    assert f"{gate['log_margin']['low']:.4f} / +{gate['log_margin']['high']:.4f}" in text.replace("\u2212", "-")
    assert f"at most {gate['exclusion_cap_fraction']:.0%}" in text
    seeds = c["seeds"]
    for k in ("confirmatory_block", "e1_calibration_block", "pilot_block", "realised_w_pilot_block"):
        lo, hi = seeds[k]
        assert f"`{lo}\u2013{hi}`" in text
    for lo, hi in seeds["sealed_ranges"]:
        assert f"{lo}-{hi}" in text
    boot = c["e2"]["bootstrap"]
    assert boot["method"] == "bca"
    assert f"BCa bootstrap interval ({boot['resamples']:,} resamples of seeds, bootstrap seed {boot['seed']})" in text
    assert f"{c['budget']['runs_total']:,} runs" in text
    assert len(c["multiplicity"]["primary_family"]) == 4
    assert "Holm across four E2 tests" in text
    assert f"{c['alternative_arms']['mutation_load']['seeds_per_cell']} seeds per cell" in text


def test_forbidden_claim_flags_pinned() -> None:
    c = _constants()
    assert c["forbidden_claim_flags"] == []
    assert c["claim_ceiling"] == "runtime_observation"


def test_holm_family_pinned() -> None:
    m = _constants()["multiplicity"]
    assert m["primary_family"] == ["e2_N200_high", "e2_N200_low", "e2_N50_high", "e2_N50_low"]
    assert m["family_alpha"] == 0.05
    assert m["e1_is_gate_not_claim"] is True


def test_claim_path_doc_pinned() -> None:
    data = (PREREG_DIR / "RED_QUEEN_CLAIM_PATH.md").read_bytes()
    assert hashlib.sha256(data).hexdigest() == CLAIM_PATH_SHA256


def test_bca_level_follows_holm_step_in_text_and_json() -> None:
    c = _constants()
    boot = c["e2"]["bootstrap"]
    family = c["multiplicity"]["primary_family"]
    alpha = c["multiplicity"]["family_alpha"]
    levels = [1 - alpha / (len(family) - i) for i in range(len(family))]
    assert boot["ci_level_rule"] == "bca_at_one_minus_holm_adjusted_alpha_of_step"
    assert all(math.isclose(a, b) for a, b in zip(boot["ci_level_by_holm_step"], levels, strict=True))
    first = f"{levels[0]:.2%}"
    claim = (PREREG_DIR / "RED_QUEEN_CLAIM_PATH.md").read_text(encoding="utf-8")
    for text in (_prereg_text(), claim):
        assert f"{first} at step 1" in text
    assert "bootstrap 95% interval (" not in claim
    assert boot["condition_c_ci_level"] == 0.95
    assert (
        "two-sided 95% intervals (10,000 resamples, seed 12345), the level that matches one-sided alpha 0.025" in claim
    )


def test_e1_estimator_is_bias_reduced() -> None:
    c = _constants()
    assert "bias_reduced" in c["gate_e1"]["estimator"]
    assert "a bias-reduced binomial GLM" in _prereg_text()
    assert c["power"]["e1"]["recheck_sd_N50_0.25"] == 0.127


# Reserved blocks listed by an earlier prereg that overlap another prereg's own
# block. Both are legacy and outside every JR5 block; they are kept, not reused.
LEGACY_OVERLAPS = {
    ("docs/campaigns/rq_redesign_20260928/PREREG_V2.md", (1000, 1009)): (
        "docs/experiments/2026-09-29/causal_tape/PREREG.md",
        (1000, 1299),
    ),
}
# A range written as "a-b", "a\u2013b", "a...b" or "a to b". Decimals are not ranges.
ANY_RANGE_RE = re.compile(r"(?<![\d.])(\d{1,6})\s*(?:-|\u2013|\u2026|\.\.\.?|\bto\b)\s*(\d{1,6})(?![\d.])")
# A single seed written as "seed 123" or "seeds 123", when not the start of a range.
SINGLE_SEED_RE = re.compile(r"\bseeds?\s+(\d{1,6})(?![\d.])(?!\s*(?:-|\u2013|\u2026|\.\.|to\b)\s*\d)", re.IGNORECASE)


def _plain_ranges(text: str) -> list[tuple[int, int]]:
    pairs = [(int(a), int(b)) for a, b in ANY_RANGE_RE.findall(text)]
    return pairs + [(int(a), int(a)) for a in SINGLE_SEED_RE.findall(text)]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("seeds 13001-13060", [(13001, 13060)]),
        ("block 13101\u201313180", [(13101, 13180)]),
        ("seeds 13901 to 13930", [(13901, 13930)]),
        ("bootstrap seed 12345", [(12345, 12345)]),
        ("sex ratio 0.5 to 0.25", []),
        ("from 0.01 to 0.05", []),
        ("generation 3", []),
    ],
)
def test_range_patterns_match_seed_forms_only(text: str, expected: list[tuple[int, int]]) -> None:
    """The patterns must catch every way a prereg writes a seed or a seed range,
    and must not read decimals (rates, sex ratios) as ranges."""
    assert sorted(_plain_ranges(text)) == sorted(expected)


def test_legacy_overlap_allow_list_is_real() -> None:
    for (doc_a, block_a), (doc_b, block_b) in LEGACY_OVERLAPS.items():
        text_a = (ROOT / doc_a).read_text(encoding="utf-8")
        assert f"`{block_a[0]}\u2013{block_a[1]}`" in text_a
        assert block_b in _doc_seed_blocks(ROOT / doc_b)
        assert block_b[0] <= block_a[0] <= block_a[1] <= block_b[1]
        sealed = _constants()["seeds"]["sealed_ranges"]
        assert list(block_a) in sealed and list(block_b) in sealed


def test_jr5_blocks_clear_every_plain_range_in_prereg_docs() -> None:
    """Any number range or single seed on any line of another prereg, backticked or not."""
    seeds = _constants()["seeds"]
    jr5 = [seeds[k] for k in ("confirmatory_block", "e1_calibration_block", "pilot_block", "realised_w_pilot_block")]
    for doc in sorted((ROOT / "docs").rglob("*PREREG*.md")):
        if doc.parent == PREREG_DIR:
            continue
        for lo, hi in _plain_ranges(doc.read_text(encoding="utf-8")):
            if lo > hi:
                continue
            for a, b in jr5:
                assert hi < a or b < lo, (doc, lo, hi)


def test_e1_fit_pinned() -> None:
    """Config-consistency test: the JSON fit entry (file, tolerance, iteration cap, method) matches the code."""
    from tests import _jr5_e1_fit as fit_mod

    fit = _constants()["gate_e1"]["fit"]
    assert fit["implementation"] == "tests/_jr5_e1_fit.py"
    assert fit["tol"] == fit_mod.TOL
    assert fit["max_iter"] == fit_mod.MAX_ITER
    assert fit["method"] == "penalised_likelihood_plus_half_log_det_fisher_information"


@pytest.mark.parametrize(("k0", "k1"), [(3.0, 11.0), (0.0, 7.0), (12.0, 20.0)])
def test_bias_reduced_fit_matches_half_count_rule(k0: float, k1: float) -> None:
    """With two groups the model is saturated; the penalised fit then equals
    the empirical logits after adding 1/2 to every count (exact, known result)."""
    np = pytest.importorskip("numpy")
    from tests._jr5_e1_fit import fit_logit

    n = np.array([20.0, 20.0])
    k = np.array([k0, k1])
    beta = fit_logit(k, n, np.array([0.0, 1.0]), bias_reduced=True)
    logit = np.log((k + 0.5) / (n - k + 0.5))
    assert math.isclose(beta[0], logit[0], abs_tol=1e-8)
    assert math.isclose(beta[1], logit[1] - logit[0], abs_tol=1e-8)


def test_plain_fit_matches_statsmodels() -> None:
    """statsmodels is the reference because it is an independent, widely used GLM
    implementation that maximises the same binomial likelihood (logit link,
    counts k out of n). The counts k are roughly a logistic curve with odds
    ratio 2 per generation from 0.2 of 200 (40), rounded, so the plain MLE
    exists and is well conditioned; any correct maximiser gives the same estimate."""
    np = pytest.importorskip("numpy")
    sm = pytest.importorskip("statsmodels.api")
    from tests._jr5_e1_fit import fit_logit

    x = np.arange(6.0)
    n = np.full(6, 200.0)
    k = np.array([40.0, 66.0, 100.0, 133.0, 160.0, 181.0])
    ours = fit_logit(k, n, x, bias_reduced=False)
    ref = sm.GLM(np.column_stack([k, n - k]), sm.add_constant(x), family=sm.families.Binomial()).fit()
    assert np.allclose(ours, ref.params, atol=1e-8)


def test_e1_gate_is_n200_only_and_n50_is_report_only() -> None:
    g = _constants()["gate_e1"]
    assert g["host_n_gate"] == 200
    assert g["host_n_reported"] == [200, 50]
    n50 = g["n50"]
    assert n50["status"] == "report_only"
    assert n50["gated"] is False
    assert n50["calibrated_margin"] is None
    assert n50["lower_bound_size_bias_reduced"] == 0.073
    table = _constants()["power"]["e1"]["tost_pass_rate_n40"]["bias_reduced"]["0.5"]["N50"]
    assert table[1] == n50["lower_bound_size_bias_reduced"]
    assert "b_e2_holm_both_N" in _constants()["gated_claim_flags"]["red_queen_proved"]["conditions"]


def _penalised_negative(beta: Any, k: Any, n: Any, x: Any) -> float:
    """Minus (log L + 1/2 log det I(beta)) for the binomial logit model."""
    np = pytest.importorskip("numpy")
    design = np.column_stack([np.ones_like(x), x])
    eta = design @ beta
    p = 1.0 / (1.0 + np.exp(-eta))
    w = n * p * (1.0 - p)
    loglik = float(np.sum(k * eta - n * np.logaddexp(0.0, eta)))
    _, logdet = np.linalg.slogdet(design.T @ (design * w[:, None]))
    return -(loglik + 0.5 * float(logdet))


@pytest.mark.parametrize(
    "k",
    [
        [2.0, 5.0, 9.0, 13.0, 15.0, 18.0],
        [0.0, 0.0, 0.0, 20.0, 20.0, 20.0],
    ],
    ids=["six_points", "complete_separation"],
)
def test_bias_reduced_fit_is_the_penalised_maximum(k: list[float]) -> None:
    """The bias-reduced fit is defined as the maximiser of log L + 1/2 log det I.
    The code solves the modified score instead, so a direct numerical maximiser
    of the same objective (scipy Nelder-Mead, started at 0) must land on the same
    point. The expected value comes from that maximiser, not from the fit."""
    np = pytest.importorskip("numpy")
    optimize = pytest.importorskip("scipy.optimize")
    from tests._jr5_e1_fit import fit_logit

    x = np.arange(6.0)
    n = np.full(6, 20.0)
    counts = np.array(k)
    ours = fit_logit(counts, n, x, bias_reduced=True)
    ref = optimize.minimize(
        _penalised_negative,
        np.zeros(2),
        args=(counts, n, x),
        method="Nelder-Mead",
        options={"xatol": 1e-10, "fatol": 1e-12, "maxiter": 20000},
    )
    assert ref.success
    assert np.allclose(ours, ref.x, atol=1e-5)
    assert _penalised_negative(ours, counts, n, x) <= ref.fun + 1e-9


def test_separation_plain_fit_diverges_penalised_fit_finite() -> None:
    """Under complete separation (all 0 before a point, all n after) the plain
    likelihood keeps rising as the slope grows, so no finite MLE exists and
    Newton steps fail. The half log det penalty goes to minus infinity as the
    fitted probabilities reach 0 and 1, which keeps the penalised maximum finite
    (a proven property for full-rank binomial logit designs; see the bias
    reduction review in REFERENCES.md)."""
    np = pytest.importorskip("numpy")
    from tests._jr5_e1_fit import fit_logit

    x = np.arange(6.0)
    n = np.full(6, 20.0)
    k = np.array([0.0, 0.0, 0.0, 20.0, 20.0, 20.0])
    with np.errstate(all="ignore"), pytest.raises((RuntimeError, np.linalg.LinAlgError)):
        fit_logit(k, n, x, bias_reduced=False)
    beta = fit_logit(k, n, x, bias_reduced=True)
    assert np.all(np.isfinite(beta))
    assert beta[1] > 0
    design = np.column_stack([np.ones_like(x), x])

    def loglik(b: Any) -> float:
        eta = design @ b
        return float(np.sum(k * eta - n * np.logaddexp(0.0, eta)))

    ll = [loglik(np.array([-2.5 * s, s])) for s in (1.0, 4.0, 16.0)]
    assert ll[0] < ll[1] < ll[2] < 0.0


def _e1_sim_module() -> Any:
    import importlib.util

    path = PREREG_DIR / "scripts" / "e1_power_sim.py"
    spec = importlib.util.spec_from_file_location("jr5_e1_power_sim", path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_e1_sim_script_constants_match_prereg() -> None:
    """The committed simulation uses the preregistered seed base, founder
    frequency, exclusion rule, group size and horizons. The t constant is the
    0.95 quantile of t with 39 df, checked against scipy when present."""
    sim = _e1_sim_module()
    c = _constants()
    g = c["gate_e1"]
    assert sim.SEED_BASE == c["power"]["e1"]["bias_reduced"]["seed_base"]
    assert sim.FOUNDER_FREQUENCY == g["founder_uniparental_frequency"]
    assert sim.EARLY_FIXATION_GENERATION == g["early_fixation_generation"]
    assert sim.GROUP == g["populations_per_cell"]
    assert sim.horizon(0.5) == g["generations"]["0.5"]
    assert sim.horizon(0.25) == g["generations"]["0.25"]
    assert c["power"]["e1"]["script"] == "docs/prereg/jr5/scripts/e1_power_sim.py"
    stats = pytest.importorskip("scipy.stats")
    assert math.isclose(sim.T_95_DF39, float(stats.t.ppf(0.95, 39)), rel_tol=1e-12)


def test_n50_lower_bound_size_recomputes() -> None:
    """Small recompute of the N = 50, m = 0.5 lower-bound size (0.073 from
    40,000 populations, seed 20261031 + 1). Here 8,000 populations on the same
    seed give 200 groups of 40, so the binomial Monte Carlo SE of the pass rate
    is sqrt(0.073 * 0.927 / 200) = 0.018. The tolerance is 4 such SEs. The bias
    of the bias-reduced slope (+0.0035 in the full run) is checked against
    its mean (SD 0.150 / sqrt(8,000) = 0.0017), also at 4 SEs.

    This is a consistency guard only, not a confirmation of the size: a
    tolerance of 4 SE (0.073) cannot tell 0.073 from 0.05 or 0.11, and the
    8,000 populations are the first part of the same seeded stream as the full
    run. The size itself is confirmed by test_n50_lower_bound_size_full_run."""
    np = pytest.importorskip("numpy")
    sim = _e1_sim_module()
    n50 = _constants()["gate_e1"]["n50"]
    size = n50["lower_bound_size_bias_reduced"]
    theory = 2.0
    w = theory * 0.9
    _, reduced, _ = sim.simulate(50, w, 5, 8000, sim.SEED_BASE + 1)
    rate, _, groups = sim.tost_pass_rate(reduced, theory)
    assert groups == 200
    tol = 4 * math.sqrt(size * (1 - size) / groups)
    assert abs(rate - size) <= tol
    assert abs(float(reduced.mean() - np.log(w)) - 0.0035) <= 4 * 0.150 / math.sqrt(8000)
    assert n50["size_mc_se"] == 0.008
    assert n50["size_seed"] == sim.SEED_BASE + 1


@pytest.mark.slow
def test_n50_lower_bound_size_full_run() -> None:
    """Exact recompute of the pinned N = 50, m = 0.5 lower-bound size through
    the committed script. At the lower equivalence bound (true w = 0.9 x 2.0)
    the TOST pass rate is the type I error of the gate. The script's full run,
    40,000 populations on seed 20261031 + 1 split into 1,000 disjoint groups of
    40, gives 0.073 with Monte Carlo SE sqrt(0.073 * 0.927 / 1000) = 0.008; both
    values are pinned in the JSON under gate_e1.n50. The simulation is seeded
    numpy only, so the rate must match to three decimals, which separates 0.073
    from the nominal 0.05 and from 0.11. Takes about 9 s."""
    pytest.importorskip("numpy")
    sim = _e1_sim_module()
    n50 = _constants()["gate_e1"]["n50"]
    assert n50["size_populations"] == 40000
    _, reduced, _ = sim.simulate(50, 2.0 * 0.9, sim.horizon(0.5), n50["size_populations"], n50["size_seed"])
    rate, se, groups = sim.tost_pass_rate(reduced, 2.0)
    assert groups == 1000
    assert round(rate, 3) == n50["lower_bound_size_bias_reduced"]
    assert round(se, 3) == n50["size_mc_se"]


def test_every_self_arm_names_the_sexes_on_self_mode() -> None:
    """Self and outcross arms run in one engine mode (sexes on, same ATP ledger),
    so the differences are biological: outcrossers make sons and pay the
    outcross mating fee, selfers make no sons by construction and pay no fee. Every arm that lists obligate selfing must therefore
    name the opt-in hermaphrodite self mode, and no outcross arm may use it.

    The self mode is also bound to a like-for-like rule: per reproduction a
    selfing hermaphrodite gets the same offspring count and the same ATP budget
    as an outcrossing mother, with no extra fitness term, and any inbreeding
    cost comes only from the existing genome model. Equal per-parent fecundity
    is what lets the outcross-minus-self
    contrast measure the cost of males; unequal egg counts by mating mode would
    fold a tuning choice into that contrast. The values are fixed in PREREG.md
    section 4 and the design note, so phase 2b cannot set them after seeing
    data. If the mode is not delivered, the self arms do not run and condition
    (d) fails."""
    c = _constants()
    modes = c["host_mating_arm_modes"]
    assert modes["config_field"] == "engine_config"
    assert set(c["host_mating_arms"]) <= set(modes)
    tables = [modes, c["alternative_arms"]["mutation_load"]["engine_mode"]]
    assert set(c["alternative_arms"]["mutation_load"]["mating"]) <= set(tables[1])
    for table in tables:
        for arm, mode in table.items():
            if not isinstance(mode, dict) or arm in ("like_for_like", "engine_config", "founders"):
                continue
            assert mode["sexes"] == "on"
            assert mode["ledger"] == "WorldATPLedger"
            if "self" in arm:
                assert mode["self_mode"] == "hermaphrodite_selfing_sexes_on"
                assert mode["makes_sons"] is False
            else:
                assert mode["self_mode"] is None
    assert "hermaphrodite_selfing_sexes_on" in _prereg_text()
    note = (PREREG_DIR / "MATING_TYPES_DESIGN_NOTE.md").read_text(encoding="utf-8")
    assert "hermaphrodite_selfing_sexes_on" in note
    lfl = modes["like_for_like"]
    assert lfl == {
        "applies_to": "hermaphrodite_selfing_sexes_on",
        "offspring_per_reproduction": "equal_to_outcrossing_mother",
        "atp_budget_per_reproduction": "equal_to_outcrossing_mother",
        "extra_fitness_term": None,
        "inbreeding_cost_source": "existing_genome_model_only",
        "fixed_at": "prereg_not_phase_2b",
        "if_mode_not_delivered": "self_arms_not_run_condition_d_fails_red_queen_proved_false_no_flag_off_substitute",
        "outcross_mating_fee": lfl["outcross_mating_fee"],
        "ledgered_arm_differences": ["son_cost"],
        "cost_of_males_estimate_uses": "son_cost_only_fee_zero",
        "selfing_genetics": {
            "haploid": "selfed_child_is_clone",
            "segregation_requires": "diploid_meiosis_on",
            "diploid_meiosis": True,
            "depends_on": "fix/diploid-fertilisation",
        },
    }
    claim = (PREREG_DIR / "RED_QUEEN_CLAIM_PATH.md").read_text(encoding="utf-8")
    for text in (_prereg_text(), note):
        assert "same number of offspring and draws the same ATP budget" in text
        assert "no extra fitness term" in text
        assert "existing genome model" in text
    for text in (_prereg_text(), claim):
        assert "mutation-load self arm and the E5 self arms are not run" in text
        assert "`red_queen_proved` stays `False`" in text
        assert "No substitute run with sexes off" in text


def test_self_arm_engine_config_and_no_delayed_selfing() -> None:
    """The self and outcross arms differ only in the mating system: the outcross
    locus (000 selfs, 001 outcrosses) and whether males are present (the
    mating type set). Every other engine setting is shared, so a difference
    between the arms cannot come from an unrelated setting. Delayed selfing
    is off: an outcrossing hermaphrodite with no mate is refused rather than
    selfing at a timeout. Late selfing would give outcrossers reproductive
    assurance and turn the obligate-outcross arm into a mixed one. Selfed
    births get no extra ATP endowment (0.0), matching the like-for-like rule,
    and sex is fixed once from the run seed and organism id. Expected values
    are the ones written in PREREG.md section 4 and the design note."""
    cfg = _constants()["host_mating_arm_modes"]["engine_config"]
    assert cfg["sexual_recombination"] == {
        "enabled": True,
        "mating_types_enabled": True,
        "sex_assignment": "random_at_birth",
        "pairing_policy": "birth_chamber",
        "two_fold_cost_sex": False,
        "hermaphrodite_selfing": True,
        "diploid_meiosis": True,
    }
    assert cfg["closed_loop_hp_life"] == {
        "outcross_enabled": True,
        "selfing_birth_atp_endowment": 0.0,
        "outcross_runtime_atp": 0.0,
    }
    assert cfg["outcross_locus"] == {"obligate_self": "000", "obligate_outcross": "001"}
    assert cfg["mating_type_set"] == {
        "obligate_self": ["hermaphrodite"],
        "obligate_outcross": ["hermaphrodite", "male"],
    }
    assert cfg["arm_differences"] == ["outcross_locus", "mating_type_set"]
    assert cfg["other_settings_shared"] is True
    assert cfg["single_manipulated_factor"] == "mating_system"
    assert cfg["delayed_selfing"] is False
    assert cfg["unmated_outcrosser"] == "refused_no_selfing_at_timeout"
    assert cfg["sex_fixed_for_life"] == {
        "rule": "assigned_once_at_birth_or_founding_from_run_seed_and_organism_id",
        "depends_on": "phase_2b_fix",
        "engine_test": "tests/test_jr5_phase2b_self_mode.py::test_no_organism_ever_changes_sex_over_many_ticks",
        "engine_test_asserts": "zero_mating_type_changes_over_multi_tick_run",
    }
    note = (PREREG_DIR / "MATING_TYPES_DESIGN_NOTE.md").read_text(encoding="utf-8")
    for text in (_prereg_text(), note):
        assert "No delayed selfing" in text
        assert "no selfing at a timeout" in text or "does not self at a timeout" in text
        assert "`selfing_birth_atp_endowment=0.0`" in text
        assert "`000`" in text and "`001`" in text
    assert "Sex is fixed for life" in note
    assert "from the run seed and the organism id" in note


def test_outcross_mating_fee_is_off_in_confirmatory_arms() -> None:
    """The two-fold cost of males is defined by the sons an outcrossing mother
    makes, all else equal. E1 estimates w from outcrosser and asexual
    frequencies, so any mating fee would enter w and the gate would no longer
    test the cost of males. A fee also lowers outcrosser fitness in the
    outcross-minus-self ratio of condition (d), which pushes toward ruling out
    mutation load and so toward the Red Queen claim. The engine's existing
    fee (outcross_runtime_atp, 1.0 ATP by default) is therefore 0.0 in every
    confirmatory arm; its ledger term stays and reads 0, and a fee-1.0 rerun on
    the same seeds is report-only and enters no gate. Expected values are
    those written in PREREG.md section 4 and the design note."""
    modes = _constants()["host_mating_arm_modes"]
    lfl = modes["like_for_like"]
    fee = lfl["outcross_mating_fee"]
    assert fee["field"] == "closed_loop_hp_life.outcross_runtime_atp"
    assert fee["atp_per_outcross_reproduction"] == 0.0
    assert fee["confirmatory_arms_atp"] == 0.0
    assert fee["ledger_term"] == "outcross_mating_fee"
    assert fee["ledger_term_reads"] == 0.0
    assert fee["ledger_row_reason"] == "outcross_runtime_cost"
    assert fee["paid_by_selfers"] is False
    assert fee["bias_if_on"] == {
        "e1_w": "raised_above_theory",
        "condition_d_outcross_minus_self": "lowered_toward_ruling_out_mutation_load",
        "direction_for_red_queen_proved": "anti_conservative",
    }
    assert fee["sensitivity_run"] == {
        "atp": 1.0,
        "report_only": True,
        "enters_gates": False,
        "cells": ["e1_m0.5_N200", "mutation_load"],
        "seeds": "same_as_confirmatory_cells",
    }
    assert modes["engine_config"]["closed_loop_hp_life"]["outcross_runtime_atp"] == 0.0
    assert _constants()["realised_w_pilot"]["outcross_mating_fee_atp"] == 0.0
    assert lfl["ledgered_arm_differences"] == ["son_cost"]
    text = _prereg_text()
    note = (PREREG_DIR / "MATING_TYPES_DESIGN_NOTE.md").read_text(encoding="utf-8")
    for t in (text, note):
        assert "`outcross_runtime_atp=0.0`" in t
        assert "single manipulated factor" in t
        assert "`outcross_runtime_atp = 1.0`" not in t
        assert "uses only the son term" not in t
    assert "in (d) a fee would be anti-conservative for `red_queen_proved`; in E1 it would bias w upward." in text
    assert "would therefore be anti-conservative" not in text
    assert "the fee enters no gate, no condition and no claim" in text
    fairness = _constants()["host_mating_arm_modes"]["fairness"]
    assert "arms_differ_only_in_son_cost" in fairness
    assert "outcross_mating_fee_set_to_zero_in_confirmatory_arms" in fairness
    assert "ledgered_separately" not in fairness
    assert text.count("Pinned in the JSON under `host_mating_arm_modes.engine_config`") == 1


def test_diploid_fertilisation_fix_is_a_hard_dependency() -> None:
    """Diploid meiosis must halve the genome into a gamete and fertilisation
    must fuse two gametes, so genome length is conserved across generations.
    On the phase 2b branch the two gametes are crossed over instead of fused,
    so length halves every generation (240, 120, 60, 30 bits), and every host
    arm would measure that artefact. The fix on fix/diploid-fertilisation is
    therefore a hard dependency, with an engine test that length is conserved
    over at least 3 generations; no JR5 arm, the pilot included, runs before
    it is merged. Sex fixed for life is pinned the same way to its phase 2b
    test. The fix is now merged, so the text and JSON pin its merge commit and
    the node id of its engine test in place of the branch-name-only pin."""
    c = _constants()
    deps = c["host_mating_arm_modes"]["engine_config"]["engine_dependencies"]
    d = deps["diploid_fertilisation"]
    assert d["branch"] == "fix/diploid-fertilisation"
    assert d["required_engine_test"] == "genome_length_conserved_over_at_least_3_generations"
    assert d["must_be_merged_before"] == "any_jr5_arm_including_pilot"
    assert deps["sex_fixed_for_life"]["engine_test"].endswith("test_no_organism_ever_changes_sex_over_many_ticks")
    assert c["realised_w_pilot"]["requires"] == "fix/diploid-fertilisation_merged"
    text = _prereg_text()
    assert "Hard engine dependency" in text
    assert "`fix/diploid-fertilisation`" in text
    assert "conserved over at least 3 generations" in text
    assert "Segregation load and E1" in text
    assert c["gate_e1"]["segregation_load"].startswith("enters_realised_w_either_direction")
    assert "pinned by branch name for now" not in text
    assert d["merge_commit"] == DIPLOID_FIX_MERGE_COMMIT
    assert d["engine_test"] == DIPLOID_FIX_ENGINE_TEST


# The merge of the diploid fertilisation fix into main (PR 134) and the engine
# test it added. PREREG.md section 4 and the JSON both pin these.
DIPLOID_FIX_MERGE_COMMIT = "4400e07b9a16a824437af3dd6afa0fb35de7837f"
DIPLOID_FIX_ENGINE_TEST = "tests/test_diploid_fertilisation.py::test_genome_length_is_conserved_over_many_generations"


def _git(*args: str) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True, check=False)
    except FileNotFoundError:
        pytest.skip("git not available")


def test_diploid_fix_pins_agree_with_prereg_text_and_json() -> None:
    """PREREG.md names the merge commit and engine test that the JSON pins.

    Basis: the text pins the commit by its short form 4400e07 and its full
    40-character sha, and the engine test by its pytest node id; the JSON holds
    the full sha and the same node id. Expected: each value appears verbatim in
    the text, the short form is the first 7 characters of the full sha, and the
    full sha is 40 hex characters.
    """

    d = _constants()["host_mating_arm_modes"]["engine_config"]["engine_dependencies"]["diploid_fertilisation"]
    sha, node = d["merge_commit"], d["engine_test"]
    assert re.fullmatch(r"[0-9a-f]{40}", sha)
    text = _prereg_text()
    assert f"merge commit `{sha[:7]}` (`{sha}`)" in text
    assert f"engine test `{node}`" in text


def _diploid_pin() -> dict[str, str]:
    pin: dict[str, str] = _constants()["host_mating_arm_modes"]["engine_config"]["engine_dependencies"][
        "diploid_fertilisation"
    ]
    return pin


def _require_full_history() -> None:
    """Skip only in a shallow clone; any other missing history is a failure."""

    shallow = _git("rev-parse", "--is-shallow-repository")
    assert shallow.returncode == 0, "not a git checkout: " + shallow.stderr
    if shallow.stdout.strip() == "true":
        pytest.skip("shallow clone: the pinned merge commit is not in local history")


# Head of fix/diploid-fertilisation when PR 134 was merged (second parent of
# 4400e07): the commit that pinned the per-version repr digests.
DIPLOID_FIX_BRANCH_HEAD = "45269184147251b5cfe93c7f97baba1fcb48323c"


def test_diploid_fix_merge_commit_is_an_ancestor_of_head() -> None:
    """The pinned commit is the merge of the fix and is in this checkout's history.

    Basis: git merge-base --is-ancestor A B exits 0 when A is an ancestor of B
    and 1 when it is not. The pin must be a merge (two parents) that contains
    the head of the fix branch, 4526918, and HEAD must contain the pin. A
    shallow clone is skipped; in a full clone a missing pin fails.
    Expected: the pin exists, has two parents, contains 4526918, and is an
    ancestor of HEAD.
    """

    _check_merge_pin(_diploid_pin()["merge_commit"])


def _check_merge_pin(sha: str) -> None:
    _require_full_history()
    assert _git("cat-file", "-e", f"{sha}^{{commit}}").returncode == 0, f"pinned commit {sha} not found"
    assert _git("merge-base", "--is-ancestor", sha, "HEAD").returncode == 0
    parents = _git("rev-list", "--parents", "-n", "1", sha).stdout.split()
    assert len(parents) == 3
    assert _git("merge-base", "--is-ancestor", DIPLOID_FIX_BRANCH_HEAD, sha).returncode == 0


def _fake_git(shallow: str, missing: str = "") -> Any:
    """A stand-in for _git: answers is-shallow-repository with `shallow`; cat-file -e fails for `missing`."""

    def run(*args: str) -> subprocess.CompletedProcess[str]:
        if args == ("rev-parse", "--is-shallow-repository"):
            return subprocess.CompletedProcess(args, 0, shallow + "\n", "")
        if args[:2] == ("cat-file", "-e") and missing and args[2].startswith(missing):
            return subprocess.CompletedProcess(args, 1, "", "fatal: Not a valid object name\n")
        return subprocess.CompletedProcess(args, 0, "", "")

    return run


def test_full_history_check_skips_in_a_shallow_clone_and_only_there(monkeypatch: pytest.MonkeyPatch) -> None:
    """The history guard skips when git reports a shallow clone and lets the test run otherwise.

    Basis: git rev-parse --is-shallow-repository prints "true" in a shallow
    clone and "false" in a full one; a shallow clone lacks the pinned merge,
    so only that case may skip. pytest.skip raises pytest.skip.Exception, so
    a skip in the full-clone case is caught here and turned into a failure
    instead of being reported as a skip. git is replaced by a stand-in, so
    the test means the same in a shallow and a full checkout.
    Expected: skip for "true"; no skip and no error for "false".
    """

    module = sys.modules[__name__]
    monkeypatch.setattr(module, "_git", _fake_git("true"))
    with pytest.raises(pytest.skip.Exception, match="shallow clone"):
        _require_full_history()
    monkeypatch.setattr(module, "_git", _fake_git("false"))
    try:
        _require_full_history()
    except pytest.skip.Exception:
        pytest.fail("the guard skipped in a full clone")


def test_missing_pin_fails_in_a_full_clone(monkeypatch: pytest.MonkeyPatch) -> None:
    """In a full clone a pin that git cannot find fails the check instead of skipping it.

    Basis: git cat-file -e <sha>^{commit} exits non-zero when the object is
    absent. In a full clone that means the pin names no commit of this
    repository, which is an error in the prereg, not missing history. git is
    replaced by a stand-in that reports a full clone and no such object, so
    the genuine pin in the JSON does not hide the case.
    Expected: AssertionError naming the missing commit; a skip is a failure.
    """

    bogus = "f" * 40
    monkeypatch.setattr(sys.modules[__name__], "_git", _fake_git("false", missing=bogus))
    try:
        with pytest.raises(AssertionError, match=f"pinned commit {bogus} not found"):
            _check_merge_pin(bogus)
    except pytest.skip.Exception:
        pytest.fail("a missing pin was skipped in a full clone")


def test_diploid_fix_engine_test_arrives_with_the_pinned_merge() -> None:
    """The pinned engine test exists at the merge commit and not at its first parent.

    Basis: the first parent of the merge is main before the fix, so the test
    the fix added must be absent there and present at the merge; git show
    <sha>:<path> prints the file at that commit. A shallow clone is skipped.
    Expected: "def <test name>(" in the file at the pin, and not in the file
    at the pin's first parent (or the file does not exist there).
    """

    _require_full_history()
    path, name = _diploid_pin()["engine_test"].split("::")
    sha = _diploid_pin()["merge_commit"]
    at_pin = _git("show", f"{sha}:{path}")
    assert at_pin.returncode == 0, at_pin.stderr
    assert f"def {name}(" in at_pin.stdout
    at_parent = _git("show", f"{sha}^1:{path}")
    assert at_parent.returncode != 0 or f"def {name}(" not in at_parent.stdout


def test_prereg_generation_count_matches_the_engine_test() -> None:
    """The generation count PREREG.md gives for the engine test is the test's own.

    Basis: the test runs range(GENOME_LENGTH_GENERATIONS); the text says
    "conserved over N generations (`GENOME_LENGTH_GENERATIONS` ...". The value
    is read from the test file's source so the two cannot drift apart.
    Expected: the same integer in both, and the loop uses the constant.
    """

    source = (ROOT / "tests" / "test_diploid_fertilisation.py").read_text(encoding="utf-8")
    m = re.search(r"^GENOME_LENGTH_GENERATIONS = (\d+)$", source, re.M)
    assert m is not None
    assert "range(GENOME_LENGTH_GENERATIONS)" in source
    t = re.search(r"conserved over (\d+) generations \(`GENOME_LENGTH_GENERATIONS`", _prereg_text())
    assert t is not None
    assert t.group(1) == m.group(1)


_DIGEST_LINE = re.compile(r"^- Record digest: `([0-9a-f]{64})` -> `([0-9a-f]{64})`$", re.M)


def test_deviations_log_names_the_current_record_digest() -> None:
    """The last DEVIATIONS.md entry names the record digest of the current plan files.

    Basis: PREREG.md section 12 requires each post-lock change to be logged with
    the new record digest. DEVIATIONS.md is in the manifest itself, so the
    digest it names is hash_plan over every manifest file except DEVIATIONS.md
    (a digest cannot include its own hash). Entries chain: each old digest is
    the previous new one. Expected: the last entry's new digest equals that
    recomputed digest, every entry has a digest line, and the chain holds.
    The last entry also declares that no endpoint moves to exploratory: before
    the realised-w pilot ran this read "no JR5 run has started"; since the
    pilot (never confirmatory) ran, it reads "no confirmatory seed has run".
    """

    rec = _record()
    paths = [p for p, _ in rec.manifest.files]
    log_path = "docs/prereg/jr5/DEVIATIONS.md"
    assert log_path in paths
    plan = hash_plan([p for p in paths if p != log_path], root=ROOT, title=rec.manifest.title)
    text = (ROOT / log_path).read_text(encoding="utf-8")
    entries = text.split("\n## ")[1:]
    assert entries
    pairs = []
    for entry in entries:
        found = _DIGEST_LINE.findall(entry)
        assert len(found) == 1, entry.splitlines()[0]
        pairs.append(found[0])
    for (_, new), (old, _) in zip(pairs, pairs[1:], strict=False):
        assert old == new
    assert pairs[-1][1] == plan.digest
    assert "so no endpoint moves to exploratory" in entries[-1]
    assert "no JR5 run has started" in entries[-1] or "no confirmatory seed has run" in entries[-1]


def test_deviations_log_starts_at_the_record_of_the_lock() -> None:
    """The first logged digest is the record at the lock merge, the next one the record after PR 133.

    Basis: PREREG.md section 12 names the merge that locked the plan, and the
    first DEVIATIONS.md entry names the merge that brought the late-logged
    changes. record.json at each of those commits holds manifest.digest, and
    DEVIATIONS.md did not exist at either, so that digest is over the same
    plan files the log uses. A shallow clone is skipped.
    Expected: the first entry's old digest equals manifest.digest at the lock
    merge, and its new digest equals manifest.digest at the named merge.
    """

    _require_full_history()
    lock = re.search(r"merged to main as ([0-9a-f]{7,40}) on", _prereg_text())
    assert lock is not None
    text = (ROOT / "docs" / "prereg" / "jr5" / "DEVIATIONS.md").read_text(encoding="utf-8")
    first = text.split("\n## ")[1]
    merged = re.search(r"\(merge ([0-9a-f]{7,40}),", first)
    assert merged is not None
    found = _DIGEST_LINE.findall(first)
    assert len(found) == 1

    def digest_at(sha: str) -> str:
        shown = _git("show", f"{sha}:docs/prereg/jr5/record.json")
        assert shown.returncode == 0, shown.stderr
        assert _git("cat-file", "-e", f"{sha}:docs/prereg/jr5/DEVIATIONS.md").returncode != 0
        value: str = json.loads(shown.stdout)["manifest"]["digest"]
        return value

    assert found[0][0] == digest_at(lock.group(1))
    assert found[0][1] == digest_at(merged.group(1))


def test_no_jr5_run_output_is_committed() -> None:
    """No committed run output belongs to JR5 except the declared realised-w pilot.

    Basis: run outputs in this repository live under runs/<name>/; a JR5 run
    would add files there. The DEVIATIONS.md run line is a declaration; this
    checks the part of it the repository can show. The realised-w pilot
    (never confirmatory) ran on 2026-11-28 and its blinded outputs may be
    committed under runs/jr5-realised-w-pilot/ only once the deviations log
    declares that pilot seeds ran (the entry on extinction before T).
    Expected: every tracked path under runs/ containing "jr5" in any case
    lies under runs/jr5-realised-w-pilot/, and if any does, the log declares
    the pilot run.
    """

    listed = _git("ls-files", "runs")
    assert listed.returncode == 0, listed.stderr
    jr5 = [p for p in listed.stdout.splitlines() if "jr5" in p.lower()]
    assert [p for p in jr5 if not p.startswith("runs/jr5-realised-w-pilot/")] == []
    if jr5:
        log = (ROOT / "docs" / "prereg" / "jr5" / "DEVIATIONS.md").read_text(encoding="utf-8")
        assert "- Pilot seeds run before this entry: 13201-13240" in log


def test_ci_runs_the_pin_tests_with_full_history() -> None:
    """One CI job checks out full history, and every full pytest run lists skip reasons.

    Basis: actions/checkout fetches one commit unless fetch-depth is set, and
    fetch-depth 0 fetches all history; the pin tests skip in a shallow clone,
    so without one full-depth job CI never checks the pin. In a workflow
    expression the string '0' is truthy (only '', 0, false and null are
    falsy), so "a && '0' || '1'" gives '0' when a holds. pytest -rs prints the
    reason of each skip in the summary.
    Expected: the 3.13 job, which runs the full suite without coverage, gets
    fetch-depth 0, and both full pytest commands pass -rs.
    """

    ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    assert "fetch-depth: ${{ matrix.python-version == '3.13' && '0' || '1' }}" in ci
    assert '"3.13"' in ci
    assert "if: matrix.python-version != '3.14'" in ci
    runs = re.findall(r"python -m pytest tests [^\n]*(?:\n\s+-p[^\n]*)?", ci)
    assert len(runs) == 2
    assert all(" -rs" in run for run in runs)


def test_diploid_fix_engine_test_is_collected() -> None:
    """The pinned node id names a test that pytest collects.

    Basis: pytest --collect-only -q prints one node id per collected item, and
    a node id that does not exist is a usage error with no items. The run is a
    fresh process with the project addopts cleared, so a second -q from the
    config does not shorten the listing to per-file counts. Expected:
    the pinned node id is printed exactly once.
    """

    node = _constants()["host_mating_arm_modes"]["engine_config"]["engine_dependencies"]["diploid_fertilisation"][
        "engine_test"
    ]
    out = subprocess.run(
        [sys.executable, "-m", "pytest", "-o", "addopts=", "--collect-only", "-q", "-p", "no:cacheprovider", node],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
        timeout=300,
    )
    assert out.returncode == 0, out.stdout + out.stderr
    assert out.stdout.splitlines().count(node) == 1


def test_self_arm_founders_are_all_hermaphrodites() -> None:
    """Obligate selfers are male-free: in the outcross-versus-self
    mutation-load design the selfing lines carry no males and the outcrossing
    lines do, so only the outcrossers pay the cost of males. The self arm uses
    the hermaphrodite-only mating type set, for which no type is drawn, so its
    founders and all their selfed offspring are hermaphrodites and the arm
    holds zero males. The outcross arm keeps [hermaphrodite, male] and draws
    each type from the run seed and organism id at the arm's sex ratio.
    Expected values come from PREREG.md section 4 and the design note."""
    modes = _constants()["host_mating_arm_modes"]
    f = modes["founders"]
    assert f == {
        "obligate_self": "all_hermaphrodite_no_draw_hermaphrodite_only_set",
        "obligate_outcross": "drawn_from_run_seed_and_organism_id_at_arm_sex_ratio",
        "self_arm_males": 0,
    }
    sets = modes["engine_config"]["mating_type_set"]
    assert "male" not in sets["obligate_self"]
    assert "male" in sets["obligate_outcross"]
    note = (PREREG_DIR / "MATING_TYPES_DESIGN_NOTE.md").read_text(encoding="utf-8")
    for text in (_prereg_text(), note):
        assert "male-free obligate selfers" in text
        assert "`mating_type_set=[hermaphrodite]`" in text
        assert "identical engine config" not in text
        assert "differ only in the outcross locus" not in text


def test_diploid_meiosis_on_in_every_host_arm() -> None:
    """With a haploid genome a selfed child is a clone of its parent, so
    selfing would carry no segregation, no inbreeding depression and no
    purging, and the mutation-load alternative in condition (d) could not
    arise. Turning diploid meiosis on in every JR5 host arm, self and outcross
    alike, makes these act through the genome model and keeps the setting
    shared between arms. Expected values come from PREREG.md section 4."""
    c = _constants()["host_mating_arm_modes"]
    assert c["engine_config"]["sexual_recombination"]["diploid_meiosis"] is True
    assert c["engine_config"]["diploid_meiosis_all_host_arms"] is True
    assert c["like_for_like"]["selfing_genetics"]["diploid_meiosis"] is True
    assert "`diploid_meiosis` is on in every JR5 host arm" in _prereg_text()


def test_realised_w_pilot_pinned() -> None:
    """The E1 power figures assume a fixed true w of 2.0 at m = 0.5, but the
    engine's outcrossers carry whatever segregation and recombination load the
    diploid genome model produces (the mating fee is 0 in these arms), so
    realised w is measured first. The pilot is sized for precision of its
    estimate rather than power: the bias-reduced SD of log w at N = 200,
    m = 0.5 is 0.076 (PREREG.md section 7 table), so 40 populations give
    SE 0.076 / sqrt(40) = 0.012. The one-sided 95% t quantile with 39 degrees
    of freedom, which sets the 90% two-sided TOST interval, is 1.685 (Student
    t distribution, computed here with scipy), giving a half-width of about
    0.020. The log margins are ln(1.8 / 2) = -0.1054 and ln(2.2 / 2) = +0.0953
    for the bounds [1.8, 2.2] around the theory value 1 / (1 - m) = 2; both
    are computed here, and twice the half-width still fits inside them. It
    uses the E1 estimator, interval and bounds unchanged and its own seed
    block. A fix after failure is allowed only for an engine defect shown by
    a failing engine test, with exactly one logged rerun on the same seeds; a
    genuine load effect or a second failure is an E1 instrument failure."""
    c = _constants()
    p = c["realised_w_pilot"]
    g = c["gate_e1"]
    assert p["confirmatory"] is False
    assert p["enters_claims"] is False
    assert p["seed_block"] == c["seeds"]["realised_w_pilot_block"] == [13201, 13240]
    assert len(_block(p["seed_block"])) == p["populations"] == g["populations_per_cell"]
    assert p["fit"] == "bias_reduced"
    assert p["ci_level"] == g["ci_level"]
    assert p["bounds"] == g["equivalence_bounds"]["0.5"]
    assert p["diploid_meiosis"] is True
    assert p["outcross_mating_fee_atp"] == 0.0
    eng = c["host_mating_arm_modes"]["engine_config"]
    assert eng["sexual_recombination"]["diploid_meiosis"] is True
    assert p["outcross_mating_fee_atp"] == eng["closed_loop_hp_life"]["outcross_runtime_atp"]
    b = p["size_basis"]
    from scipy.stats import t as student_t

    t95 = float(student_t.ppf(0.95, p["populations"] - 1))
    assert math.isclose(t95, 1.685, abs_tol=5e-4)
    lo, hi = math.log(1.8 / 2.0), math.log(2.2 / 2.0)
    assert math.isclose(lo, b["log_margins"][0], abs_tol=5e-5)
    assert math.isclose(hi, b["log_margins"][1], abs_tol=5e-5)
    se = b["sd_log_w_bias_reduced_n200_m05"] / math.sqrt(p["populations"])
    assert math.isclose(se, b["se_log_w"], abs_tol=5e-4)
    assert math.isclose(t95 * se, b["half_width_90_log"], abs_tol=5e-4)
    assert 2 * t95 * se < min(-lo, hi)
    assert p["bounds_never_widened"] is True and p["estimator_never_changed"] is True
    assert p["on_fail"] == "instrument_failure_unless_engine_defect_shown_by_failing_engine_test"
    assert p["fix_allowed_only_for"] == ("engine_defect_shown_by_engine_test_failing_before_fix_passing_after")
    assert p["max_reruns_after_fix"] == 1
    assert p["rerun_seeds"] == "same" and p["rerun_logged"] is True
    assert p["genuine_load_effect"] == "instrument_failure"
    assert p["second_failure"] == "instrument_failure"
    assert "either_direction" in c["gate_e1"]["segregation_load"]
    text = _prereg_text()
    assert "**Realised-w pilot (non-confirmatory, runs before E1).**" in text
    assert "No confirmatory seed runs until the pilot passes." in text
    assert "The bounds are never widened and the estimator is never changed." in text
    assert "re-run exactly once on the same seeds" in text
    assert "there is no further fix-and-rerun" in text
    assert "No direction is assumed." in text
    assert "raising it above 1/(1 − m)" not in text
