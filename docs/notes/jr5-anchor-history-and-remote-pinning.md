# JR5 commitment anchors: add-only history, pinned remote, shallow CI

Recorded 2026-12-05 15:50 (UTC+3, Asia/Amman), before the code changes for
the b9055d2 review (P1-P16). Current documentation searched: git-log path
filtering, git-remote get-url, and the actions/checkout fetch-depth input.

## Add-only anchors (P1)

- `git log --diff-filter=A -- <path>` lists only commits that added the path;
  `--diff-filter` with M, D, T, R, C, U, X or B selects modifications,
  deletions, type changes, renames, copies and the rest. With
  `--no-renames` a rename shows as a delete plus an add.
- A ruleset that blocks deletion and non-fast-forward updates does not stop
  a fast-forward commit that edits an existing file. So the gate cannot read
  an anchor at the branch tip and trust it.
- Rule used here: on the fetched tip, no commit may modify, delete, rename or
  change the type of anything under `anchors/`; the history must have no
  merge commits (a merge can carry an edit that `git log` does not show
  without `-m`); exactly one commit touches the anchor path, it adds it, and
  it adds nothing else. The anchor is read from that adding commit and must
  equal the blob at the tip.
- The adding commit is the recorded tip (P4). It is written only by the
  record step to the external sidecar, never read from `run.json`, and is
  mandatory for an official block.

## Pinned remote (P3)

- `git remote get-url [--push] --all <name>` prints the configured URLs with
  `insteadOf` / `pushInsteadOf` rewriting already applied, so a rewrite to
  another host is visible.
- Rule used here: for an official block the remote must be a configured name
  whose every fetch and push URL, after rewriting and without any userinfo,
  equals `https://github.com/Parvaz-Jamei/codontrace-genesis.git` (or the
  same without `.git`). File paths, other hosts and other repositories are
  refused. Tests replace the module constant with a local bare repository;
  no test touches the network remote.

## Shallow CI checkout (P16)

- actions/checkout fetches one commit by default (fetch-depth 1);
  `fetch-depth: 0` fetches all history. On the default shallow clone an
  ancestor sha such as the launcher pin is absent.
- Rule used here: the pin test that needs the real pinned commit skips when
  that commit is not in local history (as the shallow-aware prereg tests
  already do), and a separate test builds its own small repository so the
  positive and negative pin cases always run.

## Remote URL forms only (55ba551 review, Q1 / Q3)

Recorded 2026-12-05 17:33 (UTC+3, Asia/Amman), before the code change.
Current documentation searched: the "GIT URLS" section of git-clone.

- Git accepts `ssh://[user@]host[:port]/path`, `https://host[:port]/path`
  (and other transports), and an scp-like `[user@]host:path` form that is
  only recognised when there is no slash before the first colon. Anything
  else, including `github.com/owner/repo.git` with no scheme, is a local
  path relative to the working directory, and `file://` is a local path
  too.
- So normalising "whatever is not a URL" to a key is unsafe: a relative
  directory named like the canonical host/owner/repo would match.
- Rule used here: only three forms are recognised, `https://host/owner/repo`,
  `ssh://[user@]host/owner/repo` and `user@host:owner/repo` (each with or
  without `.git`), with exactly two path segments and no `.` or `..`
  segment. Every other string (relative or `./` paths, absolute paths,
  `file://`, `http://`, ports, extra segments) is refused. When tests set
  the canonical constant to a local absolute path, only that exact path is
  accepted; the shipped constant is the https URL, so a path never passes.
- The launcher pin tool applies the same three forms to the queue clone's
  `origin` (fetch and push URLs) before trusting `origin/main` as the
  reviewed ref (Q3).

## Redundant layers and equivalent mutants (Q2)

- The "content read at the tip" mutant (P1e) and the touching-count mutant
  (P1c) survive because `_anchor_history` first refuses any
  modify/delete/type/rename/copy change under `anchors/` and any merge,
  and compares the blob at the adding commit with the blob at the tip. A
  later add-only commit cannot change that blob, so reading at the tip or
  at the adding commit returns the same bytes, and the touching count is
  already implied by the add-only filter plus the single-add check.
- The X9 mutant (0755 on the first `chmod` of `withheld/`) survives because
  `run_pilot` sets the directory to 0700 again before the first withheld
  file is opened, and every withheld file is created 0600. While the mode
  is 0755 the directory is empty, so nothing can be read. Removing both
  `chmod` calls is a separate mutant and is killed.

## Delete and recreate (Q4, info)

- Only the owner's ruleset 28813984 prevents deleting and recreating
  `jr5/commitments`; the code cannot tell a recreated branch from an honest
  first push.

- At code level a deleted and recreated `jr5/commitments` with a forged
  sidecar tip is not distinguishable from an honest first push. The
  control is the owner's ruleset (deletion and non-fast-forward blocked,
  no bypass actors). A later-attempt anchor still makes the honest gate
  fail closed.

## Tests added for the 55ba551 review: basis, background, result analysis

Owner rule of 2026-12-05: each new test records its scientific basis and
background (prior work, in plain words) and an analysis of its result after
it ran. Background common to all of them: pre-registration and blinded
analysis rely on a record that is fixed before the outcome is known and kept
somewhere the analyst cannot quietly rewrite. Prior work on registered
reports and on commit-then-reveal schemes makes the same point: a
commitment is only as strong as the place it is stored, so the check must
pin that place exactly and fail closed on anything it does not recognise.
Allow-listing known-good forms, rather than block-listing bad ones, is the
standard hardening practice for this kind of input.

- `test_q1_a_scheme_less_relative_path_remote_is_refused`,
  `test_q1_a_dot_slash_path_remote_is_refused`,
  `test_q1_a_file_url_remote_is_refused`: basis is git's own URL rules (only
  scheme URLs and the scp-like form name a remote host; everything else is
  a local path). Each test first proves that git really uses the lookalike
  as a working remote (`git ls-remote` succeeds) and then that the
  canonical check refuses it. Result: all three pass on the fixed code. The
  first fails on the 55ba551 normaliser (mutant "scheme-less URL kept as its
  own key" is killed), which reproduces the tester's T5f. The normaliser
  also returns no key for dot segments.
- `test_t5fgh_a_relative_path_lookalike_remote_is_refused`: the tester's
  full attack4 chain. Basis as above. A forged anchor is planted in a bare
  repository at the relative path; the check (T5f), the gate on a forged
  passing run (T5h) and a fresh run's recording step (T5g) all refuse it
  with the shipped canonical constant, and nothing is written to the
  lookalike by the refused run. Result: passes; on the old code T5g and T5h
  were accepted in the tester's layers mode.
- `test_q3_verify_reviewed_requires_origin_to_be_the_repo_url`: basis is
  that a "reviewed" ref is only meaningful for the repository where review
  and merge happen; git applies insteadOf rewriting before `get-url`, so
  the check sees the effective URL. Result: passes; the three canonical
  forms are accepted, another repository, a scheme-less lookalike, a
  `file://` URL, a local path and a mismatched push URL are refused. The
  "skip the origin check", "push URLs not checked", "scheme-less origin
  accepted" and "resume does not pass --repo-url" mutants are killed.
- `test_q5_check_checkout_refuses_another_head_or_a_dirty_tree`: basis is
  that a pinned run is reproducible only if the code that runs is exactly
  the pinned commit with no local edits. Result: passes; the P14L and P14D
  mutants are killed.
- `test_q5_the_resume_script_refuses_a_worktree_head_other_than_the_pin`:
  same basis, for the shell guard. The script writes the live queue
  directory, so the guard block is cut from the shipped script and run in
  bash against a temporary repository; its position (after the worktree is
  set up, before verify-scripts and exec) is asserted too. Result: passes;
  the P14R mutant is killed.
