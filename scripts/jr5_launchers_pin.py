"""Load and verify the reviewed launcher commit pin.

The pin file may contain only ``sha=<40 lowercase hex>``. A branch or tag
ref is refused. The object must be a commit whose id equals that sha, and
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
        else:
            verify_scripts_match_sha(args.repo, args.sha, args.scripts_dir)
    except (RuntimeError, OSError, ValueError) as exc:
        sys.stderr.write(f"refused: {exc}\n")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
