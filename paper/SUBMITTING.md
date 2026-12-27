# JOSS submit pack

The six-month public-history gate passed on **23 November 2026**. The first
commit is dated `2026-05-21` and the repository became public on `2026-05-22`.
JOSS asks for more than six months of public development
(<https://joss.readthedocs.io/en/latest/submitting.html>).

Paper files (ready now):

- [`paper/paper.md`](paper.md)
- [`paper/paper.bib`](paper.bib)

The BAIC 2026 Persian manuscript is **not** in this repository. That earlier
draft was not accepted or published and remains outside the public tree, with
`paper/baic/` listed in `.gitignore`. The evidence it cites stays in the repository:
`docs/claimgate/biomedical_study.json`, `docs/claimgate/defect_grid.json`,
`docs/claimgate/risk_bar.json`, and `docs/hard_experiment_01/results_v7.json`.

Submit URL when the date has passed and CI on `main` is green:

https://joss.theoj.org/papers/new

## Form values

| Field | Value |
|---|---|
| Software repository | `https://github.com/Parvaz-Jamei/codontrace-genesis` |
| Paper file | `paper/paper.md` |
| Suggested citation | CodonTrace Genesis |
| Version at submit | `0.3.0b37` (or the then-current public GitHub tag / PyPI release) |
| Software license | AGPL-3.0-or-later |
| Author | Parvaz Jamei |
| ORCID | `0009-0002-9980-270X` |
| Affiliation | Independent researcher |
| Archive DOI | `10.5281/zenodo.20336664` (Zenodo concept DOI; mint a versioned DOI on acceptance) |

## Honest claims only

- Software paper, not a research-results paper.
- Avida / MABE2 adapters are skeletons.
- Biomedical ClaimGate is a `DomainProfile` port (COU / risk labels). Not SaMD,
  not FDA/CE, not ASME V&V 40 certification.
- Default sign-flip p is exhaustive only for n≤20; Monte Carlo otherwise.
  Meet-in-the-middle is opt-in and must not recut HE01 pins.
- Default paired CI is BCa. Studentized percentile-t is opt-in.
- Not an Avida replacement, not AGI, not collective intelligence.
- HE02 ceiling remains `runtime_observation` unless later evidence earns more.

## Before you click submit

1. CI green on the exact `main` tip you will name.
2. The `Draft PDF` workflow (`.github/workflows/draft-pdf.yml`) is green and
   the `paper` artifact renders correctly.
3. `paper.md` still matches the running software (commands, class names and
   numbers it quotes).
4. ORCID and affiliation in `paper.md` and `CITATION.cff` are what you want
   published.
5. The AI usage disclosure in `paper.md` accurately lists the AI tool families,
   known model versions (where logged), scope of use, and human-authored design
   decisions, and you can stand behind the review statement in it.
6. A Zenodo archive exists for the accepted version at the end of review. The
   concept DOI `10.5281/zenodo.20336664` resolves to the latest archived cut
   (currently `v0.3.0b36`, `10.5281/zenodo.25490517`); mint a versioned DOI for
   `v0.3.0b37` (or the final accepted tag) upon acceptance.
7. Do not use AI in editor/reviewer email.
