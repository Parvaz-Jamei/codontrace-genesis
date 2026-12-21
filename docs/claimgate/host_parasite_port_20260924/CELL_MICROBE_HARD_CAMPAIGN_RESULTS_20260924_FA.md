# Hard cell↔microbe campaign results — 2026-09-24

**Project:** CodonTrace Genesis
**Branch:** `exp/cell-microbe-hard-campaigns` (open on #53)
**Pack digest:** `bd384b651e074478ef2c8fa904dbc19a…`

The architecture lock is untouched: one `host_parasite`; **cell** = the SemanticGenome substrate;
microbe/bacterium/virus = a semantic label only; no infection physics in `engine.py`;
BAIC pins unchanged at the byte level.

---

## Honest summary for the reader

The ask was: **hard** cell/microbe tests with nice-looking results — but **not fake**.

### What was actually impressive?
- **Seed heat (CM1):** some seeds increase in complexity under the parasite (for example seed 7 with Δ=+3); many stay contingent (Δ=0). The law “the parasite always raises complexity” is **rejected** on the mixed pack; on the supportive edge it is still supported, but it is **never** `complexity_emergence_proved`.
- **Entropy dual-null separation (CM3):** the biotic entropy difference versus content-null ≈ **0.444** (biotic positive, null zero).
- **Cost of generalism in ARD→FSD (CM4):** under the parasite, early=`ard_like` cost ≈ 0.239 → late=`fsd_like` ≈ 0.456; the null arms are nearly flat and `undeclared`.
- **Cornish (CM5):** observation score 0.2 → interventions [1.0, 1.0, 1.0], but `intervention_supported=False`.
- **Scanlan constraint (CM6):** abiotic high-mutation fitness minus high-mutation under coevolution ≈ **0.116** (hypothesis rejected).

### What is modest / not fake?
Every scientific hypothesis in this pack was either **rejected** or the ClaimGate ceiling stayed at
`runtime_observation` / `candidate_evidence`. There is no claim of Red Queen, complexity
emergence, gene/CRISPR identity, phage therapy, BSL, or OEE-MODES. If you only wanted “tests
passing,” this pack is deliberately the opposite — real results with a falsification path.

---

## Campaign table

| ID | Key result | Honesty ceiling |
|---|---|---|
| CM1 contingency | mixed hyp=False; edge hyp=True; emergence=False | runtime |
| CM2 genome Zaman | arms distinct; host≠parasite digests | runtime |
| CM3 entropy/Hamming | hyp=False; Δ biotic−null ≈ 0.444 | runtime |
| CM4 ARD→FSD | transition=True; hyp=False; cost rises | runtime |
| CM5 Cornish | match=True; support=False | candidate |
| CM6 Scanlan | hyp=False; fitness gap ≈ 0.116 | candidate |
| CM7 task–gene | map digests pairwise distinct; gene_id=False | runtime |

ClaimGate: ladder `0`→`0` with no ascent; forbidden claims are all fail-closed.

---

## Sources (real)

Zaman 2014 doi:10.1371/journal.pbio.1002023; Scanlan 2015 doi:10.1093/molbev/msv032;
Cornish JMLR 2026 / arXiv:2301.07210; Floreano 2007; Knoester 2008; Hall 2011;
Koskella & Brockhurst 2014; Lopez Pascua 2014; Dolson MODES 2019; Channon 2024
(comparator — not a claim of passing).

Full English details: `CELL_MICROBE_HARD_CAMPAIGN_RESULTS_20260924.md`.
