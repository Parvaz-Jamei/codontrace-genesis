# Start here — next CodonTrace Genesis agent

This folder is the **role copy** of the previous agent (chat knowledge + prompts + the Wave 1c patch).

## Reading order
1. This file
2. `01_CHAT_KNOWLEDGE.md` (status, rules, numbers, root cause of the bug)
3. `04_AGENT_HANDOFF_NEXT_WAVES.md` section 3 = the executable prompt for Steps 0–5
4. `02_AGENT_PROMPT_WAVES_0_3.md` = rules + waves 0–3 + Addendum 1 (assay) + Addendum 2 (E1–E7)

## First task (right now)
Repository: `Parvaz-Jamei/codontrace-genesis`  
base must be `49b9f2c` (if main has moved ahead, rebase and retest).

```bash
git clone https://github.com/Parvaz-Jamei/codontrace-genesis.git
cd codontrace-genesis
git checkout -b cursor/wave-1c-e2-coupling-c909 49b9f2c
gunzip -c 03_0001-wave-1c-e2-coupling.patch.gz | git am --3way
```

SHA256 of the raw patch file (after gunzip):  
`af6db978e31ec38198cf2679c96e95c47d7a0fdbab69ccb3aec0234fc2172a52`

Then the tests listed in the handoff, a draft PR titled  
`fix(he01): Wave 1c e2 coupling + valid manipulation check (v3)`  
and a decision against **PR #25** (the competitor; invalid assay). Only one of them may merge.

ClaimGate ceiling: `runtime_observation`. Identity: `0.3.0b4.dev0`. A–E pins untouched. No tag/PyPI.

## After that
Wave 1d (fix sd=0 by seeded randomization of role/food) → E6 → HE02 → HE03 → wave 3.

Report each wave in at most 10 lines.
