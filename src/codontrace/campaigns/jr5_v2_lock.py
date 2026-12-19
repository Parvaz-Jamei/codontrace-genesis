"""JR5 preregistration v2: the lock check and the seed check every v2 run passes first.

A v2 seed (block 14000-14999) runs only when all of these hold, checked from
the checkout and the remote, never from a caller's word:

1. ``verify_v2_record`` re-hashes every file of ``PREREG_V2.record.json`` and
   finds the pinned digest (``jr5_v2_pin``).
2. The v2 constants say ``"status": "locked"``. The lock commit (PREREG_V2
   section 8: the tester-approved final commit, merged to main, with a new
   record) is the one that writes this value; every draft says otherwise.
3. The commitments branch on the canonical remote holds the add-only lock
   anchor for the reserved block, attempt V2_LOCK_ATTEMPT, whose digest is
   ``prereg_v2_record:<record digest>``. The coordinator writes it with
   ``scripts/jr5_record_commitment.py`` after the tester approves; the run
   code only reads it. ``recorded_tip`` is the anchor commit that the record
   step printed.
4. The anchor's pinned code sha is a commit the checkout contains, and the
   record file at that commit is byte-identical to the one on disk, so the
   lock names this record and not an earlier draft.

The result is a ``V2Lock``. Code paths that boot a v2 seed take it as an
argument (or read it from ``v2_lock_scope``) and refuse without it.
``check_v2_block_seeds`` then admits only the named v2 block, refusing the
sealed low range 0-149, every v1 sealed range and every registered v1 block,
the v1 realised-w rerun block 13201-13240 included.
"""

from __future__ import annotations

import contextlib
import contextvars
import hashlib
import json
import re
import subprocess
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from codontrace.campaigns.jr5_commitments import DEFAULT_BRANCH, verify_remote_anchor
from codontrace.campaigns.jr5_seed_guard import refuse_jr5_low_sealed_seeds
from codontrace.campaigns.jr5_v2 import V2_RECORD_RELPATH, V2_RESERVED_SEED_RANGE, V2_SEED_BLOCKS, verify_v2_record
from codontrace.errors import ConfigurationError

__all__ = [
    "V1_CONSTANTS_RELPATH",
    "V2_CONSTANTS_RELPATH",
    "V2_LOCKED_STATUS",
    "V2_LOCK_ATTEMPT",
    "V2_LOCK_BLOCK",
    "V2_LOCK_DIGEST_PREFIX",
    "V2Lock",
    "active_v2_block",
    "active_v2_lock",
    "check_v2_block_seeds",
    "check_v2_lock",
    "lock_anchor_digest",
    "v1_refused_ranges",
    "v2_lock_scope",
    "v2_run_scope",
]

V1_CONSTANTS_RELPATH = "docs/prereg/jr5/jr5_prereg_constants.json"
V2_CONSTANTS_RELPATH = "docs/prereg/jr5/jr5_prereg_v2_constants.json"
V2_LOCKED_STATUS = "locked"
V2_LOCK_BLOCK: tuple[int, int] = V2_RESERVED_SEED_RANGE
# Attempt 1 anchored the record before the A3 chamber fix and attempt 2 the
# record before the v2 attempt-binding fix (DEVIATIONS_V2, 2026-12-13);
# attempt 3 anchored the record before the engine-core settlement changes
# (DEVIATIONS_V2, 2026-12-19). The current record is locked under attempt 4.
# An anchor key is add-only, so attempts 1 to 3 stay on the commitments
# branch as history.
V2_LOCK_ATTEMPT = 4
V2_LOCK_DIGEST_PREFIX = "prereg_v2_record:"
_SHA40 = re.compile(r"^[0-9a-f]{40}$")


@dataclass(frozen=True)
class V2Lock:
    """A verified v2 lock: the record digest, the anchor commit and the pinned lock commit."""

    record_digest: str
    anchor_commit: str
    pinned_code_sha: str


_ACTIVE: contextvars.ContextVar[V2Lock | None] = contextvars.ContextVar("jr5_v2_lock", default=None)
_BLOCK: contextvars.ContextVar[str | None] = contextvars.ContextVar("jr5_v2_block", default=None)


def lock_anchor_digest(record_digest: str) -> str:
    """The digest string the lock anchor carries for a record digest."""

    return f"{V2_LOCK_DIGEST_PREFIX}{record_digest}"


def _git(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=False)


def _read_json(path: Path, what: str) -> Any:
    try:
        return json.loads(path.read_bytes().decode("utf-8"))
    except (OSError, ValueError) as exc:
        raise ConfigurationError(f"{what} is not readable at {path}.") from exc


def check_v2_lock(
    root: str | Path,
    *,
    commitments_repo: str | Path,
    remote: str,
    recorded_tip: str,
    branch: str = DEFAULT_BRANCH,
) -> V2Lock:
    """Return the verified ``V2Lock``; refuse unless every condition of the module docstring holds."""

    base = Path(root).resolve()
    record_digest = verify_v2_record(base)
    constants = _read_json(base / V2_CONSTANTS_RELPATH, "the v2 constants")
    if not isinstance(constants, dict) or constants.get("status") != V2_LOCKED_STATUS:
        raise ConfigurationError(
            f"PREREG v2 is not locked (constants status {constants.get('status') if isinstance(constants, dict) else None!r}); "
            "no v2 seed runs before the lock commit is merged and anchored."
        )
    if not isinstance(recorded_tip, str) or not _SHA40.match(recorded_tip):
        raise ConfigurationError("the v2 lock anchor commit is missing or not a 40-hex sha; no v2 seed runs.")
    info = verify_remote_anchor(
        commitments_repo,
        block=V2_LOCK_BLOCK,
        attempt=V2_LOCK_ATTEMPT,
        digest=lock_anchor_digest(record_digest),
        remote=remote,
        recorded_tip=recorded_tip,
        branch=branch,
    )
    repo = Path(commitments_repo).resolve()
    stored = json.loads(_git(repo, "show", f"{info['added_by']}:{info['rel']}").stdout or "{}")
    pinned = stored.get("pinned_code_sha")
    if not isinstance(pinned, str) or not _SHA40.match(pinned):
        raise ConfigurationError("the v2 lock anchor has no 40-hex pinned code sha.")
    if _git(base, "merge-base", "--is-ancestor", pinned, "HEAD").returncode != 0:
        raise ConfigurationError(f"the checkout does not contain the v2 lock commit {pinned}; no v2 seed runs.")
    at_lock = subprocess.run(
        ["git", "-C", str(base), "show", f"{pinned}:{V2_RECORD_RELPATH}"], capture_output=True, check=False
    )
    on_disk = (base / V2_RECORD_RELPATH).read_bytes()
    if at_lock.returncode != 0 or hashlib.sha256(at_lock.stdout).digest() != hashlib.sha256(on_disk).digest():
        raise ConfigurationError("the v2 record on disk is not the record of the anchored lock commit.")
    return V2Lock(record_digest=record_digest, anchor_commit=recorded_tip, pinned_code_sha=pinned)


@contextlib.contextmanager
def v2_lock_scope(lock: V2Lock) -> Iterator[V2Lock]:
    """Make ``lock`` the active v2 lock for the code run inside the block."""

    if not isinstance(lock, V2Lock):
        raise ConfigurationError("a v2 lock scope needs a verified V2Lock.")
    token = _ACTIVE.set(lock)
    try:
        yield lock
    finally:
        _ACTIVE.reset(token)


@contextlib.contextmanager
def v2_run_scope(lock: V2Lock, block_name: str) -> Iterator[V2Lock]:
    """A lock scope that also names the one v2 seed block the enclosed runs may boot."""

    if block_name not in V2_SEED_BLOCKS:
        raise ConfigurationError(f"{block_name!r} is not a v2 seed block.")
    with v2_lock_scope(lock):
        token = _BLOCK.set(block_name)
        try:
            yield lock
        finally:
            _BLOCK.reset(token)


def active_v2_block() -> str | None:
    """The v2 block of the enclosing ``v2_run_scope``, or None."""

    return _BLOCK.get() if _ACTIVE.get() is not None else None


def active_v2_lock() -> V2Lock | None:
    """The v2 lock of the enclosing ``v2_lock_scope``, or None."""

    return _ACTIVE.get()


def v1_refused_ranges(root: str | Path) -> tuple[tuple[str, int, int], ...]:
    """Every v1 sealed range and registered v1 block, read from the v1 constants."""

    constants = _read_json(Path(root) / V1_CONSTANTS_RELPATH, "the v1 constants")
    seeds = constants.get("seeds") if isinstance(constants, dict) else None
    if not isinstance(seeds, dict):
        raise ConfigurationError("the v1 constants have no seeds table.")
    out: list[tuple[str, int, int]] = []
    for name, value in sorted(seeds.items()):
        if name == "sealed_ranges":
            for pair in value:
                out.append(("v1 sealed range", int(pair[0]), int(pair[1])))
        else:
            out.append((f"v1 {name}", int(value[0]), int(value[1])))
    return tuple(out)


def check_v2_block_seeds(
    seeds: Sequence[object], block_name: str, lock: V2Lock | None, *, root: str | Path
) -> tuple[int, ...]:
    """Admit seeds of one named v2 block only, under a verified lock; refuse every v1 and sealed seed."""

    if not isinstance(lock, V2Lock):
        raise ConfigurationError("v2 seeds need a verified v2 lock (check_v2_lock); none was given.")
    # A V2Lock is a plain value, so one built by hand would pass the type
    # check; the record digest it names must be the one the checkout's frozen
    # record re-derives now.
    if verify_v2_record(Path(root)) != lock.record_digest:
        raise ConfigurationError("the v2 lock names another record digest than the checkout's record; refused.")
    if block_name not in V2_SEED_BLOCKS:
        raise ConfigurationError(f"{block_name!r} is not a v2 seed block.")
    chosen: list[int] = []
    for item in seeds:
        if isinstance(item, bool) or not isinstance(item, int):
            raise ConfigurationError(f"seed {item!r} is not an int.")
        chosen.append(item)
    if not chosen:
        raise ConfigurationError("no v2 seeds given.")
    refuse_jr5_low_sealed_seeds(chosen, context=f"JR5 v2 {block_name}")
    refused = v1_refused_ranges(root)
    first, last = V2_SEED_BLOCKS[block_name]
    for s in chosen:
        for what, lo, hi in refused:
            if lo <= s <= hi:
                raise ConfigurationError(f"seed {s} lies in the {what} {lo}-{hi}; a v2 run refuses it.")
        if not first <= s <= last:
            raise ConfigurationError(f"seed {s} is outside the v2 {block_name} block {first}-{last}.")
    if len(set(chosen)) != len(chosen):
        raise ConfigurationError("v2 seeds must not repeat.")
    return tuple(chosen)


# V2Lock carries the record digest as a check result, not a replay body, so it
# is registered as a non-replay-critical digest class, as the claim layer does
# for its own records.
def _register_digest_contracts() -> None:
    from codontrace.genesis.replay_integrity import register_noncritical_digest_class

    register_noncritical_digest_class(V2Lock)


_register_digest_contracts()
