# Scientific and practical review V3 — 2026-10-11 (now in English)

Repo basis: `694af75a4047c98a24eb90e7f1c8bf10ff149d8c` (b29). The V2 file attached by the user is the basis of the upgrade. The engine core and the baseline digests have not changed. No capability was removed, and no push was done.

## Fixes that were actually made

| Item | Fix | Evidence |
|---|---|---|
| image-output race when the seed changes | deep snapshot of the data and the scope before await; export lock; manifest of engine ID and counts | test of a cache change after the snapshot, and export from the real DOM |
| the Atlas token was lost under the console token | explicit Authorization takes precedence; the run list is reread with the new token | token-precedence test |
| inconsistent event markers | stop accepting a duplicate birth, a death on a living agent, a fractional cell, invalid flags, and contradictory counts | corruption tests in Python and TypeScript |
| a wrong stream on the next page | match the anchor generation to the file name, a canonical seed directory, a stable run ID | pagination/anchor test and two seeds |
| the initial snapshot showed history as a fresh event | birth links are built only across a recorded gap | test of attach to a state that already has historical lineage |
| input that lacked population was read as zero | an explicit spatial record is required | missing-population test |
| a failed recorder attach could not be retried | roll back the connection and the observer; statistics lock and finalize | retry test, and no extra observer |
| extinction and the activity clock | ascending generation and a non-decreasing tick; a constant tick after extinction is allowed | 24 real generations; exact digest match with the engine without a recorder |
| the archive grew with repeated fits | a cap of 4096, deleting the oldest entry; the selected policy stays independent | test of a full archive and a new fit |
| selecting an agent on a historical layer misled the current inspector | only the current layer is interactive; the SVG group is accessible | SVG and DOM test |
| the LLM had no access to the real layers | simulation_inspect with the selected scope, a table, a chart, and provenance | test of the parameter limit, the scope, and the engine counters |
| the standalone font depended on the main panel | the Latin font in use was bundled as a local asset | independent build |

## A usable result that was actually obtained

16 independent synthetic seeds were run, each with 64 samples and 10 probes: 160 raw records. Three paired contrasts were analyzed at the seed level, not by counting 1024 time samples as independent replicates. An exploratory bootstrap of 2000 resamples was computed with RNGManager and a fixed seed; the raw file, the hash, and the computation script are in the evidence.

| contrast | mean MSE reduction | seeds with improvement | 95% percentile interval |
|---|---:|---:|---|
| calibrated trust versus the mean | 2.765458 | 16/16 | [2.757059, 2.773886] |
| learned pipeline versus fixed | 0.141666 | 16/16 | [0.126967, 0.157495] |
| limited co-adaptation versus fixed | 0.323053 | 10/16 | [0.169375, 0.468267] |

These numbers depend on the generator, the waveform, the baseline, and the budget of this same probe. The intervals are not simultaneous, and they are not corrected for multiple tests, and they do not produce a confirmatory verdict. The two denoising comparisons do not have an advanced baseline; tuned EMA, median, a Kalman filter matched to the model, and a robust method should be added as controls. A common-mode fault cannot be identified with certainty without an independent reference; an independent positive test shows this limit. This result is useful engineering; generalizing it to a board, to Wi-Fi energy, to biological coevolution, or to a universal discovery requires separate evidence.

## A practical and interdisciplinary research path: five phases

### Phase 1 — contract and measurement

The manager locks the commit, the config hash, the dataset, and the protocol. Coder 1: message connection, clock skew, boot, and ACK; coder 2: recorder and provenance; coder 3: tools and UI; coder 4: scheduler and policies. Tester 1: positive and negative measurement controls, and replay; tester 2: security, UI, and the time budget. Before every change, reread HEAD and the related official sources. The firmware and the board type are free; the contract for data, capability, and response is fixed. A host pause does not mean that the sensor has physically stopped.

### Phase 2 — comparison without data leakage

The training history, or the training day/device, the validation, and the final test are separate from one another. Give the same trace and the same budget to raw, fixed, tuned EMA, a robust baseline, and adaptive. Selective capsule versus no transfer and versus transfer without selection; active trust versus equal weight and versus removing trust. Do not score the final decision on the data on which capsule selection was done. Nuisances include shared drift, an independent fault, an impulse, packet loss, delay, out-of-order, and restart; adding only Gaussian noise is not enough.

### Phase 3 — a map of failure and success conditions

The strong question: under what combination of drift, error correlation, and latency does selective transfer, under a message cap, become better than local adaptation, and where does it become worse? Report digital coevolution and the real sensor separately. Lock the predictions and the minimum applicable effect before seeing the test. Set the number of seeds/runs from the pilot variance and the target power; the current 16 seeds are not a general instruction that this number is enough. The bootstrap must be over independent runs/seeds. In a hardware experiment, treat device/day/site as a block or cluster structure; software seeds on a single device do not, by themselves, create hardware diversity.

### Phase 4 — real transfer

Start with 3 Wi-Fi nodes whose sensors share one quantity and one unit, together with an independent reference. Keep the log of boot/seq/sample/receive/ACK and of the processing_version change. Evaluate on an unseen day or device: MSE/MAE, preservation of a real impulse, recovery time, packet and serialized payload bytes, p50/p95 delay, and command expiry. Report joules only from a measurement of power and time; bytes are not equivalent to energy. Deliberately test a network cut, powering off one node, and a restart in the middle of a command. The LLM tool calls only bounded computation and display; it does not run arbitrary code on the board.

### Phase 5 — accepting and publishing the result

The testers rerun from a clean checkout, without access to the training choices. Install the full patch and the upgrade separately, and match the hash of every file. Test a native browser at widths 390, 768, and 1440, a real export, the card controls, and a live broker on the board. Fix a software error or a metric error, and record a new experiment version; do not turn a scientific negative result positive by changing thresholds after the fact. If the preregistered criterion passed with a valid instrument and with healthy controls, accept that same result and write the effect size and the scope of generalization.

For each phase: five rounds of brainstorming before the build, division of work by the manager, two rounds of implementation critique, running the test, and two rounds of result critique. The documented defect-fix cycle is repeated at most twice; after that, the manager states the cause that was not solved. Interdisciplinary innovation must answer a specified failure mode and must have an ablation; merely combining the names of fields is not evidence of innovation.

## Scientific search and the limits of innovation

The sources, and their exact relation to the code, are in SOURCES. Real2Sim2Real discovery and swarm transfer have already been done; the potential novelty for Genesis is a repeatable result about connecting digital ecology, contextual trust, a selective capsule, and the communication budget. In the current version, EMA/clipping, the affine twin, and the oldest-first scheduler are baseline methods, not inédit algorithms. The 2025 survey on the reality gap, and the sampling/delay study, show that evaluation of delay and of real data must be independent of success in the simulator. Official React, MQTT, and WCAG sources are also the basis of the review for races, duplicate delivery, and the meaning of shape and color.

## Items that still must be checked on your system

- A real TLS broker, an ACL per node, real duplicate delivery, and firmware ACK/idempotency.
- An Orange Pi run and real sensors; energy use, memory, latencies, and clock sync.
- Native browser and mobile layout; Chromium did not launch in the environment of this review. The DOM was checked with real HTTP, and SVG was checked independently, but a real-browser screenshot/UI has not been confirmed.
- Attach the recorder in the worker of each dedicated experiment: summary-only cannot produce real coordinates. The recorder is not a substitute for the core or for the worker.

This report does not declare the whole repository green, and it is not a guarantee that every bug is absent. The scope and the test logs accompany the package.
