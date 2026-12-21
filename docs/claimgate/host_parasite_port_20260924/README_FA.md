# Summary of the CodonTrace digital host–parasite port (2026-09-24)

This pack is an **optional DomainProfile** named `host_parasite`; it is **not a separate engine**
and it does not implement infection physics in `engine.py`. This profile only labels claims
and supplies optional environment/campaign protocols.

## Architecture and delivery status

The Genesis engine and its cells remain a domain-neutral ALife substrate. The
`host_parasite` port is an optional add-on and covers the phases below; all of
phases 1 through 9 are on main; wave 3 is placed under wave 4. Wave 4 (phases 14–17) is on `feat/host-parasite-wave4-modes`. See `DEPTH_BRAINSTORM_WAVE4.md` and `MODE_AUDIT_WAVE4.md`.

1. Declarative intervention menu and strict blocking — **delivered**.
2. Optional `HostParasiteEnv` and the dual-null pattern — **delivered**.
3. Intervention falsifiability and claim-honesty gates — **delivered**.
4. Multi-seed campaign, canonical digests, and the ClaimGate factory — **delivered**.
5. Spatial structure, vertical/hybrid transmission, and range diagnostics — **delivered**.
6. Abiotic×biotic factorial, network digest, and preregistration — **delivered**.
7. Three-arm freeze/replay/reciprocal campaign and repertoire-richness digest — **delivered**.
8. Interaction continuum and vertical-transmission × spatial-mode factorial — **delivered**.
9. Evolvability falsifiability test, Cornish campaign, comparator matrix, and HE_HP digests — **delivered**.
10. Dual-genome digest on the Zaman arms (wave 3) — **this PR**.
11. Codon entropy / Hamming distance with dual-null (wave 3) — **this PR**.
12. HGT-like protocol + intracellular/free-living pack (wave 3) — **this PR**.
13. Declarative task–gene map (wave 3 earn-in).
14. Mode-completeness hardening (wave 4) — **this PR**.
15. Genome × VT × spatial × continuum factorial (wave 4) — **this PR**.
16. Virulence/resistance quality proxy (wave 4) — **this PR**.
17. Price≠causality refusal test (wave 4 earn-in).
18. Soft-complete journal attach-registry pack (wave 5) — **this PR**.
19. ARD→FSD transition and cost of generalism (wave 5) — **this PR**.
20. Resources × coevolutionary-dynamics factorial (wave 5) — **this PR**.
21. Multi-seed contingency under parasitism (S1; wave 5) — **this PR**.
22. Sequential-intervention Cornish deepening (wave 5) — **this PR**.
23. Scanlan mutator dual-null (wave 5 earn-in) — **this PR**.

## Domain lock

For this port, digital **host** and **parasite** roles, with a microbe–virus
analogy, are enough. A separate `DomainProfile` is not added for bacteria, archaea, or laboratory cells. Genesis cells remain the domain-neutral ALife substrate, and
`host_parasite` only labels claims and optional environment/campaign
protocols. CRISPR genetics, in-engine infection, and taxonomic packs are out of scope.
Details of the additive HE_HP pack are in
[`docs/hard_experiment_hp/`](../../hard_experiment_hp/).

## Claim scope

This port makes no clinical claim, and no claim of vaccine/antiviral efficacy, phage therapy, epidemic
prediction, or BSL certification. Its evidence and results stay inside the digital scope and for
ClaimGate audit.

## Related documents

- `API_SKETCH.md` — adapter contract and API.
- `REQUIREMENTS.md` — requirements and out-of-scope items.
- `PHASE1_REVIEW.md` through `PHASE9_REVIEW.md` — reviews of the delivered phases.
- `CITATIONS.md` — bibliography and research analogies.

## De-toy brainstorm (2026-09-24)

After the SF campaigns (7 successes / 1 honest failure in SF4), a five-round workshop:

- `DETOY_BRAINSTORM_5ROUND_20260924_FA.md` — Persian summary
- `DETOY_BRAINSTORM_5ROUND_20260924.md` — full English text + wave 1 / wave 2
- `DETOY_PHASE_PLAN.md` — phases D0–D7 (first code slice: D0+D1)

Key sentence: a simulation can show an effect, but it locks a proved claim.
