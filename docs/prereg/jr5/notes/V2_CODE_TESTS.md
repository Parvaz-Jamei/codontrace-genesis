- Main re-checks the lock right before it starts: when the second lock check returned another lock, main refused
  after the three earlier stages had run.
- Mutants on the gate stop, the anchor check and the seed refusals (each on a scratch copy with the record re-hashed,
  `tests/test_jr5_v2_runs.py` and `tests/test_jr5_v2_chain.py`): 16 of 18 were killed (status check, lock-commit
  ancestry, record bytes at the lock commit, anchor digest ignored, lock check skipped at start, seeds without a
  lock, v1 range refusal, block bounds, boot branch in smoke mode, pilot path without a lock, failed gate continues,
  failed marker not final, lock re-check before main, output sha check, stage order, worker cap). Two survived and are
  redundant layers, not gaps: dropping the 0-149 check leaves 0-149 refused by the v1 sealed-range table, which
  lists it; and the per-stage check that every earlier gate passed cannot be reached, because the marker loop already
  stops at a failed gate and re-runs a stage whose marker is missing before any later stage.
