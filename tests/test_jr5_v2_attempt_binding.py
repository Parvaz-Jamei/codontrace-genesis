"""v2 attempt binding at the realised-w gate, and the gate from an already-committed v2 run.

Background: a preregistered pilot is bound to an attempt count so that a failed
pilot cannot be quietly re-run until it passes; the count and any rerun
allowance are fixed before data exist, and a same-seed rerun after a recorded
instrument failure is refused outright. The v1 pilot block 13201-13240 carries
such a recorded failure. The v2 pilot block 14201-14240 has its own rule
(one commitment attempt, no rerun fields at launch), so the v1 decision must
never be applied to it, and the v2 rule must not open anything for v1.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

from codontrace.campaigns import jr5_realised_w_pilot as P
from codontrace.campaigns import jr5_v2_chain as C
from codontrace.campaigns.jr5_v2_lock import V2Lock, v2_lock_scope
from codontrace.errors import ConfigurationError

ROOT = Path(__file__).resolve().parents[1]
V2_SEEDS = list(range(14201, 14241))
V1_SEEDS = list(range(13201, 13241))
LOCK = V2Lock(record_digest="0" * 64, anchor_commit="1" * 40, pinned_code_sha="2" * 40)


def test_v2_attempt_one_on_the_v2_block_passes_the_binding() -> None:
    """Basis: the v2 pilot rule allows one commitment attempt on 14201-14240 with no rerun fields, the same rule
    the launch-side check applies. Background: the gate-side binding held only the v1 rule, so a complete v2 run
    was refused by the v1 E1 decision. Expected: with the real v1 log (E1 failure recorded) the v2 run, attempt 1,
    passes inside a v2 lock scope. Post-run analysis: passing here with the v1 decision still present shows the v1
    decision is not consulted for v2, which is the fix; the next tests show nothing else was opened."""

    assert P.e1_instrument_failure_recorded() is True
    with v2_lock_scope(LOCK):
        P.check_official_attempt_binding({"seeds": V2_SEEDS, "attempt": 1}, 1)


@pytest.mark.parametrize(
    ("run_info", "attempt", "match"),
    [
        ({"seeds": V2_SEEDS, "attempt": 2}, 2, "one commitment attempt"),
        ({"seeds": V2_SEEDS, "attempt": 3}, 3, "one commitment attempt"),
        ({"seeds": V2_SEEDS, "attempt": 0}, 0, "one commitment attempt"),
        ({"seeds": V2_SEEDS, "rerun_after_fix": "tests/x.py::t"}, 1, "no rerun path"),
        ({"seeds": V2_SEEDS, "tester_approval": "a" * 40}, 1, "no rerun path"),
        ({"seeds": [*V2_SEEDS, 14241]}, 1, "outside 14201-14240"),
        ({"seeds": [14200, *V2_SEEDS]}, 1, "outside 14201-14240"),
        ({"seeds": [*V2_SEEDS, 13201]}, 1, "outside 14201-14240"),
        ({}, 1, "seeds on the v2 pilot block"),
    ],
)
def test_other_v2_attempts_blocks_and_rerun_fields_are_refused(run_info: dict, attempt: int, match: str) -> None:
    """Basis: the v2 branch must accept exactly the v2 block, attempt 1, no rerun fields. Background: a binding
    that accepted any attempt, a wider range or a rerun field would turn the fix into a rerun path. Expected: each
    case is refused. Post-run analysis: every refusal names its rule, so a widened range, a dropped attempt check
    or a dropped rerun check fails here."""

    with v2_lock_scope(LOCK), pytest.raises(ConfigurationError, match=match):
        P.check_official_attempt_binding(run_info, attempt)


@pytest.mark.parametrize("attempt", [1, 2, 3])
def test_a_v1_official_attempt_is_still_refused(attempt: int) -> None:
    """Basis: the recorded v1 E1 instrument failure means no official 13201-13240 attempt and no same-seed rerun.
    Background: the v2 branch applies only inside a v2 lock scope. Expected: outside it, every attempt on the v1
    block is refused with the instrument-failure message. Post-run analysis: the v1 guard is unchanged; a fix that
    skipped the E1 check for every caller would fail here."""

    with pytest.raises(ConfigurationError, match="instrument failure"):
        P.check_official_attempt_binding({"seeds": V1_SEEDS, "attempt": attempt}, attempt)


def test_the_gate_anchor_check_uses_the_real_binding_for_v2(monkeypatch: pytest.MonkeyPatch) -> None:
    """Basis: the gate reaches the binding through verify_official_remote_anchor; earlier tests replaced the
    binding there, which hid the refusal. Background: only the remote anchor lookup is replaced here. Expected:
    a v2 run anchored as attempt 1 passes; a later anchored attempt is refused; attempt 2 is refused by the real
    binding. Post-run analysis: the gate path itself, not only the function, now accepts the committed v2 run."""

    monkeypatch.setattr(P, "verify_remote_anchor", lambda *a, **k: {"digest": "x"})
    monkeypatch.setattr(P, "remote_attempts", lambda *a, **k: [1])
    spec = SimpleNamespace(seeds=())
    kw = dict(
        commitments_repo="/nonexistent",
        commitments_remote="origin",
        commitments_branch=P.COMMITMENTS_BRANCH,
        recorded_tip="f" * 40,
        required=True,
    )
    with v2_lock_scope(LOCK):
        assert P.verify_official_remote_anchor({"seeds": V2_SEEDS, "attempt": 1}, spec, "x", **kw) == {"digest": "x"}
        with pytest.raises(ConfigurationError, match="one commitment attempt"):
            P.verify_official_remote_anchor({"seeds": V2_SEEDS, "attempt": 2}, spec, "x", **kw)
        monkeypatch.setattr(P, "remote_attempts", lambda *a, **k: [1, 2])
        with pytest.raises(ConfigurationError, match="later attempts"):
            P.verify_official_remote_anchor({"seeds": V2_SEEDS, "attempt": 1}, spec, "x", **kw)


def _head() -> str:
    return subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()


def _first_commit() -> str:
    out = subprocess.run(
        ["git", "-C", str(ROOT), "rev-list", "--max-parents=0", "HEAD"], capture_output=True, text=True
    )
    return out.stdout.split()[0]


def _stage(tmp_path: Path, *, tip: str | None, seeds: list[int], pinned: str) -> tuple[Path, Path]:
    out = tmp_path / "run"
    out.mkdir(parents=True)
    (out / "run.json").write_text(json.dumps({"seeds": seeds, "pinned_code_sha": pinned}), encoding="utf-8")
    (out / "commitment.json").write_text("{}", encoding="utf-8")
    (out / "manifest.json").write_text("{}", encoding="utf-8")
    anchor = tmp_path / "commitment.anchor.json"
    anchor.write_text(json.dumps({"digest": "d", "commitments_tip": tip}), encoding="utf-8")
    return out, anchor


def test_a_committed_run_is_recognised_and_partial_or_foreign_runs_are_not(tmp_path: Path) -> None:
    """Basis: a block whose commitment is already pushed must not run again; its gate is computed from the kept
    files. Background: before this, the stage always called the seed runner, which refuses a stored run.json pinned
    to an earlier commit and would push the same commitment key a second time. Expected: a pushed sidecar with the
    block's run files and a pinned sha the checkout contains is recognised; no tip means the normal run path; a
    wrong seed list, a missing run file or an unknown pinned sha refuses. Post-run analysis: only a complete,
    pushed, in-history run skips the runner; the gate then re-verifies every file and the remote anchor."""

    ctx = SimpleNamespace(root=ROOT)
    head = _head()
    out, anchor = _stage(tmp_path / "a", tip="c" * 40, seeds=V2_SEEDS, pinned=_first_commit())
    assert C._committed_realised_w_run(ctx, out, anchor, V2_SEEDS, head) == "c" * 40
    out, anchor = _stage(tmp_path / "b", tip=None, seeds=V2_SEEDS, pinned=_first_commit())
    assert C._committed_realised_w_run(ctx, out, anchor, V2_SEEDS, head) is None
    assert C._committed_realised_w_run(ctx, out, tmp_path / "none.json", V2_SEEDS, head) is None
    out, anchor = _stage(tmp_path / "c", tip="c" * 40, seeds=V2_SEEDS[:-1], pinned=_first_commit())
    with pytest.raises(ConfigurationError, match="seeds"):
        C._committed_realised_w_run(ctx, out, anchor, V2_SEEDS, head)
    out, anchor = _stage(tmp_path / "d", tip="c" * 40, seeds=V2_SEEDS, pinned="9" * 40)
    with pytest.raises(ConfigurationError, match="lacks"):
        C._committed_realised_w_run(ctx, out, anchor, V2_SEEDS, head)
    out, anchor = _stage(tmp_path / "e", tip="c" * 40, seeds=V2_SEEDS, pinned=_first_commit())
    (out / "commitment.json").unlink()
    with pytest.raises(ConfigurationError, match="run files are missing"):
        C._committed_realised_w_run(ctx, out, anchor, V2_SEEDS, head)
    out, anchor = _stage(tmp_path / "f", tip="not-a-sha", seeds=V2_SEEDS, pinned=_first_commit())
    with pytest.raises(ConfigurationError, match="malformed"):
        C._committed_realised_w_run(ctx, out, anchor, V2_SEEDS, head)


def test_the_stage_computes_the_gate_without_running_seeds(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Basis: the committed v2 run is gated, never re-run. Background: the stage calls the seed runner and then
    the gate step. Expected: with a committed run in the stage directory the runner is never called and the gate
    step is called once with the remote check required. Post-run analysis: no seed can start on this path."""

    stage_dir = tmp_path / "stage"
    stage_dir.mkdir()
    _stage(stage_dir, tip="c" * 40, seeds=V2_SEEDS, pinned=_first_commit())
    calls: list[dict] = []

    def _no_run(*a, **k):
        raise AssertionError("a committed run must not run seeds again")

    def _gate(out, **k):
        calls.append(k)
        return {"pilot_passed": True}

    monkeypatch.setattr(P, "run_pilot", _no_run)
    monkeypatch.setattr(P, "write_pilot_gate", _gate)
    events: list[str] = []
    ctx = SimpleNamespace(
        root=ROOT,
        workers=7,
        extra={"commitments_repo": ROOT, "commitments_remote": "origin", "pinned_code_sha": _head()},
        seeds=lambda name: tuple(V2_SEEDS),
        stage_dir=lambda name: stage_dir,
        log=lambda event, **f: events.append(event),
    )
    outcome = C._realised_w_stage(ctx)
    assert outcome.passed is True
    assert len(calls) == 1 and calls[0]["require_remote"] is True
    assert "realised_w_committed" in events and "realised_w_run" not in events
