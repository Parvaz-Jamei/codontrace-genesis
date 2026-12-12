"""Load and verify the reviewed launcher commit pin.

The pin file may contain only ``sha=<40 lowercase hex>``. A branch or tag
ref is refused. The object must be a commit whose id equals that sha, and
the commit must be contained in the reviewed ref (``origin/main`` of a
clone whose origin is the canonical repository), and
the launcher scripts about to run must match the blobs at that commit
(the pin file itself is excluded, so a later revision can point at a
already-reviewed sha without being self-referential).
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

SHA_RE = re.compile(r"^[0-9a-f]{40}$")
PIN_SHA_LINE = re.compile(r"^sha=([0-9a-f]{40})$")
LAUNCHER_SCRIPT_NAMES = (
    "genesis_queue.py",
    "jr5_launch_common.py",
    "jr5_launch_main.py",
    "jr5_launch_pilot.py",
    "jr5_launchers_pin.py",
    "jr5_pilot_gate.py",
    "jr5_record_commitment.py",
    "resume-genesis-runs.sh",
)


def load_launchers_pin(path: str | Path) -> str:
    """Return the pinned 40-hex sha, or raise if the file names a ref or is malformed."""

    text = Path(path).read_text(encoding="utf-8")
    found: list[str] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("ref="):
            raise RuntimeError(f"{path} names a moving ref ({line!r}); a reviewed 40-hex sha is required.")
        if line.startswith("sha=") and not PIN_SHA_LINE.match(line):
            raise RuntimeError(f"{path} has a sha= line that is not a full lowercase 40-hex commit.")
        matched = PIN_SHA_LINE.match(line)
        if matched:
            found.append(matched.group(1))
            continue
        if SHA_RE.match(line):
            found.append(line)
            continue
        raise RuntimeError(f"{path} has a line that is not sha=<40-hex>: {line!r}.")
    if len(found) != 1:
        raise RuntimeError(f"{path} must name exactly one 40-hex sha.")
    return found[0]


def verify_commit_sha(repo: str | Path, sha: str) -> str:
    """Refuse unless ``sha`` is the id of a commit object in ``repo``."""

    if not SHA_RE.match(sha):
        raise RuntimeError(f"launcher pin {sha!r} is not a full lowercase 40-hex sha.")
    result = subprocess.run(
        ["git", "-C", str(repo), "rev-parse", "--verify", "--quiet", f"{sha}^{{commit}}"],
        capture_output=True,
        text=True,
        check=False,
    )
    got = result.stdout.strip()
    if result.returncode != 0 or not got:
        raise RuntimeError(f"{sha} is not a commit in {repo}.")
    if got != sha:
        raise RuntimeError(f"git rev-parse {sha}^{{commit}} returned {got}, not the pinned sha.")
    return got


REVIEWED_REF_DEFAULT = "refs/remotes/origin/main"
# The repository whose main is the reviewed ref (resume-genesis-runs.sh REPO_URL).
REPO_URL_DEFAULT = "https://github.com/Parvaz-Jamei/codontrace-genesis.git"
# Only https, ssh:// and scp-like user@host:path forms are recognised (git-clone
# "GIT URLS"); anything else is a local path or another transport and is refused.
_SEGMENT = r"(?!\.{1,2}(?:/|$))[A-Za-z0-9_.-]+"
_REPO_PATH = rf"({_SEGMENT}/{_SEGMENT})"
_URL_FORMS = (
    re.compile(rf"^https://(?:[^/@\s:]+(?::[^/@\s]*)?@)?([A-Za-z0-9.-]+)/{_REPO_PATH}/?$"),
    re.compile(rf"^ssh://(?:[A-Za-z0-9._-]+@)?([A-Za-z0-9.-]+)/{_REPO_PATH}/?$"),
    re.compile(rf"^[A-Za-z0-9._-]+@([A-Za-z0-9.-]+):{_REPO_PATH}/?$"),
)


def url_key(url: str) -> str | None:
    """``host/owner/repo`` for an https, ssh:// or scp-like URL; None for anything else."""

    text = url.strip()
    for form in _URL_FORMS:
        m = form.match(text)
        if m:
            path = m.group(2)
            if path.endswith(".git"):
                path = path[:-4]
            if not path.split("/")[1]:
                return None
            return f"{m.group(1).lower()}/{path}"
    return None


def same_repository(url: str, expected: str) -> bool:
    """True when ``url`` names ``expected``; a local absolute ``expected`` (tests) must match exactly."""

    if expected.startswith("/"):
        return url.strip() == expected
    want, got = url_key(expected), url_key(url)
    return want is not None and got is not None and got == want


def verify_origin_url(repo: str | Path, repo_url: str = REPO_URL_DEFAULT) -> None:
    """Refuse unless every fetch and push URL of ``origin`` in ``repo`` names ``repo_url``.

    ``git remote get-url`` applies insteadOf rewriting, so a rewrite is seen.
    """

    urls: list[str] = []
    for extra in ((), ("--push",)):
        got = subprocess.run(
            ["git", "-C", str(repo), "remote", "get-url", *extra, "--all", "origin"],
            capture_output=True,
            text=True,
            check=False,
        )
        if got.returncode != 0:
            raise RuntimeError(f"origin is not configured in {repo}.")
        urls.extend(line for line in got.stdout.splitlines() if line.strip())
    if not urls or not all(same_repository(u, repo_url) for u in urls):
        raise RuntimeError(f"origin of {repo} is not {repo_url}; its main is not the reviewed ref.")


def verify_reviewed(
    repo: str | Path, sha: str, reviewed_ref: str = REVIEWED_REF_DEFAULT, repo_url: str = REPO_URL_DEFAULT
) -> str:
    """Refuse unless ``sha`` is an ancestor of (or equal to) the reviewed ref.

    The clone's ``origin`` must be ``repo_url`` (fetch and push URLs), or a
    rewritten origin could make any commit look reviewed.

    Code reaches ``main`` only after review and a merge by the coordinator, so a
    pin that ``origin/main`` does not contain has not been reviewed yet. A
    commit fetched from any other branch is refused even if its scripts
    match themselves.
    """

    verify_commit_sha(repo, sha)
    verify_origin_url(repo, repo_url)
    ref = subprocess.run(
        ["git", "-C", str(repo), "rev-parse", "--verify", "--quiet", f"{reviewed_ref}^{{commit}}"],
        capture_output=True,
        text=True,
        check=False,
    )
    if ref.returncode != 0 or not ref.stdout.strip():
        raise RuntimeError(f"reviewed ref {reviewed_ref} is not available in {repo}.")
    probe = subprocess.run(
        ["git", "-C", str(repo), "merge-base", "--is-ancestor", sha, ref.stdout.strip()],
        capture_output=True,
        text=True,
        check=False,
    )
    if probe.returncode != 0:
        raise RuntimeError(f"launcher pin {sha} is not contained in the reviewed ref {reviewed_ref}.")
    return sha


def _blob_at(repo: Path, sha: str, rel: str) -> bytes | None:
    result = subprocess.run(
        ["git", "-C", str(repo), "show", f"{sha}:{rel}"],
        capture_output=True,
        check=False,
    )
    if result.returncode != 0:
        return None
    return result.stdout


def verify_scripts_match_sha(repo: str | Path, sha: str, scripts_dir: str | Path) -> None:
    """Refuse unless each launcher script in ``scripts_dir`` matches the blob at ``sha``.

    ``jr5_launchers.pin`` is not compared, so a follow-up commit can record the
    reviewed sha without that follow-up being the sha it names.
    """

    verify_commit_sha(repo, sha)
    base = Path(scripts_dir)
    missing: list[str] = []
    mismatch: list[str] = []
    for name in LAUNCHER_SCRIPT_NAMES:
        rel = f"scripts/{name}"
        blob = _blob_at(Path(repo), sha, rel)
        path = base / name
        if blob is None:
            if path.is_file():
                missing.append(rel)
            continue
        if not path.is_file():
            missing.append(rel)
            continue
        if path.read_bytes() != blob:
            mismatch.append(rel)
    if missing or mismatch:
        detail = ", ".join([*(f"missing {m}" for m in missing), *(f"mismatch {m}" for m in mismatch)])
        raise RuntimeError(f"launcher scripts do not match reviewed commit {sha}: {detail}.")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else None)
    sub = p.add_subparsers(dest="cmd", required=True)
    load = sub.add_parser("load", help="print the pinned sha")
    load.add_argument("pin", type=Path)
    verify = sub.add_parser("verify-commit", help="refuse unless the sha is a commit in the repo")
    verify.add_argument("repo", type=Path)
    verify.add_argument("sha")
    reviewed = sub.add_parser("verify-reviewed", help="refuse unless the sha is contained in the reviewed ref")
    reviewed.add_argument("repo", type=Path)
    reviewed.add_argument("sha")
    reviewed.add_argument("--reviewed-ref", default=REVIEWED_REF_DEFAULT)
    reviewed.add_argument("--repo-url", default=REPO_URL_DEFAULT)
    scripts = sub.add_parser("verify-scripts", help="refuse unless scripts_dir matches the sha")
    scripts.add_argument("repo", type=Path)
    scripts.add_argument("sha")
    scripts.add_argument("scripts_dir", type=Path)
    args = p.parse_args(argv)
    try:
        if args.cmd == "load":
            sys.stdout.write(load_launchers_pin(args.pin) + "\n")
        elif args.cmd == "verify-commit":
            sys.stdout.write(verify_commit_sha(args.repo, args.sha) + "\n")
        elif args.cmd == "verify-reviewed":
            sys.stdout.write(verify_reviewed(args.repo, args.sha, args.reviewed_ref, args.repo_url) + "\n")
        else:
            verify_scripts_match_sha(args.repo, args.sha, args.scripts_dir)
    except (RuntimeError, OSError, ValueError) as exc:
        sys.stderr.write(f"refused: {exc}\n")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
