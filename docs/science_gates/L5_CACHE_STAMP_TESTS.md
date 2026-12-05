# Science-gates L5: content-hash stamp tests

Written: 2026-12-05 17:39 Asia/Amman (UTC+3).
Phase: follow-up on `fix/science-gates-cache-staleness` after the
c8d5dfb review (F1, F2, and the Lows). This note is the in-repo
scientific basis, background, and result analysis for every test
added in that follow-up. Test docstrings still state the derived
expected values. No paper or author names.

## Background

A process-level cache of a source-tree scan or package walk is only
safe if the cache key changes whenever the bytes on disk change. The
first L5 fix keyed that cache on each file's relative path, size, and
modification time. That is the same class of stamp used by many
build and version-control tools to avoid rereading a file.

That class of stamp has a well-documented failure: if a file is
rewritten in place with the same length, and the write finishes
before the filesystem's modification-time tick advances, a later
status query still matches the cached stamp and the new bytes are
never read. Version-control documentation calls this a racy
timestamp. Observed tick sizes differ by filesystem: the Linux
virtual filesystem often updates modification times on a coarse
tick of a few milliseconds even on ext4 (which can store
nanoseconds on disk); FAT commonly stores modification time in
two-second steps. On this box, a natural same-size rewrite was
served stale in 280 of 300 trials. Restoring the previous
modification time after a rewrite, or simulating a 1 s or 2 s
tick, produced the same miss.

A status-change time plus inode number catches a restored
modification time and an atomic replace (new inode), but it uses
the same coarse tick, so a same-tick in-place rewrite still slips
through. A "do not trust a stamp captured within a couple of
seconds" guard also works, at the cost of a wall-clock window and
extra branches.

A content stamp does not depend on the clock: the relative path,
the byte length, and a blake2b digest of the file bytes. A rewrite
of the same length is a cache miss because the digest changes.
Measured on this tree (438 Python files, about 8.1 MB) the content
stamp takes about 21–23 ms when warm, the same order as the
7–24 ms status stamp and far below the 2.5 s AST scan and 0.7 s
package walk it protects. The cache is therefore kept, and only
the key is changed. Failed scans and raised import errors remain
uncached. Import finders are still invalidated on a walk miss so a
newly written module can be discovered.

The tests below pin that guarantee. They also close gaps the
add-a-file tests left open: a stamp that recorded only the path
set, only the size, or only the modification time still passed
those tests, because adding a file changes the path set.

## New tests

### `test_digest_scan_sees_a_same_size_rewrite_with_a_later_mtime`

Basis and background. Prior work (the c8d5dfb stamp) included
modification time, so a same-size rewrite whose time did move would
already have been a miss under that stamp. A mutant that keeps only
the modification time, and drops size and content, still needs this
case: the path set is unchanged, the length is unchanged, and only
a later time would have distinguished that weaker stamp. The
content digest changes because the `digest` field was renamed to a
same-length non-digest name, so the real stamp must miss as well.

Expected. After a first scan returns `{codontrace.zz_same.ZzSame}`,
rewriting the file to the same-length variant and setting a later
modification time makes the next scan return an empty set.

Result. The test passed. Mutant M3 (length only, no digest) and
mutant M4 (path set only) failed this test, as required. Mutant M2
(modification time only) correctly still passes this one, and is
killed by the same-mtime test below.

### `test_digest_scan_sees_a_same_size_rewrite_with_the_same_mtime`

Basis and background. This is the racy-timestamp case itself, and
the defect reported against c8d5dfb (F1). Path, length, and
modification time are all unchanged after the rewrite. Only a
digest of the bytes can see the change. The same pattern is why
status-based caches in version-control and build tools fall back
to reading file contents when a stamp is not strictly older than
the cache.

Expected. After a first scan returns `{codontrace.zz_same.ZzSame}`,
rewriting the file to the same-length variant and restoring the
previous modification time leaves size and `st_mtime_ns` unchanged,
and the next scan returns an empty set.

Result. The test passed. It killed M2 (modification time only),
M3 (length only), and M4 (path set only). Under the old
mtime-and-size stamp this test fails, which is the F1 repro.

### `test_digest_scan_sees_a_content_only_rewrite_of_different_size`

Basis and background. A stamp of path plus length, with no digest
and no time, still looks new when the length changes, and would
survive the two same-size tests. A path-only stamp survives even a
length change, because no file was added or removed. This case is
a rewrite of the same path to a longer body that is no longer
digest-bearing, which is the ordinary "the file was edited" event
in a working tree.

Expected. After a first scan returns `{codontrace.zz_same.ZzSame}`,
rewriting the file to the longer non-digest body makes the next
scan return an empty set. The two bodies have different lengths.

Result. The test passed. It killed M2 and M4. Mutant M3 (length
only) correctly still passes this one, and is killed by the
same-size tests above.

### `test_digest_scan_sees_a_dataclass_added_in_a_nested_package`

Basis and background. The committed digest-bearing classes all
live in nested packages, not at the package root. A fingerprint
that lists only the top-level `*.py` files (a non-recursive
directory listing) does not see a file added under a
subdirectory, so the cached empty scan would be reused and the
new class would be hidden. Recursive directory walk is the
standard way to enumerate a package tree.

Expected. A root that starts with only `__init__.py` scans to an
empty set. After writing `subpkg/__init__.py` and
`subpkg/zz_nested.py` with `ZzSame` and field `digest: str`, the
next scan returns exactly `{codontrace.subpkg.zz_nested.ZzSame}`.

Result. The test passed. Mutant M10 (non-recursive listing in the
fingerprint) failed it: the second scan returned an empty set.

### `test_digest_scan_reuses_a_cached_result_when_the_tree_is_unchanged`

Basis and background. Every miss-path test still passes if the
cache never hits, because each call would rescan and return the
correct set. The point of keeping the cache is that a second
look at unchanged bytes must not redo the expensive AST parse
(about 2.5 s on the real tree). Counting `ast.parse` calls is a
direct observation of that reuse, a standard way to test a
memoised scan.

Expected. The first scan returns `{codontrace.zz_same.ZzSame}` and
calls `ast.parse` at least once. A second scan of the same tree
returns the same set and does not call `ast.parse` again.

Result. The test passed. Mutant M7 (both cache lookups forced to
miss) failed it: `ast.parse` was called again on the second scan
(4 calls instead of 2).

### `test_package_walk_calls_invalidate_caches_only_on_a_miss`

Basis and background. Python's import finders may cache the
directory listing of a package path. The standard library
documents `importlib.invalidate_caches` as the way to make a
newly written module visible to those finders. Some finders
notice a new file without that call, so a walk-result test can
pass even when the call is removed. A spy on the call is the
way to pin the documented hook: it must run on a miss, and must
not run on a hit (the tree has not changed, so finders do not
need to be reset).

Expected. The first walk of a temporary directory already on
`codontrace.__path__` calls `invalidate_caches` at least once and
returns `()`. The second walk, with the tree unchanged, does not
call it and still returns `()`. After writing a no-op
`zz_probe.py`, the third walk calls it again.

Result. The test passed. Mutant M5 (the call removed) failed it
on the first walk (0 calls). Mutant M7 (never hit) failed the
"second walk does not call it" assertion.

### `test_python_tree_fingerprint_is_empty_for_a_missing_directory`

Basis and background. The fingerprint is asked to describe a
package path entry that may not exist (a stale or optional
`__path__` item). The documented behaviour is an empty stamp,
not an exception, so a missing directory is a stable cache key
rather than a crash. This is the usual treatment of a missing
root in a directory inventory.

Expected. `_python_tree_fingerprint(tmp_path / "absent")` is
exactly `()`.

Result. The test passed on the committed empty-stamp branch.

### `test_python_tree_fingerprint_skips_full_restore_files`

Basis and background. The AST scan already ignores any `*.py`
file whose name contains `FULL_RESTORE`, because those files are
restore artefacts, not part of the live package. The fingerprint
must use the same rule: if a restore artefact were included in
the stamp, adding or rewriting one would force a useless rescan;
if it were scanned but not stamped, a digest class inside it
could appear and disappear without a cache miss. The skip is
shared so the stamp and the scan describe the same tree.

Expected. A root that contains only `__init__.py` has a one-entry
stamp for `__init__.py`. After writing `legacy_FULL_RESTORE.py`
with a digest-bearing class, the stamp is unchanged, it does not
mention `FULL_RESTORE`, and the scan still returns an empty set.

Result. The test passed: the stamp was unchanged and the scan
stayed empty.

## Windows CI follow-up (2026-12-05 18:18 Asia/Amman)

CI run 47532431692 on dc44cd3 failed only in the four Core smoke
jobs on windows-latest (Python 3.11 to 3.14). In each job the
isolated sweep had the same two failures:

- `test_digest_scan_sees_a_same_size_rewrite_with_a_later_mtime`
- `test_digest_scan_sees_a_same_size_rewrite_with_the_same_mtime`

Both stopped at `assert target.stat().st_size == len(_DIGEST_V1.encode("utf-8"))`
with `94 == 89`. The bodies have five newline characters and no
carriage returns, so the UTF-8 length is 89. On Windows,
`Path.write_text` opens the file in text mode and translates each
`\n` into `\r\n`, which adds five bytes on disk (89 + 5 = 94).
The production fingerprint already hashes raw bytes
(`Path.read_bytes`). The tests now write with `Path.write_bytes`
and the UTF-8 encoding of the same source text, with no newline
translation. After the first write they record the on-disk size
from `stat`, assert that it equals `len(text.encode("utf-8"))`,
and after the rewrite they compare the new on-disk size to that
recorded size (equal for a same-size rewrite, unequal for a
longer body). A given tree then has the same on-disk bytes, and
the same stamp, on every OS.

Isolated science-gates command after this change: 27 passed.
M2, M3 and M4 were re-run against the fixed tests and were all
killed. Full suite under `/workspace/.pytest-suite.lock` with 7
workers (2026-12-05 18:28 Asia/Amman): 4761 collected, 4746
passed, 14 skipped, 1 xfailed, 0 failed. Log:
`/workspace/coder-logs/sg-fix/full_suite_winfix.log`.

## Mutant summary

Run against the content-hash implementation, then restored from
`/workspace/coder-logs/sg-fix/backup-l5-f1/` (not `git checkout`).

- M2 (stamp is path and modification time only): killed.
- M3 (stamp is path and length only): killed.
- M4 (stamp is the path set only): killed.
- M5 (`invalidate_caches` removed): killed.
- M7 (both caches always miss): killed.
- M10 (fingerprint is non-recursive): killed.

## Suites

Isolated science-gates command (as CI runs it), after the new
tests: 27 passed.

Full suite, 2026-12-05 17:46 Asia/Amman, 7 workers under
`/workspace/.pytest-suite.lock` (taken for the run and released
afterwards): 4761 collected, 4746 passed, 14 skipped, 1 xfailed,
0 failed. Log: `/workspace/coder-logs/sg-fix/full_suite_f1.log`.
`ruff check` on the touched Python files was clean, and
`mypy --strict --platform linux` on `replay_integrity.py` reported
no issues.
