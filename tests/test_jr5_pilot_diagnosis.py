"""JR5 realised-w pilot diagnosis: the genome-model load that moves realised w above 1/(1 - m).

These tests pin the mechanism behind the failed realised-w pilot gate. They pass
on main: they document how the engine behaves, they do not show a defect.

Mechanism. The founder program ``101 111 000 100 000`` (EAT_LUMEN, COPY_SELF,
WAIT, ...) is read by the diploid model as two homologs, the even and the odd
codons. The only COPY_SELF codon (``111``) sits at locus 0 of the odd homolog
(allele B); the even homolog carries EAT_LUMEN (``101``, allele A) there. The
expressed program is the interleaved genome, so a zygote that gets allele A
from both gametes reads ``101 101 ...`` and has no COPY_SELF codon at all: it
never reproduces. Every founder is A/B, so A behaves as a recessive sterile
allele at frequency 1/2, and the outcrossers lose fertile mothers each
generation while the clonal asexual line does not.

Only unregistered seeds at or above 20000 are used; nothing here reads an
asexual share by generation from an engine run.
"""

from __future__ import annotations

import math
from fractions import Fraction

import numpy as np
import pytest

from codontrace.campaigns import jr5_realised_w_pilot as P
from codontrace.genesis.birth import fuse_gametes, meiotic_gamete, split_diploid_homologs
from codontrace.genesis.closed_loop_hp_arm01 import FOUNDER_PROGRAM
from codontrace.rng import RNGManager
from tests._jr5_e1_fit import MAX_ITER, TOL, fit_logit
from tests.test_jr5_realised_w_pilot import no_engine_boot_on_registered_seeds, spec  # noqa: F401

WIDTH = 3
EAT_LUMEN = "101"
COPY_SELF = "111"
DIAG_SEED = 20101
DIAG_N = 50


def _codons(bits: str) -> list[str]:
    return [bits[i : i + WIDTH] for i in range(0, len(bits) - len(bits) % WIDTH, WIDTH)]


def _founder_genome(spec: P.RealisedWPilotSpec) -> str:  # noqa: F811
    arm = P.build_population(spec, P.PILOT_POPULATION_DESIGN, DIAG_SEED, DIAG_N)
    sexual = [o for o in arm.runner.population.organisms if not o.asexual_lineage]
    return str(sexual[0].genome.to_compact())


def test_founder_program_puts_the_only_copy_self_codon_on_one_homolog(spec: P.RealisedWPilotSpec) -> None:  # noqa: F811
    """Basis: FOUNDER_PROGRAM = 101 111 000 100 000; the even homolog is codons 0, 2, 4, ...
    and the odd homolog codons 1, 3, 5, ... (split_diploid_homologs), so locus 0 holds
    101 (EAT_LUMEN) on the even homolog and 111 (COPY_SELF) on the odd one. The mating
    locus and window codons that follow are 000/001, so 111 occurs exactly once."""

    assert _codons(FOUNDER_PROGRAM) == ["101", "111", "000", "100", "000"]
    bits = _founder_genome(spec)
    even, odd = split_diploid_homologs(bits, WIDTH)
    assert _codons(even)[0] == EAT_LUMEN
    assert _codons(odd)[0] == COPY_SELF
    assert _codons(bits).count(COPY_SELF) == 1


def test_a_by_a_zygote_has_no_copy_self_codon(spec: P.RealisedWPilotSpec) -> None:  # noqa: F811
    """Basis: fuse_gametes puts the own gamete on even and the mate gamete on odd codons.
    Two gametes that both carry the even founder homolog (allele A at every locus) give
    codons 0 and 1 = 101 101 and no 111 anywhere; the founder pairing (A, B) restores the
    founder genome exactly; (B, A) and (B, B) keep 111 at codon 0."""

    bits = _founder_genome(spec)
    a, b = split_diploid_homologs(bits, WIDTH)
    count = len(bits) // WIDTH
    aa = fuse_gametes(a, a, WIDTH, parent_codon_count=count)
    assert _codons(aa)[:2] == [EAT_LUMEN, EAT_LUMEN]
    assert COPY_SELF not in _codons(aa)
    assert fuse_gametes(a, b, WIDTH, parent_codon_count=count) == bits
    assert _codons(fuse_gametes(b, a, WIDTH, parent_codon_count=count))[0] == COPY_SELF
    assert _codons(fuse_gametes(b, b, WIDTH, parent_codon_count=count))[0] == COPY_SELF


def test_heterozygous_founder_transmits_allele_a_at_locus_0_with_probability_one_half(
    spec: P.RealisedWPilotSpec,  # noqa: F811
) -> None:
    """Basis: meiotic_gamete leads with either homolog with probability 1/2 and then copies
    a crossover window from the other homolog. Each homolog has 4 codons here, so the
    window start is uniform on 0..3 and it covers codon 0 only when it starts there:
    c = 1/4. P(allele A at locus 0) = 1/2 (1 - c) + 1/2 c = 1/2 for any c. Expected
    A/A zygotes from A/B x A/B: 1/4. 8,000 meioses, tolerance 4 binomial SE
    (4 sqrt(0.25 / 8000) = 0.0224)."""

    bits = _founder_genome(spec)
    assert len(bits) // WIDTH == 8
    stream = RNGManager(seed=20202).fork("jr5-diagnosis/meiosis")
    draws = 8000
    a_count = sum(
        meiotic_gamete(bits, WIDTH, stream.fork(f"m/{i}"), crossover=True)[:WIDTH] == EAT_LUMEN for i in range(draws)
    )
    assert abs(a_count / draws - 0.5) < 4 * math.sqrt(0.25 / draws)


def test_a_by_a_hermaphrodites_never_bear_and_every_mother_bears_a_full_brood(
    spec: P.RealisedWPilotSpec,  # noqa: F811
) -> None:
    """Basis: an A/A organism (codons 0 and 1 both 101) has no COPY_SELF codon, so in the
    pinned design it neither bears nor sires; every mother that bears gets exactly
    brood_size = 6 children. Checked on the second step, whose parents are the first
    step's sexual offspring (A/A share 1/4 in expectation). Pooled checks only."""

    design = P.PILOT_POPULATION_DESIGN
    assert design is not None
    arm = P.build_population(spec, design, DIAG_SEED, DIAG_N)
    P._discrete_step(arm, 1, DIAG_N, DIAG_SEED, endowment_atp=design.birth_atp)
    runner = arm.runner
    parents = {o.id: o for o in runner.population.organisms}
    known = parents.keys() | {r.organism_id for r in runner.population.lineage}
    aa = {
        i
        for i, o in parents.items()
        if not o.asexual_lineage and _codons(o.genome.to_compact())[:2] == [EAT_LUMEN, EAT_LUMEN]
    }
    assert aa, "the check needs at least one A/A parent"
    arm.run_generations(1)
    born = [r for r in arm.runner.population.lineage if r.organism_id not in known]
    per_mother: dict[str, int] = {}
    for r in born:
        assert r.parent_id is not None
        per_mother[r.parent_id] = per_mother.get(r.parent_id, 0) + 1
    assert not aa & per_mother.keys()
    assert not aa & {r.second_parent_id for r in born}
    assert set(per_mother.values()) == {design.brood_size}


def _expected() -> tuple[list[Fraction], list[float]]:
    q = Fraction(1, 2)
    aa = [Fraction(0)]  # A/A share among the sexual census, generation 0 (founders all A/B)
    for _g in range(1, 6):
        aa.append(q * q)
        q = q / (1 + q)  # recessive sterile: A share among the fertile parents' gametes
    w = [2 / (1 - aa[g - 1]) for g in range(1, 6)]
    logit = [math.log(0.2 / 0.8)]
    for v in w:
        logit.append(logit[-1] + math.log(float(v)))
    return w, [200.0 / (1.0 + math.exp(-v)) for v in logit]


def test_expected_per_generation_odds_ratios_and_gate_ratio_under_recessive_sterility() -> None:
    """Basis: with A/B founders and A/A sterile, the A share among the fertile parents'
    gametes follows q_g = q_{g-1} / (1 + q_{g-1}) from q = 1/2, so the A/A share of
    sexual census g is F_g = 1/(g + 1)^2 (1/4, 1/9, 1/16, 1/25, 1/36). The asexual odds
    grow by w_g = (1 / (1 - m)) / (1 - F_{g-1}) per step at m = 0.5:
    2, 8/3, 9/4, 32/15, 25/12. The registered bias-reduced fit to the noise-free
    expected counts at N = 200, p0 = 0.2, T = 5 gives exp(slope) = 2.2685 (computed with
    tests/_jr5_e1_fit.py), above the 2.2 bound, so the excess is in the expectation and
    not in sampling noise."""

    w, counts = _expected()
    assert w == [Fraction(2), Fraction(8, 3), Fraction(9, 4), Fraction(32, 15), Fraction(25, 12)]
    x = np.arange(6.0)
    beta = fit_logit(np.array(counts), np.full(6, 200.0), x, bias_reduced=True, tol=TOL, max_iter=MAX_ITER)
    ratio = math.exp(float(beta[1]))
    assert ratio == pytest.approx(2.2685, abs=5e-4)
    assert ratio > 2.2
