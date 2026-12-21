# Controlled transfer and behavioral diversity

These opt-in experiments leave population ticks, genome interpretation, ATP and evidence grading unchanged. Foraging uses the earlier independent ecology. Program search is a separate population with no ATP or birth ledger. The two policies meet in a bench firmware image as independent commands. No causal claim links these studies.

## Reproduce with the project's Python environment and Bash

Use a fresh destination for each output. The check command regenerates the entire main panel. Hashes detect inconsistency, not authorship. Preserve the plan before running a new experiment.

```bash
export PYTHONPATH=$PWD/src
p=codontrace.experiments.frontiers
python -m "$p" plan --seeds {401..416} --size 32 --generations 96 --out design.json
python -m "$p" run design.json --out results.json
python -m "$p" check design.json results.json
python -m "$p.ambiguity" --out diagnostic.json
python -m "$p.partial" design.json --out partial.json
python -m pytest -q tests/test_frontiers.py
```

### 7. What did selection identify?

Each token indexes a shared four-bit binary table. For each left fold the input bit precedes the next opcode and operand. Test compositions use the same primitives as training. This implements the split principle of [CFQ](https://arxiv.org/abs/1912.09713) and [COGS](https://aclanthology.org/2020.emnlp-main.731/) on a small Boolean grammar. It does not reproduce those benchmarks. Truth comes from the existing lifetime circuit. Fitness sees all eight inputs of each of four ordered pairs 01, 12, 23, 30. The final decoder is evaluated on reversed pairs, eight remaining pairs including repeats and all 64 triples times 16 inputs. No test score chooses a parent.

The selected and shuffled-label arms keep one elite, use three-way tournaments and one bit flip per other offspring. Shuffling retains the number of positives per expression. The neutral arm samples parents uniformly and measures final slot zero without an elite. Thus the neutral contrast also changes retention. Use shuffled for the matched search comparison. Starts and variation draws are paired across arms. Seeds are the units, not truth table rows.

The full training set identifies one decoder by enumeration. The post hoc partial panel retains either 01 and 23 or 12 and 30. Each spans the four tokens once, loses position balance and admits four exact solutions. A uniform mean over those solutions is a reference, not a null distribution for the optimizer. The diagnostic enumerates every subset and chooses an unobserved row maximizing worst-case elimination among compatible tables. Answers are diagnostic only. A future confirmatory study should freeze these interventions and choose new seeds before examining outputs.

### 8. Repeatability under native dynamics

Use upstream [Avida](https://github.com/devosoft/avida/tree/47f13dadb547fcf10f620ace60247f38b30b8b16) and [MABE2](https://github.com/mercere99/MABE2/tree/499b725b6ac6a3debf80cb011d04f1300a551961) source roots and trusted local executables. Supply paths explicitly. No network installs occur in the harness.

```bash
python scripts/prepare_native_bench.py "$AVIDA_SRC" "$MABE2_SRC" inputs
python -m "$p.benchmark" --avida "$AVIDA_BIN" --mabe2 "$MABE2_BIN" \
 --avida-inputs inputs/avida --mabe2-inputs inputs/mabe --seeds {311..316} --out bench
```

Two launches per external seed, two fresh in-process Genesis foraging worlds. Avida starts from default-heads and records fitness every ten updates through 100. MABE2 runs NK (population 1000, N=100, K=3), with a clock column through update 25. Foraging counts living offspring through generation 25 with extinction absorbing. Each repeated trajectory must match, with a binary and input fingerprint for external programs. Time columns must increase and reach the endpoint. Distinct trajectories across seeds detect a constant-output failure mode. Native units, dynamics and horizons differ. There is no shared logic task or performance ranking here. The next comparison needs equivalent observation, action and budget contracts implemented inside both external runtimes, then a conformance suite. See [digital logic evolution in Avida](https://www.nature.com/articles/nature01568).

### 9. DecisionProbe on esp32dev

```bash
d=firmware/esp32/DecisionProbe
g++ -std=c++11 -Wall -Wextra -Werror -pedantic -I "$d" tests/decision_probe/host.cpp -o probe
python scripts/decision_probe.py --host ./probe --out host.json
python scripts/check_decision_policy.py evidence/trace.json evidence/front.json
pio run -d "$d"
# With an already programmed bench board and pyserial
python scripts/decision_probe.py --port "$PORT" --out serial.json
```

Use the two evidence files in the accompanying archive for the policy check. It replays the actual birth and decoder selection. A specific offspring is a deployment example, not an optimality claim. UART 115200 ASCII LF only, up to 34 bytes excluding LF. R resets all state. Dttc requests cue 0..3 at two-digit tick 00..19. Att instead reads the raw 12-bit [ADC](https://docs.espressif.com/projects/arduino-esp32/en/latest/api/adc.html) on GPIO35 and divides by 1024. Fttb reports success bit before the next request. Abstention requires zero. C followed by one bit and 1..16 opcode-bit pairs evaluates an independent circuit. Invalid frames return ERR. No actuator, radio, authentication, swarm framing or energy measurement. This is a separate sketch from SwarmSensor. Host and serial parity use digital requests. Analog thresholds still require a characterized source and board-specific calibration. No sim-to-real inference follows from compilation.

### 10. Separate discovery from inheritance

Programs start at input zero and append operations on six input variables. At each birth the proposed mutation is insert 30%, delete 20%, replace 30%, otherwise copy. Empty tapes can only grow or stay empty. The four arms are historical rarity tournament, parity tournament, drift and frozen drift (no mutation). All use three candidate draws and matching proposal streams. A function is its exact 64-bit truth vector, so synonyms collapse without sampling. Effective diversity uses inverse concentration. Input dependence counts variables with at least one pivotal flip. It is not circuit complexity.

Count nonfounder functions first seen at generation g and transmitted unchanged down a direct chain through g+2. Rediscovery after loss cannot restart the clock. Exclude the final two arrival cohorts from the eligible denominator. Historical rarity itself penalizes repetition, so a discovery advantage need not produce a persistence advantage. Vary persistence windows and horizon in a new study. This is a finite diagnostic inspired by [MODES](https://pubmed.ncbi.nlm.nih.gov/30933626/) and [open-ended evolution research](https://alife.org/encyclopedia/introduction/open-ended-evolution/). Only 2^64 functions are possible, even though tape length can grow. No inference of unbounded innovation, general reasoning or emergent intelligence is supported.
