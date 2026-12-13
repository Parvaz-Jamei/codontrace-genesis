"""One command for the JR5 v2 runs: realised-w pilot, horizon pilot, E1, main (PREREG_V2 section 8 item 5).

Run from a clean checkout of a reviewed commit on main that contains the v2
lock commit:

    python scripts/jr5_v2_chain.py --lock-anchor-commit <40-hex anchor commit>

The anchor commit is the one ``scripts/jr5_record_commitment.py`` printed when
the coordinator anchored the v2 record (block 14000-14999, attempt ``V2_LOCK_ATTEMPT``, digest
``prereg_v2_record:<record digest>``). This script never writes that anchor.

Refused before any stage: a checkout HEAD that ``origin/main`` does not
contain, an origin that is not the canonical repository, a dirty tracked
tree, a missing or non-matching lock anchor, an unlocked record, or a second
instance (flock on ``<home>/chain.lock``). There is no seed option: each stage
runs its registered v2 block. Re-running the same command resumes; a realised-w
run whose commitment is already anchored is not run again, only its gate is computed.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DEFAULT_HOME = Path.home() / "jr5-v2-chain"
DEFAULT_RESULTS = Path.home() / "Desktop" / "genesis-results" / "jr5-v2"
DEFAULT_LOG_DIR = Path("/workspace/coder-logs/jr5-v2-chain")


def _git(*args: str) -> str:
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True, check=True).stdout.strip()


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else None)
    p.add_argument("--lock-anchor-commit", required=True, help="the commit that added the v2 lock anchor")
    p.add_argument("--commitments-remote", default="origin")
    p.add_argument("--home", type=Path, default=DEFAULT_HOME)
    p.add_argument("--results", type=Path, default=DEFAULT_RESULTS)
    p.add_argument("--log-dir", type=Path, default=DEFAULT_LOG_DIR)
    p.add_argument("--workers", type=int, default=7)
    args = p.parse_args(argv)
    src = str(ROOT / "src")
    if src not in sys.path:
        sys.path.insert(0, src)
    sys.path.insert(0, str(HERE))
    from jr5_launchers_pin import verify_reviewed

    from codontrace.campaigns.jr5_v2_chain import ChainContext, default_stages, lock_checker, run_chain
    from codontrace.errors import ConfigurationError

    try:
        import fcntl
    except ImportError:
        sys.stderr.write("refused: the run chain needs POSIX file locks (Linux or macOS).\n")
        return 2
    args.home.mkdir(parents=True, exist_ok=True)
    lock_fh = (args.home / "chain.lock").open("a")
    try:
        fcntl.flock(lock_fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        sys.stderr.write("refused: another JR5 v2 chain is running on this home.\n")
        return 2
    try:
        head = _git("rev-parse", "--verify", "HEAD^{commit}")
        if _git("status", "--porcelain", "--untracked-files=normal"):
            raise ConfigurationError("the checkout has uncommitted or untracked files.")
        _git("fetch", "--quiet", "origin", "main")
        verify_reviewed(ROOT, head, reviewed_ref="FETCH_HEAD")
        ctx = ChainContext(
            root=ROOT,
            home=args.home,
            results=args.results,
            log_path=args.log_dir / "progress.log",
            workers=args.workers,
            lock_check=lock_checker(
                ROOT, commitments_repo=ROOT, remote=args.commitments_remote, recorded_tip=args.lock_anchor_commit
            ),
            extra={
                "commitments_repo": ROOT,
                "commitments_remote": args.commitments_remote,
                "pinned_code_sha": head,
                "lock_anchor_commit": args.lock_anchor_commit,
            },
        )
        ctx.log("chain_start", head=head, home=str(args.home), results=str(args.results))
        summary = run_chain(ctx, default_stages())
    except (ConfigurationError, RuntimeError, OSError, subprocess.CalledProcessError) as exc:
        sys.stderr.write(f"refused: {exc}\n")
        return 2
    finally:
        fcntl.flock(lock_fh, fcntl.LOCK_UN)
        lock_fh.close()
    sys.stdout.write(json.dumps(summary, sort_keys=True) + "\n")
    return 0 if summary["complete"] else 3


if __name__ == "__main__":
    sys.exit(main())
