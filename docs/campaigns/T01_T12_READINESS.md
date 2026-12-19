# T01–T12 readiness

Basis: runtime-capability-registry-v2. This table is not a result.
run_enabled permits an explicitly scoped pilot, not a validated scientific campaign. T01–T10 and T12 are REFERENCE pilots. T11 is ENGINE calibration.
The Orange Pi rate has not been measured.

| ID | Backend | Status | Runner | Consumer | Owner | Gap |
|---|---|---|---|---|---|---|
| T01 | REFERENCE | آمادهٔ پایلوت | `scripts/genesis_long_board_campaign.py` | codontrace.experiments (standalone reference model) | Coder 1 | A registered cross-seed scientific campaign and GenesisEngine adapter are separate from this REFERENCE pilot. |
| T02 | REFERENCE | آمادهٔ پایلوت | `scripts/genesis_long_board_campaign.py` | codontrace.experiments (standalone reference model) | Coder 1 | A registered cross-seed scientific campaign and GenesisEngine adapter are separate from this REFERENCE pilot. |
| T03 | REFERENCE | آمادهٔ پایلوت | `scripts/genesis_long_board_campaign.py` | codontrace.experiments (standalone reference model) | Coder 2 | A registered cross-seed scientific campaign and GenesisEngine adapter are separate from this REFERENCE pilot. |
| T04 | REFERENCE | آمادهٔ پایلوت | `scripts/genesis_long_board_campaign.py` | codontrace.experiments (standalone reference model) | Coder 3 | A registered cross-seed scientific campaign and GenesisEngine adapter are separate from this REFERENCE pilot. |
| T05 | REFERENCE | آمادهٔ پایلوت | `scripts/genesis_long_board_campaign.py` | codontrace.experiments (standalone reference model) | Coder 2 | A registered cross-seed scientific campaign and GenesisEngine adapter are separate from this REFERENCE pilot. |
| T06 | REFERENCE | آمادهٔ پایلوت | `scripts/genesis_long_board_campaign.py` | T06CausalLedgerRunner | Coder 3 | Synthetic reference assay only. The original engine protocol remains unvalidated. |
| T07 | REFERENCE | آمادهٔ پایلوت | `scripts/genesis_long_board_campaign.py` | T07CapsuleTransferRunner | Coder 3 | Synthetic reference assay only. The original engine protocol remains unvalidated. |
| T08 | REFERENCE | آمادهٔ پایلوت | `scripts/genesis_long_board_campaign.py` | T08SkillCompressionRunner | Coder 3 | Synthetic reference assay only. The original engine protocol remains unvalidated. |
| T09 | REFERENCE | آمادهٔ پایلوت | `scripts/genesis_long_board_campaign.py` | T09FunctionalInfoRunner | Coder 4 | Synthetic reference assay only. The original engine protocol remains unvalidated. |
| T10 | REFERENCE | آمادهٔ پایلوت | `scripts/genesis_long_board_campaign.py` | T10EcologicalResilienceRunner | Coder 2 | Synthetic reference assay only. The original engine protocol remains unvalidated. |
| T11 | ENGINE | آمادهٔ پایلوت | `scripts/board_long_campaign.py` | GenesisEngine.run_ticks | Coder 4 | Board rate is unmeasured. UI pressure, multi-day memory, and a second architecture are not in this pilot. |
| T12 | REFERENCE | آمادهٔ پایلوت | `scripts/genesis_long_board_campaign.py` | T12SwarmControlRunner | Coder 4 | Synthetic reference assay only. The original engine protocol remains unvalidated. |

## Commands that exist

```bash
python scripts/board_long_campaign.py inventory
python scripts/board_long_campaign.py run --experiment T11 --seed 7 --arm uninterrupted --ticks 4 --population 6 --workers 1 --output <dir>
python scripts/board_long_campaign.py resume --experiment T11 --seed 7 --ticks 4 --population 6 --checkpoint <dir>/runs/T11/seed_7/arm_uninterrupted/checkpoints/mid.bin --output <dir>
python scripts/board_campaign_analyst.py --campaign <dir>
```

T11's pilot uses `GenesisRuntimeProfile.life_loop_world` and `GenesisEngine.capture_fork` / `from_fork`. It does not answer T01–T10 or T12. It does not measure the board.

## Board plan

On the Orange Pi Zero 3, with the RAM and cooling that will actually be used, run the T11 calibration for 60 to 120 minutes and record seconds per generation, RSS, temperature, and throttling. Do not multiply a single-core time by a hoped-for worker count. The long horizon stays locked only after that measurement. This file does not contain that measurement.
