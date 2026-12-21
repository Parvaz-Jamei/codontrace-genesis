# Interdisciplinary additions V4 — 2026-10-11 (now in English)

Three lightweight Python tools have been added, with no new computational dependency; the source is in `src/codontrace/swarm/decision_support.py`, the connection is in the service and the runtime, and the example is in `examples/swarm_decision_support.py`. The evolution core, the firmware, and the previous graphical interface have not changed. These tools are decision support; they do not have an automatic command or a safety theorem.

| Tool | Related fields | Practical use | Connection |
|---|---|---|---|
| residual_interval | statistics, metrology, signal processing | Alongside the sensor number, give a calibrated error radius or "insufficient data" | API action: uncertainty_interval |
| freshness_plan | networking, Age of Information, control, limited resources | With a limited budget, propose a fresh request from the sensor that has stale data and a suitable cost | real node/channel, real sample_ms, and the sample capability; API action: freshness_plan |
| capsule_shadow | transfer learning, conservative baseline, system monitoring | Before sending a new policy, compare it with the previous one on the same data; in the post-deployment window, report a drop and propose rollback | API action: capsule_shadow; send/return goes through the existing command path and with a real ACK |

Also, `freshness_schedule` is a pure computation over explicit candidates, and `swarm_decision_report` is a readonly LLM tool for the recorded report of each run/seed. The LLM tool does not make up raw numbers of its own for evaluation; it only reads the existing artifact and shows that it is synthetic, and shows the hash.

## 1. An error interval, not a fabricated confidence

For a fixed predictor, the calibration score is `abs(prediction-reference)` and the rank is `ceil((n+1)*(1-alpha))`. If the rank is greater than n, no finite interval exists; radius/lower/upper stay null. We do not replace a shortage of data with the largest existing error. training_id and calibration_id must be different; this check only catches obvious reuse and does not prove real independence. model_id must identify that same predictor and the fixed configuration.

An interval on autocorrelated time-series data, or on drift, does not by itself guarantee coverage. alpha is only a target; coverage_verified=false means that coverage-evaluation data was not supplied to this function, not that a hypothesis was rejected. calibration/test must be in the same unit, of the same quantity, and with a suitable reference. This version is a basic split residual, not ACI/AgACI or WATCH. Choosing alpha, the model, the quantile, or the threshold after seeing the test is data leakage.

Five phases: (1) lock the reference, the unit, and the pipeline digest; (2) separate training/calibration/test histories; (3) measure coverage and interval width on noise, drift, and correlation; (4) unseen node/day data with an independent reference; (5) compare with the baseline and publish every undercoverage case. The unit of independence is run/device/day, not single consecutive samples. For temporal dependence, examine a block/ACI method as a separate extension, and test its assumptions.

## 2. Staleness scheduling and budget

A simple scalar random-walk model: the current estimated variance is `noise_variance + q * age_ms`, and after a fresh sample arrives it is `noise_variance + q * latency_ms`. The expected reduction is `success_probability * max(0, q*(age-latency))`. Greedy selection is done by the incremental reduction per estimated payload byte. For nodes in one group, the cumulative benefit is the max, so that duplicate copies of one piece of information are not added more than once. A group must be justified by a test or by knowledge of the system; this is not a substitute for an estimated covariance.

freshness_plan takes times from the real snapshot. An unknown node, a channel that was not introduced, a mismatched unit, an offline node, a missing sample capability, a future sample, and a pending command are set aside or rejected. The function does not change state or the journal. Analysis is also possible in pause/stop; dispatch is done only through the usual command and under running conditions. costs, q, latency, and success probability are the caller's models; evidence_id must be tied to a real calibration measurement.

This algorithm is not an optimal scheduler, a mutual-information optimizer, or an implementation of the convex relaxation in the Boyd paper. byte_budget is a budget on estimated payload cost; it does not guarantee the real cost of TCP/TLS/MQTT, retransmission, or joules. If the costs are equal and q=0, the model may propose no new request; bootstrap or a health poll is still done by the existing oldest-first. Noise variance is reported in this model; because the noise of the same sensor is the same before and after, it is removed from the refresh gain. Choosing a "more accurate sensor" needs a separate inference model.

Five phases: (1) estimate latency/cost/q on an independent trace; (2) compare oldest-first, equal-budget random, and this greedy method; (3) duplicate group, a wrong group, and changes of latency and loss; (4) 3 real nodes, with reception and real cost recorded; (5) compare error, delay, and bytes, and analyze the model's failure boundary. Proposed hypothesis: it helps under moderate drift and unequal cost, but with a wrong q model or a wrong group it can do worse; both directions must be tested.

## 3. Policy transfer with a shadow and a proposed return

The candidate and the baseline are processed on the same values/reference; gain equals MSE_baseline − MSE_candidate. In qualification, the new policy is proposed only if the gain is greater than the locked minimum_gain. In monitoring on a fresh window, if the gain is less than the negative of maximum_regression, the baseline is proposed and rollback_advised=true is reported. A real drop reaches a negative result; a policy is not always accepted.

This result is only the complete window of this same data. The EMA pipeline takes a new initial value at the start of every window; this version does not reconstruct continuous firmware state or an incomplete stream. For continuous monitoring, match the window to warm-up and to the real state. The event index comes from the raw input; it is not proof of true-event recall. A true event needs an independent reference label. The threshold and the window length must be fixed before monitoring; repeating the test at every moment without a correction does not create a statistical guarantee.

A recommendation to transfer or to roll back is not the same as executing firmware. Send the recommended_pipeline parameter through the existing command; check boot_id, command_id, expiry, and ACK, and record the data with the new processing_version. If the ACK did not arrive, do not write "rollback was performed." This layer is inspired by the baseline idea and by deployment monitoring, but it does not implement SPIBB, an MDP, or that safe-policy-improvement theorem.

Five phases: (1) lock the baseline/pipeline and independent training; (2) qualification on separate validation data; (3) a fresh test after acceptance, without deleting rejected results; (4) a positive control of a harmful policy, and real drift, on a new node/day; (5) ablation of transfer without a guard, without rollback, and with both. Indices: total error including the failure period, time to detection, rate of unnecessary rollback, transfer benefit, message cost, and a real ACK.

## Execution and API

```bash
python examples/swarm_decision_support.py --output simulation_runs/run_decision_probe --seeds 16
```

The output `swarm_decision_support.json` contains values actually computed on synthetic input, the seed, the hash, and the RNG snapshot. An existing file is not overwritten. The LLM reads that table with swarm_decision_report and the selected seed; the run scope is limited, and the archive remains readable in stop as well.

The API is the same POST `/api/swarm` with operator Authorization; the form is `{"action": "...", "args": {"swarm_id":"lab", ...}}`. The node token is ingest only. Complete examples are in `examples/swarm_decision_support_api.json`. freshness_plan wants models for real channels such as a/s, not a fabricated sample; the example must be adapted to your nodes.

Computation limits: at most 4096 calibration/shadow pairs, 256 candidates, 32 requests, 65536 estimated bytes per payload, a one-hour staleness horizon, and 256 seeds in the report. Grouping and costs are explicit. A new dependency such as PyTorch is not required; the bench on Orange Pi still has to be measured.

## Current result of the tools

16 synthetic seeds: mean held-out coverage with a fixed predictor and a 90% target equals 0.9169921875; this is a sample mean, not a guarantee or coverage on a sensor. The proposed fixed denoiser improved in 16 qualification windows. The ramp positive control detected harmful smoothing in 16/16 and proposed rollback. The scheduler stayed within the cap of 200 estimated bytes in every sample. These are correctness and sensitivity tests of the tools; not a new discovery or a comprehensive comparison of algorithms.

## A possible research innovation for Genesis

The component methods have prior work. A defensible question for Genesis: does the interaction of "uncertainty + freshness budget + selective capsule guard", in a digital ecology / sensor network, create a repeatable boundary between useful adaptation and harmful transfer? A factorial experiment with three on/off switches (8 arms) and paired trace/seed/budget is required. The true reference and the post-adoption test must be independent; do not treat evolutionary fitness as the same thing as joules or sensor accuracy. To find an interaction effect, report the separate effect of each component and the interaction; picking only the best arm after seeing the test does not count as innovation.

We do not call this point "the first in the world" until there is a dedicated literature comparison and a locked result. The engine can produce usable knowledge both with a successful report and with a failure boundary.

## Primary sources reviewed

- [Barber & Pananjady, ALT 2026](https://proceedings.mlr.press/v313/barber26a.html): temporal dependence, a memory predictor, and reduced validity of split-conformal coverage; the code does not compute the paper's switch coefficient or bound.
- [Zaffran et al., ICML 2022](https://proceedings.mlr.press/v162/zaffran22a.html): ACI/AgACI, a future extension; the current algorithm is not that one.
- [Prinster et al., WATCH, ICML 2025](https://proceedings.mlr.press/v267/prinster25a.html): sequential monitoring and anytime tests; our windowed threshold has no such theorem.
- [Yates et al., AoI survey](https://arxiv.org/abs/2007.08564): the relation of information freshness, resources, and estimation; age by itself is not quality or energy.
- [Joshi & Boyd, Sensor Selection](https://web.stanford.edu/~boyd/papers/sensor_selection.html): model-based sensor selection has prior work; the current greedy proxy is not a substitute for implementing convex optimization.
- [Laroche et al., SPIBB, ICML 2019](https://proceedings.mlr.press/v97/laroche19a.html): baseline-constrained safe RL; a source of inspiration, not a claim that the theorem is executed.

Team rule: before a change, read the commit/candidate/config and the paper sources carefully; for each phase, five rounds of design, the manager divides the work among four coders and two testers, two rounds of code critique, a test, and two rounds of result critique. A software defect is fixed; a negative hypothesis is not turned positive by changing the threshold. Raw evidence and the hash always stay beside the report.
