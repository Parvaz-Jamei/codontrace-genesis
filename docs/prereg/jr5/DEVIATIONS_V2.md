# JR5 preregistration v2: deviations and design log

Append-only. Each entry starts with a `## YYYY-MM-DD:` heading. The v2 record
(`PREREG_V2.record.json`) hashes this file, so any change needs a new record and
both pins.

## 2026-12-12: pre-pilot design entry for the v2 realised-w pilot

- Scope: the v2 realised-w pilot (PREREG_V2 section 8 item 5, first stage), seeds 14201-14240, N = 200, m = 0.5.
- Design: the v1 pilot design of the 2026-11-28 DEVIATIONS.md entry with one change, the v2 homozygous founder
  program `111111000000000` (PREREG_V2 section 2 and gap 1). Every other field and every analysis number is the v1 one.
- Realised-w pilot population design: `jr5_e1_population_design:f66b4a0fb6d576afe9c6302c7b08d705c295baa59646d14ecd3019bbd23c18a6`
- Pilot seeds run before this entry: none.
- No v2 seed runs before the v2 lock (constants status `locked`, merged to main) and its anchor on `jr5/commitments`.

## 2026-12-12: E2 rule for whole-host extinction made final (before any v2 seed)

- Scope: PREREG_V2 section 4, gap 8, the decision-rule bullet of the review of ae35fc0 (N1). It was marked as awaiting
  the owner; the owner passed the choice to an interdisciplinary review, whose recommendation is now the final text.
- Change: the primary analysis stays the survivor pairs (S11). The decision now needs the primary analysis and both
  arm-differential worst-case bounds (`bound_low`: extinct treatment seeds 0, extinct control seeds 1; `bound_high`:
  the reverse) to reject in the same direction. These bounds replace the same-score pair (every extinct seed 0, then
  1) in the decision; that pair is now reported only, because it is not a worst-case bound when both cells lose seeds.
  Seeds extinct in both cells enter no bound but count toward the per-contrast cap. Holm uses each contrast's largest
  p of the three. A frozen-replay seed whose copassaged source died out before H is an exclusion of that cell
  (`replay_source_extinct_at`), counted toward its cap; the last pool is never held fixed.
- Reported, not decisional: stratum sizes with the exact McNemar test of S01 against S10, the same-score pair, a
  tipping-point grid, the last census of each extinct run, and E5.
- Unchanged: seeds, N, H, alpha, the Holm family, the registered E2 test and the 20% caps per cell and per contrast.
- Pilot seeds run before this entry: none. No v2 seed has run.
