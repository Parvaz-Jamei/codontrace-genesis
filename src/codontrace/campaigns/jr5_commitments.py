"""Append-only JR5 withheld-fit anchors on the jr5/commitments branch.

Anchors are keyed by (seed block, attempt), not by digest: a second anchor
for the same attempt is refused. The official path pushes immediately at
commit time. A later gate fetches the remote branch, requires the recorded
tip to remain an ancestor of the remote tip, and compares the digest. Force
and a local-only official record are refused. Tests use a local bare remote
and never touch a network origin.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from codontrace.errors import ConfigurationError

DEFAULT_BRANCH = "jr5/commitments"
ANCHOR_SCHEMA = "jr5_withheld_commitment_anchor_v2"
SHA_RE = re.compile(r"^[0-9a-f]{40}$")


def anchor_rel(block: tuple[int, int], attempt: int) -> str:
    first, last = int(block[0]), int(block[1])
    if attempt < 1 or first < 0 or last < first:
        raise ConfigurationError(f"invalid commitment key block={block!r} attempt={attempt!r}.")
    return f"anchors/{first}-{last}/attempt-{attempt}.json"


def _git(repo: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        ["git", "-C", str(repo), *args],
        check=False,
        capture_output=True,
        text=True,
    )
    if check and result.returncode != 0:
        detail = (result.stderr or result.stdout).strip()
        raise ConfigurationError(detail or f"git {' '.join(args)} failed")
    return result


def _fetch(repo: Path, remote: str, branch: str) -> str | None:
    """Fetch ``remote/branch``. Return the remote tip sha, or None if the ref is missing."""

    # A missing branch is not an error; everything else is.
    probe = _git(repo, "ls-remote", "--heads", remote, branch, check=False)
    if probe.returncode != 0:
        raise ConfigurationError((probe.stderr or probe.stdout).strip() or f"cannot list {remote} {branch}")
    line = (probe.stdout or "").strip().splitlines()
    if not line:
        return None
    sha = line[0].split()[0]
    if not SHA_RE.match(sha):
        raise ConfigurationError(f"{remote}/{branch} did not name a 40-hex sha.")
    fetched = _git(
        repo, "fetch", "--no-tags", remote, f"refs/heads/{branch}:refs/remotes/{remote}/{branch}", check=False
    )
    if fetched.returncode != 0:
        # Some remotes need a plain fetch.
        _git(repo, "fetch", "--no-tags", remote, branch)
    got = _git(repo, "rev-parse", "--verify", f"refs/remotes/{remote}/{branch}^{{commit}}", check=False)
    if got.returncode == 0 and SHA_RE.match(got.stdout.strip()):
        return got.stdout.strip()
    return sha


def _start_orphan(work: Path, branch: str) -> str:
    _git(work, "checkout", "--orphan", branch)
    _git(work, "rm", "-rf", "--ignore-unmatch", ".", check=False)
    readme = work / "README"
    readme.write_text(
        "Append-only JR5 withheld-fit commitment anchors, one file per (block, attempt).\n",
        encoding="utf-8",
    )
    _git(work, "add", "README")
    _git(work, "commit", "-m", "jr5/commitments: start the append-only anchor branch")
    return _git(work, "rev-parse", "HEAD").stdout.strip()


def record_and_push(
    repo: str | Path,
    *,
    block: tuple[int, int],
    attempt: int,
    digest: str,
    pinned_code_sha: str,
    remote: str,
    branch: str = DEFAULT_BRANCH,
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Write the one anchor for ``(block, attempt)`` and fast-forward-push it.

    A second digest for the same key is refused. A missing push is refused.
    The caller's worktree is not switched.
    """

    if not digest or not isinstance(digest, str):
        raise ConfigurationError("commitment digest is missing.")
    if not SHA_RE.match(pinned_code_sha):
        raise ConfigurationError("pinned code sha must be a full lowercase 40-hex commit.")
    repo_p = Path(repo).resolve()
    rel = anchor_rel(block, attempt)
    payload: dict[str, Any] = {
        "schema": ANCHOR_SCHEMA,
        "block": [int(block[0]), int(block[1])],
        "attempt": int(attempt),
        "digest": digest,
        "pinned_code_sha": pinned_code_sha,
    }
    if extra:
        payload.update(extra)
    remote_tip = _fetch(repo_p, remote, branch)
    tmp = Path(tempfile.mkdtemp(prefix="jr5-commitments-"))
    old_tip = ""
    try:
        if remote_tip is None:
            _git(repo_p, "worktree", "add", "--quiet", "--detach", str(tmp))
            old_tip = _start_orphan(tmp, branch)
        else:
            _git(repo_p, "worktree", "add", "--quiet", "--detach", str(tmp), remote_tip)
            old_tip = remote_tip
        dest = tmp / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        if dest.is_file():
            stored = json.loads(dest.read_text(encoding="utf-8"))
            if stored.get("digest") != digest or stored.get("attempt") != attempt:
                raise ConfigurationError(
                    f"{rel} already records a different digest for this block and attempt; a second anchor is refused."
                )
            return {"digest": digest, "rel": rel, "commit": old_tip, "pushed": False, "idempotent": True}
        dest.write_bytes(json.dumps(payload, indent=1, sort_keys=True).encode("utf-8") + b"\n")
        _git(tmp, "add", rel)
        _git(tmp, "commit", "-m", f"jr5/commitments: {rel}")
        new_sha = _git(tmp, "rev-parse", "HEAD").stdout.strip()
        # Push the new commit by sha. git refuses a non-fast-forward, so a
        # rewritten or diverged remote tip cannot be overwritten.
        result = _git(repo_p, "push", remote, f"{new_sha}:refs/heads/{branch}", check=False)
        if result.returncode != 0:
            raise ConfigurationError(
                result.stderr.strip() or result.stdout.strip() or "fast-forward push of jr5/commitments failed"
            )
        return {"digest": digest, "rel": rel, "commit": new_sha, "pushed": True, "idempotent": False}
    finally:
        _git(repo_p, "worktree", "remove", "--force", str(tmp), check=False)
        shutil.rmtree(tmp, ignore_errors=True)


def verify_remote_anchor(
    repo: str | Path,
    *,
    block: tuple[int, int],
    attempt: int,
    digest: str,
    remote: str,
    branch: str = DEFAULT_BRANCH,
    recorded_tip: str | None = None,
) -> dict[str, Any]:
    """Fetch the remote branch and require the one anchor for ``(block, attempt)``."""

    repo_p = Path(repo).resolve()
    rel = anchor_rel(block, attempt)
    tip = _fetch(repo_p, remote, branch)
    if tip is None:
        raise ConfigurationError(f"{remote}/{branch} has no official commitment anchors.")
    if recorded_tip:
        if not SHA_RE.match(recorded_tip):
            raise ConfigurationError("recorded commitments tip is not a 40-hex sha.")
        if _git(repo_p, "merge-base", "--is-ancestor", recorded_tip, tip, check=False).returncode != 0:
            raise ConfigurationError(
                f"{branch} at {tip} is not a descendant of the recorded tip {recorded_tip}; history was rewritten."
            )
    show = _git(repo_p, "show", f"{tip}:{rel}", check=False)
    if show.returncode != 0:
        raise ConfigurationError(f"no remote anchor {rel} on {branch} at {tip}.")
    stored = json.loads(show.stdout)
    if stored.get("schema") != ANCHOR_SCHEMA:
        raise ConfigurationError("remote commitment anchor has the wrong schema.")
    if stored.get("digest") != digest:
        raise ConfigurationError("remote commitment anchor does not match the run digest.")
    if int(stored.get("attempt") or 0) != int(attempt):
        raise ConfigurationError("remote commitment anchor has the wrong attempt number.")
    if list(stored.get("block") or []) != [int(block[0]), int(block[1])]:
        raise ConfigurationError("remote commitment anchor has the wrong seed block.")
    return {"digest": digest, "rel": rel, "commit": tip, "recorded_tip": recorded_tip}
