"""JR5 preregistration v2: the one-command run chain (PREREG_V2 section 8 item 5).

Stages, in this order and no other: ``realised_w_pilot`` (14201-14240),
``horizon_pilot`` (14901-14930), ``e1`` (14101-14180), ``main`` (14001-14060).

Rules the chain enforces:
- Nothing starts before ``check_v2_lock`` accepts the lock (verified record,
  constants status ``locked``, the add-only lock anchor on the canonical
  commitments branch naming that record, and a lock commit the checkout
  contains). The chain only reads the anchor; it never writes one.
- A stage starts only when every earlier stage has a DONE marker that says it
  passed and whose output file still has the recorded sha256. The lock is
  checked again right before ``main``.
- A failed gate is final: the marker records the failure, the chain stops,
  and a restart stops at the same place. A refused stage (no reviewed runner,
  a guard that refuses) writes no marker and stops the chain too; a restart
  tries it again.
- Resumable: a stage with a passing marker is not re-run; inside a stage the
  runner resumes its own seeds (kept seed files re-verified).
- Each stage writes one output file; the chain copies it to the results
  folder as ``<stage>.json`` and logs progress to a live log, with no
  estimate in it.
- Seeds are never a parameter: every stage runs its whole registered v2 block,
  and the block is checked with ``check_v2_block_seeds`` under the lock.

The horizon, E1 and main runners live in jr5_v2_runners; ``default_stages``
wires them in after the realised-w pilot.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from codontrace.campaigns.jr5_v2 import V2_SEED_BLOCKS
from codontrace.campaigns.jr5_v2_lock import V2Lock, check_v2_block_seeds, check_v2_lock, v2_lock_scope
from codontrace.errors import ConfigurationError

__all__ = [
    "CHAIN_SCHEMA",
    "MAX_WORKERS",
    "STAGE_BLOCKS",
    "STAGE_ORDER",
    "ChainContext",
    "Stage",
    "StageOutcome",
    "StageRefused",
    "default_stages",
    "run_chain",
]

CHAIN_SCHEMA = "jr5_v2_chain_marker_v1"
STAGE_ORDER = ("realised_w_pilot", "horizon_pilot", "e1", "main")
STAGE_BLOCKS: dict[str, str] = {
    "realised_w_pilot": "realised_w_pilot",
    "horizon_pilot": "horizon_pilot",
    "e1": "e1_calibration",
    "main": "confirmatory",
}
MAX_WORKERS = 7


class StageRefused(ConfigurationError):
    """A stage that may not start (or has no reviewed runner); the chain stops without a marker."""


@dataclass(frozen=True)
class StageOutcome:
    """What a stage reports: whether its gate passed and the one output file it wrote."""

    passed: bool
    output: Path
    detail: Mapping[str, Any] = field(default_factory=dict)


@dataclass
class ChainContext:
    root: Path
    home: Path
    results: Path
    log_path: Path
    workers: int
    lock_check: Callable[[], V2Lock]
    lock: V2Lock | None = None
    extra: dict[str, Any] = field(default_factory=dict)

    def log(self, event: str, **fields: Any) -> None:
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        line = {"time": datetime.now(UTC).isoformat(timespec="seconds"), "event": event, **fields}
        with self.log_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(line, sort_keys=True) + "\n")
            fh.flush()
            os.fsync(fh.fileno())

    def stage_dir(self, name: str) -> Path:
        return self.home / "stages" / name

    def seeds(self, name: str) -> tuple[int, ...]:
        """The whole registered v2 block of a stage, admitted only under the verified lock."""

        first, last = V2_SEED_BLOCKS[STAGE_BLOCKS[name]]
        return check_v2_block_seeds(list(range(first, last + 1)), STAGE_BLOCKS[name], self.lock, root=self.root)


@dataclass(frozen=True)
class Stage:
    """One stage: ``run`` does the work; ``verify`` re-derives the gate from the stage's own records.

    ``verify(ctx, output)`` must recompute pass or fail from the stage
    directory and its anchor on the canonical commitments branch (remote
    required), and raise if anything does not match. A marker alone is never
    trusted: a stage without a verifier cannot be kept on resume.
    """

    name: str
    run: Callable[[ChainContext], StageOutcome]
    verify: Callable[[ChainContext, Path], bool] | None = None


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _marker_path(ctx: ChainContext, name: str) -> Path:
    return ctx.home / "state" / f"{name}.json"


def _atomic_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_bytes(json.dumps(payload, indent=1, sort_keys=True).encode("utf-8") + b"\n")
    os.replace(tmp, path)


def _read_marker(ctx: ChainContext, name: str) -> dict[str, Any] | None:
    path = _marker_path(ctx, name)
    if not path.exists():
        return None
    try:
        marker = json.loads(path.read_bytes().decode("utf-8"))
    except ValueError as exc:
        raise ConfigurationError(f"the {name} marker is not valid JSON; the chain stops.") from exc
    if not isinstance(marker, dict) or marker.get("schema") != CHAIN_SCHEMA or marker.get("stage") != name:
        raise ConfigurationError(f"the {name} marker is malformed; the chain stops.")
    if marker.get("lock_record_digest") != (ctx.lock.record_digest if ctx.lock else None):
        raise ConfigurationError(f"the {name} marker was written under another v2 lock; the chain stops.")
    output = Path(str(marker.get("output")))
    if not output.resolve().is_relative_to(ctx.stage_dir(name).resolve()):
        raise ConfigurationError(f"the {name} marker names an output outside home/stages/{name}; the chain stops.")
    if not output.is_file() or _sha256(output) != marker.get("output_sha256"):
        raise ConfigurationError(f"the {name} output changed or is missing since its marker was written.")
    if not isinstance(marker.get("passed"), bool):
        raise ConfigurationError(f"the {name} marker has no pass or fail.")
    return marker


def _verified_marker(ctx: ChainContext, stage: Stage) -> dict[str, Any] | None:
    """A kept marker whose gate the stage's verifier re-derives from its records and the remote anchor."""

    marker = _read_marker(ctx, stage.name)
    if marker is None:
        return None
    if stage.verify is None:
        raise ConfigurationError(
            f"{stage.name} has no verifier, so its kept marker cannot be trusted; the chain stops."
        )
    again = stage.verify(ctx, Path(str(marker["output"])))
    if again is not marker["passed"]:
        raise ConfigurationError(f"the {stage.name} marker disagrees with its re-verified gate; the chain stops.")
    return marker


def _check_order(stages: Sequence[Stage]) -> None:
    if tuple(s.name for s in stages) != STAGE_ORDER:
        raise ConfigurationError(f"the chain runs exactly the stages {STAGE_ORDER}, in that order.")


def run_chain(ctx: ChainContext, stages: Sequence[Stage]) -> dict[str, Any]:
    """Run or resume the chain; return a summary. Stops at the first failed gate or refused stage."""

    _check_order(stages)
    if isinstance(ctx.workers, bool) or not isinstance(ctx.workers, int) or not 1 <= ctx.workers <= MAX_WORKERS:
        raise ConfigurationError(f"workers must be an integer from 1 to {MAX_WORKERS}.")
    ctx.lock = ctx.lock_check()
    ctx.log("lock_ok", record_digest=ctx.lock.record_digest, anchor=ctx.lock.anchor_commit, workers=ctx.workers)
    summary: dict[str, Any] = {"stages": {}, "stopped_at": None, "complete": False}
    with v2_lock_scope(ctx.lock):
        verified: dict[str, bool] = {}
        for stage in stages:
            marker = _verified_marker(ctx, stage)
            if marker is not None:
                summary["stages"][stage.name] = "passed" if marker["passed"] else "failed"
                verified[stage.name] = bool(marker["passed"])
                if not marker["passed"]:
                    ctx.log("stopped", stage=stage.name, reason="gate failed earlier; a failed gate is final")
                    summary["stopped_at"] = stage.name
                    return summary
                ctx.log("stage_kept", stage=stage.name)
                continue
            if stage.name == "main":
                again = ctx.lock_check()
                if again != ctx.lock:
                    raise ConfigurationError("the v2 lock changed during the chain; main refuses.")
            # Only gates verified in this run count (a fresh pass or a
            # re-verified kept marker), never a marker file read on its own.
            for earlier in STAGE_ORDER[: STAGE_ORDER.index(stage.name)]:
                if verified.get(earlier) is not True:
                    raise ConfigurationError(f"{stage.name} refuses: the {earlier} gate has not passed.")
            ctx.log("stage_start", stage=stage.name)
            try:
                outcome = stage.run(ctx)
            except StageRefused as exc:
                ctx.log("stage_refused", stage=stage.name, reason=str(exc))
                summary["stages"][stage.name] = "refused"
                summary["stopped_at"] = stage.name
                summary["refused"] = str(exc)
                return summary
            except BaseException as exc:
                ctx.log("stage_error", stage=stage.name, error=type(exc).__name__, message=str(exc)[:500])
                raise
            if not isinstance(outcome, StageOutcome) or not isinstance(outcome.passed, bool):
                raise ConfigurationError(f"{stage.name} returned no stage outcome.")
            output = Path(outcome.output)
            if not output.is_file():
                raise ConfigurationError(f"{stage.name} wrote no output file.")
            ctx.results.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(output, ctx.results / f"{stage.name}.json")
            _atomic_json(
                _marker_path(ctx, stage.name),
                {
                    "schema": CHAIN_SCHEMA,
                    "stage": stage.name,
                    "passed": outcome.passed,
                    "output": str(output),
                    "output_sha256": _sha256(output),
                    "lock_record_digest": ctx.lock.record_digest,
                    "lock_anchor": ctx.lock.anchor_commit,
                    "finished": datetime.now(UTC).isoformat(timespec="seconds"),
                    "detail": json.loads(json.dumps(dict(outcome.detail))),
                },
            )
            summary["stages"][stage.name] = "passed" if outcome.passed else "failed"
            verified[stage.name] = outcome.passed
            ctx.log("stage_end", stage=stage.name, passed=outcome.passed, output_sha256=_sha256(output))
            if not outcome.passed:
                ctx.log("stopped", stage=stage.name, reason="gate failed; no later stage starts")
                summary["stopped_at"] = stage.name
                return summary
    summary["complete"] = True
    ctx.log("chain_complete")
    return summary


# ------------------------------------------------------------ real stages


def _committed_realised_w_run(
    ctx: ChainContext, out: Path, anchor: Path, seeds: Sequence[int], head: str
) -> str | None:
    """The commitments tip of a finished, anchored realised-w run in ``out``, or None when the block must run.

    A run counts as committed only when the sidecar names a pushed commitment
    (40-hex tip), run.json, commitment.json and manifest.json exist, run.json
    lists exactly this stage's seeds, and its pinned code sha is a commit the
    launched checkout contains. A run with no pushed commitment returns None,
    so the usual run (or resume) path applies; a malformed sidecar refuses.
    """

    from codontrace.campaigns import jr5_realised_w_pilot as pilot

    if not anchor.is_file():
        return None
    sidecar = json.loads(anchor.read_text(encoding="utf-8"))
    tip = sidecar.get("commitments_tip") if isinstance(sidecar, dict) else None
    if tip is None:
        return None
    if not isinstance(tip, str) or not pilot._SHA40.match(tip):
        raise ConfigurationError("the realised-w commitment sidecar has a malformed commitments tip.")
    if not all((out / name).is_file() for name in ("run.json", "commitment.json", "manifest.json")):
        raise ConfigurationError("the realised-w commitment was pushed but the run files are missing.")
    run_info = json.loads((out / "run.json").read_text(encoding="utf-8"))
    if not isinstance(run_info, dict) or run_info.get("seeds") != [int(s) for s in seeds]:
        raise ConfigurationError("the committed realised-w run does not list this stage's seeds.")
    pinned = run_info.get("pinned_code_sha")
    if (
        not isinstance(pinned, str)
        or not pilot._SHA40.match(pinned)
        or not pilot._is_ancestor(Path(ctx.root), pinned, head)
    ):
        raise ConfigurationError("the committed realised-w run was pinned to code the launched checkout lacks.")
    return tip


def _realised_w_stage(ctx: ChainContext) -> StageOutcome:
    """The v2 realised-w pilot: run (or resume) the block, push its commitment, then compute the gate."""

    from codontrace.campaigns import jr5_realised_w_pilot as pilot

    seeds = ctx.seeds("realised_w_pilot")
    repo = ctx.extra.get("commitments_repo")
    remote = ctx.extra.get("commitments_remote")
    head = ctx.extra.get("pinned_code_sha")
    if not repo or not remote or not head:
        raise StageRefused("the realised-w stage needs the commitments repo, remote and pinned code sha.")
    out = ctx.stage_dir("realised_w_pilot") / "run"
    anchor = ctx.stage_dir("realised_w_pilot") / "commitment.anchor.json"
    spec = pilot.v2_realised_w_pilot_spec(pilot.load_realised_w_pilot_spec(ctx.root))
    committed = _committed_realised_w_run(ctx, out, anchor, seeds, head)
    if committed is not None:
        # The block already ran and its commitment is on the commitments branch:
        # no seed runs again; write_pilot_gate re-verifies every file, the
        # commitment and the remote anchor before it computes the decision.
        ctx.log("realised_w_committed", seeds=len(seeds), commitments_tip=committed)
    else:
        ctx.log("realised_w_run", seeds=len(seeds), first=seeds[0], last=seeds[-1], workers_used=ctx.workers)
        pilot.run_pilot(
            out,
            mode=pilot.MODE_PILOT,
            root=ctx.root,
            spec=spec,
            anchor=anchor,
            commitments_repo=repo,
            commitments_remote=remote,
            pinned_code_sha=head,
            workers=ctx.workers,
        )
    gate = pilot.write_pilot_gate(
        out, anchor=anchor, spec=spec, commitments_repo=repo, commitments_remote=remote, require_remote=True
    )
    passed = gate.get("pilot_passed")
    if not isinstance(passed, bool):
        raise ConfigurationError("the realised-w gate wrote no pass or fail.")
    return StageOutcome(passed=passed, output=out / "result.json", detail={"seeds": len(seeds)})


def _realised_w_verify(ctx: ChainContext, output: Path) -> bool:
    """Re-derive the realised-w gate: manifest, withheld commitment, remote anchor (required), recomputed decision."""

    from codontrace.campaigns import jr5_realised_w_pilot as pilot

    out = ctx.stage_dir("realised_w_pilot") / "run"
    if output.resolve() != (out / "result.json").resolve():
        raise ConfigurationError("the realised-w marker does not name the stage's result.json.")
    repo = ctx.extra.get("commitments_repo")
    remote = ctx.extra.get("commitments_remote")
    if not repo or not remote:
        raise ConfigurationError("re-verifying the realised-w gate needs the commitments repo and remote.")
    spec = pilot.v2_realised_w_pilot_spec(pilot.load_realised_w_pilot_spec(ctx.root))
    checked = pilot.verify_gate_result(
        out,
        anchor=ctx.stage_dir("realised_w_pilot") / "commitment.anchor.json",
        spec=spec,
        commitments_repo=repo,
        commitments_remote=remote,
        require_remote=True,
    )
    passed = checked.get("pilot_passed")
    if not isinstance(passed, bool):
        raise ConfigurationError("the re-verified realised-w gate has no pass or fail.")
    return passed


def default_stages(job_runner: Callable[[dict[str, Any]], dict[str, Any]] | None = None) -> tuple[Stage, ...]:
    """The four v2 stages: realised-w pilot, horizon pilot, E1 and main (jr5_v2_runners).

    ``job_runner`` replaces the engine job of the last three (tests pass a
    fake engine); the default boots the engine.
    """

    from codontrace.campaigns import jr5_v2_runners as runners

    job = runners.real_job if job_runner is None else job_runner
    return (
        Stage("realised_w_pilot", _realised_w_stage, _realised_w_verify),
        Stage("horizon_pilot", runners.horizon_stage(job), runners.horizon_verify(job)),
        Stage("e1", runners.e1_stage(job), runners.e1_verify(job)),
        Stage("main", runners.main_stage(job), runners.main_verify(job)),
    )


def lock_checker(root: Path, *, commitments_repo: Path, remote: str, recorded_tip: str) -> Callable[[], V2Lock]:
    def check() -> V2Lock:
        return check_v2_lock(root, commitments_repo=commitments_repo, remote=remote, recorded_tip=recorded_tip)

    return check
