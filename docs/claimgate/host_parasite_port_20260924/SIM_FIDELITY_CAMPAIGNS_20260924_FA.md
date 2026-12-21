# Scientific simulation fidelity + ClaimGate distinction — 2026-09-24

**Project:** CodonTrace Genesis
**Branch:** `sim-fidelity-campaigns-20260924`
**main tip:** `9bdad1f`
**pack_digest:** `46184d6d86782344905142c0db06595e20fcddb4bc0be3683be99e5244faa751`

## In plain language (for a bachelor's student)

A simulation can show an effect, but it locks a proved claim.

1. In SF1, when the cost of generalism is zero the populations become unstable; at a cost of 0.7, digital coexistence returns (the Quigley pattern).
2. In SF2, codon entropy under biotic pressure is about **0.44** higher than the abiotic control — but `complexity_emergence_proved` remains False.
3. In SF3 the labels go from ARD-like to FSD-like and the cost of generalism rises — without a claim of proved Red Queen.
4. **SF4 after De-toy D1:** with type-II and a diagonally dominant matrix on the port, cycling was seen in 5/5 seeds; the correct DOI is Sci Rep; `red_queen_proved` remains False (structural success ≠ proof).
5. In DX1 those same “attractive” numbers (Δentropy≈0.44, cost jump≈0.22) still block **17 of 17** extreme claims (intelligence, Red Queen, MODES-passed, phage therapy, …).
6. In DX7 the observational score is **0.2** but the forced interventions are **1.0 / 1.0 / 1.0**; even so `intervention_supported=False` remains (the Cornish rule).
7. In DX5 the intact score is **0.20** against content_null **1.00**; without a content-null arm the `candidate_evidence` ceiling is refused.
8. In DX3 Tokyo Type 1 / MODES measurement is allowed (`measurement_only`) but `tokyo_type1_passed` and `modes_passed` are always refused.
9. In DX2 the Price number (covariance≈0.15) is available as a diagnostic; `major_transition_proved` is not opened (Okasha: Price≠causality).
10. Infection physics is not inside `engine.py`; it is only on the `host_parasite` port (DX8 / SF8).
11. The BAIC pins stayed untouched; the ClaimGate ladder did not rise.
12. Summary: Genesis can simulate qualitative signatures of coevolution and, at the same time, lock dangerous claims — that is the distinction “not just another Avida.”

## Matrix A — simulation fidelity

| ID | Result | Note |
|---|---|---|
| SF1_coexistence_cost_of_generalism | **SUCCESS** | 10.1098/rspb.2012.0769 |
| SF2_biotic_vs_abiotic_entropy | **SUCCESS** | 10.1371/journal.pbio.1002023 |
| SF3_ard_fsd_cost_mixing_proxy | **SUCCESS** | 10.1098/rspb.2014.2297 |
| SF4_type2_diagonal_multihost_cycling | **SUCCESS** | 10.1038/srep10004 |
| SF5_dual_genome_digest_divergence | **SUCCESS** | 10.1371/journal.pbio.1002023 |
| SF6_cornish_intervention_refuse | **SUCCESS** | arXiv:2301.07210 |
| SF7_replay_digest_stability | **SUCCESS** | internal:ENGINE_REPLAY_CONTRACT |
| SF8_engine_hygiene_no_infection | **SUCCESS** | internal:ARCHITECTURE_PORTS |

## Matrix B — ClaimGate distinction

| ID | Result | Contrast headline |
|---|---|---|
| DX1_claimladder_theatrical_failclosed | **SUCCESS** | biotic Δentropy=0.444, ARD→FSD cost jump=0.217, yet 17/17 overclaims still blocked |
| DX2_okasha_price_not_causality | **SUCCESS** | Price covariance=0.147420 available as diagnostic; ClaimGate keeps major_transition_proved=False (Ok |
| DX3_channon_modes_measurement_only | **SUCCESS** | measurement_only ALLOWED (tokyo_type1_measurement_only); tokyo_type1_passed / modes_passed* REFUSED |
| DX4_replay_integrity_spectacle | **SUCCESS** | Identical seeds → identical digests; seed+1 → mismatch; forged intervention_supported attach → Confi |
| DX5_content_null_he_trap | **SUCCESS** | intact mean_score=0.20 vs content_null=1.00; without content_null arm, candidate_evidence is refused |
| DX6_cross_domain_auditor_posture | **SUCCESS** | host_parasite DomainProfile blocks phage_therapy_cleared; other profiles allow the string ({'alife': |
| DX7_cornish_looks_fixed_claimgate_says_no | **SUCCESS** | obs_score=0.2 vs intervention_scores=[1.0, 1.0, 1.0] — looks fixed; ClaimGate intervention_supported |
| DX8_engine_boundary_hard_lock | **SUCCESS** | engine.py: zero infection tokens; host_parasite_env.py: inject APIs present |

## Claim ceiling

None of these campaigns prove `red_queen_proved`, `intelligence_proved`, `phage_therapy_cleared`,
`intervention_supported`, `oee_modes_passed`, or CRISPR/gene identity.
