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
