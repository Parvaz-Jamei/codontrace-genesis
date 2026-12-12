"""Launch the JR5 main (confirmatory) run block by block, with N workers and a push per block.

Wrapper only. It never computes, reads or prints an estimand. It starts only
when every one of these holds:
- ``--i-have-owner-approval`` and ``--genesis-announced`` are both given;
- the checkout is clean at the full ``--sha`` and the child interpreter
  imports codontrace from ``<root>/src`` at the root's version;
- the realised-w pilot result is verified and passed: schema, canonical
  digest, locked plan digest, pinned design digest, the full pilot block,
  ``pilot_passed`` true (PREREG section 7: no confirmatory seed runs until
  the pilot passes);
- the confirmatory runner module exists in the checkout;
- every block's seeds lie in the confirmatory (13001-13060) or E1
  calibration (13101-13180) blocks and in no sealed range.

Parallel runs: each seed runs in its own child process with its own output
directory. The engine draws every random number from ``RNGManager(seed)``
forks, so a seed's output does not depend on which other seeds run, in what
order, or how many at once. ``--self-test-invariance`` checks this on
unregistered smoke seeds (>= 20000): one worker, four workers and one
process holding all seeds must give byte-identical per-seed files.

Resume: a seed with a COMPLETE marker whose file hashes still match is never
re-run; a block whose outputs were pushed has a PUSHED marker. A killed seed
is re-run on the same seed (PREREG section 5), never replaced.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import threading
import time
from concurrent.futures import FIRST_EXCEPTION, ThreadPoolExecutor, wait
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

import jr5_launch_common as C  # noqa: E402

DEFAULT_WORKERS = 7
PILOT_RUNNER = "codontrace.campaigns.jr5_realised_w_pilot"
PINNED_DESIGN_DIGEST = "jr5_e1_population_design:bd493d5bf37018c08613cfa843c1cc76f2755327266c4c869e558acb87059ae0"
LOCKED_PLAN_DIGEST = "577bd4ac643c02da6ab53976afbdbc216cacce95b5c68ba2a348c24cd226c382"
PILOT_BLOCK = (13201, 13240)
ALLOWED_BLOCKS = ((13001, 13060), (13101, 13180))
INVARIANCE_SEEDS = (20001, 20002, 20003, 20004)

COMMITMENTS_REMOTE = "origin"
PILOT_CHECK_SCRIPT = r"""
import hashlib, json, sys
from pathlib import Path
from codontrace.campaigns.jr5_realised_w_pilot import (
    FIT_IMPLEMENTATION_SHA256,
    PRECOMMITMENT_GATE_DIGEST,
    verify_gate_result,
)
from codontrace.genesis.canonical import canonical_digest
root, path = Path(sys.argv[1]), Path(sys.argv[2])
r = json.loads(path.read_text(encoding="utf-8"))
body = {k: v for k, v in r.items() if k != "digest"}
fit = root / "tests" / "_jr5_e1_fit.py"
fit_sha = "sha256:" + hashlib.sha256(fit.read_bytes()).hexdigest() if fit.is_file() else ""
adopted = r.get("adopted") is True or r.get("schema") == "jr5_realised_w_pilot_precommitment_gate"
run_dir = Path(sys.argv[7]) if len(sys.argv) > 7 and sys.argv[7] else path.parent
anchor = Path(sys.argv[8]) if len(sys.argv) > 8 and sys.argv[8] else None
c_repo = sys.argv[9] if len(sys.argv) > 9 and sys.argv[9] else None
c_remote = sys.argv[10] if len(sys.argv) > 10 and sys.argv[10] else None
ok = {
    "schema": r.get("schema") in ("jr5_realised_w_pilot_result_v1", "jr5_realised_w_pilot_precommitment_gate"),
    "digest": (
        (not adopted and r.get("digest") == canonical_digest(body, prefix="jr5_realised_w_pilot_result"))
        or (adopted and r.get("digest") == PRECOMMITMENT_GATE_DIGEST)
    ),
    "plan": adopted or r.get("prereg_plan_digest") == sys.argv[3],
    "design": adopted or r.get("design_digest") == sys.argv[4],
    "block": adopted or sorted(r.get("cell", {}).get("seeds", [])) == list(range(int(sys.argv[5]), int(sys.argv[6]) + 1)),
    "not_confirmatory": adopted or (r.get("confirmatory") is False and r.get("enters_claims") is False),
    "commitment_or_adopted": adopted or isinstance(r.get("commitment"), str),
    "analysis_script": adopted or r.get("fit_sha256") == FIT_IMPLEMENTATION_SHA256 or r.get("fit_sha256") == fit_sha,
    "artefacts": True,
}
if not adopted:
    if anchor is None:
        raise SystemExit("an external commitment anchor is required to use the pilot result")
    verify_gate_result(
        run_dir,
        anchor=anchor,
        result_path=path,
        commitments_repo=c_repo,
        commitments_remote=c_remote,
    )
    ok["artefacts"] = True
passed = False if adopted else (r.get("pilot_passed") is True and r.get("cell", {}).get("passed") is True)
print(json.dumps({"checks": ok, "passed": passed, "adopted": adopted}))
"""


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def file_hashes(directory: Path) -> dict[str, str]:
    return {
        str(p.relative_to(directory)): sha256_file(p)
        for p in sorted(directory.rglob("*"))
        if p.is_file() and p.name != "COMPLETE"
    }


def verify_pilot_result(
    root: Path,
    python: Path,
    env: dict[str, str],
    result: Path,
    *,
    run_dir: Path | None = None,
    anchor: Path | None = None,
    commitments_repo: Path | None = None,
    commitments_remote: str | None = None,
) -> None:
    """Raise unless the pilot result is intact, from this protocol, and passed.

    A non-adopted result is re-checked against the run manifest, the
    withheld-fit commitment and the external anchor. Anything missing is a
    failure.
    """

    if not result.is_file():
        raise RuntimeError(f"no pilot result at {result}; no confirmatory seed runs before the pilot passes.")
    r = subprocess.run(
        [
            str(python),
            "-c",
            PILOT_CHECK_SCRIPT,
            str(root),
            str(result),
            LOCKED_PLAN_DIGEST,
            PINNED_DESIGN_DIGEST,
            str(PILOT_BLOCK[0]),
            str(PILOT_BLOCK[1]),
            str(run_dir.resolve()) if run_dir is not None else "",
            str(anchor.resolve()) if anchor is not None else "",
            str(commitments_repo.resolve()) if commitments_repo is not None else "",
            commitments_remote or "",
        ],
        capture_output=True,
        text=True,
        env=env,
        cwd=str(root),
    )
    if r.returncode != 0:
        raise RuntimeError(f"pilot result check failed ({C.first_error_line_class(r.stderr)})")
    data = json.loads(r.stdout)
    bad = [k for k, v in data["checks"].items() if not v]
    if bad:
        raise RuntimeError(f"pilot result refused: {','.join(bad)}")
    if data.get("adopted"):
        raise RuntimeError(
            "the recorded precommitment pilot gate is a fail; the main run does not start (PREREG section 7)."
        )
    if not data["passed"]:
        raise RuntimeError("the realised-w pilot did not pass; the main run does not start (PREREG section 7).")


def check_block_seeds(seeds: list[int], sealed: list[tuple[int, int]]) -> None:
    for s in seeds:
        if isinstance(s, bool) or not isinstance(s, int):
            raise RuntimeError(f"seed {s!r} is not an integer")
        if not any(a <= s <= b for a, b in ALLOWED_BLOCKS):
            raise RuntimeError(f"seed {s} is outside the confirmatory and E1 calibration blocks")
        if 0 <= s <= 149:
            raise RuntimeError(f"seed {s} lies in the sealed JR5 range 0-149")
        if any(a <= s <= b for a, b in sealed):
            raise RuntimeError(f"seed {s} lies in a sealed range")
    if len(set(seeds)) != len(seeds):
        raise RuntimeError("block seeds repeat")


def load_plan(path: Path) -> list[dict[str, Any]]:
    """Blocks: [{"name": str, "seeds": [first, last], "args": [str, ...]}] in run order."""

    plan = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(plan, list) or not plan:
        raise RuntimeError("the block plan must be a non-empty list")
    names = [b.get("name") for b in plan]
    if len(set(names)) != len(names) or not all(isinstance(n, str) and n.isidentifier() for n in names):
        raise RuntimeError("block names must be unique identifiers")
    return plan


class Scheduler:
    """Runs seeds of one block on up to ``workers`` child processes, one seed per process."""

    def __init__(
        self,
        *,
        root: Path,
        python: Path,
        env: dict[str, str],
        runner: str,
        live: C.LiveLog,
        private: C.PrivateLog,
        guard: C.SignalGuard | None,
        workers: int,
        stall_seconds: float,
    ) -> None:
        self.root, self.python, self.env, self.runner = root, python, env, runner
        self.live, self.private, self.guard = live, private, guard
        self.workers, self.stall_seconds = workers, stall_seconds
        self.lock = threading.Lock()
        self.done = 0
        self.failed = threading.Event()

    def seed_cmd(self, seed: int, out: Path, extra: list[str]) -> list[str]:
        return [
            str(self.python),
            "-m",
            self.runner,
            "--root",
            str(self.root),
            "--out",
            str(out),
            "--seeds",
            str(seed),
            *extra,
        ]

    def run_seed(self, seed: int, out: Path, extra: list[str], total: int, started: float) -> None:
        marker = out / "COMPLETE"
        if marker.is_file():
            recorded = json.loads(marker.read_text(encoding="utf-8"))
            if recorded.get("files") == file_hashes(out):
                with self.lock:
                    self.done += 1
                self.live.write(f"seed_kept seed={seed} done={self.done}/{total}")
                return
            marker.rename(out / f"COMPLETE.stale-{int(time.time())}")
        if self.failed.is_set():
            return
        proc = C.start_child(
            self.seed_cmd(seed, out, extra), cwd=self.root, env=self.env, stdio_dir=out.parent / f"{out.name}-stdio"
        )
        if self.guard is not None:
            self.guard.children.append(proc)
        self.live.write(f"seed_start seed={seed} pid={proc.pid}")
        st = C.WatchState(total=1, started=time.monotonic())
        quiet = C.LiveLog(out.parent / f"{out.name}-stdio" / "seed-live.log")
        code = C.watch(
            out / "progress.log",
            proc,
            st,
            quiet,
            self.private,
            heartbeat_seconds=float("inf"),
            stall_seconds=self.stall_seconds,
        )
        if code != 0:
            self.failed.set()
            reason = quiet.path.read_text(encoding="utf-8").strip().splitlines()[-1].split("reason=")[-1]
            self.live.write(f"FAILED seed={seed} reason={reason.split()[0] if reason else 'unknown'} exit={code}")
            raise RuntimeError(f"seed {seed} failed")
        marker.write_text(
            json.dumps({"seed": seed, "files": file_hashes(out), "at": C.stamp()}) + "\n", encoding="utf-8"
        )
        with self.lock:
            self.done += 1
            done = self.done
        self.live.write(
            f"seed_end seed={seed} done={done}/{total} elapsed={C.format_duration(time.monotonic() - started)}"
        )

    def run_block(self, seeds: list[int], out: Path, extra: list[str]) -> None:
        self.done = 0
        started = time.monotonic()
        with ThreadPoolExecutor(max_workers=self.workers) as pool:
            futures = [pool.submit(self.run_seed, s, out / f"seed-{s}", extra, len(seeds), started) for s in seeds]
            finished, _ = wait(futures, return_when=FIRST_EXCEPTION)
            for f in finished:
                if f.exception() is not None:
                    self.failed.set()
                    for g in futures:
                        g.cancel()
                    raise RuntimeError(str(f.exception()))
            for f in futures:
                f.result()


def push_block(results: Path, branch: str, block_dir: Path, name: str, live: C.LiveLog) -> str:
    """Copy one finished block into the results worktree, commit and push fast-forward only."""

    dest = results / "runs" / "jr5-main-run" / name
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(block_dir, dest, ignore=shutil.ignore_patterns("*-stdio", "*.partial", "*.killed-*"))
    C.git(results, "add", "-A", str(dest))
    status = C.git(results, "status", "--porcelain", "--", str(dest))
    if status.strip():
        subprocess.run(
            [
                "git",
                "-C",
                str(results),
                "-c",
                "user.name=parvaz-jamie",
                "-c",
                "user.email=parvaz.jamie@gmail.com",
                "commit",
                "-q",
                "-m",
                f"JR5 main run: block {name} outputs",
            ],
            check=True,
        )
    subprocess.run(["git", "-C", str(results), "push", "-q", "origin", f"HEAD:refs/heads/{branch}"], check=True)
    sha = C.git(results, "rev-parse", "HEAD").strip()
    live.write(f"block_pushed block={name} branch={branch} sha={sha}")
    return sha


def run_invariance_self_test(root: Path, python: Path, env: dict[str, str], work: Path, live: C.LiveLog) -> bool:
    """Serial vs parallel vs one-process smoke runs on unregistered seeds give identical per-seed files.

    Smoke mode is blind: files are compared by sha256 only, never opened.
    """

    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    design = work / "design.json"
    subprocess.run(
        [
            str(python),
            "-c",
            "import json,sys; from codontrace.campaigns import jr5_realised_w_pilot as P; "
            "d=P.PILOT_POPULATION_DESIGN; assert d is not None; "
            "open(sys.argv[1],'w').write(json.dumps(d.to_record()))",
            str(design),
        ],
        check=True,
        env=env,
        cwd=str(root),
    )
    extra = ["--mode", "smoke", "--host-n", "20", "--horizon", "3", "--design-json", str(design)]
    private = C.PrivateLog(work / "private-failures.log")
    hashes: dict[str, dict[int, str]] = {}
    for label, workers in (("workers_1", 1), ("workers_4", 4)):
        sched = Scheduler(
            root=root,
            python=python,
            env=env,
            runner=PILOT_RUNNER,
            live=live,
            private=private,
            guard=None,
            workers=workers,
            stall_seconds=600,
        )
        sched.run_block(list(INVARIANCE_SEEDS), work / label, extra)
        hashes[label] = {
            s: sha256_file(work / label / f"seed-{s}" / "seeds" / f"seed-{s}.jsonl") for s in INVARIANCE_SEEDS
        }
    one = work / "one_process"
    seeds_arg = ",".join(str(s) for s in INVARIANCE_SEEDS)
    r = subprocess.run(
        [str(python), "-m", PILOT_RUNNER, "--root", str(root), "--out", str(one), "--seeds", seeds_arg, *extra],
        env=env,
        cwd=str(root),
        capture_output=True,
        text=True,
    )
    if r.returncode != 0:
        live.write(f"invariance FAILED reason=one_process {C.first_error_line_class(r.stderr)}")
        return False
    hashes["one_process"] = {s: sha256_file(one / "seeds" / f"seed-{s}.jsonl") for s in INVARIANCE_SEEDS}
    same = hashes["workers_1"] == hashes["workers_4"] == hashes["one_process"]
    report = {
        "seeds": list(INVARIANCE_SEEDS),
        "sha256": {k: {str(s): h for s, h in v.items()} for k, v in hashes.items()},
        "identical": same,
        "head": C.git(root, "rev-parse", "HEAD").strip(),
        "at": C.stamp(),
    }
    (work / "invariance.json").write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    live.write(f"invariance identical={'yes' if same else 'no'} seeds={seeds_arg} report={work / 'invariance.json'}")
    return same


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="JR5 main-run launcher (block by block, N workers, push per block).")
    p.add_argument("--i-have-owner-approval", action="store_true", dest="owner_approval")
    p.add_argument(
        "--genesis-announced",
        action="store_true",
        dest="announced",
        help="the coordinator announced the main run after the pilot review",
    )
    p.add_argument("--root", type=Path, required=True)
    p.add_argument("--sha", required=True, help="full 40-hex commit")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--progress", type=Path, required=True)
    p.add_argument("--state", type=Path, required=True)
    p.add_argument("--python", type=Path, default=Path(sys.executable))
    p.add_argument("--workers", type=int, default=DEFAULT_WORKERS)
    p.add_argument("--pilot-result", type=Path, help="verified realised-w pilot result.json")
    p.add_argument("--pilot-run", type=Path, help="pilot output directory (manifest, commitment, result)")
    p.add_argument("--pilot-anchor", type=Path, help="external commitment anchor for the pilot result")
    p.add_argument("--runner-module", default=None, help="confirmatory runner (python -m ...)")
    p.add_argument("--plan", type=Path, help="block plan JSON")
    p.add_argument("--results-worktree", type=Path, help="worktree on the results branch")
    p.add_argument("--results-branch", default="jr5/main-run-results")
    p.add_argument("--heartbeat-seconds", type=float, default=60.0)
    p.add_argument("--stall-seconds", type=float, default=1800.0)
    p.add_argument(
        "--self-test-invariance",
        action="store_true",
        help="only the worker-invariance check on unregistered smoke seeds; runs no registered seed",
    )
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    root, out, state = args.root.resolve(), args.out.resolve(), args.state.resolve()
    live = C.LiveLog(args.progress.resolve())
    if args.workers < 1 or args.workers > DEFAULT_WORKERS:
        sys.stderr.write(f"refused: --workers must be 1-{DEFAULT_WORKERS}\n")
        return 2
    try:
        head = C.check_checkout(root, args.sha)
        env = C.runner_env(root, C.build_distshim(root, state))
        prov = C.check_provenance(root, args.python, env)
    except Exception as exc:
        sys.stderr.write(f"refused: {exc}\n")
        return 2
    if args.self_test_invariance:
        if args.owner_approval or args.announced:
            sys.stderr.write("refused: the self-test never takes the approval or announcement flags\n")
            return 2
        live.write(f"invariance_start head={head} import={prov['file']}")
        return 0 if run_invariance_self_test(root, args.python, env, out, live) else 1
    if not (args.owner_approval and args.announced):
        sys.stderr.write("refused: --i-have-owner-approval and --genesis-announced are both required\n")
        return 2
    try:
        if args.pilot_result is None or args.plan is None or args.runner_module is None:
            raise RuntimeError("--pilot-result, --plan and --runner-module are required")
        verify_pilot_result(
            root,
            args.python,
            env,
            args.pilot_result.resolve(),
            run_dir=(args.pilot_run or args.pilot_result.parent).resolve(),
            anchor=args.pilot_anchor.resolve() if args.pilot_anchor is not None else None,
            commitments_repo=root,
            commitments_remote=COMMITMENTS_REMOTE,
        )
        found = subprocess.run(
            [
                str(args.python),
                "-c",
                "import importlib.util,sys; sys.exit(0 if importlib.util.find_spec(sys.argv[1]) else 1)",
                args.runner_module,
            ],
            env=env,
            cwd=str(root),
        )
        if found.returncode != 0 or args.runner_module == PILOT_RUNNER:
            raise RuntimeError(f"no confirmatory runner {args.runner_module!r} in this checkout")
        plan = load_plan(args.plan)
        sealed_raw = subprocess.run(
            [
                str(args.python),
                "-c",
                "import json; from codontrace.campaigns import jr5_realised_w_pilot as P; "
                "print(json.dumps([list(x) for x in P.load_realised_w_pilot_spec().sealed_ranges]))",
            ],
            env=env,
            cwd=str(root),
            capture_output=True,
            text=True,
            check=True,
        ).stdout
        sealed = [(int(a), int(b)) for a, b in json.loads(sealed_raw)]
        for block in plan:
            first, last = block["seeds"]
            check_block_seeds(list(range(int(first), int(last) + 1)), sealed)
        out_lock = C.take_lock(out.parent / f".{out.name}.launch.lock", blocking=False)
        if args.results_worktree is None:
            raise RuntimeError("--results-worktree is required (each block is pushed when it ends)")
    except Exception as exc:
        sys.stderr.write(f"refused: {exc}\n")
        return 2
    total = sum(int(b["seeds"][1]) - int(b["seeds"][0]) + 1 for b in plan)
    live.write(
        f"start head={head} workers={args.workers} blocks={len(plan)} seeds={total} "
        f"runner={args.runner_module} import={prov['file']}"
    )
    guard = C.SignalGuard(live)
    guard.install()
    private = C.PrivateLog(out / "private-failures.log")
    stop_heartbeat = threading.Event()

    def heartbeat() -> None:
        while not stop_heartbeat.wait(args.heartbeat_seconds):
            live.write("heartbeat")

    threading.Thread(target=heartbeat, daemon=True).start()
    try:
        for block in plan:
            name = block["name"]
            block_dir = out / name
            if (block_dir / "PUSHED").is_file():
                live.write(f"block_kept block={name}")
                continue
            seeds = list(range(int(block["seeds"][0]), int(block["seeds"][1]) + 1))
            live.write(f"block_start block={name} seeds={seeds[0]}-{seeds[-1]}")
            sched = Scheduler(
                root=root,
                python=args.python,
                env=env,
                runner=args.runner_module,
                live=live,
                private=private,
                guard=guard,
                workers=args.workers,
                stall_seconds=args.stall_seconds,
            )
            try:
                sched.run_block(seeds, block_dir, [str(x) for x in block.get("args", [])])
            except RuntimeError:
                live.write(f"FAILED block={name}")
                return 1
            try:
                sha = push_block(args.results_worktree.resolve(), args.results_branch, block_dir, name, live)
            except subprocess.CalledProcessError:
                live.write(f"FAILED reason=push block={name}")
                return 4
            (block_dir / "PUSHED").write_text(sha + "\n", encoding="utf-8")
        live.write("done")
        return 0
    finally:
        stop_heartbeat.set()
        out_lock.close()


if __name__ == "__main__":
    sys.exit(main())
