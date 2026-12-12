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
