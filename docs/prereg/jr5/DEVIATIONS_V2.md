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

## 2026-12-12: H runners, horizon-pilot extinction rule and run records (before the horizon pilot)

- Scope: the horizon pilot (14901-14930), E1 (14101-14180) and the confirmatory runs (14001-14060), PREREG_V2
  sections 6 and 7. Recorded before any horizon-pilot, E1 or confirmatory seed.
- Horizon pilot, no imputation: a seed whose probe population (pressured or absent) dies out is recorded with its
  extinction generation, left out of the fitness delay and counted toward floor(0.2 x 30) = 6 seeds per N; above that
  the horizon gate fails closed and the chain stops. Extinctions are reported only and tune neither H, the cap nor any
  rule. The fitness delay of N is the median of the measurable per-seed delays (first generation whose pressured
  birth-rank sign differs from the absent one); H takes the larger N value. H is anchored on `jr5/commitments`
  (block 14901-14930) and the main stage reads it only from that verified anchor.
- E1: one commitment key per (m, N) cell (block plus cell suffix); all four plan anchors before the first seed, one
  withheld-fits anchor per cell before the gate; the gate runs on the v2 seed split (m = 0.5 on 14101-14140, m = 0.25 on
  14141-14180), every other number the v1 one.
- Confirmatory: one seed vector for every cell; copassaged before frozen replay; recombination-off and migration-on
  cells carry the copassaged arm at their virulence; run records carry extinction, last-census and replay-source
  fields; the mutation-load endpoint is the log offspring per adult in generation H; A1-A3 are reported, not stops;
  the E2 family uses the final rule with the registered paired t test and BCa interval after the records are anchored.
- Parasite schedule applied by the campaign layer (the engine contact is round-robin), passage stream `jr5-passage`.
- Fix found while wiring migration: immigrants had no birth record, so the max-age death never removed them and a
  parent survived a step. Each immigrant now gets a birth record at the tick it joins. No run used migration before.
- The chain re-derives every kept gate from its records and remote anchors on resume; a marker alone is not trusted.
- Pilot seeds run before this entry: none. No v2 seed has run.

## 2026-12-12: horizon-pilot delay edges written as the runner computes them (before the horizon pilot)

- Scope: PREREG_V2 section 6, review L-D of the runner round. Documentation only; no behaviour and no parameter
  changes.
- The median of N is taken over the kept seeds whose delay is measurable, with no minimum number of such seeds (one
  is enough). If no kept seed at either N has a measurable delay, H takes the floor of 100 and the horizon gate
  passes unless the extinction cap failed.
- The record now also hashes `src/codontrace/campaigns/jr5_commitments.py` (the cell-keyed anchors).
- Pilot seeds run before this entry: none. No v2 seed has run.

## 2026-12-12: lock commit of PREREG v2

- Scope: the lock commit (PREREG_V2 section 8). The v2 constants status changes from `draft_not_locked` to `locked`
  and the PREREG_V2 status line says locked; the record and both pins are regenerated.
- No parameter, design or analysis changes. The lock holds only once this commit is merged to main and the lock
  anchor for block 14000-14999 is on `jr5/commitments`.
- No v2 seed has run.
