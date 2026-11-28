# Note: SHA-256 commitment of withheld realised-w pilot records

Recorded 2026-11-29 00:02 UTC+3 (Asia/Amman). Short search of public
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

The official recording step is `scripts/jr5_record_commitment.py`, which
appends the anchor file to `jr5/commitments` and, if asked, pushes it
fast-forward only.
