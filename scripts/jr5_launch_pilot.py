"""Launch the JR5 realised-w pilot (PREREG section 7) after owner approval.

Wrapper only: the official runner is ``python -m codontrace.campaigns.jr5_realised_w_pilot``
in pilot mode, on the registered pilot block, at the pinned population design.
The live log follows the contract in ``jr5_launch_common`` (no estimand, no
error text, ``since_last_event`` from the runner's own log, stall timeout).

Checks, in order:
1. ``--i-have-owner-approval``, ``--root`` and a full 40-hex ``--sha``.
2. Clean worktree at exactly that commit.
3. The child interpreter imports codontrace from ``<root>/src`` with the
   root's pyproject version (metadata shim rebuilt for that version).
4. Locked plan digest, record digest and the pinned design digest, from the
   repository's own verification code.
5. One run per output directory (``<out>/.launch.lock``) and the launch
   record: a second completed attempt needs ``--rerun-after-fix <engine test
   id>`` and a fresh ``--out``; a third attempt is refused (PREREG section 7:
   one re-run after an engine fix, on the same seeds).
6. After the optional suite lock is taken, checks 2 and 4 are repeated.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

import jr5_launch_common as C  # noqa: E402

PINNED_DESIGN_DIGEST = "jr5_e1_population_design:bd493d5bf37018c08613cfa843c1cc76f2755327266c4c869e558acb87059ae0"
LOCKED_PLAN_DIGEST = "577bd4ac643c02da6ab53976afbdbc216cacce95b5c68ba2a348c24cd226c382"
APPROVAL_FLAG = "--i-have-owner-approval"
MAX_ATTEMPTS = 2

PIN_SCRIPT = r"""
import json, sys
from pathlib import Path
root = Path(sys.argv[1])
from codontrace.campaigns import jr5_realised_w_pilot as P
from codontrace.campaigns.jr5_e1_gate import LOCKED_PREREG_MANIFEST_DIGEST
from codontrace.preregistration.jr5_locked_plan import verify_jr5_record_at_root
manifest, plan = verify_jr5_record_at_root(root, locked_plan_digest=LOCKED_PREREG_MANIFEST_DIGEST)
design = P.PILOT_POPULATION_DESIGN
if design is None:
    raise SystemExit("ConfigurationError: PILOT_POPULATION_DESIGN is None")
pinned, heading = P.verified_pilot_design_digest(root)
if pinned != design.digest():
    raise SystemExit("ConfigurationError: verified design digest is not PILOT_POPULATION_DESIGN")
spec = P.load_realised_w_pilot_spec(root)
print(json.dumps({"plan": plan, "record": manifest.digest, "design": pinned, "host_n": spec.host_n,
                  "horizon": spec.horizon, "seeds": [min(spec.seeds), max(spec.seeds), len(spec.seeds)]}))
"""


def load_pin(root: Path, python: Path, env: dict[str, str]) -> dict[str, Any]:
    result = subprocess.run(
        [str(python), "-c", PIN_SCRIPT, str(root)], capture_output=True, text=True, env=env, cwd=str(root)
    )
    if result.returncode != 0:
        raise RuntimeError(f"digest check failed ({C.first_error_line_class(result.stderr)})")
    pin: dict[str, Any] = json.loads(result.stdout)
    if pin["plan"] != LOCKED_PLAN_DIGEST:
        raise RuntimeError(f"plan digest {pin['plan']} is not the locked {LOCKED_PLAN_DIGEST}")
    if pin["design"] != PINNED_DESIGN_DIGEST:
        raise RuntimeError(f"design digest {pin['design']} is not the pinned {PINNED_DESIGN_DIGEST}")
    return pin


def launch_record(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise RuntimeError(f"{path} is not a list of launches")
    return data


def check_attempt(
    record: list[dict[str, Any]], out: Path, rerun_after_fix: str | None, tester_approval: str | None = None
) -> int:
    """The attempt number for this launch, or raise.

    Resuming the same output directory is the same attempt. A new output
    directory is a new attempt: the second needs ``--rerun-after-fix``, a
    third is refused.
    """

    for item in record:
        if item.get("out") == str(out):
            return int(item["attempt"])
    local_attempts = len({item["out"] for item in record})
    attempts = local_attempts
    # The first official run was launched outside this record. Count it from
    # the pinned checkout (and JR5_LAUNCH_ROOT if set) so an empty state dir
    # or a missing environment variable cannot reset the one-rerun rule.
    scripts_dir = Path(__file__).resolve().parent
    src = scripts_dir.parent / "src"
    if str(src) not in sys.path:
        sys.path.insert(0, str(src))
    from codontrace.campaigns.jr5_realised_w_pilot import (
        OFFICIAL_PILOT_BLOCK,
        official_pilot_run_count,
        require_official_pilot_attempt,
    )
    from codontrace.errors import ConfigurationError

    root = Path(os.environ["JR5_LAUNCH_ROOT"]) if os.environ.get("JR5_LAUNCH_ROOT") else None
    attempts = max(attempts, official_pilot_run_count(root))
    if attempts >= MAX_ATTEMPTS:
        raise RuntimeError("the official realised-w pilot has already been run twice; a third run is refused.")
    if attempts >= 1:
        official = list(range(OFFICIAL_PILOT_BLOCK[0], OFFICIAL_PILOT_BLOCK[1] + 1))
        try:
            require_official_pilot_attempt(
                root, official, rerun_after_fix=rerun_after_fix, tester_approval=tester_approval
            )
        except ConfigurationError as exc:
            raise RuntimeError(str(exc)) from exc
    return attempts + 1


def recheck_after_lock(root: Path, sha: str, python: Path, env: dict[str, str]) -> str:
    """HEAD and the pinned digests must still match after waiting for a lock."""

    head = C.check_checkout(root, sha)
    load_pin(root, python, env)
    return head


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else None)
    p.add_argument(APPROVAL_FLAG, action="store_true", dest="owner_approval")
    p.add_argument("--root", type=Path, required=True, help="clean worktree")
    p.add_argument("--sha", required=True, help="full 40-hex commit the worktree must be at")
    p.add_argument("--out", type=Path, required=True, help="runner output directory (outside the repo)")
    p.add_argument("--progress", type=Path, required=True, help="live status log")
    p.add_argument("--state", type=Path, required=True, help="launcher state dir (launch record, shim)")
    p.add_argument("--python", type=Path, default=Path(sys.executable))
    p.add_argument("--suite-lock", type=Path, default=None, help="optional shared lock to wait for and hold")
    p.add_argument("--heartbeat-seconds", type=float, default=60.0)
    p.add_argument("--stall-seconds", type=float, default=1800.0)
    p.add_argument("--rerun-after-fix", default=None, help="engine test id that showed the defect")
    p.add_argument(
        "--tester-approved-diagnosis",
        default=None,
        help="reference to the tester's approval of the engine diagnosis (required for a re-run)",
    )
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if not args.owner_approval:
        sys.stderr.write(f"refused: {APPROVAL_FLAG} is required; no pilot seed will be started.\n")
        return 2
    root, out, state = args.root.resolve(), args.out.resolve(), args.state.resolve()
    live = C.LiveLog(args.progress.resolve())
    private = C.PrivateLog(out.parent / f"{out.name}-private-failures.log")
    try:
        head = C.check_checkout(root, args.sha)
        shim = C.build_distshim(root, state)
        env = C.runner_env(root, shim)
        prov = C.check_provenance(root, args.python, env)
        pin = load_pin(root, args.python, env)
        out_lock = C.take_lock(out.parent / f".{out.name}.launch.lock", blocking=False)
        record_path = state / "pilot-launches.json"
        os.environ["JR5_LAUNCH_ROOT"] = str(root)
        attempt = check_attempt(launch_record(record_path), out, args.rerun_after_fix, args.tester_approved_diagnosis)
    except Exception as exc:  # refuse with a live-safe reason
        sys.stderr.write(f"refused: {exc}\n")
        return 2
    live.write(
        f"start head={head} plan={pin['plan']} record={pin['record']} design={pin['design']} "
        f"seeds={pin['seeds'][0]}-{pin['seeds'][1]} n_seeds={pin['seeds'][2]} host_n={pin['host_n']} "
        f"horizon={pin['horizon']} attempt={attempt} import={prov['file']} version={prov['version']} workers=1"
    )
    suite = None
    if args.suite_lock is not None:
        live.write(f"lock_wait lock={args.suite_lock}")
        suite = C.take_lock(args.suite_lock, blocking=True)
        live.write("lock_held")
        try:  # the tree or HEAD may have moved during the wait
            head = recheck_after_lock(root, args.sha, args.python, env)
        except Exception as exc:
            live.write(f"FAILED reason=recheck_after_lock {C.sanitize_failure(type(exc).__name__)}")
            private.write(f"recheck after lock: {exc}")
            return 2
        live.write(f"recheck clean=yes head={head}")
    record = launch_record(record_path)
    if not any(item.get("out") == str(out) for item in record):
        record.append(
            {
                "attempt": attempt,
                "out": str(out),
                "head": head,
                "at": C.stamp(),
                "rerun_after_fix": args.rerun_after_fix,
                "tester_approved_diagnosis": args.tester_approved_diagnosis,
            }
        )
        state.mkdir(parents=True, exist_ok=True)
        record_path.write_text(json.dumps(record, indent=1) + "\n", encoding="utf-8")
    anchor = state / "commitment.anchor.json"
    cmd = [
        str(args.python),
        "-m",
        "codontrace.campaigns.jr5_realised_w_pilot",
        "--mode",
        "pilot",
        "--root",
        str(root),
        "--out",
        str(out),
        "--anchor",
        str(anchor),
    ]
    if args.rerun_after_fix:
        cmd.extend(["--rerun-after-fix", args.rerun_after_fix])
    if args.tester_approved_diagnosis:
        cmd.extend(["--tester-approved-diagnosis", args.tester_approved_diagnosis])
    cmd.extend(
        [
            "--commitments-repo",
            str(root),
            "--commitments-remote",
            "origin",
            "--pinned-code-sha",
            head,
        ]
    )
    guard = C.SignalGuard(live)
    guard.install()
    proc = C.start_child(cmd, cwd=root, env=env, stdio_dir=out.parent / f"{out.name}-stdio")
    guard.children.append(proc)
    live.write(f"launch pid={proc.pid}")
    st = C.WatchState(total=int(pin["seeds"][2]), started=time.monotonic())
    try:
        code = C.watch(
            out / "progress.log",
            proc,
            st,
            live,
            private,
            heartbeat_seconds=args.heartbeat_seconds,
            stall_seconds=args.stall_seconds,
        )
        if code not in (0, 3) and proc.returncode not in (None, 0):
            live.write(f"runner_error {C.first_error_class(out.parent / f'{out.name}-stdio' / 'runner-stderr.log')}")
    finally:
        C.stop_child(proc)
        if suite is not None:
            suite.close()
            live.write("lock_released")
        out_lock.close()
    live.write(f"exit code={code}")
    return code


if __name__ == "__main__":
    sys.exit(main())
