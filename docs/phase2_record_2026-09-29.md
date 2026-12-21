# Continuation of the Phase 2 record — six discovery questions

**29 September 2026.** Continuation of the "Discovery questions" document dated 28 September. This text is not a discovery. The ceiling remains `phase2_design`. `hypothesis_supported=false`. `red_queen_proved=false`. The synthetic Red Queen score is still −0.148 and has not reached the 0.20 threshold. This number was not recomputed in this round and is untouched.

The previous tip of `main`, `d8b431bcc706be90a068c0f0981266e8d22e98d4`, had returned the idea-2 cell module without a host-lineage score: 11411 bytes, blob `c9552215`, against 11408 bytes in `05c016b`. This same revision replaces that module with a census of founder lineages. The combination `0.7 * survival + 0.3 * energy` remains in `discovery_q_20260928_idea1.py`, `idea2.py`, and `idea6.py`. The file `discovery_q_20260928_measurement.py` is the same 2069 bytes and blob `42cdc158`. The ledger, the coupler, the idea-4 gate, and the rejection of idea 5's injected accuracy come with this same revision.

The census numbers and the population paths are from a Python 3.11 run on this same tree, before the commit. Historical JSONL was not re-run. In the engine's recorded output up to the previous tip, for the gene arm in the `sham_predphase` cell, there are 64 records and 18 unique values of `survival_to_T`, with a minimum of 0.2625 and a maximum of 0.70751955. This range belongs to the energy combination, not to the lineage census.

## This round's search, before the formulation was locked

Three nearby results did not change the question and removed the claim of being "first."

1. Lässig, Mustonen, and Nourmohammad, *Nat. Rev. Genet.* **24**, 851–867 (2023), doi:10.1038/s41576-023-00623-8. Evolutionary control has costs and benefits, but the controller is outside the population: a sensor, a computational prediction, or a treatment. This is not the same as an allele inside the population that pays ATP to separate two same-looking graphs. If our experiment only repeats that external control on the ledger, the gap is not filled.
2. Buckingham and Ashby, *J. Evol. Biol.* **35**, 205–224 (2022), doi:10.1111/jeb.13981. In 219 models, the two assumptions that change the result qualitatively are population dynamics and the genetics of infection, not the name "cause." The same authors published timescale separation separately: *J. Theor. Biol.* **579**, 111688 (2024), doi:10.1016/j.jtbi.2023.111688. If one side evolves much faster, convergence and diversity change. Time-shift as a method is Gaba and Ebert: *Trends Ecol. Evol.* **24**, 226–232 (2009), doi:10.1016/j.tree.2008.11.005. None of them separated the value of a causal lineage against a pattern lineage and a gene lineage. The digital host–parasite network of Strona and Lafferty, *Nat. Commun.* **7**, 12462 (2016), doi:10.1038/ncomms12462, shows the historical robustness of the network and does not separate pattern memory from cause. Zaman and colleagues, *PLoS Biol.* **12**, e1002023 (2014), doi:10.1371/journal.pbio.1002023, raise complexity under coevolution in Avida; this too is not a three-lineage metric.
3. Blount, Lenski, and Losos, *Science* **362**, eaam5979 (2018), doi:10.1126/science.aam5979. Replaying the tape separates historical contingency from repeatability. Cit+ in the Lenski experiment returned at a higher rate only after a potentiating mutation, around generation 20000. "The replay output differed" is not the same as "a lost innovation returned by another path." A `rare` label on a ledger edge is also not a genotype innovation.

Other works that again lowered the ceiling this round and did not make a new question: Field and Bonsall, *Ecol. Evol.* **8**, 71–77 (2018), doi:10.1002/ece3.3627, on the benefit of not knowing when gathering information has a cost; DreamCoder, Ellis and colleagues, PLDI 2021, doi:10.1145/3453483.3454080 (preprint arXiv:2006.08381), which builds a program library from examples; AlphaGeometry, Trinh and colleagues, *Nature* **625**, 476–482 (2024), doi:10.1038/s41586-023-06747-5, which solves 25 of 30 olympiad geometry problems without a human proof. None of them is natural selection of a rule in an unseen world. Critique of the Darwinian template of culture: Nettle, *Phil. Trans. R. Soc. B* **375**, 20190358 (2020), doi:10.1098/rstb.2019.0358.

## Shared contract of this continuation

Phase 1 of all six ideas was bounded in the 28 September document. This file advances Phase 2 only as far as a falsifiable formulation. Phase 3 is closed for all six ideas. Opening Phase 3 is allowed only after a behavioral metric for that same idea, at most two repeats of the cycle, and a failure must remain "unresolved." Forbidden: raising −0.148, reducing death until one arm stays alive, reading `engineering_green` in place of accuracy, reading `match_exact` in place of the window law, and drawing more seeds on the same twin graph.

---

## Idea 4 — recovery window

The closest work is Blount and colleagues 2018. The claimed gap is that the window is a function of intervention time: before it closes, a lost functional innovation returns by another path; after that, it does not return. A replay that only changes the population digest does not fill this gap.

**Round 1.** The 28 September document separated recovery from "the output differed." This is still not a metric. If every digest difference is counted as recovery, ordinary historical contingency becomes the window law.

**Round 2, critique of round 1.** The engine's previous metric was worse: `recover` means three consecutive generations in which the yield of the `rare` label is above 1.25 times baseline. The recovery token and the failure digest are present from the moment the ledger is built. The return of that yield is not a genome.

**Round 3, critique of round 2.** Turning off the `lineage_branching_real` flag hides the opportunity, but the flag itself is not recovery. In the re-run, if the checkpoint is generation 1, after that there are two new identifiers and one new genomic digest and the flag becomes true. If the checkpoint is generation 2 itself, birth after that is zero and the flag stays false. Birth inside the checkpoint generation itself is not recovery after the cut. `rare_yield_rebound` stayed false at both times, so the old rule of 1.25 times also did not turn on in this run.

**Round 4, critique of round 3.** Opening the gate on any birth repeats the flaw in reverse. Genesis has no `parent_id` field. A child means an identifier that is not in the checkpoint census and whose genomic digest is also not in the checkpoint set. A new identifier with a repeated digest is not an innovation.

**Round 5, critique of round 4.** Locked formulation: `recover` holds only when a genome present at the checkpoint becomes absent and is then present again. A new genome does not make `recover` true. In the aggregation, `window_test_valid` becomes true only when the positive-control `recover` rate holds and, in the same category, both lineage branching and innovation are seen. `match_exact` is not in this gate; it only leaves the inexact arm out of `|ΔP|`. `window_law_tested` is the constant false in the aggregation code and is not computed from those conditions. This formulation is still not a window curve against `t_tilde`.

**Round 6, critique of round 5.** The round-5 formulation was wrong in the aggregation. The control rate, branching, and innovation could be summed from three separate records and `window_test_valid` would turn green without cause. Current formulation: all three flags must be on the same control record, with the same seed and the same `t_tilde`, and accompanied by a paired arm that is neither an inexact match nor a planted mirror. A record without a dated definition does not enter this gate. The paired arm must also have the same identifier and the same exploratory date; a dated control beside an old arm does not open the gate. A blocked control does not open it either. Even if the gate turns green, `window_law_tested` and `lineage_recovery_established` stay false. The engine's `recover` is the exploratory definition `GENOME-DIGEST-LOST-THEN-REGAINED-V1` dated 2026-09-29. The registered question is separate: `FI-RARECLASS-CONTACT-YIELD-V1` dated 2026-09-28, that is, 1.25 times the `rare` yield for three borders. These two series are not mixed in the aggregation. A digest return is not a fork of the whole checkpoint state and has no parent identifier and no child identifier.

**Built.** The observer keeps the identifier and the genomic digest every generation. The aggregation leaves the arm with `match_exact=false` out of `|ΔP|`. `hypothesis_supported` is false in the aggregation. This build is in this revision, not in `d8b431b`.

**Post-build critique, scientific.** An opportunity on a short horizon is not the window law. Generation 1 on seed 301 has one new genome and zero lost-and-returned genomes. Generations 2 and 10 have no new genome after the checkpoint. At generation 10 the count of living at the end is 1. Generalizing the generation-1 number to horizons 10 and 20 and 30 was wrong and was withdrawn.

**Post-build critique, bias.** `match_exact=true` on seed 301 means the control cut is `E6` and `E7`, `used_nearest_fallback=false`, and `E5` is not in the cut. The degree sums are 12 and 12, and the lost ATP on both sides is exactly 1.8868976316601382. This equality was made by a pre-placed twin: `E0→E6` and `E1→E7`, and the twin yield after `ecology_scale` is copied from the rare edge. The sentence "without the twin, this same seed previously cut `E4` and `E7` with exact=false" was not re-run in this revision and is not counted as fresh evidence. Seeds 7 and 42 and 320 in this same run also cut `E6` and `E7` with exact=true and degree 12; this is one graph family, not every ledger. If there is no twin, exact must stay false and the arm is removed from the contrast, rather than the nearest degree being called exact.

**Test.** Seed 301, population 4, `t_horizon=5`. Three intervention times, 1 and 2 and 10, on the control cell: `lost_then_regained=false`, `recover=false`, and the aggregation of each record has `window_test_valid=false` and `window_law_tested=false`. A new genome was seen only at time 1: two births and one new digest, and the branching flag is true. At time 2, birth after the checkpoint is zero and the same flag is false. At time 10 the new genome was also zero. Living at the end: time 1 equals 6, time 2 equals 6, time 10 equals 1. Intervention at generation 2, the same population: before the intervention each of the five cells has one `pre_intervene_pop_digest`. Four path classes after the intervention: control (living at the end 6), scrambling the contacts (5), the named cut and the equivalent cut with the same path (5), deletion of the knowledge digest (6). So the living count does not separate knowledge deletion from the control, and it also does not separate scrambling from the cut. The separation is in the path digest. The named cut is `E0` and `E1`. The equivalent cut is `E6` and `E7`, `match_exact=true`, `used_nearest_fallback=false`, degree sums 12 and 12, and lost ATP on both sides exactly 1.8868976316601382.

**Reading 1, reproduction.** The gate staying closed at these three times repeats that same definition; it is not a rejection of the window law. The test of the law has not started.

**Reading 2, against the background.** Blount and colleagues saw innovation after potentiation over tens of thousands of generations. Here a checkpoint genome was not lost and then found. Drawing a window curve, or more seeds on this same twin, does not open Phase 3.

**Decision.** Phase 2 was locked up to the metric contract and did not go past the data. Status: unresolved. Phase 3 closed. A repeat is allowed only when a checkpoint genome is truly absent and then present, and the equivalent control remains exact without a manual twin or is honestly removed.

---

## Idea 2 — three lineages under a parasite

The closest work is Buckingham and Ashby 2022, plus the 2024 timescale separation. The gap, if it remains, is that the cause lineage gets ahead of the pattern lineage only when the parasite itself has birth and death and changes the phase; with a frozen parasite this distance is lost; with a very fast parasite all three lose. The cycle itself, time-shift, and the name Red Queen do not fill this gap.

**Round 1.** The energy formula is still on idea 1, idea 2, and idea 6: `min(1, 0.7 * survival + 0.3 * energy / generations)`. The idea-2 cell engine in this revision does not have that combination. Pressure in that same engine is built from the tanh of mean ATP, the tanh of the living count, the sine of the resource location, and `ecology_scale`. The energy metric can stay high while no lineage is alive.

**Round 2, critique of round 1.** Swapping 0.7 and 0.3 is the same flaw. Until there is birth and death on the individuals of one lineage, the name "survival" is misleading.

**Round 3, critique of round 2.** A census with 2 parasites, increasing by one each generation, kills the six founders within a few generations in every seed. A permanent zero separates neither the seed nor the arm.

**Round 4, critique of round 3.** After one step, seeds 301 and 305 both have 4 living, resource mass 48, and mean ATP equal to 24.975. `resource_loc_fp` is 456 for one and 384 for the other. The condition "food greater than zero" and the ATP condition do not separate these two. Birth must be tied to a meter that actually differs, and it must see the phase error; otherwise the name of the cell is decorative.

**Round 5, critique of round 4.** Each arm starts with six founders, and the parasite count sits beside that same list, from 1. Birth does not create a new lineage identifier: the offspring copies the identifier of the oldest living individual. So the lineage count decreases only by death, and birth does not raise it. Death is equal to the parasite count, plus one death if the phase error passes 1 and that generation is not a cause intervention. A cause intervention is every generation whose index is divisible by 3, not every other one. The `alive_n == 0` branch does not run separately, because the condition `alive_n <= 2` has already reduced the counter by one unit. With two parasites and the extra death, the living reach zero and the counter stays at 1, not zero. This extinction is not a separate parasite population. Gene birth is when `int(resource_loc_fp) % 5 < 3`. Pattern birth is only when the generation is even and the phase error is under 0.5. Cause birth is when the intervention is on, or the error is under 0.5 and the location is even. Survival equals living lineages divided by 6. The module's default horizon is 24, not 12. This is calibration and is not an ecological boundary.

**Built.** The 0.7/0.3 combination was removed from the idea-2 cell engine and remained in the other three files. The pressure tail is the realized phase. The parasite count is in `parasite_series_tail`, not in the pressure tail. The lineage list is beside the engine; it is not inside the engine `Population`. `hypothesis_supported` on the records is false.

**Post-build critique, scientific.** Two horizon cuts, both seed 301 and population 4, after connecting pattern birth to the phase error. Horizon 12, baseline: gene 1/6, pattern 2/6, cause 2/6. π deception and sham: all three arms 0/6 and `parasite_end=0`. The `do` cut is the same as the baseline, because in the honest phase the error is small and `do` carries no survival load. Cause intervention in generations divisible by 3 did not separate cause from the zero under π. The module's default horizon of 24, the same population: baseline gene 1/6, pattern 2/6, cause 1/6. That is, the advantage of cause over gene that was seen at horizon 12 disappears at the module's own horizon. Seed 305 at horizon 12 and population 4 gives the same three survival fractions, and only the gene `parasite_end` differs (2 versus 0). At the module default, horizon 24 and population 8, seed 301 keeps gene at 1/6 and seed 305 brings gene to 0/6; pattern is 2/6 in both and cause is 1/6. This inequality is not a stable rank for cause.

**Post-build critique, bias.** Staying at zero under π must not be made "visible" by reducing death. Sham and deception both shift the phase by the amount π, so this census does not separate those two cells. The coefficients were not tuned to make cause the winner. If they are tuned, that is a soft-pass.

**Test.** The deception cell is no longer a copy of the baseline. The `do`-cut cell is still there. The window and Red Queen do not follow from this table. `hypothesis_supported=false`.

**Reading 1, reproduction.** The table above is the output of these same birth and death rules, not a fit to infection data. Seeds 301 and 305 not being the same at the module default only moves the gene arm, and that comes from the resource location, not from infection genetics. Horizon 12 must not be cited in place of horizon 24.

**Reading 2, against the background.** Buckingham and Ashby say that without population dynamics and without infection genetics, the qualitative result of the model changes. Here there is no infection genetics, and the parasite is a counter. The 2024 timescale separation is also not implemented: the three arms run on one shared board, not two species with different evolutionary speeds. Time-shift is mature. Nothing was added to it.

**Decision.** Unresolved. Phase 3 closed. Repeat only if the lineages are inside the engine population, the parasite has birth and death that depend on the arm, and sham changes the prediction phase without mixing energy with deception. Until then, more seeds are not a discovery.

---

## Idea 1 — a costly causal experiment

The closest work is Lässig and colleagues 2023. The gap is not merely "every experiment is costly." Directed evolution already pays a cost for information, but the controller is outside the population.

**Round 1.** If the gap is not written down, the contact ledger is only another name for that same external control.

**Round 2, critique of round 1.** Foraging for food is not a causal experiment. An intervention is this idea only when it separates two observationally identical graphs and reduces ATP in the short term. Without this constraint, a reactive policy takes the same result from correlation.

**Round 3, critique of round 2.** If, in the correlation-only world, the costly allele is not eliminated, or, in the causal world, it does not get ahead of the cheap allele, the selective transition is rejected. Absence of elimination can be drift. Survival must be counted on the lineage of the costly allele, not on a ledger flag.

**Round 4, critique of round 3.** The cost must be a heritable reduction of ATP. The domain-free kernel is not touched. The ledger alone, even with a green test, is not an exit from Phase 2. `do_rival_discriminate` today covers one edge for one generation and reduces the label yield. This is not an allele.

**Round 5, critique of round 4.** The Phase 3 question, if the Phase 2 meter is closed, is only this: does selection keep the payer only when the intervention separates two same-looking graphs? This sentence has no data and must not be called Phase 3.

**Built.** An exit contract, not a two-graph world. A fixed number in place of the survival and the frequency of the payer lineage is forbidden. Two same-looking worlds were not built.

**Post-build critique, scientific.** Rejecting the injected accuracies 0.85 and 0.40 is a requirement of idea 5 and is not enough for this idea. A difference in the series of the living after an edge cut is not retention of the experimenter allele.

**Post-build critique, bias.** A green harness must not be mistaken for a selective transition. A `genealogical` flag on the ledger does not make a lineage and was deliberately not added.

**Test.** There is no test that counts the payer lineage in the two worlds. The existing test of idea 5 only repeats the refusal of a fixed number.

**Reading 1.** That refusal is reproducible and shows no closed population.

**Reading 2.** Against Lässig 2023 the distinct prediction has not been tested: the controller is still outside the organisms.

**Decision.** Formulation locked, Phase 3 closed, unresolved. A repeat only after a heritable allele and two same-looking worlds.

---

## Idea 5 — a short law in an unseen world

The closest works are DreamCoder and AlphaGeometry. The first builds a program library from examples, and the second builds a geometry proof. Neither keeps a rule under selection, in an unseen world. The question here is exactly this distance, together with the rejection of a shortcut specific to the simulator.

**Round 1.** Up to `d8b431b`, `shortcut_probe` took the defaults 0.85 and 0.40, and if the first was at least 0.80 and the second was under 0.80 it became `pass`. The same action in the idea-5 program sends these same two numbers. This revision does not write those numbers down as a result. The held world is only the strings `W-HOLD-0` and `W-HOLD-1`. On these strings there is no behavior that is 85 percent correct.

**Round 2, critique of round 1.** `engineering_green` was tied to that same `pass`. The wiring can stay green while the scientific pass is wrong. These two must be separated.

**Round 3, critique of round 2.** Four imaginary factors and a collision ratio are the same class of shortcut. They were not built. Train-fit by itself is a failure; this lock was already there and is not enough.

**Round 4, critique of round 3.** θ=0.80 and a transfer margin of 0.15 are design thresholds, not a result. An empty identifier for the world family, the law, or the probe must close the run. These locks are not a discovery of transfer.

**Round 5, critique of round 4.** The injected number is ignored. `measured_from_behavior=false`, scientific `pass` is false, `scientific_pass=false`. `engineering_green` means only that the refusal was recorded. Until the second world has real behavior, the transfer phase does not start.

**Built.** `shortcut_probe` does not write injected accuracy as a result. On `d8b431b`, `pass` still came from the comparison with 0.80. If the smoke of seed 42 again wants scientific `pass` to be true, the shortcut has returned.

**Post-build critique, scientific.** Engineering green can be mistaken for accuracy in an unseen world. The test text must explicitly reject this sentence: `shortcut_probe_pass=false` and `shortcut_measured_from_behavior=false` and `hypothesis_supported=false` and `engineering_green=true`, on `run_idea5_smoke(seed=42)`.

**Post-build critique, bias.** Held-out is still only a name. No agent action is connected to `W-HOLD-*`. Building an imaginary agent to produce 0.85 stayed forbidden.

**Test.** Smoke of seed 42 on this same tree: the refusal was recorded; accuracy was not constructed.

**Reading 1.** The refusal is a repetition of the same function. It does not reproduce transfer, because no transfer was measured.

**Reading 2.** DreamCoder and AlphaGeometry are neither behind nor ahead of this refusal; their problem is not natural selection. Comparing "we rejected the law" with "they built the law" does not fill the gap.

**Decision.** The numerical shortcut was closed, in the sense that a claim is forbidden, not that transfer was measured. Phase 3 closed. Unresolved.

---

## Idea 3 — criticizable knowledge, not more data

The nearest danger is that we call shared memory, or a social-learning allele (the ALife literature, and also the critique of the Darwinian template of culture, including a reading of the Price equation in *Phil. Trans. R. Soc. B* **375**, 20190358, 2020), "collective causal knowledge." The claimed gap is transfer of a failed intervention and of the bounds of validity, such that a society sees a law for which no member, in its own lifetime, has enough data, and a regime in which imitation reverses this ordering.

**Round 1.** If the package is only raw observation, this is not the idea. `pool_raw_only` is already this same control and wipes the reasons.

**Round 2, critique of round 1.** Transfer of a package with a law identifier is still not accumulation. One agent can build that same package in its own lifetime. Accumulation means the law is still alive in an intervention test after the death of all of its original makers.

**Round 3, critique of round 2.** `cut_failed_and_bounds`, if it clears no field, closes the run. This is an engineering lock. It does not show whether imitation is better or worse than transfer of the bounds.

**Round 4, critique of round 3.** Survival must separate the collective lineage from a mute witness and from a lone member. Group size alone is a failure. If only the agent count rises and the package is not transferred, the claimed advantage is rejected.

**Round 5, critique of round 4.** Phase 3, after this meter, asks whether only a society that passes a failed intervention to the next generation pulls ahead of the two controls, and whether an imitation regime reverses the ordering. This question has no data.

**Built.** A three-cell contract: package transfer, raw pool, imitation of success. The cells are on the scaffold ledger. A collective lineage with a limited lifetime was not built.

**Post-build critique, scientific.** `law_id` and `reversal_cell_id` not being empty prevents the identifier from collapsing; it is not the emergence of knowledge. A green smoke of this idea, if there is one, is wiring.

**Post-build critique, bias.** "More individuals" must not be mistaken for "understanding beyond one individual's lifetime." No living series has separated these two.

**Test.** A three-cell behavioral test on the engine population does not exist. No number is reported, so that the absence of data is not filled with fake precision.

**Reading 1.** The absence of a number is a negative result of the method: the data are not sufficient for Phase 3.

**Reading 2.** The cumulative-culture literature has already shown information transfer. Without an imitation cell and without the death of the maker, this document adds nothing to that literature.

**Decision.** Formulation locked, Phase 3 closed, unresolved.

---

## Idea 6 — withholding as a trait, not an audit of claims

The closest work is Field and Bonsall 2018: if gathering information has a cost, the reproductive value of information can become negative. ClaimGate is an auditor of a research claim and is not the decision of the organisms themselves. This distance must remain.

**Round 1.** `withhold_if_u_below` holds the action when `u < u*`. In the scaffold, `u*=0.55` and `u=0.30` are smoke locks so that the path runs. This threshold was not discovered.

**Round 2, critique of round 1.** If we move the threshold so that withholding stays alive more often, that is the same soft-pass. The threshold was not moved in this round.

**Round 3, critique of round 2.** Withholding must reduce the cost of a wrong action on the lineage and, at the same time, if the neighbor is deceptive, lead to elimination. Today, consultation only checks the name of the support channel. An empty channel closes the run; this is not epistemic honesty.

**Round 4, critique of round 3.** `bold_act_below_threshold` subtracts from the yield of one edge. A loss on one edge is not a genealogical consequence. Adding a lineage flag without a population makes a false green, and it was not added.

**Round 5, critique of round 4.** The Phase 3 question is that "I do not know" remains stable only when the cost of a weak action is real and deception eliminates withholding that was not tested. The genotype set for this question is still not an operational definition of a withholding allele. The digest set, if it is built, does not count a repeat as a new genotype; this is necessary and not sufficient.

**Built.** The −0.148 barrier stayed closed. `genotype_set` removes repeats: `{g1, g1, g2}` equals `{g2, g1}`. `process_cycle_complete` rejects five identical texts. None of these puts the withholding trait into a population. `red_queen_proved` is still false. The structural path that writes `slowinski_scored=false` was not opened in this round. Seals 701–708 and 801–816 were not opened.

**Post-build critique, scientific.** Completeness of the text of this document does not prove completeness of the repository's historical phases. Those files were not filled by this cycle.

**Post-build critique, bias.** The genotype-set function must not be mistaken for lifting the Red Queen barrier. Turning the definition on, without running the synthetic case, neither opens the barrier nor closes it. It was closed and it stayed closed.

**Test.** `rq_barrier_holds` measures the absolute value against 0.20, not the signed number against positive 0.20. For −0.148 the barrier holds. For −0.245 the absolute value has passed the limit and the barrier does not hold, but the positive direction is not accepted and `red_queen_proved` stays false. The generator of −0.148 was not run in this round; the number is the recorded case and it was not raised.

**Reading 1.** The cycle audit only measures the shape of the record. The five rounds of this section are not the same as one another, and this is not scientific novelty.

**Reading 2.** Field and Bonsall have already written the condition under which the value of information becomes negative. Until withholding is an allele and deception eliminates it, this idea adds nothing to that result.

**Decision.** Unresolved. Phase 3 closed. Red Queen is not proved.

---

## What this continuation deliberately did not do

Phase 3 of no idea was opened. No window curve was drawn. The gene/pattern/cause table was not called an ecological boundary; at the default horizon, cause is not even ahead of gene. `match_exact` on the `E6`/`E7` twin is a control of this same scaffold, not a discovery. The accuracy 0.85 was not constructed. −0.148 was not raised and was not recomputed from the generator. The energy combination stayed in place in idea 1, idea 2, and idea 6. The next repeat, if there is one, starts from a fresh search and is at most two times. A failure again must stay unresolved.

## Sixfold critique after `e5ae88a`

This section is not a discovery. `hypothesis_supported=false`. `red_queen_proved=false`. Phase 3 is closed. −0.148 was not recomputed.

1. A topology effect was not identified. Spreading the cost globally makes the path digest of the named cut and of the mirror cut the same, and this equality is a null result, not evidence of structure. The `incident_endpoints` state only places the edge's share on an organism built from the node digit and the remainder of the population size. Food does not follow the edge. This is not the physics of contact and of resource transfer on a lineage. `topology_effect_identified=false`.

2. The definitions were separated. The exploratory series of digest return and the registered series of `rare` yield are not mixed. A record without a dated identifier is outside `p_recover`, and its count is reported. Lineage recovery is not established.

3. The example of three separate records no longer turns `window_test_valid` green. Flags spread across different rows also do not open the gate. A dated control beside an arm that lacks that same exploratory definition also does not open the gate. The gate is not the window law.

4. Idea 2 is that same calibration census. The output version is `IDEA2-HOST-CENSUS-CALIBRATION-V1`. A fresh hypothesis-test sample was not built. The parasite is still a counter, not a genotypic population.

5. The registered direction is `S<0` with a floor of 0.20. `rq_positive_direction_reaches_threshold` is not acceptance. In this model's decision, all three are absent — the delay control, the fixed-parasite arm, and the population condition — so even −0.245 is not a sufficient input for a claim. −0.148 is still behind the absolute-value barrier. The Red Queen proof is false.

6. A search for an exact match without the `E6`/`E7` mirror, on this scaffold, is a design failure and does not change the ledger. The mirror cut is a code check and is removed from both contrasts. The removal count is reported at each `t_tilde`. Mirror success is not analyzed.

A multi-seed run was not started. The positive and negative controls of the biological mechanism still have not passed.

## Level zero of the 29 September program

The eight named tests had not been written, and they were not run here as a population either. Level zero is only a hand calculation. Three rows of the continuity table do not agree with the 3×2 rule; the rule was not changed. The difference in example 1, which had been written as 0.700, is 0.800 under that same rule. The number 0.700 is not a threshold and is not a result. The pre-written time matrices, and the manual channel `S=−0.600` with the fixed pair `S=0`, only check the metric. The model decision for RQ-1 and RQ-3 and D-2 is `BLOCKED_MEASUREMENT`. `hypothesis_supported=false`. `red_queen_proved=false`. −0.148 stayed in place.

