# Research note: the v2 runner round (horizon pilot, E1, confirmatory runs, chain resume)

Written 2026-12-12 (Asia/Amman, UTC+3) for the runner package (b68fde4..614b4fe) and the pre-lock fixes. No v2 seed
has run. Sources are current practice in simulation preregistration, experimental design and missing-data analysis,
described in plain words.

**Contact lottery and common random numbers.** When several arms of a simulation share the same random draws for a
process that is not the treatment (here the contact lottery, keyed by seed and generation with no arm in the name),
the arms differ only in the factor that is manipulated, and paired comparisons have lower variance. The lottery
draws hosts with replacement, and the one-seat rule keeps a host from being infected twice in one generation, so the
contact rate stays the registered one. The run records keep contact, infection and kill totals so the realised
contact can be checked afterwards.

**Time-shift replay.** Coevolution experiments separate the effect of a changing antagonist from other changes by
replaying, against the evolving host, the antagonist population as it was at the same time point in a paired
coevolving line (a time-shift design). The frozen-replay arm follows that logic: in generation g it contacts with
the ordered pool the copassaged run of the same seed, N and virulence used in generation g, read from that run's
contact archive and checked by digest. If the source died out before H, the replay has no contemporary source and
the seed is an exclusion counted toward the cap, never a held-fixed last pool.

**Extinction as an outcome.** Under hard selection a population can die out, and whether it dies can depend on the
outcome being measured, so an analysis of the survivors alone can be biased in either direction. The registered
rules therefore record extinction with its generation and last census, exclude such seeds by a cap fixed in advance,
bound the missing values at the extremes in each arm for E2, and never impute. The horizon pilot applies the same
principle: extinct probe seeds are recorded, left out of the delay, counted toward the cap and reported only.

**Withheld results and commitments.** A commitment pushed to an append-only branch before results are read ties an
analysis to the data it used. Each E1 cell has its own key, all plans are committed before the first seed, and a
resumed chain re-derives each gate from its records and the remote anchors, because a local marker is only a cache.

**Parallel replicates.** Independent replicates whose random numbers come only from their own seed can run in
parallel without changing results if the merge is in seed order. The realised-w pilot does this; the test compares
1 and 7 workers byte for byte.

**Registered E2 test.** The call is the agreement of a paired t test and a paired BCa interval in the same
direction; the BCa interval accounts for skew and bias. The runner reuses the v1 implementations unchanged.
