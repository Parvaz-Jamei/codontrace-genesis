# PREREG gaps found while designing the JR5 confirmatory runner

Status: list of gaps only. Nothing here changes PREREG.md, the constants, DEVIATIONS.md, record.json or any code.
No value is proposed for any gap. Whether these gaps are closed by DEVIATIONS.md entries or by a new
preregistration is the owner's decision.

Line references are to `docs/prereg/jr5/PREREG.md` (224 lines) on this branch, unless another file is named.
Constants are `docs/prereg/jr5/jr5_prereg_constants.json`. Until a gap is closed, the confirmatory runner should
refuse the affected path rather than pick a value.

## 1. No E1 population design for N = 50 or for m = 0.25

- PREREG.md:40 runs E1 at N = 200 and, on the same seeds, at N = 50; PREREG.md:34 sets T = 11 at m = 0.25;
  PREREG.md:86 counts 2 sex ratios x 2 host N x 40 = 160 runs; PREREG.md:99 assigns one seed block to both N.
- The only pinned population design is the realised-w pilot design (PREREG.md:128-129, m = 0.5, N = 200, T = 5),
  pinned by digest in DEVIATIONS.md. No design (generation model, world size, soft carrying capacity and the other
  `PopulationDesign` fields) is pinned for the E1 cells at N = 50 or at m = 0.25.

## 2. No E1 rule for whole-population extinction or for a census below N

- PREREG.md:35-39 covers fixation and loss of the asexual line (early fixation before generation 3 is excluded,
  cap 20% at PREREG.md:38). It does not say what happens when the whole population dies out before T, or when the
  census falls below N.
- The extinction rule written for the pilot (DEVIATIONS.md entry on branch `jr5/pilot-extinction-rule`, not on
  this branch) applies to the realised-w pilot only.
- The verdict's E1 path (`src/codontrace/claimgate/jr5_verdict.py:879`, `_e1`) has no rule for either case, and its
  counts are read against the registered census.

## 3. No virulence values

- "Low" and "high" virulence are used at PREREG.md:57 (one E2 test per virulence level), PREREG.md:73 (fixed,
  copassaged and frozen replay, each low and high), PREREG.md:88 (E5 {low, high}) and PREREG.md:90 (uniform tax,
  recombination off, migration on: 2 virulence levels).
- The constants carry only the labels `"low"` and `"high"` (`uniform_tax`, `recombination_off`, `migration_on`) and
  the arm names in `parasite_arms`. No numeric virulence, infection cost or kill probability is registered for
  either level.

## 4. Parasite arms not defined

- PREREG.md:73 lists none, heat-killed, fixed, copassaged and frozen replay of a coevolved archive.
- What each arm does in the engine (what "heat-killed" removes, what "fixed" holds fixed, how copassage updates the
  parasite) and which coevolved archive the frozen replay reads are not specified in PREREG.md or the constants.

## 5. Horizon H not yet measured

- PREREG.md:110: H = max(100, ceil(max(host replacement, parasite replacement, fitness delay))), measured in the
  phase 4 pilot (PREREG.md:205; seed block at PREREG.md:100). The constants `horizon` entry holds the rule,
  floor 100 and cap 200, not a value.
- The phase 4 pilot has not run, so H is unknown and no E2, E5 or alternative arm can run.

## 6. E2 mutant not specified

- PREREG.md:55: "obligate outcross residents, uniparental mutant introduced at 0.2" (constants `e2.intro_frequency`).
- Whether the mutant is a selfer or an asexual line, how its genome and mating locus are set, and when it is
  introduced are not specified.

## 7. E5 extinction not defined

- PREREG.md:67: "E5: extinction of obligate selfers versus obligate outcrossers under copassage." PREREG.md:88
  gives the E5 grid.
- What counts as extinction (host population, mating-type lineage), when it is scored (at H or at any time) and the
  per-seed value are not defined.
- The verdict's run record allows no E5 data field (`src/codontrace/claimgate/jr5_verdict.py:459-460`, field sets
  for e1, e2, uniform_tax and mutation_load only).

## 8. No population design for the H = 100 runs

- PREREG.md:163: "3,760 runs, all but E1 at H = 100". PREREG.md:72 runs every arm at N = 200 and N = 50.
- No population design (generation model, census rule, world size, soft carrying capacity and the other design
  fields) is pinned for these long runs.

## 9. The verdict needs all 3,760 runs

- PREREG.md:85-92 defines the grid (total 3,760 at PREREG.md:92), with the alternative arms at PREREG.md:78-83 and
  the phases at PREREG.md:205-207.
- The verdict requires the run set to equal the full grid (`src/codontrace/claimgate/jr5_verdict.py:502-505`,
  grid from `jr5_run_grid` at :344). E1, E2 and E5 alone cannot produce a verdict; runners for mutation load,
  uniform tax, recombination off, migration on and sex ratio 0.25 are also needed.

## 10. EC-3 items held pending the owner

- EC-3 in `docs/prereg/jr5/notes/NOTE.md:325` ("founder homologs have identical coding prefixes") and M1 at
  `docs/prereg/jr5/notes/NOTE.md:290` are not enforced by the boot check
  (`src/codontrace/campaigns/jr5_realised_w_pilot.py:948-969`).
- Held, unchanged, until the owner decides: the founder genome, the `check_founder_coding_prefixes` docstring
  (`jr5_realised_w_pilot.py:953-955`), the segregation-load statement at PREREG.md:125, and the pre-pilot line rule
  (`jr5_realised_w_pilot.py:198`, used by `verified_pilot_design_digest` at :656-697).
- The proposal on this branch, `EC3_HOMOZYGOUS_FOUNDER.md`, is on hold for the same decision.

## Consequence for the runner

E1 calibration (PREREG.md:29-47, seeds at PREREG.md:99) is the only path close to ready, and it still waits on
gaps 1 and 2 and on a passing realised-w pilot gate (PREREG.md:132). E2, E5 and the alternative arms wait on gaps
3 to 8. A verdict waits on gap 9. Changes after the lock go in DEVIATIONS.md before the affected run starts
(PREREG.md:219).
