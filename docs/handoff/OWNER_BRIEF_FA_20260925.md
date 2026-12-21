# Owner brief for the next person (2026-09-25)

The order is locked: first the complete engine, then the open problem, then innovation, then the test.

The work must be precise and comprehensive. "Best" means real, falsifiable dynamics on this same engine, not a slogan and not a meter on a fixed population. The claim "the best world," or "we solved a problem that no one has solved," is forbidden. The test question must be open in the literature; the digital result is an analog, and the claim ceiling stays `runtime_observation` / `candidate_evidence`. `red_queen_proved` and the other refuses are not loosened. Infection physics does not enter `engine.py`. A guessed DOI is forbidden.

**Until the completion gate is green, build no "unresolved" test.** Completion means all of the following are in the code, not in a docstring:

- `tick` changes both populations by birth and death, and extinction and coexistence of both are recorded.
- Mutation on both sides comes from the kernel's mutation and RNG, not from a separate hash.
- Quantitative attachment, with a capacity and a reason for failure, is for the whole population, not only the first pair.
- Energy comes from the kernel's energy account, and the trade-off comes from a parameter, not from a hard-coded coefficient.
- Inheritance is actually called. Right now `InheritAttachedPolicy` is constructed and is not used in `tick`.
- The registry is connected to the `GenesisEngine` loop. A parallel ledger is a second engine.
- Bit-identical replay. The main effect only with `n ≥ 30`.

The current innovation campaign (`β₁` on a hand-built graph, Fisher between two synthetic maps, DiD on a fixed census) is not the template for the next work. Those arrived before the engine was complete.

**After completion, this order is mandatory.**

1. Find the open problem in the literature and write why it is still unsolved (starting point: oscillatory Red Queen vs an arms race with time-shift; the data-poor virulence–transmission trade-off; maintenance of recombination under a coevolving parasite; any other problem only with a confirmed DOI).
2. Take the innovation from another strand only if the mechanism changes the loop.
3. Build the test, run it, and write the result like SF1–SF8 with the mandatory fields; an honest FAIL is accepted; softening the criterion is forbidden.
4. Put the result in the repo, and beside it one sentence on what was falsified and which claim is still closed.

If the engine is still shallow and an "unsolved challenge" test was written, that test is rejected even if it passes.

Take these into account in the campaigns.
