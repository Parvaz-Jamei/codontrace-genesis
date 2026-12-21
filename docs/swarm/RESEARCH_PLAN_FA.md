# Research plan for ten ideas with a sensor swarm (now in English)

Each idea has at most five phases. Each phase: five rounds of brainstorming, division of work by the manager, build, two rounds of defect review, test, and two rounds of result review; if there is a defect, the correction cycle is repeated twice. This cycle is for finding faults, not for manipulating the result until it turns positive. Before each phase, record HEAD and the dependencies, and search new primary sources with a date/DOI or URL. If the existing method is not sufficient, the team proposes an interdisciplinary solution and compares it with the baseline; naming something "innovation" is not a substitute for evidence.

Four coders: contract/transport; coordinator/engine; policy/experiment; panel/LLM. Two independent testers: correctness/security; design/statistics/reproducibility. The manager is responsible for pinning the commit, the issue log, control of scope change, and the dataset manifest.

Shared rules: every metric must pass a synthetic positive control and a negative/no-effect control; sampling capacity for lag/oscillation is checked. A single seed is not independent real data: define an independent board/day/run or a cluster. Do not random-row-split time-series data; hold out time/board/environment. Training, capsule selection, the pilot, and the confirmatory test are separate. The primary metric and the minimum useful effect are locked before the final test; a clustered CI matched to the design, a multiple-testing correction, and the effect size are reported. A failed test is archived as well. Fix the bug, but do not mix runs that were under different specifications. Accepting a valid positive finding and a negative finding are both required. Firmware and use of an actuator are outside this patch.

## H01 Context-dependent trust

**Question:** Is calibrated trust better than mean/median in a new context?

**V1 path:** calibrate + fusion. **Metrics:** MSE, coverage, and error during a shared fault.

1. **Design and search:** review direct and nearby work; define the experimental unit, the difference from prior art, a falsifiable hypothesis, and a practical criterion; controls: mean, median, fixed weight; training without access to the test reference.
2. **Instrument validity:** run the existing synthetic probe, then a dedicated positive/negative control at several effect magnitudes; check the message contract, the clock, and the unit. An engineering pass is not a discovery claim.
3. **Hardware pilot:** at least several Wi-Fi nodes with the real capability that was declared; an independent reference, a network cut, and bounded errors; record raw, version, boot, command/ACK, and energy only if it was measured; estimate variance and power before determining the final number of runs.
4. **Locked experiment:** hold out board/day/context; equal budget and equal evaluation cost; no parameter change after seeing the test; run the ablation and the baseline; report the CI and the effect size with correct independence.
5. **Replication and release of evidence:** independent replication, a raw path for every number, commit/dependency/seed/clock provenance, failure cases, journal replay, and a supported/not-supported/inconclusive decision based on the locked design.

## H02 Noise, failure, or a real change

**Question:** Does a group discrepancy against an independent reference separate error from a real change?

**V1 path:** diagnosis. **Metrics:** precision/recall, false alarm, time to detection.

1. **Design and search:** review direct and nearby work; define the experimental unit, the difference from prior art, a falsifiable hypothesis, and a practical criterion; controls: a shared real change, a shared bias, independent noise; without a reference, the identification limit must be accepted.
2. **Instrument validity:** run the existing synthetic probe, then a dedicated positive/negative control at several effect magnitudes; check the message contract, the clock, and the unit. An engineering pass is not a discovery claim.
3. **Hardware pilot:** at least several Wi-Fi nodes with the real capability that was declared; an independent reference, a network cut, and bounded errors; record raw, version, boot, command/ACK, and energy only if it was measured; estimate variance and power before determining the final number of runs.
4. **Locked experiment:** hold out board/day/context; equal budget and equal evaluation cost; no parameter change after seeing the test; run the ablation and the baseline; report the CI and the effect size with correct independence.
5. **Replication and release of evidence:** independent replication, a raw path for every number, commit/dependency/seed/clock provenance, failure cases, journal replay, and a supported/not-supported/inconclusive decision based on the locked design.

## H03 Active sampling

**Question:** Does capability-aware allocation, and then an information-aware policy, help under an equal budget?

**V1 path:** plan oldest-first baseline. **Metrics:** MSE relative to request/byte/measured joule.

1. **Design and search:** review direct and nearby work; define the experimental unit, the difference from prior art, a falsifiable hypothesis, and a practical criterion; controls: round-robin, equal-budget random, oldest-first; an information-gain comparison is an extension.
2. **Instrument validity:** run the existing synthetic probe, then a dedicated positive/negative control at several effect magnitudes; check the message contract, the clock, and the unit. An engineering pass is not a discovery claim.
3. **Hardware pilot:** at least several Wi-Fi nodes with the real capability that was declared; an independent reference, a network cut, and bounded errors; record raw, version, boot, command/ACK, and energy only if it was measured; estimate variance and power before determining the final number of runs.
4. **Locked experiment:** hold out board/day/context; equal budget and equal evaluation cost; no parameter change after seeing the test; run the ablation and the baseline; report the CI and the effect size with correct independence.
5. **Replication and release of evidence:** independent replication, a raw path for every number, commit/dependency/seed/clock provenance, failure cases, journal replay, and a supported/not-supported/inconclusive decision based on the locked design.

## H04 Evolution of processing

**Question:** Does an evolved pipeline reduce error and preserve an important event?

**V1 path:** PolicyArchive + Pipeline. **Metrics:** held-out MSE, event recall, delay, CPU time.

1. **Design and search:** review direct and nearby work; define the experimental unit, the difference from prior art, a falsifiable hypothesis, and a practical criterion; controls: identity, EMA with a locked parameter, random search with an equal number of evaluations.
2. **Instrument validity:** run the existing synthetic probe, then a dedicated positive/negative control at several effect magnitudes; check the message contract, the clock, and the unit. An engineering pass is not a discovery claim.
3. **Hardware pilot:** at least several Wi-Fi nodes with the real capability that was declared; an independent reference, a network cut, and bounded errors; record raw, version, boot, command/ACK, and energy only if it was measured; estimate variance and power before determining the final number of runs.
4. **Locked experiment:** hold out board/day/context; equal budget and equal evaluation cost; no parameter change after seeing the test; run the ablation and the baseline; report the CI and the effect size with correct independence.
5. **Replication and release of evidence:** independent replication, a raw path for every number, commit/dependency/seed/clock provenance, failure cases, journal replay, and a supported/not-supported/inconclusive decision based on the locked design.

## H05 Selective knowledge transfer

**Question:** Does local validation reduce negative transfer between heterogeneous nodes?

**V1 path:** capsule_validate + capsule command. **Metrics:** post-adoption gain, negative transfer rate, transfer bytes.

1. **Design and search:** review direct and nearby work; define the experimental unit, the difference from prior art, a falsifiable hypothesis, and a practical criterion; controls: no transfer, universal transfer, equal-budget random transfer; validation independent of the test.
2. **Instrument validity:** run the existing synthetic probe, then a dedicated positive/negative control at several effect magnitudes; check the message contract, the clock, and the unit. An engineering pass is not a discovery claim.
3. **Hardware pilot:** at least several Wi-Fi nodes with the real capability that was declared; an independent reference, a network cut, and bounded errors; record raw, version, boot, command/ACK, and energy only if it was measured; estimate variance and power before determining the final number of runs.
4. **Locked experiment:** hold out board/day/context; equal budget and equal evaluation cost; no parameter change after seeing the test; run the ablation and the baseline; report the CI and the effect size with correct independence.
5. **Replication and release of evidence:** independent replication, a raw path for every number, commit/dependency/seed/clock provenance, failure cases, journal replay, and a supported/not-supported/inconclusive decision based on the locked design.

## H06 Processing audit

**Question:** Do raw/reference help separate a firmware processing error from a measurement error?

**V1 path:** processing_contrast. **Metrics:** detection of the error type, false alarm, raw overhead.

1. **Design and search:** review direct and nearby work; define the experimental unit, the difference from prior art, a falsifiable hypothesis, and a practical criterion; controls: corrupted processing with healthy raw, corrupted raw, both corrupted, a real event; a raw median is suitable only for a simultaneous reference.
2. **Instrument validity:** run the existing synthetic probe, then a dedicated positive/negative control at several effect magnitudes; check the message contract, the clock, and the unit. An engineering pass is not a discovery claim.
3. **Hardware pilot:** at least several Wi-Fi nodes with the real capability that was declared; an independent reference, a network cut, and bounded errors; record raw, version, boot, command/ACK, and energy only if it was measured; estimate variance and power before determining the final number of runs.
4. **Locked experiment:** hold out board/day/context; equal budget and equal evaluation cost; no parameter change after seeing the test; run the ablation and the baseline; report the CI and the effect size with correct independence.
5. **Replication and release of evidence:** independent replication, a raw path for every number, commit/dependency/seed/clock provenance, failure cases, journal replay, and a supported/not-supported/inconclusive decision based on the locked design.

## H07 Reconfiguration when a node drops out

**Question:** Does requesting again from the remaining nodes preserve measurement coverage?

**V1 path:** TTL + plan + pending ACK. **Metrics:** coverage, recovery time, fusion error, duplicate command.

1. **Design and search:** review direct and nearby work; define the experimental unit, the difference from prior art, a falsifiable hypothesis, and a practical criterion; controls: random and targeted dropouts of equal size, no reallocation, all nodes dropped; None is the correct output.
2. **Instrument validity:** run the existing synthetic probe, then a dedicated positive/negative control at several effect magnitudes; check the message contract, the clock, and the unit. An engineering pass is not a discovery claim.
3. **Hardware pilot:** at least several Wi-Fi nodes with the real capability that was declared; an independent reference, a network cut, and bounded errors; record raw, version, boot, command/ACK, and energy only if it was measured; estimate variance and power before determining the final number of runs.
4. **Locked experiment:** hold out board/day/context; equal budget and equal evaluation cost; no parameter change after seeing the test; run the ablation and the baseline; report the CI and the effect size with correct independence.
5. **Replication and release of evidence:** independent replication, a raw path for every number, commit/dependency/seed/clock provenance, failure cases, journal replay, and a supported/not-supported/inconclusive decision based on the locked design.

## H08 Information level

**Question:** Does choosing raw/features/result under a quality constraint reduce cost?

**V1 path:** information_level + command. **Metrics:** payload bytes, validation/test error, latency; energy only with a measuring instrument.

1. **Design and search:** review direct and nearby work; define the experimental unit, the difference from prior art, a falsifiable hypothesis, and a practical criterion; controls: always raw, always result, random with an equal budget; a claimed validation error must have a dataset behind it.
2. **Instrument validity:** run the existing synthetic probe, then a dedicated positive/negative control at several effect magnitudes; check the message contract, the clock, and the unit. An engineering pass is not a discovery claim.
3. **Hardware pilot:** at least several Wi-Fi nodes with the real capability that was declared; an independent reference, a network cut, and bounded errors; record raw, version, boot, command/ACK, and energy only if it was measured; estimate variance and power before determining the final number of runs.
4. **Locked experiment:** hold out board/day/context; equal budget and equal evaluation cost; no parameter change after seeing the test; run the ablation and the baseline; report the CI and the effect size with correct independence.
5. **Replication and release of evidence:** independent replication, a raw path for every number, commit/dependency/seed/clock provenance, failure cases, journal replay, and a supported/not-supported/inconclusive decision based on the locked design.

## H09 Twin and replay

**Question:** Does a calibration model trained on one day predict the error of another day/board?

**V1 path:** SensorTwin + journal replay. **Metrics:** held-out prediction error, drift residual, replay equality.

1. **Design and search:** review direct and nearby work; define the experimental unit, the difference from prior art, a falsifiable hypothesis, and a practical criterion; controls: identity, affine baseline, shuffled pairing; a complete network/physics twin is not in V1.
2. **Instrument validity:** run the existing synthetic probe, then a dedicated positive/negative control at several effect magnitudes; check the message contract, the clock, and the unit. An engineering pass is not a discovery claim.
3. **Hardware pilot:** at least several Wi-Fi nodes with the real capability that was declared; an independent reference, a network cut, and bounded errors; record raw, version, boot, command/ACK, and energy only if it was measured; estimate variance and power before determining the final number of runs.
4. **Locked experiment:** hold out board/day/context; equal budget and equal evaluation cost; no parameter change after seeing the test; run the ablation and the baseline; report the CI and the effect size with correct independence.
5. **Replication and release of evidence:** independent replication, a raw path for every number, commit/dependency/seed/clock provenance, failure cases, journal replay, and a supported/not-supported/inconclusive decision based on the locked design.

## H10 Coevolution of disturbance and defense

**Question:** Does co-adaptation against an unseen disturbance beat fixed training under an equal budget?

**V1 path:** coevolve + RNGManager. **Metrics:** held-out worst-case MSE, policy diversity, compute cost.

1. **Design and search:** review direct and nearby work; define the experimental unit, the difference from prior art, a falsifiable hypothesis, and a practical criterion; controls: fixed disturbance, fixed defender, locked curriculum, equal-cost random search; an independent Red Queen requires a time-shift test and reciprocal adaptation.
2. **Instrument validity:** run the existing synthetic probe, then a dedicated positive/negative control at several effect magnitudes; check the message contract, the clock, and the unit. An engineering pass is not a discovery claim.
3. **Hardware pilot:** at least several Wi-Fi nodes with the real capability that was declared; an independent reference, a network cut, and bounded errors; record raw, version, boot, command/ACK, and energy only if it was measured; estimate variance and power before determining the final number of runs.
4. **Locked experiment:** hold out board/day/context; equal budget and equal evaluation cost; no parameter change after seeing the test; run the ablation and the baseline; report the CI and the effect size with correct independence.
5. **Replication and release of evidence:** independent replication, a raw path for every number, commit/dependency/seed/clock provenance, failure cases, journal replay, and a supported/not-supported/inconclusive decision based on the locked design.

## V1 execution status

Ten probes produce numbers from the real behavior of the functions in this patch, but all of them are synthetic. The engineering tests include error and no-effect. The set by itself proves no discovery, no on-board improvement, no decentralized consensus, and no biological Red Queen. Cooperation among nodes is currently done by the Genesis coordinator; distributed self-organization and learning inside firmware are independent lines of development.
