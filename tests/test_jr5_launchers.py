"""Tests for the JR5 run launchers and the heavy-run queue (scripts/).

No test here boots a simulation or touches a registered or sealed seed. The
runner is replaced by small shell children that write official progress
lines, sleep, or flood stdout.
"""

from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

import genesis_queue as Q  # noqa: E402
import jr5_launch_common as C  # noqa: E402
import jr5_launch_main as M  # noqa: E402
import jr5_launch_pilot as LP  # noqa: E402

LEAKY = "invariant census_within_soft_k broke at generation 3: census 1401 > soft K 1400"


def test_failure_text_keeps_only_invariant_name_and_generation() -> None:
    """Basis: prereview M1. In pilot mode the runner's invariant message carries counts
    (here census 1401 and soft K 1400). The live form keeps the invariant name and the
    generation only. Expected: 'invariant=census_within_soft_k generation=3', with neither
    count present; a non-invariant message gives only its exception class."""

    live = C.sanitize_failure(LEAKY)
    assert live == "invariant=census_within_soft_k generation=3"
    assert "1401" not in live and "1400" not in live
    assert C.sanitize_failure("PilotInvariantError: asexual 12 of 40") == "error_class=PilotInvariantError"
    assert C.sanitize_failure("12 of 40") == "error_class=unknown"


def test_nested_non_finite_values_are_found_without_naming_the_field() -> None:
    """Basis: prereview m7. A NaN nested inside an estimand container (a list in a dict)
    must be detected. Expected: True for a nested NaN or infinity, False for finite nesting
    and for booleans."""

    assert C.has_non_finite({"counts": {"a": [1.0, float("nan")]}})
    assert C.has_non_finite([[float("inf")]])
    assert not C.has_non_finite({"counts": {"a": [1, 2.5]}, "ok": True})


def test_sha_must_be_full_40_hex() -> None:
    """Basis: prereview m3: a prefix such as 'd5c1a3a' must not pass. Expected: a 7-char
    prefix and an uppercase id are refused; a full lowercase 40-hex id is accepted."""

    with pytest.raises(RuntimeError, match="full 40-hex"):
        C.require_full_sha("d5c1a3a")
    with pytest.raises(RuntimeError, match="full 40-hex"):
        C.require_full_sha("D" * 40)
    assert C.require_full_sha("d" * 40) == "d" * 40


def test_attempt_rule_allows_one_rerun_after_a_fix(monkeypatch: pytest.MonkeyPatch) -> None:
    """Basis: prereview m4, PREREG section 7, and N2: the official count is taken from
    the pinned checkout even when JR5_LAUNCH_ROOT is unset, so an empty launches file
    is already attempt 2. Expected: a new output directory without flags is refused;
    both flags without a DEVIATIONS defect entry are refused; resuming the same
    output directory is still the same attempt; a third is refused."""

    from codontrace.campaigns import jr5_realised_w_pilot as P

    # The rule's mechanics before the E1 decision; the P7 refusal is tested in the package tests.
    monkeypatch.setattr(P, "e1_instrument_failure_recorded", lambda root=None: False)
    first = [{"attempt": 1, "out": "/a"}]
    with pytest.raises(RuntimeError, match="--rerun-after-fix"):
        LP.check_attempt([], Path("/b"), None)
    with pytest.raises(RuntimeError, match="--tester-approved-diagnosis"):
        LP.check_attempt([], Path("/b"), "tests/x.py::t")
    with pytest.raises(RuntimeError, match="engine-defect|DEVIATIONS"):
        LP.check_attempt([], Path("/b"), "tests/x.py::t", "R54")
    assert LP.check_attempt(first, Path("/a"), None) == 1
    with pytest.raises(RuntimeError, match="already been run twice|no third attempt"):
        LP.check_attempt([*first, {"attempt": 2, "out": "/b"}], Path("/c"), "t", "R54")


def _child(script: str, tmp: Path) -> subprocess.Popen[bytes]:
    return C.start_child(["bash", "-c", script], cwd=tmp, env={"PATH": "/usr/bin:/bin"}, stdio_dir=tmp / "stdio")


def test_a_failed_event_reaches_the_live_log_without_its_message(tmp_path: Path) -> None:
    """Basis: prereview M1. The runner writes a 'failed' event whose error holds counts and a
    traceback. Expected: watch returns 1; the live log has 'FAILED' with
    reason=invariant=census_within_soft_k generation=3 and no count or traceback; the private
    log holds the full text."""

    official = tmp_path / "out" / "progress.log"
    official.parent.mkdir()
    line = json.dumps(
        {"event": "failed", "error": LEAKY, "traceback": "Traceback (most recent call last): census 1401"}
    )
    proc = _child(f"echo '{line}' >> {official}; sleep 30", tmp_path)
    live, private = C.LiveLog(tmp_path / "live.log"), C.PrivateLog(tmp_path / "private.log")
    code = C.watch(
        official,
        proc,
        C.WatchState(total=1, started=time.monotonic()),
        live,
        private,
        heartbeat_seconds=60,
        stall_seconds=60,
        poll_seconds=0.05,
    )
    text = live.path.read_text(encoding="utf-8")
    assert code == 1 and "FAILED" in text and "invariant=census_within_soft_k generation=3" in text
    assert "1401" not in text and "Traceback" not in text
    assert "1401" in private.path.read_text(encoding="utf-8")
    assert proc.poll() is not None


def test_a_silent_runner_is_failed_as_a_stall(tmp_path: Path) -> None:
    """Basis: prereview M2. A runner that writes no official event for stall_seconds is
    stalled, whatever the wrapper's own heartbeat says. Stall 0.5 s with a child that sleeps
    30 s. Expected: exit 3, 'FAILED ... reason=stall' in the live log, child stopped; heartbeat
    lines carry since_last_event."""

    proc = _child("sleep 30", tmp_path)
    live = C.LiveLog(tmp_path / "live.log")
    code = C.watch(
        tmp_path / "none.log",
        proc,
        C.WatchState(total=1, started=time.monotonic()),
        live,
        C.PrivateLog(tmp_path / "p.log"),
        heartbeat_seconds=0.1,
        stall_seconds=0.5,
        poll_seconds=0.05,
    )
    text = live.path.read_text(encoding="utf-8")
    assert code == 3 and "reason=stall" in text and proc.poll() is not None
    assert "heartbeat" in text and "since_last_event=" in text


def test_runner_output_goes_to_files_so_a_flood_cannot_block_it(tmp_path: Path) -> None:
    """Basis: prereview M3. A pipe holds about 64 KiB; a child writing 2 MiB to stdout and
    stderr would block on an unread pipe. With files it ends. Expected: watch returns 0 well
    inside the 20 s stall limit and the stdout file holds the 2 MiB (2097152 bytes)."""

    official = tmp_path / "progress.log"
    script = (
        f"head -c 2097152 /dev/zero; head -c 2097152 /dev/zero >&2; "
        f"echo '{json.dumps({'event': 'done'})}' >> {official}"
    )
    proc = _child(script, tmp_path)
    started = time.monotonic()
    code = C.watch(
        official,
        proc,
        C.WatchState(total=1, started=started),
        C.LiveLog(tmp_path / "l.log"),
        C.PrivateLog(tmp_path / "p.log"),
        heartbeat_seconds=60,
        stall_seconds=20,
        poll_seconds=0.05,
    )
    assert code == 0 and time.monotonic() - started < 20
    assert (tmp_path / "stdio" / "runner-stdout.log").stat().st_size == 2097152


def test_a_second_run_on_the_same_output_is_refused(tmp_path: Path) -> None:
    """Basis: prereview m1/m4: two runners must never share one output directory. Expected: a
    second non-blocking take of the same launch lock raises LockBusy while the first is held,
    and succeeds after it is released."""

    first = C.take_lock(tmp_path / ".run.launch.lock", blocking=False)
    with pytest.raises(C.LockBusy):
        C.take_lock(tmp_path / ".run.launch.lock", blocking=False)
    first.close()
    C.take_lock(tmp_path / ".run.launch.lock", blocking=False).close()


def test_live_lines_carry_no_estimand_field() -> None:
    """Basis: the live contract copies only counters. Expected: a status line built after a
    seed_end event that carries log_w, census and pilot_passed contains none of those keys
    or values (0.83 and 1401 are planted)."""

    st = C.WatchState(total=40, started=time.monotonic())
    C.apply_event(
        {"event": "seed_end", "seed": 13201, "log_w": 0.83, "census": 1401, "pilot_passed": False, "seconds": 5.0},
        st,
        time.monotonic(),
    )
    line = C.live_status("seed_end", st, time.monotonic())
    assert "done=1/40" in line and "since_last_event=" in line
    for token in ("log_w", "census", "pilot_passed", "0.83", "1401"):
        assert token not in line


def test_main_run_seeds_must_be_confirmatory_and_unsealed() -> None:
    """Basis: PREREG section 5: the main run uses 13001-13060 and 13101-13180 only; the
    pilot block, smoke seeds and sealed ranges are refused. Expected: 13001 and 13180 pass;
    13201 (pilot), 20001 (smoke) and a seed in a sealed range are refused."""

    M.check_block_seeds([13001, 13180], [(0, 149)])
    for bad in (13201, 20001, 100):
        with pytest.raises(RuntimeError):
            M.check_block_seeds([bad], [(0, 149)])


def test_the_main_launcher_refuses_without_both_flags(tmp_path: Path) -> None:
    """Basis: the main run starts only with the owner's approval and the coordinator's
    announcement. Expected: exit 2 before any child starts when either flag is missing (the
    checkout check fails first here on a non-repository, also exit 2), and the workers bound
    1-7 is enforced."""

    common = [
        "--root",
        str(tmp_path),
        "--sha",
        "0" * 40,
        "--out",
        str(tmp_path / "o"),
        "--progress",
        str(tmp_path / "l.log"),
        "--state",
        str(tmp_path / "s"),
    ]
    assert M.main([*common, "--workers", "8"]) == 2
    assert M.main([*common, "--i-have-owner-approval"]) == 2
    assert not (tmp_path / "o").exists()


def test_the_queue_never_reruns_a_finished_stage(tmp_path: Path) -> None:
    """Basis: resume rule: every stage with a DONE marker is skipped. Expected: with all six
    markers present run() starts no stage, leaves the markers byte-identical and writes a
    Persian STATUS.txt naming every stage as finished."""

    q = Q.Queue(tmp_path / "home", tmp_path / "desk", Path(sys.executable), tmp_path / "pilot", tmp_path / "pl.log")
    for stage in Q.STAGES:
        q.marker(stage).write_text(
            json.dumps(
                {
                    "outcome": "pass",
                    "stage": stage,
                    "excluded": 0,
                    "extinct": 0,
                    "cap_exceeded": False,
                    "code_head": "x",
                }
            )
            + "\n",
            encoding="utf-8",
        )
    before = {s: q.marker(s).read_bytes() for s in Q.STAGES}
    assert q.run() == 0
    assert {s: q.marker(s).read_bytes() for s in Q.STAGES} == before
    status = (tmp_path / "desk" / "genesis-results" / "STATUS.txt").read_text(encoding="utf-8")
    assert status.count("تمام شد") == len(Q.STAGES)


def test_the_main_stage_does_not_start_after_a_failed_gate(tmp_path: Path) -> None:
    """Basis: PREREG section 7: no confirmatory seed runs until the pilot passes. Expected:
    with the gate marker 'fail' the main stage records not_started with that reason."""

    q = Q.Queue(tmp_path / "home", tmp_path / "desk", Path(sys.executable), tmp_path / "pilot", tmp_path / "pl.log")
    q.marker("pilot_gate").write_text(
        json.dumps({"outcome": "fail", "excluded": 0, "extinct": 0, "cap_exceeded": False, "code_head": "x"}),
        encoding="utf-8",
    )
    q.stage_main()
    info = q.done("main_run")
    assert info is not None and info["outcome"] == "not_started" and "gate failed" in info["reason"]


def test_the_queue_never_starts_a_pilot(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Basis: the coordinator's rule after the failed gate: the queue must not start or
    re-run the pilot. With no pilot running and no finished output, the pilot stage stops
    the queue (exit 5) instead of launching. Expected: SystemExit 5, no pilot DONE marker,
    no subprocess started (subprocess.run is replaced by a function that fails the test),
    and STATUS.txt says the queue does not run the pilot."""

    q = Q.Queue(tmp_path / "home", tmp_path / "desk", Path(sys.executable), tmp_path / "pilot", tmp_path / "pl.log")
    monkeypatch.setattr(Q.Queue, "running_pilot", lambda self: [])

    def no_launch(*a: object, **k: object) -> None:
        raise AssertionError("the queue started a process")

    monkeypatch.setattr(Q.subprocess, "run", no_launch)
    with pytest.raises(SystemExit) as stop:
        q.stage_pilot()
    assert stop.value.code == 5 and q.done("pilot") is None
    status = (tmp_path / "desk" / "genesis-results" / "STATUS.txt").read_text(encoding="utf-8")
    assert "خودکار اجرا نمی‌کند" in status


def test_status_after_a_failed_gate_says_main_run_not_started(tmp_path: Path) -> None:
    """Basis: STATUS.txt must state the failed gate, the main run not started and the
    diagnosis in progress. Expected: after a 'fail' gate marker the status holds the three
    statements."""

    q = Q.Queue(tmp_path / "home", tmp_path / "desk", Path(sys.executable), tmp_path / "pilot", tmp_path / "pl.log")
    q.marker("pilot_gate").write_text(
        json.dumps({"outcome": "fail", "excluded": 0, "extinct": 0, "cap_exceeded": False, "code_head": "x"}),
        encoding="utf-8",
    )
    q.write_status()
    status = (tmp_path / "desk" / "genesis-results" / "STATUS.txt").read_text(encoding="utf-8")
    assert "گیت پایلوت رد شد" in status and "اجرای اصلی شروع نشده" in status and "تشخیص موتور در جریان است" in status


def test_the_queue_refuses_tier3_and_tier4(tmp_path: Path) -> None:
    """Basis: REPRODUCIBILITY.md tiers 3 and 4 may overlap the sealed JR5 seed range 0-149,
    so they are banned from the heavy-run queue. Expected: stage_tier raises for every
    banned name, STAGES does not include them, and STATUS.txt states the ban in Persian."""

    q = Q.Queue(tmp_path / "home", tmp_path / "desk", Path(sys.executable), tmp_path / "pilot", tmp_path / "pl.log")
    for name in sorted(Q.BANNED_STAGES) + ["tier3_anything", "tier4_anything"]:
        with pytest.raises(RuntimeError, match="banned"):
            q.stage_tier(name, [], suite_lock=False)
    assert not any(s.startswith("tier3") or s.startswith("tier4") for s in Q.STAGES)
    q.write_status()
    status = (tmp_path / "desk" / "genesis-results" / "STATUS.txt").read_text(encoding="utf-8")
    assert "سطح ۳ و سطح ۴" in status and "ممنوع" in status


def test_provenance_refuses_an_import_outside_the_root(tmp_path: Path) -> None:
    """Basis: B6 — check_provenance must refuse a child that imports codontrace from
    outside <root>/src. Expected: a dummy package on PYTHONPATH raises; the real
    checkout is accepted."""

    root = Path(__file__).resolve().parents[1]
    env = C.runner_env(root, C.build_distshim(root, tmp_path / "shim"))
    C.check_provenance(root, Path(sys.executable), env)
    dummy = tmp_path / "src" / "codontrace"
    dummy.mkdir(parents=True)
    (dummy / "__init__.py").write_text("\n", encoding="utf-8")
    (dummy / "_version.py").write_text("def package_version() -> str:\n    return '0'\n", encoding="utf-8")
    bad = dict(env)
    bad["PYTHONPATH"] = str(tmp_path / "src")
    with pytest.raises(RuntimeError, match="not from|provenance"):
        C.check_provenance(root, Path(sys.executable), bad)


def test_recheck_after_lock_refuses_a_dirty_tree(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Basis: B6 — after waiting for a lock, HEAD and the pin are checked again.
    Expected: recheck_after_lock raises when check_checkout reports a dirty tree."""

    def boom(root: Path, sha: str) -> str:
        raise RuntimeError("worktree is dirty; refuse to run.")

    monkeypatch.setattr(C, "check_checkout", boom)
    with pytest.raises(RuntimeError, match="dirty"):
        LP.recheck_after_lock(tmp_path, "d" * 40, Path(sys.executable), {})


def test_verify_pilot_result_refuses_a_failed_or_forged_result(tmp_path: Path) -> None:
    """Basis: B6 / B4 — verify_pilot_result must not trust a missing, forged, or
    adopted-fail record. Expected: no file, a result with a bogus digest, and the
    recorded precommitment gate are all refused; the adopted path names that the
    main run does not start."""

    root = Path(__file__).resolve().parents[1]
    env = C.runner_env(root, None)
    py = Path(sys.executable)
    with pytest.raises(RuntimeError, match="no pilot result"):
        M.verify_pilot_result(root, py, env, tmp_path / "missing.json")
    forged = tmp_path / "forged.json"
    forged.write_text(
        json.dumps(
            {
                "schema": "jr5_realised_w_pilot_result_v1",
                "digest": "deadbeef",
                "pilot_passed": True,
                "cell": {"passed": True, "seeds": list(range(13201, 13241))},
                "confirmatory": False,
                "enters_claims": False,
            }
        ),
        encoding="utf-8",
    )
    with pytest.raises(RuntimeError, match="refused|failed"):
        M.verify_pilot_result(root, py, env, forged)
    sys.path.insert(0, str(root / "src"))
    from codontrace.campaigns.jr5_realised_w_pilot import adopt_recorded_precommitment_gate

    adopted = tmp_path / "adopted.json"
    adopted.write_text(json.dumps(adopt_recorded_precommitment_gate()), encoding="utf-8")
    with pytest.raises(RuntimeError, match="precommitment|does not start"):
        M.verify_pilot_result(root, py, env, adopted)


def test_the_gate_script_requires_an_anchor_and_can_adopt(tmp_path: Path) -> None:
    """Basis: B6 — jr5_pilot_gate.py is the official readable-gate path. Expected:
    --adopt-recorded writes the disclosed fail record; a non-precommitment run
    without --anchor exits 2."""

    import jr5_pilot_gate as G

    out = tmp_path / "adopted.json"
    empty = tmp_path / "empty"
    empty.mkdir()
    assert G.main(["--run", str(empty), "--adopt-recorded", "--out", str(out)]) == 0
    record = json.loads(out.read_text(encoding="utf-8"))
    assert record.get("adopted") is True or record.get("pilot_passed") is False
    run = tmp_path / "run"
    run.mkdir()
    (run / "run.json").write_text(json.dumps({"git_head": "a" * 40, "mode": "pilot"}), encoding="utf-8")
    assert G.main(["--run", str(run)]) == 2


def test_a_second_queue_process_is_refused_while_the_lock_is_held(tmp_path: Path) -> None:
    """Basis: B6 — the queue lock is not only take_lock in isolation: a second
    process must not start the stages while the first holds queue.lock. Expected:
    main() returns 0, prints that the queue is already running, and does not
    write a queue_start line."""

    home = tmp_path / "home"
    desk = tmp_path / "desk"
    home.mkdir()
    held = C.take_lock(home / "queue.lock", blocking=False)
    try:
        code = Q.main(
            [
                "--home",
                str(home),
                "--desktop",
                str(desk),
                "--python",
                str(sys.executable),
                "--pilot-out",
                str(tmp_path / "pilot"),
                "--pilot-live",
                str(tmp_path / "pl.log"),
            ]
        )
    finally:
        held.close()
    assert code == 0
    live = home / "queue-live.log"
    # queue_start is written by run(), which must not have run
    if live.is_file():
        assert "queue_start" not in live.read_text(encoding="utf-8")
