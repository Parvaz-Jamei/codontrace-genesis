Moved here from the README. English text (translated from the Persian record) is the program as written. The English text below it is the README rendering at `e90f9cd`, kept so nothing from that page was dropped. Neither text is a completed run.

# Long and scientific Genesis experiments on the Orange Pi Zero 3

Design date: 10 October 2026 — for the manager, four coders, and two testers.

## Aim and boundary of this delivery

This file is the design and acceptance specification of the experiments; it is not a ready execution script. The team must implement the required runners and measures, confirm that they are correct, and then run the campaign on the board. It has not been run on your board in this turn, and the board’s run rate has not been measured.

Four hypotheses have been identified from `scripts/grand_frontier_4challenge_campaign.py`: OEE_NOVELTY, MLS_PRICE, TRANSITION_MUTUALISM, and CONTINGENCY_REPLAY. The Red Queen, functional information, and engine-capability experiments have also been added separately. If “the four hypotheses” meant another set, the manager must reconcile the names before the campaign is locked.

Reference repository: https://github.com/Parvaz-Jamei/codontrace-genesis

Remote HEAD at the time of review: `bf5439355c3c378422b51b6c752156b5d9e5363c`. The scientific code reviewed in the worktree equals `b836396502b4a8f102f5e9d6944d8d773b1d2677`; the difference between these two is only one line in the discovery of panel model paths. This result does not include changes after this date.

The principle of the work: a long duration, computational power, and a large line count do not by themselves create a scientific discovery. An experiment must have a real mechanism, a matched control, independent replication, and data that can be reanalyzed. A valid positive result is accepted; a valid negative result is also a result. Fix a technical error, not an unwanted result.

## 1. Separate the three execution paths explicitly

| Path | What actually runs? | Allowed claim |
|---|---|---|
| `REFERENCE` | An independent mathematical model, such as the current four-challenge campaign | Behavior of that model, validation of a measure, reproduction of a theory |
| `ENGINE` | GenesisEngine, organism, translation/action, ecology, and real reproduction | Behavior and capability of a specified engine version |
| `INTEGRATED` | A recorded attachment of a submodel to the engine and a real exchange of data/effect | Behavior of the integrated system, with evidence of the attachment |

A REFERENCE output is never introduced as use of all of the engine’s facilities. `engine_backend`, the runner class name, and the call path go in the manifest. Any capability that has no consumer gets `NOT_IMPLEMENTED`; having a config field does not mean it is on.

### Necessary corrections related to the existing four-challenge campaign

These come from reading the code of the version above and are a precondition for a scientific interpretation of that same campaign; they need not become an excuse to rewrite the whole project.

1. **OEE:** `_match_count` is computed but is not consumed in selection, reproduction, or survival. Host and parasite populations currently have mutational change, but this loop is not evidence of selective coevolution. “Cumulative activity” also increases by counting old parts that are observed again; a positive slope is not, by itself, novelty. The two-byte genome has a finite space. Separate the RNG of the mutation event from the choice of mutation site; using the same conditional number as the mutation site biases the distribution.
2. **MLS:** A positive between-group term can come from a designed fitness formula. Check the Price identity with the realized offspring count and with the share of transmission/mutation controlled. Mutation noise of individuals with the same index, in the same generation, comes from the same key for all demes; the RNG key must also include deme and lineage, unless that correlation is deliberately the experimental variable.
3. **Transition:** In the current model `w_h=1−0.85u` and `w_p=1.2(1−v)u+1.5v(1−0.85u)`. The slope of parasite fitness with respect to harm `u` equals `1.2−2.475v`; its sign changes near `v=0.484848`. A positive correlation after this point can be an algebraic consequence of the formula. In addition, the fitness of a host accompanied by the parasite does not rise above the baseline of 1; a reduction in harm is still not proof of mutual benefit. Record the generation count for each regime separately: in the existing loop each regime takes about `epoch_gens/5` steps, but the overall count increases by `epoch_gens`.
4. **Contingency:** The existing loop has no selection or functional fitness, and genomes mostly mutate. Under `r<0.18`, the expression `int(r*32)` only gives sites 0 through 5; not all 32 bits are uniformly mutable. The real founder is built from a fixed string; the founder_seed parameter in practice changes the future stream. Genetic distance and the threshold 0.25 are not, by themselves, evidence of historical dependence of an innovation.
5. **All paths:** selectable seeds, a locked manifest, a checkpoint that includes the RNG/measure, a comparison of uninterrupted/resume, and an independent analysis are required. Ending by the clock is suitable for an endurance test; a scientific comparison must have an equal biological horizon / equal number of evaluations.

## 2. The search rule and scientific design for the team

Before a change related to any experiment, refresh the code and HEAD; work on a clean checkout at a specified SHA. A fetch does not mean an automatic merge. The experiment’s version does not change after the lock.

For each experiment, build a `literature_review.md` file: at least one foundational source and two works close to the question, a search of recent work up to the start date of the run, DOI/URL, the date consulted, the status of the paper or preprint, the exact definition of the measure, and how our proposal differs from the earlier work. A count of sources does not replace source quality. Use the original text and method; an abstract and an LLM answer are not enough for a detailed claim. If no recent work exists, document that; do not add an unrelated fresh source.

Before naming a result an “innovation,” examine the nearest studies in ALife, evolutionary biology, learning, and control/robotics. A cross-disciplinary combination must create a distinct question or prediction. Use of known tools is not, by itself, novelty. This design confirms no claim that “nobody has done this before.”

Every measure, before the long run, must pass a constructed positive control, a zero control, and a counterexample control. Synthetic data stay only in `SYNTHETIC_CONTROL` and do not enter the engine inference. Uncertain descriptor measures are computed from raw data by a versioned extractor, instead of from an alias; genome length is read from the genome, accuracy from the ratio of correct/attempts, and graph size from the graph itself.

## 3. Size and duration: genuinely long, but manageable on the board

### Profiles

| Profile | Baseline independent repeats | Default horizon per arm | Population / ticks per generation | Use |
|---|---:|---:|---|---|
| `CALIBRATION` | 2 to 4 separate seeds | 100 to 200 generations | the proposed final size | Speed, memory, tool correctness; no confirmatory result |
| `LONG` | 24 paired seeds | 2,000 generations | 96 / 16 | The main engine campaign, controls with an equal budget |
| `ULTRA` | 24 new seeds | 6,000 generations | 96 / 16 | Long-term stability on selected arms named in advance |
| `REFERENCE_LONG` | 24 seeds | 100,000 generations | the size defined by the model | The fast reference model only, with full controls |

These numbers are design proposals, not a present API or a claim about the board’s runtime. Experiments with a different size are specified in their own section. 24 seeds are not a guarantee of statistical power: the minimum meaningful effect and the pilot variance must be examined before the final horizon is confirmed. If the budget is limited, first reduce the number of questions. Cutting the repeats to 12, before the primary result is seen, can be done with an exploratory label; one seed of a million generations does not take the place of 24 repeats.

On the LONG profile, four arms and 24 seeds have about `24×4×2000×96×16 = 294,912,000` action opportunities; real time includes the unequal costs of action, snapshot, reproduction, and analysis. Running all 12 experiments on one board is not one 72-hour campaign and may take several weeks or longer. Measure the time; do not promise a calendar.

### Time calibration

On the board, with the real recorded RAM and the final cooling conditions, run a profile for 60 to 120 minutes. Record the cost per generation and per action, the RSS of all processes, archive growth, IO, temperature, and throttling. The campaign estimate comes from the number of seeds × arms × generations and the mean generation time; an estimate based on a fourfold speedup with four workers is not allowed. Allow time for the data and for stop/resume.

Before the scientific endpoints are observed, the manager locks one size that can be finished. If 2,000 generations do not fit the budget, change the horizon in advance or reduce the number of simultaneous experiments; do not declare incomplete runs complete. If a lot of time is left free, run only a pre-registered extension or a fresh cohort.

### Board schedule

Start with two compute workers and one light analyst; after calibration, increase up to the number of CPUs that are actually allowed. Do not put a fixed limit of four cores in the general runner; on the Zero 3 the hardware capacity is usually four cores, but the allowed affinity must be read from the system and confirmed after it is applied. Each worker has only one active seed/arm. Internal BLAS/OpenMP takes one thread so that process nesting is not created. The UI and the LLM must not consume the experiment’s RAM without an account.

The biological horizon is equal for all compared arms; wall-time and energy consumed are independent outcome variables. The seed/arm order in the queue is a random order locked in advance, so that the effect of day, temperature, and run time is not mixed with the treatment.

## 4. Shared rules of inference and stopping

- The independent unit is the seed or the founder; thousands of generations are not thousands of independent repeats. Arms of one seed are run with a shared founder and named random streams. For arms with a different action order, sharing of the RNG must rest on the meaningful event, not on a raw random index.
- For each experiment, one primary endpoint, the direction of the hypothesis, the minimum practical effect, the time window, and the main comparison are locked. The effect threshold is set from the scale of the problem/pilot; it is not extracted from the confirmatory result.
- CI at seed level; a paired effect with permutation/sign-flip only under a suitable exchangeability assumption, or a bootstrap of the seed pairs. In contingency, replays are clustered inside the founder. A time series is analyzed with a suitable block/model; generations are not assumed independent.
- For the 12 primary questions, the family and the method of multiplicity control are pre-registered; the default is Holm for the primary endpoints of the full campaign. Diagnostic analyses and extra interactions are exploratory. Selecting only the successful arm or seed is forbidden.
- Effect size and CI beside the p-value; a small p does not by itself prove a mechanism, a large effect, or novelty. The statistical model and the sensitivity check are reanalyzed by an independent method.
- Scientific statuses: `SUPPORTED_IN_THIS_MODEL`, `NOT_SUPPORTED`, `INCONCLUSIVE`, `INVALID_MEASUREMENT`. Engineering status and scientific status have separate fields. No hard-coded false or hard-coded true takes the place of the evaluator.
- Every 10 minutes, automatic technical monitoring: worker liveness, real progress, parseable output, RAM, disk space, RNG/checkpoint, temperature, and throttling. Only a bug, data corruption, or crossing a registered hardware limit causes a technical stop; a weak plot or a non-significant p does not cause the engine to be stopped or edited.
- Temperature limits are read from the hardware documentation and the system policy; do not set one arbitrary number for all boards. Near the limit, reduce workers and record the event. A RAM shortage is solved by bounding compute memory; silent dropping of raw data is not allowed.
- A bug fix that can affect results: record the cause, the diff, the old data, and the scope of contamination; affected confirmatory arms are run again from the start, on the new version, under a separate version. An incompatible checkpoint is not loaded silently. A valid negative result does not need a “fix.”

## 5. Four primary experiments

### T01 — stable functional novelty, beyond mutation turnover

**Question:** Does ecological selection together with a diversity archive create new functional solutions that remain in unseen environments, or does it only count different genomes / old parts?

**Path:** ENGINE; a separate REFERENCE for the activity measure and the null. LONG profile; an ULTRA extension for all primary arms in a fresh cohort, not only the best seed. Four arms: real selection without QD; real selection with QD; neutral mutation and reproduction on the same budget, without fitness dependence; QD with a random descriptor / a control that preserves the distribution. On the random arm, archive occupancy and the number of evaluations are matched to real QD.

Environment: a fixed, pre-registered distribution of tool, routing, and resource problems; evaluation families outside training are separated from the start. Do not raise difficulty after seeing success. If a curriculum is used, its schedule is independent of the result and equal for all arms. Do not pass off the insertion of new tasks as spontaneous innovation.

Record: genotype, functional phenotype, first appearance, number of reappearances, share of active generations, lineage, and retention/held-out performance. Genetic, behavioral, and functional novelty stay separate. The return of an old part is not made into a new “first appearance”; genome length is not a measure of functional complexity.

**Primary endpoint:** AUC of the count of valid functional phenotypes on held-out in the second half of the campaign, relative to the arm without QD; each phenotype is validated by a locked behavioral definition and an independent test. Secondary: rate of valid first appearances in four quarters, activity normalized against the null, extinction, archive saturation, and computational cost.

**Measure control:** a constructed cycle with fully repeated parts must give zero novelty, even if cumulative activity rises; a stream with a genuinely new phenotype must be identified. A finite space may saturate; the scientific output is “stable novelty over horizon X,” and one finite run cannot prove eternal unboundedness.

**Potential value:** an energy/archive-capacity boundary that separates useful diversity from neutral turnover. Growth in the count of observed parts is not, by itself, enough.

### T02 — multilevel selection with real reproductive accounting

**Question:** Can a group advantage compensate the individual cost of cooperation and create transferable roles?

**Path:** ENGINE with real demes and real generations/parent–child relations; if group generations do not exist, first REFERENCE and a limited claim. Population 128, 8 demes × 16 individuals, 2,000 generations, 24 founders. A 2×2 design: between-group selection on/off × low/high migration; the migration value is locked from the pilot and from the sources. Random group replacement of the same count is kept on the off arm.

Cooperation must have a real ATP/time cost and must contribute to a shared product or to a survival output. A role is defined from behavior that was executed, not from a threshold label on a trait. Record the role, the share of work, the benefit, individual offspring, and group offspring.

For each generational transition, with `w_i=realized offspring count`, `z_i=parent trait`, and `z'_i=mean trait of that parent’s offspring`, the following identity is controlled:

`Δz̄ = Cov(w,z)/w̄ + E[w(z'−z)]/w̄`.

The covariance component is split, with the correct weights, into between-group and within-group; the sum must reconstruct the observed change, taking transmission/mutation and the sampling rules into account. Do not hide the mutation share inside the residual. If generations overlap or migration is complicated, the version of the equation with accounting appropriate to that same model is derived. Formula fitness before selection and the realized offspring count are recorded separately.

**Primary endpoint:** the difference in mean functional cooperation over the last 500 generations, between group selection on and off, at low migration. The migration interaction is a secondary endpoint. The individual cost and the share of group production are the mechanism evidence.

**Controls:** no cooperation cost; no shared benefit; random grouping of the same size; an accounting fixture with a generation without mutation and with mutation. The numerical residual must be inside a tolerance matched to computational precision; accepting a tolerance must not cover a statistical mistake.

**Potential value:** determining the range in which group selection overcomes the within-group decline of cooperation. A covariance being positive inside a pre-designed formula is not a complete result.

### T03 — from a reduction in harm to mutual benefit and collective inheritance

**Question:** Can vertical transmission and a real coordination cost create mutual dependence and a collective reproductive unit?

**Path:** INTEGRATED or ENGINE with a real interaction/transmission contract and group offspring; the current harm model is only a theoretical baseline. 24 founders, 2,000 generations, population 96. A separate exploratory screen at vertical-transmission rates 0, 0.25, 0.5, 0.75, 1; then three independent rates chosen in advance for the main stage × two cooperation costs. The rates are locked after screening; screening seeds do not enter confirmation.

To detect mutualism, at the snapshots of generations 500, 1000, 1500, and 2000, examine the host and the partner in four same-resource assays: with the real partner; partner removed; a non-cooperating partner at the same cost; mixing of partners at the same count. Removal must not change resource inputs without a reason, and the immediate effect is separated from adaptation after removal.

**Primary endpoint:** the probability that a mutually beneficial partnership survives at the end, relative to the locked transmission-rate baseline. “Mutual benefit” means both sides, in the standard assay, have a benefit relative to the no-relationship baseline / a valid control; reduced harm is a separate criterion.

**For a claim of a transition to higher individuality:** in addition to mutualism, reproduction of a collective unit, transmission of collective traits to the next generation, dependence of the parts, and a response to selection at the collective level are required. A fitness correlation alone, different roles, or reduced harm is not enough. Each condition has an independent output; if only mutualism is supported, that is what is accepted.

**Controls:** a formula surrogate must show the sign change at the algebraic boundary and be labeled as calibration; removal of collective reproduction while keeping the interaction; scrambling of partner inheritance while keeping the transmission rate; a resource/cost control. “A positive control that forces the transition into the model in advance” only tests the measure.

**Potential value:** a real threshold among transmission, cost, and inheritance that stabilizes mutual benefit; a demonstration that the threshold is not only a property of the formula.

### T04 — history replay, separating founder, chance, and environment

**Question:** Does an agent’s past state change the probability of reaching a functional innovation, when the future environment is the same?

**Path:** ENGINE with a real fork; 12 independent histories, snapshots at generations 0, 500, and 1000; for each snapshot, eight independent future streams; each branch 1,500 generations. That is 288 branches, not 288 independent founders. Execution order is random and the future environment is fixed in the comparisons. The checkpoint includes genome, memory, policy, RNG, ecology, and archive; anything omitted is explicitly the intervention variable.

First, deterministic replay with the same snapshot/RNG must match. Then change only the future RNG. In separate interventions, clear or randomize memory/knowledge while keeping energy, size, and maintenance cost matched; deletion of specified background genes is done only under a controlled assay and with side effects recorded.

**Primary endpoint:** the difference in the probability of reaching the locked held-out function between early and late snapshots, with clustered analysis at founder level. Convergent performance/phenotype can be produced by different genomes; Hamming distance is only a diagnostic output. Future chance and the historical effect are separated by a hierarchical model or by a permutation consistent with the founder structure.

**Controls:** a neutral same-mutation model for genetic divergence; a task with a unique answer to detect convergence; a task with multiple paths to identify contingency; a uniform RNG with an independent stream for the mutation site. The effect of clearing memory is not mistaken for a reduction in energy.

**Potential value:** identifying whether inherited knowledge, genome structure, or ecological state opens or closes future paths. Divergence of eight random walks is not sufficient evidence of historical dependence of an innovation.

## 6. Eight complementary experiments for engine capabilities and science

### T05 — the Red Queen: temporal replay and two-sided causation

**Question:** Does a change in each population create selection pressure on the other side, and does a pre-registered temporal pattern of adaptation appear?

**Path:** a real host–parasite submodel with an explicit backend boundary; if it is not attached to GenesisEngine, the result belongs to that same submodel. 24 seeds, 4,000 generations, a snapshot every 10 generations; assay sampling every 40 generations and lags of 20, 40, and 80, with 40 as the primary lag. If a faster cycle is observed in the pilot, the save interval is reduced before the lock. These settings do not guarantee that a cycle exists.

Four arms: two-sided coevolution; frozen parasite; frozen host; a selective interaction cut while keeping the recorded contact load/cost. If the benefit of exchange is being measured, exchange on/off is a separate factor with equal pairing; do not attribute a mating difference to exchange.

In the assay, the raw matrix `M(t_h,t_p)` is built from real resistance/infection and a matched budget; past–present–future of both sides are tested against a fixed standard. Exposure, resources, and contact counts are the same. A time-shift result depends on the definition of the score; the direction of the contrast must be taken from the locked model and from calibration.

**Primary endpoint:** the paired two-sided temporal contrast on the coevolution arm relative to the one-sided frozen controls; for a cyclic model use a lag/phase contrast, and for an arms race use directional escalation. Pre-register one of them; the other is exploratory. A frozen control does not necessarily put every measure’s effect at zero: the varying side can adapt to the frozen side.

Secondary: gene/trait frequency, diversity, lag and autocorrelation, extinction, and spectral analysis with a null of the same autocorrelation. Oscillation alone is not RQ, and superiority over ancestors is only one signature. A valid positive result is “supporting evidence for RQ in the specified model and regime” and must be accepted without resistance; for confirmation, do not turn the parameter until p becomes small.

### T06 — the causal value of knowledge and the ledger in survival

**Question:** Does ledger information / a causal model actually improve decisions and survival, or is it only reported in the output?

**Path:** ENGINE with a real consumer of knowledge in the decision/resources; observer-only is not enough for this claim. LONG, 24 seeds, four arms: real knowledge; cut of the relevant causal edge; a random cut of the same count/degree; a sham with no change of information. In a match of two edges, two edges are removed in both controls. ATP, time, memory volume, and log overhead are matched.

The environment has a training confounder and a held-out change, for example a color cue correlated with the resource in training but changed at evaluation. The real causal relation is known only to the measure control and is hidden from the agent. The engine sees only the observation/action it is allowed to see, not the simulator’s answer table.

**Primary endpoint:** success in the intervention/held-out environment, the difference between real knowledge and the targeted ablation, together with a comparison to the matched control. Survival AUC and ATP/success are secondary. The chain `ledger change→decision/resource change→outcome` is recorded in the log. If the ledger acts only by changing ATP, the claim is “a resource-feedback effect”; “the agent’s causal reasoning” requires that knowledge is consumed in the choice of action.

### T07 — capsule transfer, skill inheritance, and social role

**Question:** Does transferred knowledge increase the speed of learning a new problem, or does it only give extra facilities/ATP?

**Path:** ENGINE, LONG, 24 seeds; 2×2 transfer on/off × valid/shuffled content, with a sham transfer on the off arm for cost matching. Choose the knowledge source from training performance; the hold-out must not appear in the capsule or the prompt.

Every 400 generations a new task from a table locked in advance is introduced, and the speed of reaching the success criterion is recorded. The direction of knowledge flow donor→receiver→child is recorded with a content hash before/after, adoption, action bias, and the real action. If a policy is built but not consumed, this run is invalid for the hypothesis.

**Primary endpoint:** the number of evaluations until the locked functional criterion on the transfer tasks, with correct censoring for unsuccessful/extinct agents. Secondary: retention after transfer, lineage effect, harm from invalid knowledge, real specialization, and total ATP. A named role without a behavioral difference is not evidence of division of labor.

### T08 — skill compression and the energy economy

**Question:** Does ADF/skill composition, at a real energy cost, improve functional transfer to an unseen problem?

**Path:** ENGINE, 24 seeds, 3,000 generations; 2×2 ADF on/off × low/ordinary energy budget. The budget and the price of each action are locked in the pilot. The off arm must have the equivalent primitive sequence and the same access to information. The cost of discovery, expansion, memory, and execution of actions is counted; a macro that only hides the action account is not a “reduction in real cost.”

**Primary endpoint:** functional success on held-out per real ATP, with success and ATP reported separately so that a small-denominator ratio is not misleading. Secondary: real trace length, reuse from the execution log, the speed/memory trade-off, and macro inheritance. Removing/expanding the macro from a snapshot and assaying again is evidence of dependence on it.

### T09 — functional information with a defined reference space

**Question:** How does the probability of reaching a specific function in a fixed genome/program space change with evolution, and how much does it depend on the choice of reference space?

**Path:** ENGINE for the real function; an independent sampler distribution for the estimate. 24 seeds, 2,000 generations, two arms, selection/neutral. At generations 0, 500, 1000, and 2000 a representative phenotype is assayed under a pre-registered rule. At least 10,000 independent reference samples for each primary definition of the space; a run of a shared reference pool with different thresholds must have its statistical dependence recorded.

The definition `I(E)=−log2 F(E)` is clear only when the space, the length, the sampling distribution, and the threshold E are specified. A local neutral network around an elite is not a uniform sample of the whole space. If genome length changes, spaces conditional on length, or a length distribution fixed in advance, are defined; a direct comparison of I in two different spaces is not allowed.

**Primary endpoint:** the change in defined functional information in a fixed reference space, relative to the neutral arm, with a sampling CI and a between-seed CI. Local and global information stay separate. Zero successes in N samples does not mean the success probability is exactly zero: an upper bound on p gives a lower bound on I. The “rule of three” approximation is used only for independent identically distributed Bernoullis and a suitable sampler; an exact binomial or a method appropriate to the sampler is preferred.

### T10 — ecological adaptation, collapse, and recovery

**Question:** Do diversity and knowledge transfer increase resistance and recovery under a real environmental shock?

**Path:** ENGINE, LONG with a horizon of 3,000 generations, 24 seeds; baseline, QD-only, transfer-only, both. First shock at generation 1000: a resource reduction at a locked intensity; second shock at generation 2000: a change in resource geography. The interventions have the same schedule for all arms. Chemistry/element-grid enters only if consumption/production are real inputs to behavior.

**Primary endpoint:** the area of the drop in functional output relative to the pre-shock level in the window of generations 1000–1500. Extinction is a separate event, and failed recovery is censored/defined; an extinct seed is not removed from the mean. Secondary: time to recovery, diversity, resource use, migration, and the effect of the second shock.

A positive recovery control must show, in a world with known replenishment, that the measure has the power to detect. Conservation of energy/materials and input–output are checked with a numerical tolerance. A healthy account and the presence of a scientific effect are two separate conditions.

### T11 — endurance, replay, and equivalence on ARM

**Engineering aim:** to find out whether the engine, in multi-day runs, through stop and resume, and under UI pressure, changes the data/behavior. This test is not, by itself, a biological discovery, but it supports the validity of the experiments.

**Path:** ENGINE; 72 continuous hours for each of three workloads: ecology+reproduction; memory+ADF+transfer; QD+ledger. Repeated seeds for comparison of uninterrupted and resume; a controlled cut at several checkpoints determined in advance, not a physical power pull without a file-protection protocol. Crash injection is only on an isolated test path.

Comparison at the same horizon: a continuous run, pause/resume, restart from a checkpoint, workers at 1/2/allowed capacity. Parallel processing of independent seeds must not change the results of each seed; parallelism inside a simulation needs a separate contract. A canonical state hash is compared without timestamp and PID. For floating-point numbers the exact/tolerance contract is registered in advance; an architecture difference is not solved by a hidden tolerance after the difference is seen.

Record every 60 seconds: RSS/CPU/IO/temperature/throttle, cache/archive/abort-set size, command queue, and display lag. Bounded memory is proved by the absence of unbounded growth of active structures, an eviction policy, and the memory curve; a comparison of a flat line over two hours with three days is not enough.

The UI tester issues pause/resume/stop commands with a session and a command_id; the ACK must come from the worker and the real tick, not merely from writing a file. Percent is computed from the real work finished; endurance time progress is shown separately. An old verdict must not cover the result of a fresh run after a refresh. The live log is not the final scientific criterion; the sealed raw artifact is the reference.

If an x86/second machine is available, the same workload is run with the recorded CPU and version; without a second machine, do not claim ARM/x86 equivalence. Efficiency is measured per equal work; power consumption is reported only with a measurement instrument or valid telemetry, not as a CPU percentage.

### T12 — an applied swarm and control problem with a long horizon

**Question:** Does the engine’s learning/logic system, under delay, failure, and incomplete information, solve a realistic task better than simple policies?

**Path:** ENGINE with a controlled environment simulator. One specified problem: resource collection with 8 to 16 agents, a battery limit, return to station, limited messages, obstacles, and sensor failure. The task, the action interface, and the costs are locked before the run. Training for 2,000 generations for 24 seeds; evaluation of 100 unseen episodes for each seed and for each condition: ordinary / messages cut / delay / sensor failure / agent removed. Episodes are nested inside the seed; they are not independent evolutionary replicates.

Arms: the full engine with real paths; without knowledge/logic; without messages/roles while keeping the sham cost; a greedy/A*/simple control-policy baseline matched to the task. Access to information and the evaluation budget are the same. The baseline algorithm must not be chosen by deliberately weak tuning; tuning is only on train/validation and on the same budget.

**Primary endpoint:** resources successfully delivered in the held-out episodes, relative to the locked baseline; secondary: collisions, battery death, fairness, recovery time, and communication cost. A link to a microcontroller takes a hardware-in-the-loop claim only with a real sensor/action/ACK interface and recorded timestamps; a stub and a loopback are simulations.

An LLM is optional only after these baselines: a fixed plan / a tool-using LLM with a token cap, a timeout, and the total cost recorded. Non-use of an LLM in the other experiments is recorded. If a small model does not fit in the board’s RAM, an external host with the real latency is allowed, but the result is not “everything on the board.” Less thinking time is claimed only with a measured comparison and a correct answer.

## 7. Capability coverage and components outside the scope

| Capability | Main experiment | Real evidence |
|---|---|---|
| Codon translation, dispatch, and action | All ENGINE runs | A trace from translation→action→world change |
| Reproduction, mutation, lineage, and inheritance | T01–T05, T07–T10 | Parent/child, genome difference, child config |
| Resources, ATP, element grid, and ecology | T02, T03, T08, T10, T12 | Input/output accounting, an effect on survival |
| Host–parasite and the temporal assay | T05 | The raw interaction matrix and a two-sided lineage |
| Deme, role, communication, and cooperation | T02, T03, T07, T12 | A real act, a cost, a collective output |
| Knowledge, ledger, and learning | T04, T06, T07 | Consumption of information and a causal intervention |
| ADF and skill composition | T07, T08 | Expansion trace and real reuse |
| QD and the archive | T01, T10, T11 | A correct extractor, parent choice, and retention |
| Checkpoint, RNG, replay, and parallelism | T04, T11 | Hash and equivalent events |
| Panel, progress, and commands | T11 | Worker ACK, tick, run_id, and the raw artifact |
| LLM/API and microcontroller | Extension of T12 | Call/response and the real latency |
| Specialized medical/materials branches | Outside these 12 questions unless they are directly consumed | An independent domain-validation protocol is required |

“The fullest capabilities” does not mean turning every option on in one experiment. Everything on may hide the cause of an effect. After the limited ablations, the integrated stress of T11 shows that the pieces which passed work side by side. A claim of one-hundred-percent coverage is possible only after an automatic inventory of real paths and of the remaining features.

## 8. Live log, dataset, and the seal of the result

For each run the structure below is required. The names are a delivery contract and are not necessarily all implemented in the repository now.

```text
campaign_id/
  preregistration.yaml
  literature_review.md
  code_patch.diff
  source_manifest.json
  queue_manifest.json
  runs/Txx/seed_x/arm_y/
    manifest.json
    live.log
    status.json
    metrics.jsonl
    events.jsonl.zst
    assays/
    checkpoints/
    artifacts_manifest.json
    completion.json
  analysis/
    analyze.py
    environment.lock
    per_seed_endpoints.csv
    hypothesis_assessment.json
    figures/
    limitations.md
```

`manifest`: SHA, dirty flag and diff hash, real source hashes, config/spec hash, extractor source/version hash, dependency lock, Python/OS/ARM, RAM, backend, seeds and the stream map, the budget table, and the parent snapshot name.

`metrics`: run_id, seed, arm, generation, the real tick, living count, births/deaths, ATP, task success/attempts, diversity, and the numerators/denominators of the measures. Raw counts are kept without destructive rounding.

`events`: mutation/parentage, capsule transfer, action/outcome, intervention, and ledger change. A full action log is calibrated against the board’s IO; probabilistic sampling is specified in advance and the sampling weight/probability is recorded. For conservation, the endpoint, and provenance, the required events are kept in full. Compressed chunks and an independent hash are used; silent truncation is forbidden.

`assays`: for T05 the full matrix with time axes and the contact count; for T06 the intervention trace; for T09 the sampler definition and the successes; for T04 the snapshot and the lineage of the branches. A plot without these data is not a complete delivery.

`completion`: target/finished work count, stop_reason, the real exit_code, missing data, validity, and assessment, separate. `COMPLETE` is built only after the horizon is reached and the artifacts have been checked; a marker file is not, by itself, evidence of completeness.

During the run the panel must show the active seed/arm, current/target generation, finished/total seeds, an approximate ETA with the method of calculation, worker health, RAM/temperature, the metric plot, and a link to the raw record. The label `RUNNING — UNSEALED` for provisional results. The public UI has the title “Genesis Experiments”; not every card is named with RQ/a hard-coded false. The hypothesis name and the real status of the evaluation are shown.

Analysis must work from the raw data and the manifest, not from summary text or a flag inside the runner. File-byte hashes are recomputed. An empty artifact, a fabricated file, and a forged digest are rejected in a negative test. Every reported number is tied to the file/row/function that computed it. The coder of the runner is not the only evaluator of that runner’s correctness.

## 9. Five shared phases for each experiment, and the division of work

Each experiment independently goes through these five phases. For each phase: five brainstorming rounds before building, a division of tasks by the manager, two critique rounds after building, execution of the test, two critique rounds on the result. If a technical error remains, at most two correction cycles inside the same phase; then the manager reports the cause/blocker explicitly. A negative scientific result is not a reason to repeat the correction cycle. The rounds are short, have a written output, and ask a different question; volume of conversation does not take the place of validation.

1. **Question and evidence:** scientific search, the nearest works, backend, hypothesis, mechanism, and the boundary of the claim. Output: a literature review and a prereg draft.
2. **Runner and measurement:** real attachment of the required features, the measure and the positive/zero control, a fixture, and invariants. Output: a valid trace and a correct extractor.
3. **Pilot and lock:** speed/memory/minimum effect, the sampling plan, power/sensitivity, a matched control, resume. Output: locked SHA/config/seed/budget/analysis.
4. **Long campaign:** the seed/arm queue, monitoring every ten minutes, live data, and checkpoint. Output: a complete dataset or a transparent incomplete status. No hidden parameter change to make a plot look better.
5. **Independent reanalysis:** artifact correctness, statistics, controls, effect size, limitations, and a repeat of a fresh cohort if planned. Output: a defensible report that accepts a valid positive or a valid negative.

| Member | Responsibility |
|---|---|
| Manager | Lock of question/version/budget, distribution of work, the board queue, and the call on validity/completion |
| Coder 1 | T01/T02: selection, QD, deme, and Price accounting |
| Coder 2 | T03/T05/T10: interaction, ecology, resources, and assay |
| Coder 3 | T04/T06/T07/T08: fork, knowledge, transfer, and skill |
| Coder 4 | T09/T11/T12: sampler, run infrastructure, data/UI, and the applied task |
| Tester 1 | Controls, engine attachment, invariants, replay, and mutation sensitivity |
| Tester 2 | An independent statistics/artifact pipeline, UI testing, and scientific validation |

The suggested order, instead of rushing all the runs: first calibration and a short T11 of the selected paths; then T05 and T06 for interaction/causation; then the four hypotheses T01–T04; then T07–T10 and T12. The full T11 endurance is run at the same time as a cohort of compatible size, without an unaccounted competition for resources. Development work can be parallel; limit the board queue by real capacity.

## 10. A copyable preregistration template

This YAML is the team’s proposed contract and is not considered an existing CLI command. Null/REQUIRED values must be filled before the lock.

```yaml
campaign_id: genesis_board_long_v1
source_sha: REQUIRED_FRESH_COMMIT
dirty_tree_allowed: false
hardware:
  board: Orange_Pi_Zero_3
  ram_bytes: null
  allowed_cpu_ids: []
  workers_initial: 2
  workers_max: measured_available_capacity
  inner_threads: 1
profile: LONG
randomness:
  pilot_seed_namespace: pilot_v1
  confirmatory_seed_namespace: confirm_v1
  seed_count: 24
  generator_version: REQUIRED
  stream_mapping: REQUIRED_EVENT_KEYED_MAPPING
execution:
  horizon_type: fixed_biological_work
  generations: 2000
  population: 96
  ticks_per_generation: 16
  checkpoint_max_interval_seconds: 600
  snapshot_interval_generations: REQUIRED_PER_TEST
  health_interval_seconds: 60
  integrity_review_interval_seconds: 600
  action_on_technical_failure: checkpoint_stop_and_invalidate_affected_scope
  action_on_negative_scientific_result: continue_to_locked_horizon
measurement:
  backend: REQUIRED_REFERENCE_ENGINE_OR_INTEGRATED
  positive_control_passed: false
  zero_control_passed: false
  counterexample_control_passed: false
  extractor_source_hash: REQUIRED
  primary_endpoint: REQUIRED_PER_TEST
  minimum_relevant_effect: REQUIRED_BEFORE_LOCK
analysis:
  independent_unit: seed_or_founder
  clustered_subruns: REQUIRED_IF_APPLICABLE
  main_comparison: REQUIRED
  confidence_level: 0.95
  multiple_testing: Holm_for_registered_primary_family
  missing_data_policy: REQUIRED
  extinction_policy: REQUIRED
  optional_stopping: false
  posthoc_parameter_tuning: false
  frozen_analysis_hash: REQUIRED
assessment:
  allowed: [SUPPORTED_IN_THIS_MODEL, NOT_SUPPORTED, INCONCLUSIVE, INVALID_MEASUREMENT]
  scientific_status: UNASSESSED
```

## 11. Conditions for the team’s final delivery

Before the long run of each question, only the preconditions of that same question must pass; do not stop the project for unrelated components. Required evidence:

- A manifest of the fresh, real version; a shown runtime effect of the necessary features; a valid measure control; a complete preregistration; a board pilot and a budget that can be finished; a correct resume.
- After the run: all seeds/arms, or the reasons for a gap; the raw file of every endpoint; a real hash; an independent analysis; the effect size and CI; the mechanism conditions; limitations and the scope of the result.
- A valid positive result must be accepted. A null result with a narrow CI can be informative; a wide CI means still uncertain. Good engineering function is also an achievement, even if no biological discovery occurs.
- Placeholder, synthetic, REFERENCE, and ENGINE numbers are labeled separately in the dataset and the report; a claim of “all capabilities” only with the real coverage matrix.

## 12. Scientific sources reviewed, and their use

This list is a starting point. Before locking each experiment, the team must read the text of the related methods and the nearest new work. A preprint is not presented as the same thing as a refereed paper. The novelty claims proposed by this design still need a targeted review.

1. Dolson et al. (2019), **The MODES Toolbox: Measurements of Open-Ended Dynamics in Evolving Systems**, Artificial Life 25(1). Activity/change/novelty and multi-part measurement; T01. https://direct.mit.edu/artl/article/25/1/50/2915/The-MODES-Toolbox-Measurements-of-Open-Ended
2. de Pinho & Sinapayen (2026), **A speciation simulation that partly passes open-endedness tests**, preprint arXiv:2603.01701. Cumulative activity may grow while new activity is zero and the normalized criteria are bounded; a nearby example for avoiding a conclusion from a simple slope. https://arxiv.org/abs/2603.01701
3. Hedayatian & Nikolaidis, **AutoQD: Automatic Discovery of Diverse Behaviors with Quality-Diversity Optimization**, arXiv:2506.05634v2 (March 2026; the page announces acceptance at ICLR 2026). Behavior-based descriptor and occupancy; for T01 and for examining the place of QD novelty. https://arxiv.org/abs/2506.05634
4. **CausalEvolve: Towards Open-Ended Discovery with Causal Scratchpad** (2026), arXiv:2603.14575, preprint. Work close to the combination of evolution and reasoning/LLM; for the search of non-repetition of T06 and the T12 extension, not a guarantee of the effect of our method. https://arxiv.org/abs/2603.14575
5. Ratcliff et al. (2012), **Experimental evolution of multicellularity**, PNAS. Reproduction, bottleneck, and collective transition; T02/T03. https://pmc.ncbi.nlm.nih.gov/articles/PMC3277146/
6. West et al. (2015), **Major evolutionary transitions in individuality**, PNAS, DOI:10.1073/pnas.1421402112. The definition of a transition and the distinction from simple cooperation; T03. https://pmc.ncbi.nlm.nih.gov/articles/PMC4547252/
7. Blount, Borland & Lenski (2008), **Historical contingency and the evolution of a key innovation in an experimental population of Escherichia coli**, PNAS, DOI:10.1073/pnas.0803151105. Replay and an innovation conditional on history; T04. https://pmc.ncbi.nlm.nih.gov/articles/PMC2430337/
8. Morran et al. (2011), **Running with the Red Queen: Host-Parasite Coevolution Selects for Biparental Sex**, Science, DOI:10.1126/science.1206360. A design comparing coevolving/fixed, and the limits of an exchange/mating result; T05. https://pmc.ncbi.nlm.nih.gov/articles/PMC3402160/
9. Betts et al. (2018), **High Parasite Diversity Accelerates Host Adaptation and Diversification**, Science, DOI:10.1126/science.aam9974. Time-shift and two-sided interaction; T05. https://pmc.ncbi.nlm.nih.gov/articles/PMC7612933/
10. Hazen et al. (2007), **Functional information and the emergence of biocomplexity**, PNAS, DOI:10.1073/pnas.0701744104. Reference space, function, and information; T09. https://pmc.ncbi.nlm.nih.gov/articles/PMC1876432/

Price/MLS sources inserted in the repository header must be matched again against title/version and the original method; this design does not treat the mere header names as an independent confirmation of every citation. The evaluation of novelty is done on the basis of the final result, the nearest studies, and a reproducible mechanism.

**Operational message to the team:** the aim is to build a campaign that can reveal a real effect with enough power and show the reason for it. First the measure and the right path, then independent seeds and a long horizon, then acceptance of the result on the basis of the data. In that order, a board run both becomes usable for science and makes clear which engine capability actually helped solve the problem.

---

## Orange Pi Zero 3 long program

This section is a design and an acceptance spec, dated 10 October 2026. It is not a runner, not a command, and not a result. Nothing in it has been executed on the board, and no board rate has been measured. It does not amend the 29 September 2026 ledger above. On that ledger `red_queen_proved` stays false.

If a later campaign earns a reading, it uses its own four words, and only those: `SUPPORTED_IN_THIS_MODEL`, `NOT_SUPPORTED`, `INCONCLUSIVE`, `INVALID_MEASUREMENT`. They are not aliases of `SUPPORTED_IN_MODEL`, `FALSIFIED_IN_MODEL`, `INCONCLUSIVE`, and `BLOCKED_MEASUREMENT`. A long clock, a large population, or a large diff is not a discovery. A valid positive result is accepted. A valid negative result is also a result. Fix a technical fault. Do not fix an unwanted number.

The four hypotheses named from [`scripts/grand_frontier_4challenge_campaign.py`](../../scripts/grand_frontier_4challenge_campaign.py) are `OEE_NOVELTY`, `MLS_PRICE`, `TRANSITION_MUTUALISM`, and `CONTINGENCY_REPLAY`. Red Queen, functional information, and engine-capability questions are separate additions. If "the four hypotheses" meant another set, the manager reconciles the names before the campaign is locked.

The review behind this section read remote HEAD `bf5439355c3c378422b51b6c752156b5d9e5363c`. The scientific tree then matched `b836396502b4a8f102f5e9d6944d8d773b1d2677` except one line of panel model-path discovery. Commits after that instant are outside the review. Before code moves for an experiment, refresh HEAD and work on a clean checkout at a named SHA. A fetch is not a merge. After the lock, that experiment’s version does not move.

### Three paths, kept apart

| Path | What actually runs | Claim that path may carry |
|---|---|---|
| `REFERENCE` | An independent mathematical model, such as the current four-challenge campaign | Behavior of that model, a check of a measure, a reproduction of a theory |
| `ENGINE` | GenesisEngine, with organism, translation and action, ecology, and real reproduction | Behavior and capability of one named engine version |
| `INTEGRATED` | A recorded attachment of a submodel to the engine, with a real exchange of data or effect | Behavior of the integrated system, with evidence of the attachment |

A `REFERENCE` output is never introduced as use of the engine’s facilities. The manifest records `engine_backend`, the runner class, and the call path. A capability with no consumer is `NOT_IMPLEMENTED`. A config field does not mean the feature is on.

The notes below are what a reading of that script requires before the same campaign can be interpreted. They are not a reason to rewrite the project.

1. **OEE.** `_match_count` is computed and is not consumed by selection, reproduction, or survival. Host and parasite populations currently change by mutation, and that loop is not evidence of selective coevolution. "Cumulative activity" also rises when an old part is seen again. A positive slope is not, by itself, novelty. The two-byte genome is a finite space. Draw the mutation event and the mutation site from separate random numbers. Re-using the same conditional draw as the site biases the distribution.
2. **MLS.** A positive between-group term can come from a fitness formula that was written to produce it. Check the Price identity with the realized offspring count, and keep transmission and mutation in the account. Mutation noise for individuals who share an index, in the same generation, currently comes from the same key in every deme. The random key includes deme and lineage, unless that correlation is itself the experimental variable.
3. **Transition.** The current model is `w_h = 1 − 0.85u` and `w_p = 1.2(1−v)u + 1.5v(1−0.85u)`. The slope of parasite fitness in harm `u` is `1.2 − 2.475v`, and it changes sign near `v = 0.484848`. A positive correlation past that point can be algebra. Host fitness beside the parasite also does not rise above the baseline of 1, so less harm is not yet mutual benefit. Record generations per regime. In the present loop each regime takes about `epoch_gens / 5` steps while the shared counter still advances by `epoch_gens`.
4. **Contingency.** The present loop has no selection and no functional fitness. Genomes mostly mutate. Under `r < 0.18`, `int(r * 32)` only reaches sites 0 through 5, so the 32 bits are not uniformly mutable. The founder is built from a fixed string. `founder_seed` changes the future stream, not the founder. Genetic distance, and a threshold of 0.25, are not by themselves evidence that an innovation depended on history.
5. **Every path.** Selectable seeds, a locked manifest, a checkpoint that includes the generator and the measure, an uninterrupted run compared with resume, and an independent analysis. A clock is a fit ending for an endurance test. A scientific comparison needs the same biological horizon, or the same number of evaluations.

### Before a long run

Build one `literature_review.md` per experiment: at least one foundational source and two works close to the question, a search of recent work up to the start date, DOI or URL, the date consulted, whether the item is a paper or a preprint, the exact definition of the measure, and how the proposed contrast differs. Count is not quality. Use the original text and method. An abstract, or a model’s paraphrase, is not enough for a detailed claim. If nothing recent is relevant, write that down. Do not add a fresh source that does not bear on the question.

Before calling a result an innovation, read the nearest work in artificial life, evolutionary biology, learning, and control or robotics. A cross-field mix has to produce a distinct question or prediction. Using a known tool is not novelty. This design does not claim that nobody has done the work before.

Every measure, before the long run, passes a constructed positive control, a zero control, and a counterexample control. Synthetic data stay in `SYNTHETIC_CONTROL` and do not enter the engine inference. An uncertain descriptor is computed from raw data by a versioned extractor, not from an alias: genome length from the genome, accuracy from correct over attempts, graph size from the graph.

### Size

These profiles are design proposals. They are not a present API, and they are not a claim about how long the board takes.

| Profile | Independent repeats | Default horizon per arm | Population / ticks per generation | Use |
|---|---:|---:|---|---|
| `CALIBRATION` | 2 to 4 separate seeds | 100 to 200 generations | the final proposed size | Speed, memory, and tool correctness. No confirmatory result. |
| `LONG` | 24 paired seeds | 2,000 generations | 96 / 16 | The main engine campaign. Controls spend the same budget. |
| `ULTRA` | 24 new seeds | 6,000 generations | 96 / 16 | Long-run stability on arms named before the run, in a fresh cohort. |
| `REFERENCE_LONG` | 24 seeds | 100,000 generations | the model’s own size | The fast reference model only, with its full controls. |

Experiments with a different size say so in their own block. Twenty-four seeds are not a power guarantee. The smallest effect that would matter, and the pilot variance, are checked before the horizon is confirmed. If the budget is short, drop questions first. Cutting the repeats to 12, before the confirmatory result is seen, is allowed only with an exploratory label. One seed run for a million generations does not stand in for 24 repeats.

On `LONG`, four arms and 24 seeds are `24 × 4 × 2,000 × 96 × 16 = 294,912,000` action opportunities. Real time also includes unequal action costs, snapshots, reproduction, and analysis. All twelve experiments on one board are not one 72-hour campaign. They may take several weeks or longer. Measure the time. Do not promise a calendar.

Calibrate on the board with the RAM that will actually be used, and with the final cooling, for 60 to 120 minutes. Record cost per generation and per action, RSS of every process, archive growth, IO, temperature, and throttling. Estimate the campaign from seeds × arms × generations × mean generation time. Do not estimate by assuming four workers make the run four times faster. Leave time for the record and for stop and resume.

Before the scientific endpoints are looked at, the manager locks one size that can be finished. If 2,000 generations do not fit, change the horizon beforehand, or run fewer experiments at once. Do not call a partial run complete. If time is left over, run only a pre-registered extension, or a fresh cohort.

Start with two compute workers and one light analyst. After calibration, raise the count only to the CPUs the machine actually allows. Do not hard-code a universal cap of four cores in a general runner. A Zero 3 usually has four cores of hardware, but the allowed affinity is read from the system and checked after it is applied. Each worker holds one active seed and arm. BLAS and OpenMP stay at one thread, so the process tree does not nest. The interface and any local model do not spend the experiment’s RAM without an account.

Compared arms share a biological horizon. Wall time and energy are outcomes, not ways to equalize the work. The seed and arm order is a random queue locked in advance, so day, temperature, and clock do not mix with the treatment.

### Inference, and when a run may stop

- The independent unit is the seed, or the founder. A thousand generations are not a thousand independent repeats. Arms of one seed share the founder and use named random streams. Where action order differs, share randomness on the meaningful event, not on a raw random index.
- Each experiment locks one primary endpoint, a direction, a minimum effect that would matter, a time window, and the main comparison. The effect threshold comes from the problem, or from the pilot. It is not taken from the confirmatory result.
- Intervals are at seed level. A paired effect uses a permutation or a sign flip only when exchangeability fits, or a bootstrap of the seed pairs. In the contingency design, replays are clustered inside the founder. A time series uses a block or a model that respects the series. Generations are not treated as independent.
- For the twelve primary questions, the family and the multiplicity rule are registered first. The default for the full campaign’s primary endpoints is Holm. Diagnostics, and extra interactions, stay exploratory. Choosing the successful arm or the successful seed after the fact is not allowed.
- Report the effect and the interval beside any p-value. A small p-value does not by itself establish a mechanism, a large effect, or novelty. A second person re-runs the statistical model and the sensitivity check.
- Engineering status and scientific status are different fields. No hard-coded false, and no hard-coded true, replaces the evaluator.
- Every ten minutes, check automatically that the worker is alive, that progress is real, that the output parses, and that RAM, disk, the generator, the checkpoint, temperature, and throttling are inside the registered limits. Stop for a bug, for broken data, or for a hardware limit that was written down. Do not stop, and do not edit the engine, because a plot looks weak or a p-value is large.
- Read temperature limits from the board’s documentation and from the system policy. Do not invent one number for every board. Near the limit, drop a worker and record the event. Answer a RAM shortage by bounding the compute memory. Silent dropping of raw data is not allowed.
- If a bug can change results, record the cause, the diff, the old data, and how far the contamination reaches. Re-run the affected confirmatory arms from the start, on the new version, under a separate version id. Do not load an incompatible checkpoint in silence. A valid negative result does not need a fix.

### T01 — functional novelty that outlasts mutation turnover

Does ecological selection, together with a diversity archive, produce functional solutions that still work in environments they were not trained on, or does it only count different genomes and old parts?

`ENGINE`, with a separate `REFERENCE` null for the activity measure. Profile `LONG`. An `ULTRA` extension, if it is run, covers every primary arm in a fresh cohort, not only the best seed. Four arms: real selection without quality-diversity; real selection with it; neutral mutation and reproduction on the same budget, with fitness not in the loop; quality-diversity whose descriptors are random, as a control that keeps the same distribution. The random arm matches the real archive’s occupancy and the number of evaluations.

The environment is a pre-registered, fixed distribution of tool, routing, and resource problems. Held-out families are separated before training. Do not raise difficulty after seeing success. If a curriculum is used, its schedule does not depend on the result, and it is the same on every arm. A task that the experimenter inserts is not spontaneous innovation.

Record genotype, functional phenotype, first appearance, later reappearances, share of active generations, lineage, and held-out retention. Genetic, behavioral, and functional novelty stay separate. Seeing an old part again is not a new first appearance. Genome length is not functional complexity.

**Primary endpoint.** Area under the curve of the count of valid functional phenotypes on the held-out set, in the second half of the campaign, against the arm without quality-diversity. Each phenotype has a locked behavioral definition and an independent check.

**Secondary.** Rate of valid first appearances in four quarters, activity normalized against the null, extinction, archive saturation, and compute cost.

**Measure controls.** A constructed cycle of only repeated parts scores zero novelty, even if cumulative activity is high. A stream with a genuinely new phenotype is detected. A finite space can saturate. The allowed scientific sentence is "stable novelty over horizon X". One finite run does not prove that novelty continues forever.

### T02 — multilevel selection with real reproductive accounting

Can a group advantage pay the individual cost of cooperation and produce roles that transmit?

`ENGINE`, with real demes and real parent–offspring generations. If group generations do not exist yet, run `REFERENCE` and keep the claim inside that model. Population 128, as 8 demes of 16, for 2,000 generations and 24 founders. A 2×2: between-group selection on or off, crossed with low or high migration. Lock the migration rates from the pilot and from the sources. The off arm still replaces groups at random, at the same count.

Cooperation costs real ATP or time, and it contributes to a shared product or to survival. A role is behavior that ran, not a threshold label on a trait. Record the role, the share of work, the benefit, individual offspring, and group offspring.

For each generational transition, with `w_i` the realized offspring count, `z_i` the parent trait, and `z'_i` the mean trait of that parent’s offspring, the controlled identity is:

`Δz̄ = Cov(w, z) / w̄ + E[w (z' − z)] / w̄`.

Split the covariance, with the correct weights, into between-group and within-group parts. The parts, together with transmission, mutation, and the sampling rules, reconstruct the observed change. Do not hide mutation inside the residual. If generations overlap, or migration is more complicated than the identity assumes, derive the identity that matches that model. Record formula fitness before selection separately from offspring that were actually born.

**Primary endpoint.** Difference in mean functional cooperation over the last 500 generations, between group selection on and off, at low migration. The migration interaction is secondary. The individual cost, and the share of group production, are the mechanism evidence.

**Controls.** No cooperation cost. No shared benefit. Random groups of the same size. An accounting fixture with a generation that does not mutate, and one that does. The numerical residual stays inside a tolerance matched to the arithmetic. The tolerance does not hide a statistical mistake.

A positive covariance inside a formula that was designed to be positive is not the whole result.

### T03 — from less harm to mutual benefit and collective inheritance

Can vertical transmission and a real coordination cost produce mutual dependence and a collective reproductive unit?

`INTEGRATED`, or `ENGINE`, with a real interaction and transmission contract and with group offspring. The current harm model is only a theoretical baseline. Twenty-four founders, 2,000 generations, population 96. An exploratory screen at vertical-transmission rates 0, 0.25, 0.5, 0.75, and 1. Then three rates, chosen and locked before the main stage, crossed with two cooperation costs. Screening seeds do not enter the confirmation.

To call the relation mutualism, assay host and partner at generations 500, 1,000, 1,500, and 2,000, on the same resources, in four conditions: the real partner; the partner removed; a non-cooperating partner at the same cost; partners mixed at the same count. Removal does not quietly change the resource inputs. Separate the immediate effect of removal from adaptation after removal.

**Primary endpoint.** Probability that a mutually beneficial partnership is still intact at the end, against the locked transmission-rate baseline. Mutual benefit means both sides, in the standard assay, do better than a no-relationship baseline or a valid control. Reduced harm is a separate measure.

A claim of a transition in individuality needs, in addition to mutualism, reproduction of a collective unit, transmission of collective traits, dependence of the parts, and a response to selection at the collective level. A fitness correlation, different roles, or less harm is not enough. Each condition has its own output. If only mutualism is supported, accept that and stop there.

**Controls.** A formula surrogate must show the sign change at the algebraic boundary, and it is labeled calibration. Remove collective reproduction while keeping the interaction. Scramble partner inheritance while keeping the transmission rate. Control resources and cost. A "positive control" that builds the transition into the model only tests the measure.

### T04 — replay history, with founder, chance, and environment taken apart

Does an agent’s past change the probability of reaching a functional innovation, when the future environment is the same?

`ENGINE`, with a real fork. Twelve independent histories. Snapshots at generations 0, 500, and 1,000. Eight independent future streams from each snapshot. Each branch runs 1,500 generations. That is 288 branches, not 288 independent founders. Execution order is randomized. The future environment is held fixed across the comparisons. The checkpoint includes genome, memory, policy, generator, ecology, and archive. Anything omitted is named as the intervention.

First, a deterministic replay of the same snapshot and the same generator must match. Then change only the future generator. In separate interventions, clear or randomize memory or knowledge, and keep energy, size, and maintenance cost matched. Delete specified background genes only under a controlled assay, and record side effects.

**Primary endpoint.** Difference in the probability of reaching the locked held-out function between early and late snapshots, clustered at founder level. The same performance, or the same phenotype, can sit on different genomes. Hamming distance is diagnostic only. Separate future chance from historical effect with a hierarchical model, or with a permutation that respects the founder structure.

**Controls.** A neutral model with the same mutation, for genetic divergence. A task with one answer, to detect convergence. A task with several paths, to detect contingency. A uniform generator with an independent stream for the mutation site. Do not mistake the effect of clearing memory for a loss of energy.

Eight random walks diverging is not enough evidence that an innovation depended on history.

### T05 — Red Queen: time shift and two-sided causation

Does change in each population create selection on the other, and does a pre-registered temporal pattern of adaptation appear?

A real host–parasite submodel, with the backend boundary written down. If it is not attached to GenesisEngine, the result belongs to that submodel. Twenty-four seeds, 4,000 generations, a snapshot every 10 generations. Assay sampling every 40 generations, at lags 20, 40, and 80, with 40 as the primary lag. If the pilot shows a faster cycle, shorten the save interval before the lock. These settings do not guarantee a cycle.

Four arms: two-sided coevolution; frozen parasite; frozen host; selective interaction cut, while the recorded contact load and cost are kept. If the benefit of exchange is being measured, exchange on or off is its own factor, with matched pairing. Do not attribute a mating difference to exchange.

The raw matrix `M(t_h, t_p)` is built from real resistance or infection, on a matched budget. Past, present, and future of both sides are tested against one fixed standard. Exposure, resources, and contact counts match. A time-shift result depends on how the score is defined. Take the direction of the contrast from the locked model and from calibration.

**Primary endpoint.** The paired two-sided temporal contrast on the coevolution arm, against the one-sided frozen controls. For a cyclic model, pre-register a lag or phase contrast. For an arms race, pre-register directional escalation. One of those is primary. The other is exploratory. A frozen control need not put every measure at zero: the side that still varies can adapt to the side that is held still.

**Secondary.** Gene or trait frequency, diversity, lag and autocorrelation, extinction, and a spectral analysis against a null with the same autocorrelation. Oscillation alone is not a Red Queen. Beating ancestors is only one signature. A valid positive result is evidence for the Red Queen in the named model and regime, and it is accepted without resistance. Do not turn parameters until the p-value shrinks.

### T06 — whether knowledge and the ledger causally earn their survival

Does ledger information, or a causal model, actually change decisions and survival, or is it only printed?

`ENGINE`, with a real consumer of knowledge in the decision or in the resources. An observer-only log is not enough for this claim. Profile `LONG`, 24 seeds, four arms: real knowledge; the relevant causal edge cut; a random cut of the same count and degree; a sham that does not change the information. If the match is two edges, both controls remove two edges. ATP, time, memory volume, and log overhead stay matched.

The environment has a training confounder and a held-out change. A color cue can correlate with the resource in training and then move at evaluation. The true causal relation is known only to the measure-control, and hidden from the agent. The engine sees only the observations and actions it is allowed to see, not the simulator’s answer table.

**Primary endpoint.** Success in the intervention or held-out environment: real knowledge against the targeted ablation, and against the matched control.

**Secondary.** Survival area under the curve, and ATP per success. The log has to show `ledger change → decision or resource change → outcome`. If the ledger acts only by changing ATP, the claim is a resource-feedback effect. "The agent used a causal model" requires that the knowledge was consumed when the action was chosen.

### T07 — capsule transfer, inherited skill, and social role

Does transferred knowledge shorten learning of a new problem, or does it only hand over extra facilities or extra ATP?

`ENGINE`, profile `LONG`, 24 seeds. A 2×2 of transfer on or off, crossed with valid or shuffled content. The off arm pays a sham transfer cost. Choose the knowledge source by training performance. The hold-out must not appear in the capsule, or in a prompt.

Every 400 generations, introduce a new task from a table locked in advance, and record evaluations until the success criterion. Record donor to receiver to child by a content hash before and after, by adoption, by action bias, and by the action that actually ran. If a policy is built and never consumed, the run is invalid for this hypothesis.

**Primary endpoint.** Evaluations until the locked functional criterion on the transfer tasks, with censoring of failures and extinctions.

**Secondary.** Retention after transfer, lineage effect, harm from invalid knowledge, real specialization, and total ATP. A named role with no behavioral difference is not division of labor.

### T08 — skill compression and the energy account

Does an automatically defined function, or skill composition, improve transfer to an unseen problem per unit of real energy?

`ENGINE`, 24 seeds, 3,000 generations. A 2×2 of the macro facility on or off, crossed with low or ordinary energy budget. Lock the budget and the price of each action in the pilot. The off arm has the equivalent primitive sequence and the same information. Count discovery, expansion, memory, and action execution. A macro that only hides the action account is not a real saving.

**Primary endpoint.** Functional success on the held-out set per real ATP. Report success and ATP separately, so a small denominator cannot flatter the ratio.

**Secondary.** Real trace length, reuse taken from the execution log, the speed and memory trade, and inheritance of the macro. Removing or expanding the macro from a snapshot, then assaying again, is the evidence that the result depended on it.

### T09 — functional information in a defined reference space

How does the probability of a specified function, in a fixed genome or program space, change under evolution, and how much does that number depend on the choice of reference space?

`ENGINE` for the real function, and an independent sampler for the estimate. Twenty-four seeds, 2,000 generations, selection against neutral. At generations 0, 500, 1,000, and 2,000, assay a representative phenotype under a pre-registered rule. At least 10,000 independent reference samples for each primary definition of the space. If one reference pool is shared across thresholds, record that statistical dependence.

`I(E) = −log2 F(E)` is defined only when the space, the length, the sampling distribution, and the threshold `E` are specified. A local neutral network around an elite is not a uniform sample of the whole space. If genome length changes, use spaces conditioned on length, or a length distribution fixed in advance. Do not compare `I` directly across two different spaces.

**Primary endpoint.** Change in that defined functional information, in a fixed reference space, against the neutral arm, with a sampling interval and a between-seed interval. Local and global information stay separate. Zero successes in `N` samples do not mean the probability is exactly zero: an upper bound on `p` is a lower bound on `I`. The "rule of three" is only an approximation for independent identically distributed Bernoulli trials under a suitable sampler. Prefer an exact binomial, or the method that matches the sampler.

### T10 — ecological adjustment, collapse, and recovery

Do diversity and knowledge transfer increase resistance and recovery under a real environmental shock?

`ENGINE`, profile `LONG` with a horizon of 3,000 generations, 24 seeds. Arms: baseline, quality-diversity only, transfer only, and both. First shock at generation 1,000: a resource cut at a locked intensity. Second shock at generation 2,000: the resource geography changes. Every arm sees the same schedule. Chemistry or an element grid enters only if consumption and production are real inputs to behavior.

**Primary endpoint.** Area of the drop in functional output, relative to the pre-shock level, over generations 1,000–1,500. Extinction is its own event. A failed recovery is censored, or otherwise defined, and an extinct seed is not dropped from the mean.

**Secondary.** Time to recover, diversity, resource use, migration, and the effect of the second shock.

A positive recovery control, in a world whose replenishment is known, has to show that the measure can detect recovery. Check conservation of energy or materials, and the input–output account, inside a numerical tolerance. A clean account and a scientific effect are two separate conditions.

### T11 — endurance, replay, and equivalence on ARM

This one asks whether the engine, over multi-day runs, through stop and resume, and under interface load, keeps the data and the behavior. It is not, by itself, a biological discovery. It is what makes the other experiments interpretable.

`ENGINE`. Seventy-two continuous hours for each of three workloads: ecology and reproduction; memory, macros, and transfer; quality-diversity and the ledger. Repeated seeds compare an uninterrupted run with resume. The cuts are controlled, at checkpoints chosen in advance. Do not pull power without a file-protection protocol. Inject crashes only on an isolated test path.

Compare at the same horizon: one continuous run, pause and resume, restart from a checkpoint, and workers at 1, at 2, and at the allowed capacity. Parallel independent seeds must not change the result of a seed. Parallelism inside one simulation is a separate contract. Compare a canonical state hash that excludes timestamps and process ids. Register exact-or-tolerance for floating point before the run. Do not hide an architecture difference inside a tolerance chosen after the difference is seen.

Every 60 seconds record RSS, CPU, IO, temperature, throttle, cache and archive and abort-set sizes, the command queue, and display lag. Bounded memory means the live structures do not grow without a bound, an eviction policy exists, and the memory curve shows it. A flat line over two hours is not a proof about three days.

The interface tester issues pause, resume, and stop with a session and a `command_id`. The acknowledgement comes from the worker and from the real tick, not from writing a file. Percent complete is finished work over the work that was asked for. Endurance clock progress is shown separately. An old verdict must not cover a new run after a refresh. The live log is not the final scientific record. The sealed raw artifact is.

The campaign surface, once this program is implemented, shows the active seed and arm, generation against target, finished seeds against the total, an approximate ETA with its method, worker health, RAM and temperature, the metric plot, and a link to the raw record. Provisional rows are labeled `RUNNING — UNSEALED`. The public title is `Genesis Experiments`. Cards are not named by a frozen Red Queen flag. Show the hypothesis name and the assessment that was actually reached. This paragraph does not describe the local preview console, which still does not run the engine.

If a second machine, including x86, is available, run the same workload on the recorded CPU and version. Without that machine, do not claim ARM and x86 equivalence. Measure efficiency per equal work. Report power only from a meter or from valid telemetry, not from a CPU percentage.

### T12 — a long-horizon swarm and control task

Does the engine’s learning or logic path solve a realistic task, under delay, failure, and missing information, better than simple policies?

`ENGINE`, inside a controlled environment simulator. One locked task: collect resources with 8 to 16 agents, a battery limit, a return to station, limited messages, obstacles, and sensor failure. Lock the task, the action interface, and the costs before the run. Train for 2,000 generations on 24 seeds. Evaluate 100 unseen episodes per seed, in each of: ordinary conditions, messages cut, delay, sensor failure, and an agent removed. Episodes are nested inside the seed. They are not independent evolutionary replicates.

Arms: the full engine, on paths that actually run; without knowledge or logic; without messages or roles, paying a sham cost; a greedy, A*, or similarly simple control baseline. Information and evaluation budget match. Do not pick a weak baseline on purpose. Tune only on train and validation, and on the same budget.

**Primary endpoint.** Resources delivered in the held-out episodes, against the locked baseline.

**Secondary.** Collisions, battery death, fairness, recovery time, and communication cost. A microcontroller link is hardware-in-the-loop only with a real sensor, action, and acknowledgement, and with timestamps. A stub or a loopback is a simulation, which is already how `SimEsp32Bridge` is described above.

A language model is optional, and only after these baselines: a fixed plan, or a tool-using model, with a token cap, a timeout, and the total cost recorded. Record that the other experiments did not use one. If a small model does not fit in the board’s RAM, an external host with the real latency is allowed, and the result is not "everything ran on the board". A claim of faster thought requires a measured comparison and a correct answer.

### What a capability has to show

| Capability | Main experiment | Real evidence |
|---|---|---|
| Codon translation, dispatch, and action | Every `ENGINE` run | A trace from translation to action to a world change |
| Reproduction, mutation, lineage, inheritance | T01–T05, T07–T10 | Parent and child, genome difference, child config |
| Resources, ATP, element grid, ecology | T02, T03, T08, T10, T12 | Input and output account, and an effect on survival |
| Host and parasite, time-shift assay | T05 | Raw interaction matrix and a two-sided lineage |
| Deme, role, communication, cooperation | T02, T03, T07, T12 | A real act, a cost, a collective output |
| Knowledge, ledger, learning | T04, T06, T07 | Information consumed, and a causal intervention |
| Macros and skill composition | T07, T08 | Expansion in the trace, and real reuse |
| Quality-diversity and the archive | T01, T10, T11 | A correct extractor, parent choice, and retention |
| Checkpoint, generator, replay, parallelism | T04, T11 | Hash match and equivalent events |
| Panel, progress, commands | T11 | Worker acknowledgement, tick, run id, raw artifact |
| Language-model API, microcontroller | Extension of T12 | Call and response, and the real latency |
| Medical or materials specializations | Outside these twelve questions unless a question consumes them | A separate domain-validation protocol |

"All capabilities" does not mean turning every option on in one experiment. Everything on can hide the cause. After the limited ablations, the T11 stress shows that the pieces which passed can run together. A claim of complete coverage waits on an automatic inventory of real call paths and of the features still unused.

### Records

The tree below is a delivery contract. The names are not all implemented in the repository today.

```text
campaign_id/
  preregistration.yaml
  literature_review.md
  code_patch.diff
  source_manifest.json
  queue_manifest.json
  runs/Txx/seed_x/arm_y/
    manifest.json
    live.log
    status.json
    metrics.jsonl
    events.jsonl.zst
    assays/
    checkpoints/
    artifacts_manifest.json
    completion.json
  analysis/
    analyze.py
    environment.lock
    per_seed_endpoints.csv
    hypothesis_assessment.json
    figures/
    limitations.md
```

`manifest.json` carries the SHA, the dirty flag and the diff hash, the real source hashes, the config and spec hashes, the extractor source and version hashes, the dependency lock, Python, OS, and ARM details, RAM, backend, seeds and the stream map, the budget table, and the parent snapshot name.

`metrics.jsonl` carries run id, seed, arm, generation, the real tick, living count, births and deaths, ATP, task success and attempts, diversity, and the numerators and denominators of the measures. Keep raw counts. Do not round them away.

`events` carries mutation and parentage, capsule transfer, action and outcome, interventions, and ledger edits. Calibrate a full action log against the board’s IO. If sampling is probabilistic, specify it in advance and record the sampling weight. Conservation, the endpoint, and provenance keep the events they need in full. Use compressed chunks with their own hashes. Silent truncation is forbidden.

Assays are part of the delivery, not an optional figure. T05 needs the full matrix with time on both axes and the contact count. T06 needs the intervention trace. T09 needs the sampler definition and the successes. T04 needs the snapshot and the branch lineage. A plot without those data is not a complete delivery.

`completion.json` carries target work and finished work, `stop_reason`, the real exit code, missing data, validity, and the assessment, in separate fields. `COMPLETE` is written only after the horizon is reached and the artifacts have been checked. A marker file is not evidence of completeness.

Analysis reads the raw files and the manifest. It does not read the runner’s summary prose or a flag the runner set. Recompute file hashes from the bytes. An empty artifact, a fabricated file, and a forged digest fail a negative test. Every number in the report points at a file, a row, and the function that computed it. The person who wrote the runner is not the only judge of that runner.

### Five phases, and who does what

Each experiment walks the same five phases. Each phase has five short written rounds before the build, a split of tasks by the manager, two written critiques after the build, a test run, and two written critiques of the result. If a technical fault remains, at most two repair cycles stay inside that phase. The manager then writes the cause and the blocker. A negative scientific result is not a reason to open another repair cycle. The rounds are short, written, and about different questions. Volume of talk is not validation.

| Phase | Output |
|---|---|
| Question and sources | Nearest work, backend, hypothesis, mechanism, and the edge of the claim. A literature note and a preregistration draft. |
| Runner and measure | The required features actually attached, the measure, positive and zero controls, a fixture, and the invariants. A valid trace and a correct extractor. |
| Pilot and lock | Speed, memory, the smallest effect that matters, the sampling plan, sensitivity, matched controls, and resume. A locked SHA, config, seed list, budget, and analysis. |
| Long campaign | The seed and arm queue, a check every ten minutes, live data, and checkpoints. A complete dataset, or an explicit incomplete status. No hidden parameter change to improve a plot. |
| Independent reanalysis | Artifact checks, statistics, controls, effect size, limitations, and a fresh cohort if one was planned. A report that can accept a valid positive or a valid negative. |

| Role | Owns |
|---|---|
| Manager | Lock of question, version, and budget. Task split, the board queue, and the call on validity and completion. |
| Coder 1 | T01 and T02: selection, quality-diversity, demes, and the Price account. |
| Coder 2 | T03, T05, and T10: interaction, ecology, resources, and assays. |
| Coder 3 | T04, T06, T07, and T08: fork, knowledge, transfer, and skill. |
| Coder 4 | T09, T11, and T12: the sampler, the run substrate, data and interface, and the applied task. |
| Tester 1 | Controls, engine attachment, invariants, replay, and mutation sensitivity. |
| Tester 2 | An independent statistics and artifact pipeline, the interface tests, and the scientific check. |

Suggested order, instead of launching every run at once: calibration, and a short T11 on the paths that will be used; then T05 and T06 for interaction and causation; then T01 through T04; then T07 through T10 and T12. The full T11 endurance runs beside a cohort whose size is compatible with it, without an unaccounted fight for the machine. Development can proceed in parallel. The board queue is limited by the capacity that was measured.

### Preregistration, to be filled before lock

This block is the team’s proposed contract. It is not an existing command. Replace every `REQUIRED` and every null before the lock. `positive_control_passed` stays false until the control has passed.

```yaml
campaign_id: genesis_board_long_v1
source_sha: REQUIRED_FRESH_COMMIT
dirty_tree_allowed: false
hardware:
  board: Orange_Pi_Zero_3
  ram_bytes: null
  allowed_cpu_ids: []
  workers_initial: 2
  workers_max: measured_available_capacity
  inner_threads: 1
profile: LONG
randomness:
  pilot_seed_namespace: pilot_v1
  confirmatory_seed_namespace: confirm_v1
  seed_count: 24
  generator_version: REQUIRED
  stream_mapping: REQUIRED_EVENT_KEYED_MAPPING
execution:
  horizon_type: fixed_biological_work
  generations: 2000
  population: 96
  ticks_per_generation: 16
  checkpoint_max_interval_seconds: 600
  snapshot_interval_generations: REQUIRED_PER_TEST
  health_interval_seconds: 60
  integrity_review_interval_seconds: 600
  action_on_technical_failure: checkpoint_stop_and_invalidate_affected_scope
  action_on_negative_scientific_result: continue_to_locked_horizon
measurement:
  backend: REQUIRED_REFERENCE_ENGINE_OR_INTEGRATED
  positive_control_passed: false
  zero_control_passed: false
  counterexample_control_passed: false
  extractor_source_hash: REQUIRED
  primary_endpoint: REQUIRED_PER_TEST
  minimum_relevant_effect: REQUIRED_BEFORE_LOCK
analysis:
  independent_unit: seed_or_founder
  clustered_subruns: REQUIRED_IF_APPLICABLE
  main_comparison: REQUIRED
  confidence_level: 0.95
  multiple_testing: Holm_for_registered_primary_family
  missing_data_policy: REQUIRED
  extinction_policy: REQUIRED
  optional_stopping: false
  posthoc_parameter_tuning: false
  frozen_analysis_hash: REQUIRED
assessment:
  allowed: [SUPPORTED_IN_THIS_MODEL, NOT_SUPPORTED, INCONCLUSIVE, INVALID_MEASUREMENT]
  scientific_status: UNASSESSED
```

### What has to be true before, and after, a long run

Before the long run of a question, only that question’s preconditions have to pass. Do not stop the project for an unrelated component. Required beforehand: a manifest of the fresh, real version; a runtime trace that the necessary features were consumed; a valid measure control; a complete preregistration; a board pilot and a budget that can be finished; a correct resume.

After the run: every seed and arm, or an explicit reason for the gap; raw files for every endpoint; real hashes; an independent analysis; the effect and its interval; the mechanism conditions; the limitations and the scope. A valid positive is accepted. A null with a narrow interval can be informative. A wide interval means the question is still open. A solid piece of engineering is a result even when no biological discovery appears.

Placeholder numbers, synthetic rows, `REFERENCE`, and `ENGINE` stay labeled apart in the dataset and in the report. "All capabilities" is allowed only with the real coverage matrix.

### Sources this design started from

This list is a start. Before each lock, read the methods of the relevant papers and the nearest new work. Do not present a preprint as a refereed paper. Naming a source here is not a claim that this repository has reproduced it. The header names for Price and multilevel selection still need to be matched, title and version, against the original method. This section does not treat those header names as an independent check of every citation. Novelty, if it is claimed later, rests on the finished result, the nearest studies, and a mechanism that can be run again.

1. Dolson et al. (2019), *The MODES Toolbox: Measurements of Open-Ended Dynamics in Evolving Systems*, Artificial Life 25(1). Activity, change, novelty, and a multi-part measurement. Used for T01. <https://direct.mit.edu/artl/article/25/1/50/2915/The-MODES-Toolbox-Measurements-of-Open-Ended>
2. de Pinho and Sinapayen (2026), *A speciation simulation that partly passes open-endedness tests*, preprint arXiv:2603.01701. Cumulative activity can rise while new activity is zero and normalized measures stay bounded. A nearby warning against reading a slope as novelty. <https://arxiv.org/abs/2603.01701>
3. Hedayatian and Nikolaidis, *AutoQD: Automatic Discovery of Diverse Behaviors with Quality-Diversity Optimization*, arXiv:2506.05634v2 (March 2026; the page says ICLR 2026 accepted). Behavior descriptors and occupancy. Used for T01 and for placing quality-diversity novelty. <https://arxiv.org/abs/2506.05634>
4. *CausalEvolve: Towards Open-Ended Discovery with Causal Scratchpad* (2026), arXiv:2603.14575, preprint. Nearby work on evolution plus reasoning and a language model. Used when searching whether T06 and the T12 extension repeat that work, not as evidence that this design works. <https://arxiv.org/abs/2603.14575>
5. Ratcliff et al. (2012), *Experimental evolution of multicellularity*, PNAS. Reproduction, a bottleneck, and a collective transition. Used for T02 and T03. <https://pmc.ncbi.nlm.nih.gov/articles/PMC3277146/>
6. West et al. (2015), *Major evolutionary transitions in individuality*, PNAS, DOI:10.1073/pnas.1421402112. What a transition is, and how it differs from cooperation. Used for T03. <https://pmc.ncbi.nlm.nih.gov/articles/PMC4547252/>
7. Blount, Borland, and Lenski (2008), *Historical contingency and the evolution of a key innovation in an experimental population of Escherichia coli*, PNAS, DOI:10.1073/pnas.0803151105. Replay, and an innovation conditional on history. Used for T04. <https://pmc.ncbi.nlm.nih.gov/articles/PMC2430337/>
8. Morran et al. (2011), *Running with the Red Queen: Host-Parasite Coevolution Selects for Biparental Sex*, Science, DOI:10.1126/science.1206360. A coevolving versus frozen comparison, and the limit of what a mating or exchange result can say. Used for T05. <https://pmc.ncbi.nlm.nih.gov/articles/PMC3402160/>
9. Betts et al. (2018), *High Parasite Diversity Accelerates Host Adaptation and Diversification*, Science, DOI:10.1126/science.aam9974. Time shift and two-sided interaction. Used for T05. <https://pmc.ncbi.nlm.nih.gov/articles/PMC7612933/>
10. Hazen et al. (2007), *Functional information and the emergence of biocomplexity*, PNAS, DOI:10.1073/pnas.0701744104. A reference space, a function, and information. Used for T09. <https://pmc.ncbi.nlm.nih.gov/articles/PMC1876432/>

The point of the program is a campaign that can reveal a real effect, with enough power, and can show why. First the measure and the path. Then independent seeds and a long horizon. Then the result, taken from the data. In that order a board run is usable as science, and it also shows which engine capability actually helped.

---
