# 02d — ADDENDA (Wave 1c + engine upgrade E1–E7)
Full source: AGENT_PROMPT_WAVES_0_3.md in this project's workspace (commit b5945f5).

## ADDENDUM 1 — Wave 1c assay validity
v2 results are bitwise-identical in every one of the 4 arms (mean 0.164375). This null is not interpretable.
Manipulation check is mandatory. accept_provisional_source_fitness must be False in the treatment. If the capsule is not wired to action, edge e2 is missing. births>0 is the validity condition for a next-generation claim. A formal amendment with its own digest. Pilot seeds 1000–1009 stay separate from analysis seeds 11–40. oracle_capsule is the positive control. Without a manipulation check the ceiling = runtime_observation / assay_invalid. Wave 3 only after a valid 1c.

## ADDENDUM 2 — mandatory code template
XConfig frozen slots enabled=False, ConfigurationError, conditional to_dict, canonical digest, a pins-unchanged-when-off test, and an enabled-changes-runtime test.

E1 FoodPatchSignalConfig + MOVE_TOWARD_CAPSULE_TARGET + payload mutual information. Floreano 2007, Knoester 2008.
E2 DemeSelectionConfig 2x2 GERMLINE/INDIVIDUAL x CLONAL/MIXED. Grimm POM.
E3 TaskSwitchCostConfig + gorelick_nmi + IsolationAssay. Goldsby 2012, Gorelick 2004.
E4 ScaffoldConfig only if HE02 had a Holm-significant signal. Black 2020.
E5 SteppingStoneRewardConfig. Lenski/Ofria 2003.
E6 morris_screen is a prerequisite of HE02. Grimm ODD 2020.
E7 RecordPolicy with no change of meaning.
Order: E6 → HE02 (E1+E2+E5) → HE03 (E3) → E4 conditional. No Phase M+.

Executable detail for Steps 0–5 is in 04_AGENT_HANDOFF_NEXT_WAVES.md and 01_CHAT_KNOWLEDGE.md.
