# Note: pinning a reviewed commit, and binding a later result digest

Recorded 2026-12-05 13:56 UTC+3 (Asia/Amman). Short search of current public
git and workflow documentation on pinning a full commit, verifying that
checkout, and why a self-digest is not by itself tamper-evident. No paper
names and no author names are recorded here.

A branch name or a floating tag is not a pin: the name can move, and a later
checkout can silently follow it. Public tooling treats a pin as a full
40-hex commit object. The usual verification is `git rev-parse --verify
<sha>^{commit}` (or an equivalent that cannot be confused with a branch
whose name looks like a hash), and the printed object id must equal the
pinned sha. A checkout of that object, or a byte comparison of each file
against `git show <sha>:<path>`, is what shows that the scripts about to
run are the reviewed ones.

A file cannot honestly record the sha of the commit that first adds it.
The pin therefore names a previously reviewed commit, and the scripts used
for a launch are taken from that commit (or checked against it). The pin
file itself may later point at that commit from a follow-up revision.

A digest stored only inside the file it hashes (for example a result
document that carries its own digest) is a binding of that file to itself,
not an external commitment. Anyone who can rewrite the decision can
rewrite the digest. The remedies used here are the same as for the
withheld-fit commitment: cover the inputs that would change the later
use of the result; compare the result to the run manifest, to the
commitment, and to the external anchor; and treat anything missing as a
failure, never as a skipped check.
