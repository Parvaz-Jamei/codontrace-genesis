"""Record a JR5 withheld-fit commitment digest on the append-only commitments branch.

The official external anchor for a realised-w pilot run is a commit on
``jr5/commitments``. This script copies the already-written anchor file
into ``anchors/<digest>.json`` on that branch and makes one new commit.
Existing files are never rewritten. The caller's worktree is not switched;
the commit is made in a temporary worktree. A push, if requested, is
fast-forward only; force is refused.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

DEFAULT_BRANCH = "jr5/commitments"


def _git(repo: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        ["git", "-C", str(repo), *args],
        check=False,
        capture_output=True,
        text=True,
    )
    if check and result.returncode != 0:
        detail = (result.stderr or result.stdout).strip()
        raise RuntimeError(detail or f"git {' '.join(args)} failed")
    return result


def _digest_from_anchor(anchor: Path) -> str:
    src = str(Path(__file__).resolve().parents[1] / "src")
    if src not in sys.path:
        sys.path.insert(0, src)
    from codontrace.campaigns.jr5_realised_w_pilot import read_commitment_anchor

    return read_commitment_anchor(anchor)


def _anchor_name(digest: str) -> str:
    token = digest.split(":")[-1] if ":" in digest else digest
    if len(token) < 16 or any(c not in "0123456789abcdef" for c in token.lower()):
        raise RuntimeError(f"commitment digest {digest!r} is not a hex digest.")
    return f"anchors/{token.lower()}.json"


def _branch_exists(repo: Path, branch: str) -> bool:
    return _git(repo, "rev-parse", "--verify", "-q", f"refs/heads/{branch}", check=False).returncode == 0


def _start_orphan_branch(work: Path, branch: str) -> None:
    _git(work, "checkout", "--orphan", branch)
    _git(work, "rm", "-rf", "--ignore-unmatch", ".", check=False)
    readme = work / "README"
    readme.write_text(
        "Append-only JR5 withheld-fit commitment anchors. New files only; never rewrite history.\n",
        encoding="utf-8",
    )
    _git(work, "add", "README")
    _git(work, "commit", "-m", "jr5/commitments: start the append-only anchor branch")


def record_commitment(repo: Path, anchor: Path, *, branch: str = DEFAULT_BRANCH) -> str:
    """Copy ``anchor`` onto ``branch`` and return the new (or existing) commit sha.

    The caller's worktree is left on its current branch.
    """

    repo = repo.resolve()
    anchor = anchor.resolve()
    digest = _digest_from_anchor(anchor)
    rel = _anchor_name(digest)
    payload = json.loads(anchor.read_text(encoding="utf-8"))
    tmp = Path(tempfile.mkdtemp(prefix="jr5-commitments-"))
    try:
        if _branch_exists(repo, branch):
            # Detached so this still works when the branch is already checked out.
            _git(repo, "worktree", "add", "--quiet", "--detach", str(tmp), branch)
        else:
            _git(repo, "worktree", "add", "--quiet", "--detach", str(tmp))
            _start_orphan_branch(tmp, branch)
        dest = tmp / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        if dest.is_file():
            stored = json.loads(dest.read_text(encoding="utf-8"))
            if stored.get("digest") != payload.get("digest"):
                raise RuntimeError(f"{rel} already exists with a different digest; the branch is append-only.")
            return _git(tmp, "rev-parse", "HEAD").stdout.strip()
        dest.write_bytes(json.dumps(payload, indent=1, sort_keys=True).encode("utf-8") + b"\n")
        _git(tmp, "add", rel)
        _git(tmp, "commit", "-m", f"jr5/commitments: record {Path(rel).stem[:16]}")
        sha = _git(tmp, "rev-parse", "HEAD").stdout.strip()
        _git(tmp, "update-ref", f"refs/heads/{branch}", sha)
        return sha
    finally:
        _git(repo, "worktree", "remove", "--force", str(tmp), check=False)
        shutil.rmtree(tmp, ignore_errors=True)


def push_fast_forward_only(repo: Path, *, branch: str, remote: str) -> None:
    """Push ``branch`` to ``remote``. Refuse a non-fast-forward; never pass --force."""

    repo = repo.resolve()
    local = _git(repo, "rev-parse", f"refs/heads/{branch}").stdout.strip()
    remote_ref = _git(repo, "rev-parse", "--verify", "-q", f"refs/remotes/{remote}/{branch}", check=False)
    if remote_ref.returncode == 0:
        remote_sha = remote_ref.stdout.strip()
        if _git(repo, "merge-base", "--is-ancestor", remote_sha, local, check=False).returncode != 0:
            raise RuntimeError(
                f"{branch} at {local} is not a fast-forward of {remote}/{branch} ({remote_sha}); refuse to push."
            )
    result = _git(repo, "push", remote, f"{branch}:{branch}", check=False)
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or result.stdout.strip() or "fast-forward push failed")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else None)
    p.add_argument("--repo", type=Path, required=True, help="git checkout that holds jr5/commitments")
    p.add_argument("--anchor", type=Path, required=True, help="external commitment.anchor.json written at commit time")
    p.add_argument("--branch", default=DEFAULT_BRANCH)
    p.add_argument("--remote", default="origin")
    p.add_argument("--push", action="store_true", help="fast-forward push the new commit; never force")
    given = list(argv) if argv is not None else sys.argv[1:]
    if "--force" in given or "--force-with-lease" in given:
        sys.stderr.write("refused: force is not allowed on the commitments branch.\n")
        return 2
    args = p.parse_args(argv)
    try:
        sha = record_commitment(args.repo, args.anchor, branch=args.branch)
        if args.push:
            push_fast_forward_only(args.repo, branch=args.branch, remote=args.remote)
    except (RuntimeError, OSError, ValueError) as exc:
        sys.stderr.write(f"refused: {exc}\n")
        return 2
    sys.stdout.write(f"{sha}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
