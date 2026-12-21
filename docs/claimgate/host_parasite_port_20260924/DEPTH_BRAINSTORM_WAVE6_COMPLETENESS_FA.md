# Design workshop — wave 6 completeness audit (Persian summary)

**Project:** CodonTrace Genesis
**Base:** `main` at SHA `fa01873f8e565c66e8901282b3f8128d93fe925e` (squash-merge PR #48)
**Audit branch:** `docs/host-parasite-wave6-completeness-audit`

This document summarizes the five English expert rounds
(`DEPTH_BRAINSTORM_WAVE6_COMPLETENESS.md`) for deciding the next step.

## Roles

- **A** digital evolution / ALife
- **B** microbial honesty / genome
- **C** ClaimGate / causal verification

## Round 1 — inventory and defect hunt

Wave 6 (phases 24–26) sits on main: one-pack attach smoke of phases 18–23,
a refresh of the locked HE_HP digests, and the entropy×contingency bridge of phases 11×21.
Each phase has a `PHASE*_REVIEW.md` with wave 1 and wave 2.

**Specific defects:**

1. **Blocking (docs):** the README still said wave 6 was on
   `feat/host-parasite-wave6` / “this PR” — whereas after #48 it is on main.
2. **Blocking:** phase 26 had no Zaman/Adami evidence note and no explanation of
   the companion seed (`S+1000`/`S+2000`).
3. **Blocking (honesty):** DOI `10.3389/fevo.2021.750772` had been wrongly called “Fortuna
   2021”; the real paper is Acosta & Zaman 2022.
4. **Blocking:** wrong Fortuna 2017 title in the evidence for DOI
   rstb.2016.0431.
5. **Documentary:** the wave 6 bridge row was missing from COMPARATOR_MATRIX; there was no phase 25
   double-attach test.

The hard locks were healthy: one DomainProfile, no infection in `engine.py`, BAIC pins
untouched, no `population/`, no claim of Red Queen / phage therapy / CRISPR.

## Round 2 — literature pressure

Real DOIs were confirmed (Zaman 2014, Adami 2000, Acosta & Zaman 2022, Fortuna
2017 rstb, Cornish JMLR 2026, MODES, Channon, Goldsby, JaxLife). Quality pressure:
the ClaimGate protocols are correct; the remaining work is packaging evidence honesty and the README
after the merge — not new infection physics and not a JaxLife/Avida port.

## Round 3 — fix or refuse

| Defect | Decision |
|-----|--------|
| Stale README after #48 | **FIX** |
| Phase 26 evidence note + companion-seed docstring | **FIX** |
| DOI attribution to Acosta & Zaman | **FIX** |
| Fortuna 2017 title | **FIX** |
| COMPARATOR row + phase 25 double-attach test | **FIX** |
| Adapter `__all__` | **REFUSE** (the pattern of earlier waves; not unique to wave 6) |
| Live coevolution / MLS / OEE / therapy / CRISPR / separate profile / BAIC pin | **REFUSE** (hard lock) |

## Round 4 — completeness gate

**Is wave 6 soft-complete for this port slice?**
**Yes, conditional** on running the P0/P1 fixes above, green pytest, the BAIC pins, and
an empty diff / no `engine.py` change against main.

- **Must, before declaring wave 6 finished:** D1–D5 (+ the phase 25 double-attach test)
- **Nice to have but not required:** re-export in `__all__`; richer live-env coupling
- **Out of scope:** infection in the engine, a separate DomainProfile, MLS, exporting Avida
  identity, JaxLife HP, multi-seat co-infection, HGT/CRISPR/therapy/BSL/clinical, proof of
  Red Queen or OEE-MODES

## Round 5 — sign-off and wave 7 seeds (only if earned)

Post-fix scores: A/B/C all accept soft-complete (A’s quality a bit lower because of
the thin digital bridge, not live coevolution).

**Wave 7 seed:** no new numbered biology phase **is earned**. Only an optional sweep of
historical documents that still say “Fortuna 2021” (W7-a deferred; the official reference is CITATIONS +
the corrected evidence) — and a refusal of live coevolution in the engine.

## Fixes made on this branch

- README: phases 24–26 on main @ `fa01873`
- `evidence/phase26_entropy_contingency_bridge.md` + the phase 26 docstring
- CITATIONS + evidence: Acosta & Zaman 2022; the correct Fortuna 2017 title
- COMPARATOR_MATRIX wave 6 bridge row
- Phase 25 double-attach test
- CHALLENGES / REQUIREMENTS: a living reference to Acosta & Zaman

## One-liner

Wave 6 is soft-complete after #48; the DOI/title honesty defects and the stale README were
corrected in this audit — without a wave 7 biology seed and without opening the locks.
