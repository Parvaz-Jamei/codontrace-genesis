"""Tests for crash-safe FIRST_COMPLETED persistence, atomic status.json, fail-fast shutdown, and packaging.

Scientific basis: multi-seed confirmatory runs must persist every verified
replicate immediately using crash-safe atomic replacement so a late failure
or power loss never discards completed seeds or leaves partial JSON files.
Fail-fast shutdown on the first worker exception prevents wasted compute
and hanging pools while recording terminal failure state atomically.

Post-run analysis: a passing suite confirms durable fsync atomic replacement,
immediate FIRST_COMPLETED seed persistence, fail-fast worker termination,
atomic status.json updates, untouched V2_LOCK_ATTEMPT, and native packaging;
any failure indicates a crash-recovery or runner-shutdown regression.
"""

from __future__ import annotations

import json
import os
import time
import tomllib
from pathlib import Path
from typing import Any

import pytest

from codontrace.campaigns.jr5_v2_chain import ChainContext
from codontrace.campaigns.jr5_v2_lock import V2_LOCK_ATTEMPT, V2Lock
from codontrace.campaigns.jr5_v2_runners import E1_RUN_SCHEMA, _atomic, _seal, run_jobs

REPO_ROOT = Path(__file__).resolve().parents[1]


def _dummy_lock() -> V2Lock:
    return V2Lock(
        record_digest="0" * 64,
        anchor_commit="0" * 40,
        pinned_code_sha="0" * 40,
    )


def _make_e1_job(seed: int) -> dict[str, Any]:
    return {
        "job_id": f"e1_seed_{seed}",
        "schema": E1_RUN_SCHEMA,
                "kind": "e1",
        "cell_key": "e1_m50",
        "seed": seed,
        "horizon": 10,
    }


def _staggered_runner(job: dict[str, Any]) -> dict[str, Any]:
    seed = int(job["seed"])
    if seed == 1:
        return _seal(
            {
                "schema": E1_RUN_SCHEMA,
            "kind": "e1",
                "cell_key": job["cell_key"],
                "seed": seed,
                "horizon": job["horizon"],
                "value": 1.0,
            }
        )
    if seed == 2:
        time.sleep(0.35)
        raise RuntimeError("injected worker failure on seed 2")
    # Slow sibling that must be terminated fail-fast rather than awaited for 30s.
    time.sleep(30.0)
    return _seal(
        {
            "schema": E1_RUN_SCHEMA,
            "kind": "e1",
            "cell_key": job["cell_key"],
            "seed": seed,
            "horizon": job["horizon"],
            "value": 3.0,
        }
    )


def _fast_runner(job: dict[str, Any]) -> dict[str, Any]:
    return _seal(
        {
            "schema": E1_RUN_SCHEMA,
            "kind": "e1",
            "cell_key": job["cell_key"],
            "seed": int(job["seed"]),
            "horizon": int(job["horizon"]),
            "value": float(job["seed"]),
        }
    )


def test_atomic_writes_valid_json_fsyncs_and_leaves_no_tmp_files(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fsync_calls: list[int] = []
    real_fsync = os.fsync

    def _tracking_fsync(fd: int) -> None:
        fsync_calls.append(fd)
        real_fsync(fd)

    monkeypatch.setattr(os, "fsync", _tracking_fsync)
    target = tmp_path / "nested" / "record.json"
    _atomic(target, {"seed": 7, "ok": True})

    assert json.loads(target.read_text(encoding="utf-8")) == {"seed": 7, "ok": True}
    assert list(target.parent.glob("*.tmp")) == []
    if os.name != "nt":
        # At least one fsync for the temp file and one for the parent directory.
        assert len(fsync_calls) >= 2


def test_run_jobs_first_completed_persists_completed_seed_and_fails_fast(tmp_path: Path) -> None:
    ctx = ChainContext(
        root=tmp_path,
        home=tmp_path,
        results=tmp_path / "results",
        log_path=tmp_path / "chain.log",
        lock_check=lambda: _dummy_lock(),
        lock=_dummy_lock(),
        workers=3,
    )
    jobs = [_make_e1_job(1), _make_e1_job(2), _make_e1_job(3)]

    t0 = time.monotonic()
    with pytest.raises(RuntimeError, match="injected worker failure on seed 2"):
        run_jobs(ctx, "e1", jobs, _staggered_runner)
    elapsed = time.monotonic() - t0

    # Must terminate the 30s sibling promptly instead of waiting for it.
    assert elapsed < 10.0
    # Seed 1 finished before seed 2 failed and must already be durably persisted.
    seed1_path = ctx.stage_dir("e1") / "runs" / "e1_seed_1.json"
    assert seed1_path.is_file()
    assert json.loads(seed1_path.read_text(encoding="utf-8"))["seed"] == 1

    status_path = ctx.stage_dir("e1") / "status.json"
    assert status_path.is_file()
    status = json.loads(status_path.read_text(encoding="utf-8"))
    assert status["state"] == "failed"
    assert status["failed_job_id"] == "e1_seed_2"
    assert status["done"] == 1
    assert status["total"] == 3
    assert status["error"] == "RuntimeError"


def test_run_jobs_completes_and_writes_completed_status_json(tmp_path: Path) -> None:
    ctx = ChainContext(
        root=tmp_path,
        home=tmp_path,
        results=tmp_path / "results",
        log_path=tmp_path / "chain.log",
        lock_check=lambda: _dummy_lock(),
        lock=_dummy_lock(),
        workers=2,
    )
    jobs = [_make_e1_job(10), _make_e1_job(11), _make_e1_job(12)]
    out = run_jobs(ctx, "e1", jobs, _fast_runner)

    assert len(out) == 3
    status = json.loads((ctx.stage_dir("e1") / "status.json").read_text(encoding="utf-8"))
    assert status["state"] == "completed"
    assert status["done"] == 3
    assert status["total"] == 3
    assert status["remaining"] == 0


def test_v2_lock_attempt_red_line_and_native_pyproject_launchers() -> None:
    assert V2_LOCK_ATTEMPT == 3
    assert not (REPO_ROOT / "setup.py").exists()
    data = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    pkg_data = data["tool"]["setuptools"]["package-data"]
    assert "_launchers/*.py" in pkg_data["codontrace.console"]
    launcher_dir = REPO_ROOT / "src" / "codontrace" / "console" / "_launchers"
    for name in (
        "board_long_campaign.py",
        "genesis_long_board_campaign.py",
        "rq_full_engine_parallel.py",
    ):
        assert (launcher_dir / name).is_file()
