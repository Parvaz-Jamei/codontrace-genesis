"""Append-only JR5 withheld-fit anchors on the jr5/commitments branch.

Anchors are keyed by (seed block, attempt), not by digest: a second anchor
for the same attempt is refused. The official path pushes immediately at
commit time. A later gate fetches the canonical remote branch, requires the
recorded anchor commit to be the one that added the anchor and an ancestor of
the remote tip, refuses any history that edited an anchor, and compares the
digest. Force, a local-only official record and any remote other than the
canonical repository are refused. Tests replace ``CANONICAL_REMOTE_URL`` with
a local bare remote and never touch a network origin.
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
# The only remote an official anchor may be recorded on or read from. Tests
# replace this with a local bare repository; nothing else may.
CANONICAL_REMOTE_URL = "https://github.com/Parvaz-Jamei/codontrace-genesis.git"
ANCHORS_DIR = "anchors"
# The only remote URL forms recognised (git-clone "GIT URLS"): https, ssh://
# and scp-like user@host:path. Anything else (a relative path such as
# "github.com/O/R.git", "./x", an absolute path, file://, http://) is a local
# path or another transport to git and is refused.
_SEGMENT = r"(?!\.{1,2}(?:/|$))[A-Za-z0-9_.-]+"
_REPO_PATH = rf"({_SEGMENT}/{_SEGMENT})"
_HTTPS_FORM = re.compile(rf"^https://(?:[^/@\s:]+(?::[^/@\s]*)?@)?([A-Za-z0-9.-]+)/{_REPO_PATH}/?$")
_SSH_FORM = re.compile(rf"^ssh://(?:[A-Za-z0-9._-]+@)?([A-Za-z0-9.-]+)/{_REPO_PATH}/?$")
_SCP_FORM = re.compile(rf"^[A-Za-z0-9._-]+@([A-Za-z0-9.-]+):{_REPO_PATH}/?$")


def _normalise_url(url: str) -> str | None:
    """Reduce an https, ssh:// or scp-like remote URL to ``host/owner/repo``.

    ``https://github.com/O/R(.git)``, ``ssh://git@github.com/O/R(.git)`` and
    ``git@github.com:O/R(.git)`` give the same key; any other host, owner or
    repository name (including a longer name with the same prefix) does not.
    Any other string, including a scheme-less ``github.com/O/R.git`` (which
    git reads as a relative local path), returns None and is refused.
    """

    text = url.strip()
    for form in (_HTTPS_FORM, _SSH_FORM, _SCP_FORM):
        m = form.match(text)
        if m:
            path = m.group(2)
            if path.endswith(".git"):
                path = path[:-4]
            if not path.split("/")[1]:
                return None
            return f"{m.group(1).lower()}/{path}"
    return None


def _url_matches_canonical(url: str, canonical: str) -> bool:
    """True only for a recognised URL form whose key equals the canonical key.

    Tests replace the canonical constant with a local absolute path to a bare
    repository; then only that exact path matches. The shipped constant is an
    https URL, so a path never matches it.
    """

    if canonical.startswith("/"):
        return url.strip() == canonical
    want = _normalise_url(canonical)
    got = _normalise_url(url)
    return want is not None and got is not None and got == want


def check_canonical_remote(repo: str | Path, remote: str) -> str:
    """Require every fetch and push URL of ``remote`` to be the canonical repository.

    ``git remote get-url`` applies ``insteadOf`` rewriting, so a rewrite to
    another host is seen here. A path or URL in place of a remote name is
    refused, as is any other repository.
    """

    if not remote or "/" in remote or ":" in remote or remote.startswith("."):
        raise ConfigurationError(f"commitments remote must be a configured remote name, not {remote!r}.")
    repo_p = Path(repo).resolve()
    urls: list[str] = []
    for extra in ((), ("--push",)):
        got = _git(repo_p, "remote", "get-url", *extra, "--all", remote, check=False)
        if got.returncode != 0:
            raise ConfigurationError(f"remote {remote!r} is not configured in {repo_p}.")
        urls.extend(line for line in got.stdout.splitlines() if line.strip())
    if not urls or not all(_url_matches_canonical(u, CANONICAL_REMOTE_URL) for u in urls):
        raise ConfigurationError(
            f"remote {remote!r} does not point at the canonical repository; official anchors are refused."
        )
    return CANONICAL_REMOTE_URL


# A cell suffix is one path segment that cannot read as an attempt file, so
# (block, attempt, cell) maps to distinct paths and a cell key never shadows
# the block's own attempt keys.
_CELL_RE = re.compile(r"^(?!attempt-)[a-z0-9][a-z0-9_.=-]{0,95}$")


def anchor_rel(block: tuple[int, int], attempt: int, cell: str | None = None) -> str:
    """Path of the one anchor for ``(block, attempt)``, or for one cell of the block when ``cell`` is set."""

    first, last = int(block[0]), int(block[1])
    if attempt < 1 or first < 0 or last < first:
        raise ConfigurationError(f"invalid commitment key block={block!r} attempt={attempt!r}.")
    if cell is None:
        return f"anchors/{first}-{last}/attempt-{attempt}.json"
    if not isinstance(cell, str) or not _CELL_RE.match(cell) or ".." in cell:
        raise ConfigurationError(f"invalid commitment cell key {cell!r}.")
    return f"anchors/{first}-{last}/{cell}/attempt-{attempt}.json"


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
    # A unique local name: the caller's repository may already hold a branch
    # called ``branch``; the new history is pushed by sha, and the temporary
    # name is deleted with the worktree.
    del branch
    _git(work, "checkout", "--orphan", f"jr5-commitments-start-{work.name}")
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
    cell: str | None = None,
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
    check_canonical_remote(repo_p, remote)
    rel = anchor_rel(block, attempt, cell)
    payload: dict[str, Any] = {
        "schema": ANCHOR_SCHEMA,
        "block": [int(block[0]), int(block[1])],
        "attempt": int(attempt),
        "digest": digest,
        "pinned_code_sha": pinned_code_sha,
    }
    if extra:
        payload.update(extra)
    if cell is not None:
        payload["cell"] = cell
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
            added = _git(repo_p, "log", "--format=%H", "--diff-filter=A", old_tip, "--", rel).stdout.split()
            return {
                "digest": digest,
                "rel": rel,
                "commit": added[-1] if added else old_tip,
                "pushed": False,
                "idempotent": True,
            }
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
        _git(repo_p, "branch", "-D", f"jr5-commitments-start-{tmp.name}", check=False)


def _anchor_history(repo: Path, tip: str, rel: str) -> str:
    """Return the commit that added ``rel``; refuse any history in which an anchor was edited.

    The remote ruleset blocks deletion and non-fast-forward updates only, so a
    fast-forward commit could still edit an anchor in place. Here: no merge
    commits; nothing under ``anchors/`` is ever modified, deleted, renamed or
    retyped; exactly one commit touches ``rel``, it adds it, and it adds
    nothing else.
    """

    merges = _git(repo, "rev-list", "--merges", tip).stdout.split()
    if merges:
        raise ConfigurationError(f"{DEFAULT_BRANCH} history has merge commits; an anchor edit could hide there.")
    edited = _git(
        repo, "log", "--no-renames", "--format=%H", "--diff-filter=MDTRCUXB", tip, "--", f"{ANCHORS_DIR}/"
    ).stdout.split()
    if edited:
        raise ConfigurationError(f"an anchor under {ANCHORS_DIR}/ was modified or deleted at {edited[0]}; refused.")
    touching = _git(repo, "log", "--no-renames", "--format=%H", tip, "--", rel).stdout.split()
    added = _git(repo, "log", "--no-renames", "--format=%H", "--diff-filter=A", tip, "--", rel).stdout.split()
    if len(touching) != 1 or added != touching:
        raise ConfigurationError(f"{rel} must be added by exactly one commit and never touched again.")
    adding = added[0]
    changed = _git(repo, "diff-tree", "--no-commit-id", "--no-renames", "--name-only", "-r", "--root", adding)
    if changed.stdout.split() != [rel]:
        raise ConfigurationError(f"the commit that added {rel} must add only that anchor.")
    at_add = _git(repo, "rev-parse", f"{adding}:{rel}").stdout.strip()
    at_tip = _git(repo, "rev-parse", f"{tip}:{rel}", check=False).stdout.strip()
    if at_add != at_tip:
        raise ConfigurationError(f"{rel} at the remote tip differs from the content its adding commit recorded.")
    return adding


def verify_remote_anchor(
    repo: str | Path,
    *,
    block: tuple[int, int],
    attempt: int,
    digest: str,
    remote: str,
    recorded_tip: str,
    branch: str = DEFAULT_BRANCH,
    cell: str | None = None,
) -> dict[str, Any]:
    """Fetch the canonical remote branch and require the one add-only anchor for ``(block, attempt)``.

    ``recorded_tip`` is mandatory: it is the anchor commit the record step
    pushed. It must be the commit that added this anchor and an ancestor of
    the fetched tip, so a deleted and recreated branch fails.
    """

    repo_p = Path(repo).resolve()
    check_canonical_remote(repo_p, remote)
    rel = anchor_rel(block, attempt, cell)
    if not isinstance(recorded_tip, str) or not SHA_RE.match(recorded_tip):
        raise ConfigurationError("the recorded commitments tip is missing or not a 40-hex sha; the gate fails.")
    tip = _fetch(repo_p, remote, branch)
    if tip is None:
        raise ConfigurationError(f"{remote}/{branch} has no official commitment anchors.")
    if _git(repo_p, "merge-base", "--is-ancestor", recorded_tip, tip, check=False).returncode != 0:
        raise ConfigurationError(
            f"{branch} at {tip} is not a descendant of the recorded tip {recorded_tip}; history was rewritten."
        )
    if _git(repo_p, "cat-file", "-e", f"{tip}:{rel}", check=False).returncode != 0:
        raise ConfigurationError(f"no remote anchor {rel} on {branch} at {tip}.")
    adding = _anchor_history(repo_p, tip, rel)
    if adding != recorded_tip:
        raise ConfigurationError(f"{rel} was added by {adding}, not by the recorded anchor commit {recorded_tip}.")
    stored = json.loads(_git(repo_p, "show", f"{adding}:{rel}").stdout)
    if stored.get("schema") != ANCHOR_SCHEMA:
        raise ConfigurationError("remote commitment anchor has the wrong schema.")
    if stored.get("digest") != digest:
        raise ConfigurationError("remote commitment anchor does not match the run digest.")
    if stored.get("attempt") != int(attempt):
        raise ConfigurationError("remote commitment anchor has the wrong attempt number.")
    if stored.get("block") != [int(block[0]), int(block[1])]:
        raise ConfigurationError("remote commitment anchor has the wrong seed block.")
    if stored.get("cell") != cell:
        raise ConfigurationError("remote commitment anchor has the wrong cell key.")
    return {"digest": digest, "rel": rel, "commit": tip, "recorded_tip": recorded_tip, "added_by": adding}


def remote_attempts(
    repo: str | Path, *, block: tuple[int, int], remote: str, branch: str = DEFAULT_BRANCH
) -> list[int]:
    """Attempt numbers anchored for ``block`` at the canonical remote tip (sorted)."""

    repo_p = Path(repo).resolve()
    check_canonical_remote(repo_p, remote)
    tip = _fetch(repo_p, remote, branch)
    if tip is None:
        return []
    first, last = int(block[0]), int(block[1])
    listing = _git(repo_p, "ls-tree", "--name-only", tip, f"{ANCHORS_DIR}/{first}-{last}/", check=False)
    found: list[int] = []
    for name in listing.stdout.split():
        m = re.fullmatch(rf"{ANCHORS_DIR}/{first}-{last}/attempt-([1-9][0-9]*)\.json", name)
        if m:
            found.append(int(m.group(1)))
    return sorted(found)
