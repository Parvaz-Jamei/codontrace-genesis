# Proposal: homozygous JR5 founder to meet EC-3 (not applied)

Status: proposal only, written 2026-11-28 (Asia/Amman). Nothing here is applied. The founder genome, the engine,
the harness, the pinned design, PREREG.md, the constants and DEVIATIONS.md are unchanged on this branch. No run was
made for it: no pilot, no registered or sealed seed. The owner decides whether the finding below is a harness defect
(PREREG section 7: one logged fix, then exactly one re-run on the same seeds) or an instrument failure.

## 1. Locked text and the gap

- EC-3, `docs/prereg/jr5/notes/NOTE.md:325`: "Boot assertion: in every JR5 arm, founder homologs have identical
  coding prefixes."
- M1, `docs/prereg/jr5/notes/NOTE.md:290`: "The fix must cap reproduction events at 1 per lifetime and assert that
  founder coding prefixes are homozygous (see EC-3)."
- Implemented check, `src/codontrace/campaigns/jr5_realised_w_pilot.py:948-969` (`check_founder_coding_prefixes`):
  it requires the (even, odd) prefix pair to be the same across founders, and its docstring (:954-955) says "within a
  founder the two homologs may still differ". That is weaker than the locked text.
- Founder genome on main: tape = `FOUNDER_PROGRAM + mating locus + window`
  (`src/codontrace/genesis/closed_loop_hp_arm01.py:540-545`), `FOUNDER_PROGRAM = "101111000" + "100000"`
  (:129, :133-135; `runtime_profiles.py:47`). Codons 101 111 000 100 000 | 001 | w w. Homologs are the even and odd
  codons (`src/codontrace/genesis/birth.py:1622-1645`): even 101 000 000 ..., odd 111 100 001 ....
- Literal EC-3 test: `tests/test_jr5_ec3_homozygous_founder.py::test_every_founder_has_identical_coding_prefixes_on_both_homologs`,
  `xfail(strict=True)` pending this decision. Output on main with `--runxfail`:
  `AssertionError: 50 of 50 founders break EC-3; first: founder 0: even-homolog prefix 101000 != odd-homolog prefix 111100`.

## 2. Constraints, all from the specification

C1. EC-3: every founder carries one allele twice at each codon pair of the coding prefix.
C2. COPY_SELF must be executed. A discrete-census life runs exactly two tokens: `ticks_per_generation=2`
    (`closed_loop_hp_arm01.py:769`), the token cursor starts at 0 (`organism.py:185`) and advances one token per tick
    (`organism.py:317-318`), max-age death at `tick - birth_tick >= 2` (`death.py:565-570`), and a newborn is not
    stepped in its birth step (`NOTE.md:283`). Tokens 0 and 1 are codons 0 and 1, which is codon pair 0.
    COPY_SELF is codon 111 (`src/codontrace/codon.py:260`), the only reproduction action.
C3. The asexual and the sexual founders come from one genome. `build_population` already boots every founder from
    the same tape and marks the asexual share by index only (`jr5_realised_w_pilot.py:759, 818-820`); keep that.
C4. No ATP constant and no design parameter changes: b = 6, cap 1, census re-endowment to birth_atp 48,
    soft_k_multiple 7, world_size 38, mate search, food, bolus, basal cost, max_age_ticks 2 all stay.
C5. The tape layout stays: program 15 bits, mating locus at bits 15-17, window at bits 18-23, so the locus lock and
    the window decoder read the same offsets.
C6. Sealed and other arms stay byte-identical: the change is opt-in for the JR5 discrete census only.

## 3. Why the obvious homozygous founder does not work

Interleaving the program into itself (`fuse_gametes(P, P)`, `birth.py:1695-1720`) doubles every codon:

    101 101 111 111 000 000 100 100 000 000 | 001 | w w
    tokens: EAT_LUMEN, EAT_LUMEN, COPY_SELF, COPY_SELF, WAIT, WAIT, MOVE_AWAY, MOVE_AWAY, WAIT, WAIT, ...

COPY_SELF moves to tokens 2-3, which a 2-token life never reaches (C2), so every founder would be sterile; the
program also grows to 30 bits and moves the locus and window (breaks C5). Pinned by
`test_interleaving_the_program_into_itself_moves_copy_out_of_the_executed_tokens`.

## 4. The founder that follows from C1-C6

Codon pair 0 is tokens 0-1 (C2) and must hold one allele twice (C1). It must contain COPY_SELF, so it is forced to
111/111. Pair (2, 3) is never executed; it keeps the WAIT allele 000 that the founder already carries at codon 2.
Codon 4 keeps 000. Program:

    proposed FOUNDER_PROGRAM_JR5 = 111 111 000 000 000   (15 bits)
    tape: 111 111 000 000 000 | 001 | w w
    tokens: COPY_SELF, COPY_SELF, WAIT, WAIT, WAIT, SENSE_FOOD, WAIT, WAIT

- Executed: COPY_SELF at tick 1 (one reproduction event, brood 6); the second COPY_SELF is refused by the lifetime cap
  (`semelparous_event_cap`, `population.py:2184-2186`), the M1 safeguard. Any zygote of two such founders has the same
  pair 0 (`test_proposed_homozygous_program_meets_ec3_and_keeps_copy_in_the_executed_tokens` checks all four
  gamete pairings), so no sterile segregant can arise at the executed pair.
- EAT_LUMEN is no longer executed, so food and the bolus become inert in this arm; their values are not changed (C4).
  The brood's pre-census endowment no longer includes eaten food, and it is overwritten by the census re-endowment
  to 48 (EC-2) before any recruit acts, so recruits start every generation exactly as now.
- One reading question for the owner: under the strict reading of "coding prefix" (the homolog regions that overlap
  the 15-bit program, codons 0/2/4 against 1/3/5), codon 4 would also have to equal codon 5, which is the mating locus
  (001, written by `_tape` and the locus lock). The test uses the pairs that lie wholly inside the program
  (0-1 and 2-3). If the strict reading is chosen, codon 4 becomes 001 (SENSE_FOOD, never executed); nothing else moves.

## 5. Implementation sketch (not done)

- `LifeLoopEcologyArm.boot(..., program: str = _PROGRAM)`, used by `_tape`; default keeps every existing arm and sealed
  replay byte-identical (C6).
- `PopulationDesign.founder_program: str | None = None`, added to `_DESIGN_OPT_IN_DEFAULTS` so the old design digests
  hold when unset; the new design sets it to `"111111000000000"`.
- Boot check that enforces the locked text, replacing the weaker check for discrete designs:

      def check_founder_homozygous_prefixes(founders, prefix_bits, codon_width=3, executed_tokens=2):
          # EC-3 (NOTE.md:325) and M1 (NOTE.md:290)
          check_founder_coding_prefixes(founders, prefix_bits, codon_width)        # same across founders (kept)
          pairs = (prefix_bits // codon_width) // 2
          for org in founders:
              even, odd = split_diploid_homologs(org.genome.to_compact(), codon_width)
              if even[: pairs * codon_width] != odd[: pairs * codon_width]:
                  raise PilotInvariantError(f"founder {org.id} is heterozygous in its coding prefix (EC-3).")
              if "COPY_SELF" not in [t.action.name for t in org.compiled_brain.tokens[:executed_tokens]]:
                  raise PilotInvariantError(f"founder {org.id} executes no COPY_SELF in its {executed_tokens} tokens.")

- Tests: (a) the xfail test above loses its marker and passes; (b) the boot check refuses the main founder with the
  EC-3 message and refuses the self-interleaved program with the COPY_SELF message; (c) default-off digests of every
  existing design and the sealed replays are unchanged; (d) mutants: dropping either new condition makes (b) fail.

## 6. Digest impact and the deviation entry it would need

- Plan digest `577bd4ac...` and constants sha256 `e27d3d9e...`: unchanged (no PREREG, constants or plan file edit).
- Pilot design digest: moves from `jr5_e1_population_design:bd493d5b...` to a new value (new `founder_program` field).
- `record.json` manifest digest: moves with the new DEVIATIONS.md entry (DEVIATIONS.md is in the manifest, not in the
  plan digest).
- Required DEVIATIONS.md entry (append-only): the finding (EC-3 / M1 not enforced, heterozygous founders, A/A sterile
  at the executed pair), the failing test and its output, the fix, the new design line, that the pilot gate values were
  seen before this entry (the gate was computed and read on 2026-11-28 before any remedy), and that the re-run is the
  single PREREG section 7 re-run on seeds 13201-13240.
- Blocker to resolve first: `verified_pilot_design_digest` (`jr5_realised_w_pilot.py:656-697`) only accepts a design
  entry that contains `PRE_PILOT_LINE` ("Pilot seeds run before this entry: none.", :198). After the pilot ran that
  line would be false, so the runner needs a reviewed rule for the one permitted re-run entry before any re-run.

## 7. Expected w (analytic; NOT used to choose the genome)

Kept separate: sections 2-4 fix the genome from the locked text alone. This section explains the failed gate.

- Current founders: allele A (101) at pair 0 has no COPY_SELF partner when homozygous, so A/A never reproduces;
  founders are all A/B, q0 = 1/2. Under random union q_g = q0/(1 + g q0), A/A share F_g = 1/(g + 1)^2 for g >= 1
  (the founders have F_0 = 0; the formula would give 1). Per step w_1 = 1/(1 - m) and, for g >= 2,
  w_g = (1/(1 - m)) / (1 - F_{g-1}): 2, 8/3, 9/4, 32/15, 25/12. Registered fit to the noise-free expected counts
  (N 200, p0 0.2, T 5): w = 2.2685. Individual-based model (pairing, segregation, sex draw, brood 6, uniform thinning;
  `scripts/jr5_pilot_expected_w.py`): mean w 2.295, median 90% interval over 40 populations [2.239, 2.352],
  P(pass) 0.000. Observed pilot interval: [2.248, 2.357]. Constant w = 2 control: [1.964, 2.045], P(pass) 1.000.
- Engine probes on unregistered seeds 20001-20020 (N 200): A/A share of sexual newborns 0.2498, 0.1112, 0.0653, 0.0522,
  0.0308 (theory 1/4, 1/9, 1/16, 1/25, 1/36); hermaphrodite fertility 1.000, 0.776, 0.902, 0.913, 0.917; asexual
  fertility 1.000 at every step; every brood exactly 6.
- Proposed founders: no sterile class at the executed pair, so the expectation is w = 1/(1 - m) = 2 with equal
  fecundity per mother. This is a consequence, not the reason for the choice.
