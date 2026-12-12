"""Tests for the v2 lock check and the v2 realised-w pilot adapter (PREREG_V2 section 8, items 2 and 5).

Basis and background. A staged preregistration is only binding if the run
code checks, at run time, that the stage it runs was frozen first: progression
rules for pilots are fixed before the pilot and applied as written, and a
commitment pushed to an append-only place before the data exist is what lets
an outside reader confirm that order. Here the v2 lock is the frozen text
(record digest pinned, constants status locked) plus an add-only anchor on the
commitments branch that names the same record and a commit the checkout
contains. Every test below checks one leg of that rule and expects a refusal
when the leg is missing, or acceptance when all legs hold. The seed tests
follow the reservation rule of the v2 seed table: the v2 block runs only under
the lock, and every v1 sealed range and registered v1 block (the 13201-13240
realised-w rerun block included) stays refused. No test boots the engine on a
v2 seed. The post-run analysis is in docs/prereg/jr5/notes/V2_CODE_TESTS.md.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from codontrace.campaigns import jr5_commitments, jr5_v2_lock
from codontrace.campaigns import jr5_realised_w_pilot as pilot
from codontrace.campaigns.jr5_v2_lock import (
    V2Lock,
    active_v2_lock,
    check_v2_block_seeds,
    check_v2_lock,
    lock_anchor_digest,
    v2_lock_scope,
)
from codontrace.errors import ConfigurationError

ROOT = Path(__file__).resolve().parents[1]
FAKE_DIGEST = "d" * 64
LOCK = V2Lock(record_digest=FAKE_DIGEST, anchor_commit="a" * 40, pinned_code_sha="b" * 40)


@pytest.fixture
def hand_lock(monkeypatch: pytest.MonkeyPatch) -> None:
    """LOCK is built by hand, so the seed check's record re-derivation (review L6) is pointed at its digest."""

    monkeypatch.setattr(jr5_v2_lock, "verify_v2_record", lambda root: FAKE_DIGEST)


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True).stdout.strip()


def _write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


@pytest.fixture
def locked(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> dict[str, object]:
    """A checkout whose lock commit says locked, a bare canonical remote, and the record check stubbed."""

    work = tmp_path / "work"
    bare = tmp_path / "remote.git"
    subprocess.run(["git", "init", "-q", "--bare", str(bare)], check=True)
    subprocess.run(["git", "init", "-q", str(work)], check=True)
    _git(work, "config", "user.email", "t@example.invalid")
    _git(work, "config", "user.name", "t")
    _git(work, "remote", "add", "origin", str(bare))
    _write(work / jr5_v2_lock.V2_CONSTANTS_RELPATH, b'{"status": "locked"}\n')
    _write(work / jr5_v2_lock.V1_CONSTANTS_RELPATH, (ROOT / jr5_v2_lock.V1_CONSTANTS_RELPATH).read_bytes())
    _write(work / "docs/prereg/jr5/PREREG_V2.record.json", b'{"record": "locked"}\n')
    _git(work, "add", "-A")
    _git(work, "commit", "-q", "-m", "lock")
    lock_sha = _git(work, "rev-parse", "HEAD")
    monkeypatch.setattr(jr5_commitments, "CANONICAL_REMOTE_URL", str(bare))
    monkeypatch.setattr(jr5_v2_lock, "verify_v2_record", lambda root: FAKE_DIGEST)
    return {"work": work, "bare": bare, "lock_sha": lock_sha}


def _anchor(work: Path, digest: str, pinned: str) -> str:
    info = jr5_commitments.record_and_push(
        work,
        block=jr5_v2_lock.V2_LOCK_BLOCK,
        attempt=jr5_v2_lock.V2_LOCK_ATTEMPT,
        digest=digest,
        pinned_code_sha=pinned,
        remote="origin",
    )
    return str(info["commit"])


def _check(work: Path, tip: str) -> V2Lock:
    return check_v2_lock(work, commitments_repo=work, remote="origin", recorded_tip=tip)


def test_lock_refuses_the_current_draft(locked: dict[str, object]) -> None:
    """Basis: a preregistration counts as locked only when its status says so; a draft must refuse even when an
    anchor exists, so no v2 seed can run from an unreviewed or unfinished text. Until the lock commit this test read
    the checked-in draft; the lock commit makes the checked-in constants locked, so the draft is now a fixture: the
    locked checkout with its constants rewritten to draft_not_locked and its anchor in place. Expected: refused with
    "not locked". Post-run analysis: see the lock-commit paragraph of docs/prereg/jr5/notes/V2_CODE_TESTS.md."""

    work = Path(str(locked["work"]))
    tip = _anchor(work, lock_anchor_digest(FAKE_DIGEST), str(locked["lock_sha"]))
    _write(work / jr5_v2_lock.V2_CONSTANTS_RELPATH, b'{"status": "draft_not_locked"}\n')
    with pytest.raises(ConfigurationError, match="not locked"):
        _check(work, tip)


def test_lock_passes_on_the_locked_checkout_once_anchored(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Basis: the lock check accepts a v2 run only when the record re-hashes to its pins, the constants say locked,
    and the add-only lock anchor on the canonical commitments branch names that record and a lock commit the checkout
    contains. Background: preregistration guidance asks that the plan be frozen and publicly timestamped before any
    confirmatory data exist; the anchor is that timestamp, and the byte comparison of the record at the anchored
    commit with the record on disk ties the anchor to this exact text. This test clones this checkout (committed
    state) into a temporary repository whose origin is a local bare repository standing in for the canonical remote,
    and anchors the lock there; nothing is written to the real remote. Expected: without an anchor the check refuses;
    after the anchor is pushed it returns a V2Lock whose record digest is the pinned one and whose pinned code sha is
    the clone's HEAD. Post-run analysis: see the lock-commit paragraph of
    docs/prereg/jr5/notes/V2_CODE_TESTS.md."""

    import json

    from codontrace.campaigns.jr5_v2_pin import V2_RECORD_DIGEST

    constants = json.loads((ROOT / jr5_v2_lock.V2_CONSTANTS_RELPATH).read_bytes())
    assert constants["status"] == "locked"
    work = tmp_path / "clone"
    bare = tmp_path / "remote.git"
    subprocess.run(["git", "init", "-q", "--bare", str(bare)], check=True)
    subprocess.run(["git", "clone", "-q", "--no-hardlinks", str(ROOT), str(work)], check=True, capture_output=True)
    _git(work, "config", "user.email", "t@example.invalid")
    _git(work, "config", "user.name", "t")
    _git(work, "remote", "set-url", "origin", str(bare))
    monkeypatch.setattr(jr5_commitments, "CANONICAL_REMOTE_URL", str(bare))
    with pytest.raises(ConfigurationError, match="no official commitment anchors"):
        check_v2_lock(work, commitments_repo=work, remote="origin", recorded_tip="c" * 40)
    head = _git(work, "rev-parse", "HEAD")
    tip = _anchor(work, lock_anchor_digest(V2_RECORD_DIGEST), head)
    lock = check_v2_lock(work, commitments_repo=work, remote="origin", recorded_tip=tip)
    assert lock.record_digest == V2_RECORD_DIGEST and lock.anchor_commit == tip and lock.pinned_code_sha == head


def test_lock_accepts_an_anchored_locked_record(locked: dict[str, object]) -> None:
    """Expected: a V2Lock naming the lock commit, when status, anchor digest and record bytes all agree."""

    work = Path(str(locked["work"]))
    tip = _anchor(work, lock_anchor_digest(FAKE_DIGEST), str(locked["lock_sha"]))
    lock = _check(work, tip)
    assert lock == V2Lock(record_digest=FAKE_DIGEST, anchor_commit=tip, pinned_code_sha=str(locked["lock_sha"]))


def test_lock_refuses_without_an_anchor(locked: dict[str, object]) -> None:
    """Expected: refused. A locked text with no anchor on the remote is not a lock the run may use."""

    with pytest.raises(ConfigurationError, match="no official commitment anchors"):
        _check(Path(str(locked["work"])), "c" * 40)


def test_lock_refuses_an_anchor_for_another_record(locked: dict[str, object]) -> None:
    """Expected: refused. The anchor names another record digest (an earlier draft), so it does not lock this one."""

    work = Path(str(locked["work"]))
    tip = _anchor(work, lock_anchor_digest("e" * 64), str(locked["lock_sha"]))
    with pytest.raises(ConfigurationError, match="does not match"):
        _check(work, tip)


def test_lock_refuses_a_draft_status_even_with_an_anchor(locked: dict[str, object]) -> None:
    """Expected: refused. The anchor exists, but the checkout's constants are not the locked ones."""

    work = Path(str(locked["work"]))
    tip = _anchor(work, lock_anchor_digest(FAKE_DIGEST), str(locked["lock_sha"]))
    _write(work / jr5_v2_lock.V2_CONSTANTS_RELPATH, b'{"status": "draft_not_locked"}\n')
    with pytest.raises(ConfigurationError, match="not locked"):
        _check(work, tip)


def test_lock_refuses_a_record_that_differs_from_the_lock_commit(locked: dict[str, object]) -> None:
    """Expected: refused. The record on disk is not byte-identical to the record at the anchored commit."""

    work = Path(str(locked["work"]))
    tip = _anchor(work, lock_anchor_digest(FAKE_DIGEST), str(locked["lock_sha"]))
    _write(work / "docs/prereg/jr5/PREREG_V2.record.json", b'{"record": "edited"}\n')
    with pytest.raises(ConfigurationError, match="not the record of the anchored lock commit"):
        _check(work, tip)


def test_lock_refuses_a_checkout_without_the_lock_commit(locked: dict[str, object]) -> None:
    """Expected: refused. The anchored lock commit lives on a side branch the checkout does not contain."""

    work = Path(str(locked["work"]))
    base = str(locked["lock_sha"])
    _git(work, "checkout", "-q", "-b", "side")
    _write(work / "side.txt", b"side\n")
    _git(work, "add", "side.txt")
    _git(work, "commit", "-q", "-m", "side")
    side = _git(work, "rev-parse", "HEAD")
    _git(work, "checkout", "-q", base)
    tip = _anchor(work, lock_anchor_digest(FAKE_DIGEST), side)
    with pytest.raises(ConfigurationError, match="does not contain the v2 lock commit"):
        _check(work, tip)


def test_v2_seeds_need_a_lock() -> None:
    """Expected: refused. Without a verified V2Lock no v2 seed is admitted, whatever the block."""

    with pytest.raises(ConfigurationError, match="verified v2 lock"):
        check_v2_block_seeds([14201], "realised_w_pilot", None, root=ROOT)


@pytest.mark.parametrize(
    ("seed", "reason"),
    [
        (13201, "v1 realised_w_pilot_block"),
        (13240, "v1 realised_w_pilot_block"),
        (13001, "v1 confirmatory_block"),
        (0, "sealed"),
        (149, "sealed"),
        (12001, "v1 sealed range"),
        (14200, "outside the v2 realised_w_pilot block"),
        (14241, "outside the v2 realised_w_pilot block"),
        (14001, "outside the v2 realised_w_pilot block"),
    ],
)
def test_v2_pilot_seeds_refuse_v1_sealed_and_other_blocks(seed: int, reason: str, hand_lock: None) -> None:
    """Expected: refused with the named reason; each seed is a v1 block, a sealed range or another v2 block."""

    with pytest.raises(ConfigurationError, match=reason):
        check_v2_block_seeds([seed], "realised_w_pilot", LOCK, root=ROOT)


def test_v2_pilot_seeds_accept_the_whole_block_once(hand_lock: None) -> None:
    """Expected: the 40 seeds 14201-14240 pass under a lock; a repeat or a bool is refused."""

    assert check_v2_block_seeds(list(range(14201, 14241)), "realised_w_pilot", LOCK, root=ROOT) == tuple(
        range(14201, 14241)
    )
    with pytest.raises(ConfigurationError, match="repeat"):
        check_v2_block_seeds([14201, 14201], "realised_w_pilot", LOCK, root=ROOT)
    with pytest.raises(ConfigurationError, match="not an int"):
        check_v2_block_seeds([True], "realised_w_pilot", LOCK, root=ROOT)


def test_realised_w_adapter_gates_the_v2_block_on_the_lock_scope(hand_lock: None) -> None:
    """Expected: the v2 pilot spec refuses 14201 outside a lock scope and admits it inside one; the v1 spec keeps
    refusing every v2 seed even inside the scope, and the boot guard follows the same rule."""

    v1 = pilot.load_realised_w_pilot_spec(ROOT)
    v2 = pilot.v2_realised_w_pilot_spec(v1)
    assert v2.seed_block == (14201, 14240)
    assert ("v1_realised_w_pilot", 13201, 13240) in v2.other_blocks
    assert (v2.host_n, v2.horizon, v2.bounds, v2.sex_ratio) == (v1.host_n, v1.horizon, v1.bounds, v1.sex_ratio)
    with pytest.raises(ConfigurationError, match="verified v2 lock"):
        pilot.check_pilot_seeds(v2, [14201])
    with pytest.raises(ConfigurationError, match="verified v2 lock"):
        pilot._guard_boot(v2, pilot.MODE_PILOT, 14201)
    with pytest.raises(ConfigurationError, match="v1 realised_w_pilot_block"):
        with v2_lock_scope(LOCK):
            pilot.check_pilot_seeds(v2, [13201])
    with v2_lock_scope(LOCK):
        assert pilot.check_pilot_seeds(v2, [14201]) == (14201,)
        assert active_v2_lock() == LOCK
        assert pilot.official_block() == (14201, 14240)
        with pytest.raises(ConfigurationError, match="reserved block"):
            pilot.check_pilot_seeds(v1, [14201])
        with pytest.raises(ConfigurationError, match="reserved block"):
            pilot._guard_boot(v2, pilot.MODE_SMOKE, 14201)
    assert active_v2_lock() is None
    assert pilot.official_block() == (13201, 13240)


def test_v2_pilot_design_is_the_v1_design_plus_the_v2_founder_and_is_pinned() -> None:
    """Expected: the v2 design differs from the v1 pilot design only in label and founder program, and its digest
    is the one the pre-pilot entry of DEVIATIONS_V2.md names (that file is hashed by the v2 record)."""

    v1 = pilot.PILOT_POPULATION_DESIGN
    v2 = pilot.V2_PILOT_POPULATION_DESIGN
    assert v1 is not None and v2 is not None
    a = {k: x for k, x in v1.to_record().items() if k != "label"}
    b = {k: x for k, x in v2.to_record().items() if k not in ("label", "founder_program")}
    assert a == b
    assert v2.founder_program == "111111000000000"
    digest, heading = pilot.verified_v2_pilot_design_digest(ROOT)
    assert digest == v2.digest()
    assert heading.startswith("## 2026-12-12:")
    with v2_lock_scope(LOCK):
        assert pilot.pilot_design() is v2
    assert pilot.pilot_design() is v1


def test_pilot_run_refuses_v2_without_a_lock(tmp_path: Path) -> None:
    """Expected: run_pilot on the v2 spec without a lock scope refuses before any boot (no v2 seed runs)."""

    v2 = pilot.v2_realised_w_pilot_spec(pilot.load_realised_w_pilot_spec(ROOT))
    with pytest.raises(ConfigurationError):
        pilot.run_pilot(tmp_path / "out", mode=pilot.MODE_PILOT, root=ROOT, spec=v2)
    assert not (tmp_path / "out" / "seeds").exists()


def test_lock_scope_takes_only_a_verified_lock() -> None:
    """Expected: refused. A lock scope cannot be opened with anything but a V2Lock."""

    with pytest.raises(ConfigurationError):
        with v2_lock_scope(json.loads('{"record_digest": "x"}')):
            pass
