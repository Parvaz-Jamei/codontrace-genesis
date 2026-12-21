# Design workshop — wave 5 completeness audit (Persian summary)

**Project:** CodonTrace Genesis
**Base:** `main` at SHA `f093ed826876b916a140c39e9bba1ef7baeff257` (squash-merge #43–#46)
**Audit branch:** `docs/host-parasite-wave5-completeness-audit`

This document summarizes the five English expert rounds
(`DEPTH_BRAINSTORM_WAVE5_COMPLETENESS.md`) for deciding the next step.

## Roles

- **A** digital evolution / ALife
- **B** microbial honesty / genome
- **C** ClaimGate / causal verification

## Round 1 — inventory and defect hunt

Wave 5 (phases 18–23) sits on main: a soft-complete attach registry, the ARD→FSD transition,
a resources×dynamics factorial, multi-seed contingency, sequential Cornish, and the Scanlan mutator.

**Specific defects:**

1. **Blocking:** wrong title of the Lopez Pascua 2014 paper in
   `evidence/hall_lopez_pascua_ard_fsd.md` (real title: Higher resources
   decrease fluctuating selection…; the DOI was correct). Hall’s title was also incomplete.
2. **Blocking:** phase 23 had no dedicated Scanlan 2015 evidence note.
3. **Blocking (V&V):** `WAVE5_ATTACH_KEYS` had no wiring assert to the
   `attach_*` functions.
4. **Documentary:** the Hall/Lopez DOIs on the ARD/FSD row of the comparator matrix were incomplete.

The hard locks were healthy: one DomainProfile, no infection in `engine.py`, BAIC pins
untouched, no `population/`, no claim of Red Queen / phage therapy / CRISPR.

## Round 2 — literature pressure

Real DOIs were confirmed (Hall 2011, Lopez Pascua 2014, Scanlan 2015, Koskella
2014, Zaman 2014, Fortuna 2021, Cornish, MODES, Channon, Goldsby, JaxLife).
Quality pressure: the ClaimGate protocols are correct; the remaining work is evidence-honesty
packaging and attach wiring — not new infection physics and not a JaxLife/Avida port.

## Round 3 — fix or refuse

| Defect | Decision |
|-----|--------|
| Hall/Lopez evidence title | **FIX** |
| Scanlan note | **FIX** |
| Wave 5 wiring assert | **FIX** + test |
| Matrix DOI | **FIX** |
| Live Avida-scale coevolution inside phase 19/20 | **REFUSE** (engine creep / identity theater) |
| MLS / proved OEE / therapy / CRISPR / separate profile / BAIC pin | **REFUSE** (hard lock) |

## Round 4 — completeness gate

**Is wave 5 soft-complete for this port slice?**
**Yes, conditional** on running the P0/P1 fixes above, green pytest, the BAIC pins, and
an empty `engine.py` diff against main.

- **Must, before declaring wave 5 finished:** D1–D4 (in this audit PR)
- **Nice to have but not required:** richer live-env coupling; re-export in
  `adapters/__init__`
- **Out of scope:** infection in the engine, a separate DomainProfile, MLS, exporting Avida
  identity, JaxLife HP, multi-seat co-infection, HGT/CRISPR/therapy/BSL/clinical, proof of
  Red Queen or OEE-MODES

## Round 5 — sign-off and wave 6 seeds (only if earned)

Post-fix scores: A/B/C all accept soft-complete (A’s quality a bit lower because of
composite digital assays, not live coevolution).

**Wave 6 seeds that survived the five rounds:**

- **W6-a** one-pack smoke bundle: sequential attach of phases 18–23 on one bundle with a ladder audit
- **W6-b** a refresh note for the locked HE_HP digests without touching the BAIC pin
- **W6-c** (optional) a contingency bridge between phase 11 (entropy) and phase 21 without a new biology claim

Killed seeds: the MLS engine, an OEE/MODES-passed claim, infection in the engine, and the rest of
the refuse list.

## Fixes made on this branch

- Hall/Lopez title corrected in the evidence + a pointer to phases 19/20
- Added `evidence/scanlan_2015_mutator_abiotic.md` and an evidence README row
- `WAVE5_ATTACH_CALLABLES` + `assert_wave5_attach_surface_wired` + a phase 18 test
- DOI and `COMPARATOR_MATRIX` format

## Suggested decision for you

1. Merge this audit PR to main → wave 5 is officially soft-complete.
2. If you want to continue: open only seeds W6-a/b (and optional c); do not open the rest.
3. If the priority is elsewhere (for example HE or open discovery), postpone wave 6 — the
   host–parasite locks are stable.
