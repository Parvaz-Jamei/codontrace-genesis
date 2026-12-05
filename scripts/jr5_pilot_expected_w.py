"""Expected realised w and gate ratio of the pinned JR5 realised-w pilot design (numpy only, seeded).

Diagnosis of the failed realised-w pilot gate (tests/test_jr5_pilot_diagnosis.py and
docs/prereg/jr5/proposals/EC3_HOMOZYGOUS_FOUNDER.md, section 7). No
engine run and no registered seed: the model below is derived from the engine
code. Founders are heterozygous A/B at diploid locus 0 (A = codon 101 EAT_LUMEN
on the even homolog, B = codon 111 COPY_SELF on the odd homolog). The expressed
program is the interleaved genome, so an A/A zygote has no COPY_SELF codon and
never reproduces (recessive sterility). Every fertile hermaphrodite and every
asexual mother bears exactly b = 6; sons at m = 0.5; census thinned to N
uniformly without replacement.

Part 1: deterministic per-step odds ratios w_g = 2 / (1 - F_{g-1}), F_g = 1/(g + 1)^2,
        and the registered fit to the noise-free expected counts.
Part 2: Wright-Fisher sampling with those w_g (the registered power-simulation model
        with only w changed), plus the constant w = 2 control.
Part 3: individual-based genotype model (random pairing with male x male refused,
        hermaphrodite x hermaphrodite pairs both bear, segregation 1/2, sex draw,
        brood 6, uniform thinning).
All fits use tests/_jr5_e1_fit.py (the registered bias-reduced fit).

Usage: python scripts/jr5_pilot_expected_w.py [POPULATIONS_PART2] [POPULATIONS_PART3]
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tests._jr5_e1_fit import MAX_ITER, TOL, fit_logit  # noqa: E402

T, N, P0, BROOD, MALE = 5, 200, 0.2, 6, 0.5
T_95_DF39 = 1.6848751217112248
GROUP = 40
X = np.arange(T + 1.0)
Organism = tuple[bool, int, int]  # (is male, allele on even homolog, allele on odd homolog); 0 = A, 1 = B


def slope(counts: list[float]) -> float:
    beta = fit_logit(
        np.asarray(counts, float), np.full(T + 1, float(N)), X, bias_reduced=True, tol=TOL, max_iter=MAX_ITER
    )
    return float(beta[1])


def per_step_w() -> list[float]:
    aa = [0.0] + [1.0 / (g + 1) ** 2 for g in range(1, T + 1)]
    return [2.0 / (1.0 - aa[g - 1]) for g in range(1, T + 1)]


def summarise(name: str, slopes: list[float]) -> None:
    s = np.array(slopes)
    groups = s[: len(s) // GROUP * GROUP].reshape(-1, GROUP)
    mean, sd = groups.mean(1), groups.std(1, ddof=1)
    half = T_95_DF39 * sd / math.sqrt(GROUP)
    lo, hi = np.exp(mean - half), np.exp(mean + half)
    print(
        f"{name}: populations {len(s)}, mean log w {s.mean():.4f} (w {math.exp(s.mean()):.4f}), SD {s.std(ddof=1):.4f}; "
        f"groups of {GROUP}: median 90% CI [{np.median(lo):.3f}, {np.median(hi):.3f}], "
        f"P(pass) {np.mean((lo >= 1.8) & (hi <= 2.2)):.4f}, P(CI above 2.2) {np.mean(lo > 2.2):.4f}"
    )


def wright_fisher(w: list[float], populations: int, seed: int) -> list[float]:
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(populations):
        k = [int(P0 * N)]
        for g in range(T):
            p = k[-1] / N
            q = w[g] * p / (w[g] * p + 1 - p)
            k.append(int(rng.binomial(N, q)))
        out.append(slope([float(v) for v in k]))
    return out


def individual_population(rng: np.random.Generator) -> list[float] | None:
    asexual = int(P0 * N)
    sexual: list[Organism] = [(bool(rng.random() < MALE), 0, 1) for _ in range(N - asexual)]
    counts = [float(asexual)]
    for _ in range(T):
        fertile = [o for o in sexual if not (o[1] == 0 and o[2] == 0)]
        pool = [fertile[i] for i in rng.permutation(len(fertile))]
        mothers: list[tuple[Organism, Organism]] = []
        waiting: list[Organism] = []
        for o in pool:
            partner = next((j for j, other in enumerate(waiting) if not (other[0] and o[0])), None)
            if partner is None:
                waiting.append(o)
                continue
            other = waiting.pop(partner)
            mothers.extend((mom, dad) for mom, dad in ((o, other), (other, o)) if not mom[0])
        kids: list[Organism] = []
        for mom, dad in mothers:
            for _ in range(BROOD):
                even = mom[1] if rng.random() < 0.5 else mom[2]
                odd = dad[1] if rng.random() < 0.5 else dad[2]
                kids.append((bool(rng.random() < MALE), even, odd))
        born_asexual = asexual * BROOD
        total = born_asexual + len(kids)
        if total == 0:
            return None
        if total > N:
            keep = rng.choice(total, N, replace=False)
            asexual = int(np.sum(keep < born_asexual))
            sexual = [kids[i - born_asexual] for i in keep if i >= born_asexual]
        else:
            asexual, sexual = born_asexual, kids
        counts.append(float(asexual))
    return counts


def main(argv: list[str]) -> None:
    part2 = int(argv[0]) if argv else 20000
    part3 = int(argv[1]) if len(argv) > 1 else 4000
    w = per_step_w()
    print("Part 1: per-step w_g =", [round(v, 4) for v in w])
    logit = [math.log(P0 / (1 - P0))]
    for v in w:
        logit.append(logit[-1] + math.log(v))
    p = [1 / (1 + math.exp(-v)) for v in logit]
    print("  expected asexual frequency p_g =", [round(v, 4) for v in p])
    s = slope([N * v for v in p])
    print(f"  bias-reduced fit to the expected counts: log w = {s:.4f}, w = {math.exp(s):.4f}")
    summarise("Part 2 (Wright-Fisher, w_g)", wright_fisher(w, part2, 20261128))
    summarise("Control (Wright-Fisher, constant w = 2)", wright_fisher([2.0] * T, part2, 20261129))
    rng = np.random.default_rng(20261130)
    slopes = [slope(c) for c in (individual_population(rng) for _ in range(part3)) if c is not None]
    summarise("Part 3 (individual-based genotype model)", slopes)


if __name__ == "__main__":
    main(sys.argv[1:])
