# Note: SHA-256 commitment of withheld realised-w pilot records

Recorded 2026-11-29 00:02 UTC+3 (Asia/Amman). Updated 2026-12-05 14:20 UTC+3 (Asia/Amman) for the official remote-anchor method and the public population_lost disclosure, and 2026-12-05 16:20 UTC+3 (Asia/Amman) for the add-only history rule. Short search of public
specifications and protocol notes on hash commitments and fail-closed
manifest checks, done before the commitment path in this repository was
tightened. No paper names and no author names are recorded here.

A bare SHA-256 digest stored next to the bytes it hashes is a binding, not
a concealment, and it is not by itself unforgeable: anyone who can rewrite
the records can also rewrite the digest. The usual remedies, taken from
that search, are:

- Cover the inputs that would change the later decision, not only the
  point estimates: the run record (design, estimator, host N, horizon,
  code head), the per-generation series, and the frozen analysis
  specification.
- Write the digest to an external, append-only anchor at the moment of
  commitment (a pushed commit or an append-only branch), and have the
  later check compare against that anchor rather than only against a
  file in the run directory.
- Treat a missing or unverifiable manifest as a failure, never as a
  skipped check.
- Load the analysis specification from the pinned path that was frozen
  with the code, not from a caller-supplied tree that could hold
  different bounds or a different rule.

Those four points are the method used for the JR5 realised-w pilot
commitment. The digest does not hide the withheld values; concealment
is a separate matter of what the public run files and live log may
contain. The already-finished first pilot (head d5c1a3a) has no
commitment; its gate was computed and recorded once, and is adopted
from that record rather than recomputed by a later path.

The official recording step is done by the runner (or launcher) at the
moment of commit: it pushes one anchor to `jr5/commitments` on the remote,
keyed by seed block and attempt, bound to the attempt number and the
pinned code sha. The gate fetches that branch and requires exactly one
anchor for that key; a second anchor or a rewritten history (the recorded
tip is no longer an ancestor of the remote tip) is a failure. A local-only
official record is refused. Since the b9055d2 review the anchor history
must also be add-only (see `jr5-anchor-history-and-remote-pinning.md`):
the anchor is read at its adding commit, the recorded tip is mandatory and
must be that commit, and the remote must be the canonical repository. The
official attempt must be the declared count plus one (at most two) with
anchors 1..attempt present, and no attempt is accepted after the E1
instrument-failure entry. Design and fit identifiers are compared to
`PILOT_POPULATION_DESIGN` and `FIT_IMPLEMENTATION_SHA256`, not to
`run.json` itself. Withheld seed files are written with mode 0600.

Public `progress.log` may contain `population_lost` events. That is a
disclosed gate input (an exclusion counted toward the cap), not a
readable w or generation series. The digest does not hide those events;
they are already public.

`scripts/jr5_record_commitment.py` is the thin CLI for the same push; a
push is required, and force is refused. Setting a GitHub ruleset on
`jr5/commitments` is an owner action; the owner-managed ruleset
`jr5-commitments-append-only` is active and this branch does not change it.
