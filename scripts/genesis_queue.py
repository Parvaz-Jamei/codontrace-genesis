"""Resumable queue of the registered heavy runs (JR5 pilot, pilot gate, main run, validation tiers).

Run it through ``resume-genesis-runs.sh``. One instance at a time (flock on
``<home>/queue.lock``); a second start only reports the status. Every stage
writes a DONE marker in ``<home>/state/<stage>.json`` when it ends, so a
restart picks up the first unfinished stage and never re-runs a finished
one. Seeds inside a stage are resumed by the runners themselves (kept seed
files are re-verified against their sha256, a killed seed is re-run on the
same seed).

Stages, in order:
1. ``pilot``: the JR5 realised-w pilot. A pilot already running (launched
   before the queue existed) is adopted: the queue waits for it and never
   starts a second one. A finished pilot output is accepted as is. The queue
   never starts or re-runs a pilot itself.
2. ``pilot_gate``: the gate, from this package checkout (``jr5_pilot_gate.py``),
   after the withheld-fit commitment is checked against its external
   anchor. The already-finished official pilot at d5c1a3a has no
   commitment; that gate is adopted from the record named in the
   868ec96 DEVIATIONS entry and is not recomputed. Pass or fail is
   announced.
3. ``main_run``: only when the gate passed, the worker-invariance self-test
   reported identical outputs, and a confirmatory runner exists in the
   checkout. Otherwise the stage records why it did not start.
4. ``tier0_gates``, ``tier1_benchmark_smoke``, ``tier2_full_suite``: the
   validation tiers registered in REPRODUCIBILITY.md section 8, on
   origin/main (the sha is recorded when the stage starts). The full suite
   waits for the shared suite lock and uses at most 7 workers.

Tier 3 (extended research validation) and Tier 4 (publication campaign)
from REPRODUCIBILITY.md section 8 are not in this queue and must not be
added: their seed lists may overlap the sealed JR5 range 0-149, so they
are banned here.

Nothing here reads or prints an estimand. The status file says what is safe
to show. The readable pilot gate is computed only in the ``pilot_gate``
stage, after the run's withheld-fit commitment is checked.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

import jr5_launch_common as C  # noqa: E402

REPO_URL = "https://github.com/Parvaz-Jamei/codontrace-genesis.git"
PILOT_SHA = "d5c1a3a626549c0a9f131849a26f1e439c78f5e2"
COMMITMENTS_REMOTE = "origin"
# Gate code is this checkout (the package branch), not a pre-commitment sha.
STAGES = ("pilot", "pilot_gate", "main_run", "tier0_gates", "tier1_benchmark_smoke", "tier2_full_suite")
BANNED_STAGES = frozenset(
    {"tier3", "tier4", "tier3_extended", "tier4_publication", "tier3_extended_research", "tier4_publication_campaign"}
)
SUITE_LOCK = Path("/workspace/.pytest-suite.lock")
MAX_WORKERS = 7

STAGE_FA = {
    "pilot": "پایلوت JR5 (seedهای 13201 تا 13240)",
    "pilot_gate": "گیت پایلوت (محاسبه از کد، با قاعدهٔ انقراض پیش از T)",
    "main_run": "اجرای اصلی تأییدی JR5 (بلوک‌به‌بلوک، تا ۷ ورکر)",
    "tier0_gates": "سطح ۰ اعتبارسنجی: compileall و genesis_gates و science_gates روی main",
    "tier1_benchmark_smoke": "سطح ۱: smoke بنچمارک روی main",
    "tier2_full_suite": "سطح ۲: سوئیت کامل pytest روی main (حداکثر ۷ ورکر)",
}


class Queue:
    def __init__(self, home: Path, desktop: Path, python: Path, pilot_out: Path, pilot_live: Path) -> None:
        self.home, self.desktop, self.python = home, desktop, python
        self.pilot_out, self.pilot_live = pilot_out, pilot_live
        self.state = home / "state"
        self.results = desktop / "genesis-results"
        self.live = C.LiveLog(home / "queue-live.log")
        for d in (self.state, self.results):
            d.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------ helpers
    def marker(self, stage: str) -> Path:
        return self.state / f"{stage}.json"

    def done(self, stage: str) -> dict[str, Any] | None:
        m = self.marker(stage)
        return json.loads(m.read_text(encoding="utf-8")) if m.is_file() else None

    def finish(self, stage: str, **info: Any) -> None:
        info.update(stage=stage, finished_at=C.stamp())
        tmp = self.marker(stage).with_suffix(".tmp")
        tmp.write_text(json.dumps(info, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        os.replace(tmp, self.marker(stage))
        self.live.write(f"stage_done stage={stage} outcome={info.get('outcome')}")
        self.write_status()

    def repo(self) -> Path:
        """A clone that survives box resets; rebuilt from origin when missing."""

        repo = self.home / "repo"
        if not (repo / ".git").exists():
            self.live.write(f"clone {REPO_URL}")
            subprocess.run(["git", "clone", "-q", REPO_URL, str(repo)], check=True)
        subprocess.run(["git", "-C", str(repo), "fetch", "-q", "origin"], check=True)
        return repo

    def worktree(self, name: str, sha: str) -> Path:
        path = self.home / "worktrees" / name
        if not (path / ".git").exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            subprocess.run(
                ["git", "-C", str(self.repo()), "worktree", "add", "-q", "--detach", str(path), sha], check=True
            )
        C.check_checkout(path, sha)
        return path

    def env(self, root: Path) -> dict[str, str]:
        return C.runner_env(root, C.build_distshim(root, self.state))

    # ------------------------------------------------------------- stages
    def running_pilot(self) -> list[int]:
        out = subprocess.run(
            ["pgrep", "-f", "codontrace.campaigns.jr5_realised_w_pilot --mode pilot"], capture_output=True, text=True
        ).stdout
        return [int(x) for x in out.split()]

    def stage_pilot(self) -> None:
        """Adopt a running pilot or accept a finished one. The queue never starts or re-runs the pilot.

        A pilot re-run is allowed only once, after an engine defect is shown by
        a failing engine test and the tester approves the diagnosis (PREREG
        section 7). It is started by hand with ``jr5_launch_pilot.py
        --rerun-after-fix <test id> --tester-approved-diagnosis <ref>``, never
        from here. An unfinished pilot that is not running is reported and the
        queue stops, so a person decides.
        """

        while self.running_pilot():
            self.live.write(f"pilot_adopted pids={self.running_pilot()} waiting=yes")
            self.write_status(running="pilot")
            time.sleep(60)
        if not (self.pilot_out / "manifest.json").is_file() or not (self.pilot_out / "populations.csv").is_file():
            self.live.write("FAILED stage=pilot reason=pilot_unfinished_and_not_running queue_stopped=yes")
            self.write_status(running=None, note="پایلوت نیمه‌کاره است و اجرا نمی‌شود؛ صف آن را خودکار اجرا نمی‌کند.")
            raise SystemExit(5)
        self.finish("pilot", outcome="complete", out=str(self.pilot_out), head=PILOT_SHA)

    def stage_gate(self) -> None:
        record = self.state / "pilot-gate.json"
        # The first official pilot has no commitment.json; adopt the recorded
        # gate (868ec96 DEVIATIONS / the existing pilot-gate.json) and do not
        # recompute a different decision.
        cmd = [
            str(self.python),
            str(Path(__file__).resolve().parent / "jr5_pilot_gate.py"),
            "--run",
            str(self.pilot_out),
            "--out",
            str(record),
        ]
        script_root = Path(__file__).resolve().parents[1]
        src = script_root / "src"
        if str(src) not in sys.path:
            sys.path.insert(0, str(src))
        from codontrace.campaigns.jr5_realised_w_pilot import is_precommitment_pilot_run

        if is_precommitment_pilot_run(self.pilot_out) or not (self.pilot_out / "commitment.json").is_file():
            cmd.append("--adopt-recorded")
            existing = self.state / "pilot-gate.json"
            if existing.is_file():
                cmd.extend(["--recorded-gate", str(existing)])
        else:
            anchor = self.state / "commitment.anchor.json"
            sidecar = Path(str(self.pilot_out) + ".anchor.json")
            if sidecar.is_file():
                anchor = sidecar
            if not anchor.is_file():
                self.live.write("FAILED stage=pilot_gate missing_anchor")
                raise SystemExit(2)
            cmd.extend(["--anchor", str(anchor)])
            # The gate compares the digest to jr5/commitments on the canonical
            # remote, read through this pinned checkout's origin.
            cmd.extend(["--commitments-repo", str(script_root), "--commitments-remote", COMMITMENTS_REMOTE])
        r = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            env=self.env(script_root),
            cwd=str(script_root),
        )
        if r.returncode != 0:
            self.live.write(f"FAILED stage=pilot_gate {C.first_error_line_class(r.stderr)}")
            raise SystemExit(r.returncode)
        summary = json.loads(r.stdout)
        outcome = "pass" if summary.get("pilot_passed") is True else "fail"
        excluded = int(summary.get("excluded") or 0)
        extinct = int(summary.get("extinct") or 0)
        cap_exceeded = bool(summary.get("cap_exceeded"))
        self.live.write(
            f"pilot_gate outcome={outcome} excluded={excluded} extinct={extinct} cap_exceeded={cap_exceeded}"
        )
        self.finish(
            "pilot_gate",
            outcome=outcome,
            excluded=excluded,
            extinct=extinct,
            cap_exceeded=cap_exceeded,
            record=str(record),
            code_head=summary.get("code_head"),
            commitment=summary.get("commitment"),
            adopted=summary.get("adopted") is True,
            digest=summary.get("digest"),
        )

    def stage_main(self) -> None:
        gate = self.done("pilot_gate") or {}
        if gate.get("outcome") != "pass":
            self.finish(
                "main_run",
                outcome="not_started",
                reason="the realised-w pilot gate failed; PREREG section 7: no confirmatory seed runs",
            )
            return
        inv = self.home / "invariance" / "invariance.json"
        if not inv.is_file() or not json.loads(inv.read_text(encoding="utf-8")).get("identical"):
            self.finish("main_run", outcome="not_started", reason="worker invariance not verified")
            return
        self.finish(
            "main_run",
            outcome="not_started",
            reason="no confirmatory runner exists in the repository yet; jr5_launch_main.py refuses",
        )

    def stage_tier(self, stage: str, cmds: list[list[str]], *, suite_lock: bool) -> None:
        if stage in BANNED_STAGES or stage.startswith("tier3") or stage.startswith("tier4"):
            raise RuntimeError(f"{stage} is banned from the queue (tier 3 / tier 4 may overlap sealed seeds 0-149)")
        main_sha = C.git(self.repo(), "rev-parse", "origin/main").strip()
        prev = self.marker(stage).with_suffix(".started")
        if prev.is_file():
            main_sha = json.loads(prev.read_text(encoding="utf-8"))["sha"]
        else:
            prev.write_text(json.dumps({"sha": main_sha, "at": C.stamp()}) + "\n", encoding="utf-8")
        root = self.worktree(f"main-{main_sha[:12]}", main_sha)
        log = self.results / f"{stage}.log"
        self.live.write(f"stage_start stage={stage} sha={main_sha}")
        self.write_status(running=stage)
        lock = C.take_lock(SUITE_LOCK, blocking=True) if suite_lock else None
        try:
            codes = []
            with log.open("a", encoding="utf-8") as fh:
                for cmd in cmds:
                    fh.write(f"\n$ {' '.join(cmd)}\n")
                    fh.flush()
                    codes.append(
                        subprocess.run(
                            cmd, cwd=str(root), env=self.env(root), stdout=fh, stderr=subprocess.STDOUT
                        ).returncode
                    )
        finally:
            if lock is not None:
                lock.close()
        outcome = "pass" if all(c == 0 for c in codes) else "fail"
        self.finish(stage, outcome=outcome, exit_codes=codes, sha=main_sha, log=str(log))

    # ------------------------------------------------------------- status
    def write_status(self, running: str | None = None, note: str | None = None) -> None:
        lines = ["وضعیت صف اجراهای سنگین Genesis", f"به‌روزرسانی: {C.stamp()} (به وقت امان، UTC+3)", ""]
        gate_info = self.done("pilot_gate")
        if gate_info and gate_info.get("outcome") == "fail":
            lines += [
                "مهم: گیت پایلوت رد شد. اجرای اصلی شروع نشده و شروع نمی‌شود.",
                "تشخیص موتور در جریان است (کار جداگانه). اجرای دوبارهٔ پایلوت فقط یک بار و فقط بعد از",
                "تأیید تشخیص توسط تستر مجاز است، و آن هم دستی و با پرچم صریح؛ این صف هرگز پایلوت را دوباره اجرا نمی‌کند.",
                "",
            ]
        if note:
            lines += [note, ""]
        for stage in STAGES:
            info = self.done(stage)
            if info:
                state = f"تمام شد ({info.get('outcome')})"
                if info.get("reason"):
                    state += f" — دلیل: {info['reason']}"
            elif stage == running:
                state = "در حال اجرا"
            else:
                state = "در انتظار"
            lines.append(f"- {STAGE_FA[stage]}: {state}")
        lines.append("- اجرای دوبارهٔ پایلوت: خودکار نیست؛ فقط دستی، با --rerun-after-fix و --tester-approved-diagnosis")
        lines += [
            "",
            "سطح ۳ و سطح ۴ اعتبارسنجی (REPRODUCIBILITY.md) وارد این صف نمی‌شوند و اجرایشان ممنوع است،",
            "چون ممکن است با seedهای مهرشده ۰ تا ۱۴۹ هم‌پوشانی داشته باشند.",
            "",
            "از نظر بلایندینگ چه چیزی امن است:",
            "- لاگ زنده (progress-live.log و queue-live.log) فقط شمارنده‌ها، نام invariantها و زمان را دارد و امن است.",
            "- نتیجهٔ گیت پایلوت فقط به صورت قبول/رد و تعداد استثناها اعلام می‌شود و امن است.",
            "- مقادیر w و log_w، فاصله‌های اطمینان، سری‌های census و births و فایل‌های per-seed را نشان نده و باز نکن.",
            "- خروجی کامل گیت در state/pilot-gate.json است و فقط پس از اجازهٔ مالک یا Genesis باز شود.",
            "",
            "اجرای دوباره: روی resume-genesis-runs روی دسکتاپ دابل‌کلیک کن. اگر صف در حال اجرا باشد، نسخهٔ دوم فقط وضعیت را نشان می‌دهد.",
        ]
        (self.results / "STATUS.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
        for name, target in (("progress-live.log", self.pilot_live), ("queue-live.log", self.live.path)):
            link = self.results / name
            if link.is_symlink() or link.exists():
                link.unlink()
            link.symlink_to(target)
        gate = self.done("pilot_gate")
        if gate:
            (self.results / "pilot-gate-summary.txt").write_text(
                f"pilot gate: {gate['outcome']}\nexcluded: {gate['excluded']}\nextinct before T: {gate['extinct']}\n"
                f"cap exceeded: {gate['cap_exceeded']}\ncode head: {gate['code_head']}\n",
                encoding="utf-8",
            )
        blinded = self.home / "pilot-blinded" / "BLINDED_STATUS.md"
        if blinded.is_file():
            shutil.copy2(blinded, self.results / "pilot-BLINDED_STATUS.md")

    def run(self) -> int:
        self.live.write("queue_start")
        self.write_status()
        tiers = {
            "tier0_gates": (
                [
                    [str(self.python), "-m", "compileall", "-q", "src", "tests", "examples", "tools"],
                    [str(self.python), "-m", "pytest", "tests/genesis_gates", "-q", "-p", "no:cacheprovider"],
                    [str(self.python), "-m", "pytest", "tests/science_gates", "-q", "-p", "no:cacheprovider"],
                ],
                False,
            ),
            "tier1_benchmark_smoke": (
                [
                    [
                        str(self.python),
                        "-m",
                        "pytest",
                        "-q",
                        "-p",
                        "no:cacheprovider",
                        "tests/examples/test_collective_joss_evidence_benchmark_smoke.py",
                    ]
                ],
                False,
            ),
            "tier2_full_suite": (
                [
                    [
                        str(self.python),
                        "-m",
                        "pytest",
                        "tests",
                        "-q",
                        "-p",
                        "no:cacheprovider",
                        "-n",
                        str(MAX_WORKERS),
                        "--durations=25",
                    ]
                ],
                True,
            ),
        }
        for stage in STAGES:
            if self.done(stage):
                continue
            if stage == "pilot":
                self.stage_pilot()
            elif stage == "pilot_gate":
                self.stage_gate()
            elif stage == "main_run":
                self.stage_main()
            else:
                cmds, lock = tiers[stage]
                self.stage_tier(stage, cmds, suite_lock=lock)
        self.live.write("queue_done")
        self.write_status()
        return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Resume the Genesis heavy-run queue.")
    p.add_argument("--home", type=Path, default=Path("/workspace/genesis-queue"))
    p.add_argument("--desktop", type=Path, default=Path("/home/box/Desktop"))
    p.add_argument("--python", type=Path, default=Path("/workspace/jr5-venv/bin/python"))
    p.add_argument("--pilot-out", type=Path, default=Path("/workspace/coder-logs/pilot/run"))
    p.add_argument("--pilot-live", type=Path, default=Path("/workspace/coder-logs/pilot/progress.log"))
    p.add_argument("--status-only", action="store_true")
    args = p.parse_args(argv)
    q = Queue(args.home, args.desktop, args.python, args.pilot_out, args.pilot_live)
    try:
        lock = C.take_lock(args.home / "queue.lock", blocking=False)
    except C.LockBusy:
        print("The queue is already running; showing status only.")
        if not (q.results / "STATUS.txt").is_file():
            q.write_status()
        print((q.results / "STATUS.txt").read_text(encoding="utf-8"))
        return 0
    try:
        if args.status_only:
            q.write_status()
            print((q.results / "STATUS.txt").read_text(encoding="utf-8"))
            return 0
        return q.run()
    finally:
        lock.close()


if __name__ == "__main__":
    sys.exit(main())
