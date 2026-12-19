"""JR5 preregistration v2: the horizon-pilot, E1 and confirmatory stage runners.

Each stage runs its whole registered v2 block inside ``v2_run_scope`` (the
verified lock and that one block), writes one atomic, content-addressed run
record per job, resumes by re-verifying kept records, pushes its commitment
anchor before any gate reads the records, and returns one output file to the
chain (jr5_v2_chain).

- ``horizon_pilot`` (14901-14930, PREREG_V2 section 6): per seed and N the
  pressured probe (E2 ``copassaged_high``) and the absent probe (E2
  ``none``), 200 generations, with the birth-rank sign per generation. The
  per-seed fitness delay is the first generation where the two signs differ
  (genesis.rq_mechanism_v2_phase6.fitness_response_delay). A seed whose probe
  population dies out is recorded with its extinction generation, left out
  of the delay and counted toward the cap of 20 percent of the block per N;
  above the cap the gate fails closed and nothing is imputed. The fitness
  delay of N is the median over the kept seeds with a measurable delay; H =
  max(100, ceil(max(host replacement, parasite replacement, delay))) over
  both N, cap 200, refused above and never shortened. Host replacement is 1
  (checked every generation: no parent survives a step) and parasite
  replacement is 1 (k = 1, one passage per generation). Extinctions are
  reported only and tune nothing.
- ``e1`` (14101-14180, PREREG_V2 gap 1): four (m, N) cells, m = 0.5 on the
  first 40 seeds and m = 0.25 on the last 40, at N = 200 (gated) and 50
  (reported). Each cell has its own commitment key (the block plus a cell
  suffix). All four plan anchors (design digest, seeds, T) are pushed before
  the first seed; after the runs each cell's withheld fits get their own
  anchor, then jr5_e1_gate.evaluate_e1_gate (v2 seed split) decides.
- ``main`` (14001-14060, PREREG_V2 section 7): every confirmatory cell on the
  same 60-seed vector at the horizon the horizon stage anchored; the
  copassaged runs finish before the frozen replays that read their contact
  archives. ``main_gate`` refuses unless the lock anchor matches the one the
  chain was started with and every earlier gate passed. The run records are
  committed by one anchor; the verdict step reads them afterwards.
"""

from __future__ import annotations

import errno
import json
import math
import multiprocessing
import os
import secrets
import statistics
import time
from collections.abc import Callable, Mapping, Sequence
from concurrent.futures import FIRST_COMPLETED, Future, ProcessPoolExecutor, wait
from dataclasses import replace
from pathlib import Path
from typing import Any

from codontrace.campaigns.jr5_v2 import V2_SEED_BLOCKS
from codontrace.campaigns.jr5_v2_chain import STAGE_ORDER, ChainContext, StageOutcome, StageRefused
from codontrace.campaigns.jr5_v2_hp import HPCell, PoolSchedule, confirmatory_cells, e2_cells, verify_record
from codontrace.campaigns.jr5_v2_lock import V2Lock, v2_run_scope
from codontrace.errors import ConfigurationError
from codontrace.genesis.canonical import canonical_digest

__all__ = [
    "E1_CELLS",
    "HORIZON_CAP_FRACTION",
    "HORIZON_PROBE_GENERATIONS",
    "JobRunner",
    "e1_cell_key",
    "e1_stage",
    "horizon_decision",
    "horizon_stage",
    "main_gate",
    "main_stage",
    "real_job",
    "registered_e2_family",
    "e1_verify",
    "horizon_verify",
    "main_verify",
    "run_jobs",
]

HORIZON_PROBE_GENERATIONS = 200
HORIZON_FLOOR = 100
HORIZON_CAP = 200
HORIZON_CAP_FRACTION = 0.2
E1_CELLS: tuple[tuple[float, int], ...] = ((0.5, 200), (0.25, 200), (0.5, 50), (0.25, 50))
E1_GENERATIONS: Mapping[float, int] = {0.5: 5, 0.25: 11}
E1_RUN_SCHEMA = "jr5_v2_e1_run_v1"
STAGE_SCHEMA = "jr5_v2_stage_result_v1"

JobRunner = Callable[[dict[str, Any]], dict[str, Any]]

# ------------------------------------------------------------------ jobs

_SCOPE: tuple[V2Lock, str] | None = None


def _init_worker(lock: V2Lock, block: str) -> None:
    global _SCOPE
    _SCOPE = (lock, block)


def real_job(job: dict[str, Any]) -> dict[str, Any]:
    """Run one job in the engine, inside the run scope the worker was started with."""

    from codontrace.campaigns import jr5_realised_w_pilot as rw
    from codontrace.campaigns import jr5_v2_hp as hp

    if _SCOPE is None:
        raise ConfigurationError("a v2 job runs only in a worker started with the lock and its block.")
    lock, block = _SCOPE
    with v2_run_scope(lock, block):
        if job["kind"] == "hp":
            cell = _cell_from(job["cell"])
            source = None
            if job.get("source_path"):
                src = json.loads(Path(job["source_path"]).read_bytes().decode("utf-8"))
                verify_record(src)
                source = PoolSchedule.from_record(src["contact_archive"])
                if source.digest != src["contact_archive_digest"]:
                    raise ConfigurationError("the copassaged record's archive digest disagrees; the replay refuses.")
            return hp.run_hp(
                cell,
                int(job["seed"]),
                int(job["horizon"]),
                mode=rw.MODE_V2_RUN,
                source=source,
                signs=bool(job.get("signs")),
            )
        if job["kind"] == "e1":
            spec = rw.v2_realised_w_pilot_spec(rw.load_realised_w_pilot_spec())
            spec = replace(spec, sex_ratio=float(job["m"]))
            fit_module, _ = rw.load_fit(spec)
            design = hp.v2_design(int(job["host_n"]))
            rows, fit = rw._run_seed(
                spec,
                design,
                int(job["seed"]),
                int(job["host_n"]),
                int(job["horizon"]),
                fit_module,
                lambda _row, _checked: None,
                rw.MODE_V2_RUN,
            )
            return _seal(
                {
                    "schema": E1_RUN_SCHEMA,
                    "cell_key": job["cell_key"],
                    "seed": int(job["seed"]),
                    "host_n": int(job["host_n"]),
                    "m": float(job["m"]),
                    "horizon": int(job["horizon"]),
                    "fit": fit,
                    "rows_digest": canonical_digest({"rows": rows}, prefix="jr5_v2_e1_rows"),
                }
            )
        raise ConfigurationError(f"unknown job kind {job['kind']!r}.")


def _cell_to(cell: HPCell) -> dict[str, Any]:
    return {
        "experiment": cell.experiment,
        "mating": cell.mating,
        "parasite": cell.parasite,
        "virulence": cell.virulence,
        "host_n": cell.host_n,
        "sex_ratio": cell.sex_ratio,
        "host_mutation": cell.host_mutation,
        "recombination_off": cell.recombination_off,
        "migration": cell.migration,
        "levels": [list(x) for x in cell.levels],
    }


def _cell_from(data: Mapping[str, Any]) -> HPCell:
    d = dict(data)
    d["levels"] = tuple((str(k), v) for k, v in d["levels"])
    return HPCell(**d)


def _seal(record: dict[str, Any]) -> dict[str, Any]:
    body = {k: v for k, v in record.items() if k != "sha256"}
    record["sha256"] = canonical_digest(body, prefix="jr5_v2_job").split(":", 1)[-1]
    return record


def _verify_job_record(record: Mapping[str, Any], job: Mapping[str, Any]) -> None:
    if record.get("schema") == E1_RUN_SCHEMA:
        body = {k: v for k, v in record.items() if k != "sha256"}
        if canonical_digest(body, prefix="jr5_v2_job").split(":", 1)[-1] != record.get("sha256"):
            raise ConfigurationError("E1 run record sha256 does not address its content.")
    else:
        verify_record(record)
    if record.get("cell_key") != job["cell_key"] or record.get("seed") != job["seed"]:
        raise ConfigurationError(f"run record {job['job_id']} does not belong to its job.")
    if record.get("horizon") != job["horizon"]:
        raise ConfigurationError(f"run record {job['job_id']} was run at another horizon.")


def _fsync_dir(directory: Path) -> None:
    """Flush directory metadata so an atomic replace survives power loss on POSIX."""

    if os.name == "nt":
        return
    flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0)
    fd = os.open(str(directory), flags)
    try:
        os.fsync(fd)
    except OSError as exc:
        if exc.errno not in (errno.EINVAL, errno.EBADF, errno.EROFS):
            raise
    finally:
        os.close(fd)


def _atomic(path: Path, payload: Mapping[str, Any]) -> None:
    """Persist JSON atomically via fsync(tmp) -> os.replace -> fsync(dir)."""

    path.parent.mkdir(parents=True, exist_ok=True)
    data = json.dumps(payload, sort_keys=True, allow_nan=False).encode("utf-8") + b"\n"
    tmp = path.with_name(f".{path.name}.{os.getpid()}.{time.monotonic_ns()}.{secrets.token_hex(6)}.tmp")
    try:
        with tmp.open("wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp, path)
        _fsync_dir(path.parent)
    except BaseException:
        try:
            tmp.unlink(missing_ok=True)
        except OSError:
            pass
        raise


def _shutdown_pool_fail_fast(pool: ProcessPoolExecutor) -> None:
    """Stop a worker pool immediately on failure without blocking on sibling jobs."""

    pool.shutdown(wait=False, cancel_futures=True)
    procs = getattr(pool, "_processes", None)
    if isinstance(procs, Mapping):
        for proc in list(procs.values()):
            if proc.is_alive():
                proc.terminate()
        for proc in list(procs.values()):
            proc.join(timeout=2.0)


def _load(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_bytes().decode("utf-8"))
    if not isinstance(data, dict):
        raise ConfigurationError(f"{path} is not a JSON object.")
    return data


def run_jobs(
    ctx: ChainContext,
    stage: str,
    jobs: Sequence[dict[str, Any]],
    runner: JobRunner,
    *,
    verify_only: bool = False,
) -> dict[str, dict[str, Any]]:
    """Run (or resume) ``jobs`` with up to ``ctx.workers`` processes; return the verified record of every job.

    Records go to ``<stage dir>/runs/<job id>.json``. A kept record is
    re-verified against its job; a malformed one stops the stage. One worker
    runs in this process; more use a spawn pool started with the lock and
    the block. The first failure stops the pool (fail fast). ``verify_only``
    runs nothing and refuses when a record is missing (resume verification).
    """

    if ctx.lock is None:
        raise ConfigurationError("jobs run only under the verified v2 lock.")
    block = _block_of(stage)
    runs = ctx.stage_dir(stage) / "runs"
    out: dict[str, dict[str, Any]] = {}
    todo: list[dict[str, Any]] = []
    ids = [j["job_id"] for j in jobs]
    if len(set(ids)) != len(ids):
        raise ConfigurationError("job ids collide.")
    for job in jobs:
        path = runs / f"{job['job_id']}.json"
        if path.exists():
            record = _load(path)
            _verify_job_record(record, job)
            out[job["job_id"]] = record
        else:
            todo.append(job)
    if verify_only:
        if todo:
            raise ConfigurationError(f"{stage} is missing {len(todo)} run records; its gate cannot be re-verified.")
        return out
    status_path = ctx.stage_dir(stage) / "status.json"
    initial_kept = len(out)

    def write_status(
        state: str,
        *,
        last_job_id: str | None = None,
        failed_job_id: str | None = None,
        error: str | None = None,
        message: str | None = None,
    ) -> None:
        payload: dict[str, Any] = {
            "stage": stage,
            "state": state,
            "total": len(jobs),
            "done": len(out),
            "kept": initial_kept,
            "remaining": len(jobs) - len(out),
            "workers": ctx.workers,
        }
        if last_job_id is not None:
            payload["last_job_id"] = last_job_id
        if failed_job_id is not None:
            payload["failed_job_id"] = failed_job_id
        if error is not None:
            payload["error"] = error
        if message is not None:
            payload["message"] = message
        _atomic(status_path, payload)

    ctx.log("jobs", stage=stage, total=len(jobs), kept=initial_kept, todo=len(todo), workers=ctx.workers)
    write_status("completed" if not todo else "running")

    def keep(job: Mapping[str, Any], record: dict[str, Any]) -> None:
        _verify_job_record(record, job)
        job_id = str(job["job_id"])
        _atomic(runs / f"{job_id}.json", record)
        out[job_id] = record
        write_status("completed" if len(out) == len(jobs) else "running", last_job_id=job_id)
        if len(out) % 10 == 0 or len(out) == len(jobs):
            ctx.log("progress", stage=stage, done=len(out), total=len(jobs))

    if not todo:
        return out
    if ctx.workers == 1 or len(todo) <= 1:
        _init_worker(ctx.lock, block)
        for job in todo:
            try:
                record = runner(job)
            except BaseException as exc:
                job_id = str(job["job_id"])
                write_status(
                    "failed",
                    failed_job_id=job_id,
                    error=type(exc).__name__,
                    message=str(exc)[:500],
                )
                ctx.log(
                    "job_failed",
                    stage=stage,
                    job=job_id,
                    error=type(exc).__name__,
                    message=str(exc)[:500],
                )
                raise
            keep(job, record)
        return out
    pool = ProcessPoolExecutor(
        max_workers=min(ctx.workers, len(todo)),
        mp_context=multiprocessing.get_context("spawn"),
        initializer=_init_worker,
        initargs=(ctx.lock, block),
    )
    pending: set[Future[dict[str, Any]]] = set()
    failed = False
    try:
        futures: dict[Future[dict[str, Any]], dict[str, Any]] = {
            pool.submit(runner, job): job for job in todo
        }
        pending = set(futures)
        while pending:
            done, pending = wait(pending, return_when=FIRST_COMPLETED)
            for fut in done:
                fut_exc = fut.exception()
                if fut_exc is not None:
                    failed = True
                    for other in pending:
                        other.cancel()
                    job_id = str(futures[fut]["job_id"])
                    write_status(
                        "failed",
                        failed_job_id=job_id,
                        error=type(fut_exc).__name__,
                        message=str(fut_exc)[:500],
                    )
                    ctx.log(
                        "job_failed",
                        stage=stage,
                        job=job_id,
                        error=type(fut_exc).__name__,
                        message=str(fut_exc)[:500],
                    )
                    _shutdown_pool_fail_fast(pool)
                    raise fut_exc
                keep(futures[fut], fut.result())
    except BaseException:
        if not failed:
            failed = True
            for other in pending:
                other.cancel()
            _shutdown_pool_fail_fast(pool)
        raise
    finally:
        if not failed:
            pool.shutdown(wait=True)
    return out


def _block_of(stage: str) -> str:
    from codontrace.campaigns.jr5_v2_chain import STAGE_BLOCKS

    return STAGE_BLOCKS[stage]


class _Anchors:
    """Push mode (``recorded`` None) pushes each anchor; verify mode checks the recorded anchor commits on the remote.

    Verify mode re-derives every digest from the kept records and requires
    the anchor the stage recorded for it on the canonical commitments branch
    (the remote is mandatory), so a resumed gate never rests on a local file.
    """

    def __init__(self, ctx: ChainContext, recorded: Mapping[str, Any] | None) -> None:
        repo, remote = ctx.extra.get("commitments_repo"), ctx.extra.get("commitments_remote")
        if not repo or not remote:
            raise StageRefused("this stage needs the commitments repo and remote.")
        self.repo, self.remote = str(repo), str(remote)
        self.head = ctx.extra.get("pinned_code_sha")
        self.recorded = recorded
        self.made: dict[str, str] = {}

    def __call__(self, block_name: str, digest: str, cell: str | None = None) -> str:
        from codontrace.campaigns.jr5_commitments import record_and_push, verify_remote_anchor

        key = cell or "block"
        if self.recorded is None:
            if not self.head:
                raise StageRefused("this stage needs the pinned code sha to push its anchor.")
            out = record_and_push(
                self.repo,
                block=V2_SEED_BLOCKS[block_name],
                attempt=1,
                digest=digest,
                pinned_code_sha=str(self.head),
                remote=self.remote,
                cell=cell,
            )
            commit = str(out["commit"])
        else:
            commit = str(self.recorded.get(key) or "")
            verify_remote_anchor(
                self.repo,
                block=V2_SEED_BLOCKS[block_name],
                attempt=1,
                digest=digest,
                remote=self.remote,
                recorded_tip=commit,
                cell=cell,
            )
        self.made[key] = commit
        return commit


def _finish(ctx: ChainContext, stage: str, body: dict[str, Any], stored: Mapping[str, Any] | None) -> tuple[Path, str]:
    """Write the stage output (run mode) or require the stored output to equal the recomputed one (verify mode)."""

    body = {
        "schema": STAGE_SCHEMA,
        "stage": stage,
        "lock_record_digest": ctx.lock.record_digest if ctx.lock else None,
        **body,
    }
    body["digest"] = canonical_digest(body, prefix=f"jr5_v2_{stage}")
    path = ctx.stage_dir(stage) / "result.json"
    if stored is None:
        _atomic(path, body)
    elif json.loads(json.dumps(body)) != dict(stored):
        raise ConfigurationError(f"the {stage} output does not match a recomputation from its records and anchors.")
    return path, str(body["digest"])


def _stored(ctx: ChainContext, stage: str, output: Path) -> dict[str, Any]:
    path = ctx.stage_dir(stage) / "result.json"
    if output.resolve() != path.resolve():
        raise ConfigurationError(f"the {stage} marker does not name the stage's result.json.")
    return _load(path)


# --------------------------------------------------------------- horizon


def horizon_decision(
    probes: Mapping[int, Mapping[int, tuple[Mapping[str, Any], Mapping[str, Any]]]], block_size: int
) -> dict[str, Any]:
    """The horizon gate from the probe records: ``probes[N][seed] = (pressured, absent)``.

    Extinct seeds (either probe extinct) are excluded and listed with their
    extinction generation; above floor(0.2 x block) per N the gate fails.
    Nothing is imputed. Fitness delay of N: median of the measurable delays
    of the kept seeds (None if none is measurable). H = max(100, ceil(max(1,
    1, delays))); above 200 the gate fails (refused, never shortened).
    """

    from codontrace.claimgate.jr5_v2_e2 import exclusion_cap
    from codontrace.genesis.rq_mechanism_v2_phase6 import fitness_response_delay

    cap = exclusion_cap(block_size, HORIZON_CAP_FRACTION)
    per_n: dict[str, Any] = {}
    passed = True
    delays_all: list[float] = []
    for n in sorted(probes, reverse=True):
        extinct = []
        delays: dict[str, int | None] = {}
        for seed in sorted(probes[n]):
            pressured, absent = probes[n][seed]
            gone = [
                (name, r["extinction_generation"])
                for name, r in (("pressured", pressured), ("absent", absent))
                if r["extinct"]
            ]
            if gone:
                extinct.append({"seed": seed, "extinct_at": {name: g for name, g in gone}})
                continue
            got = fitness_response_delay(absent["signs"], pressured["signs"])
            delays[str(seed)] = got["delay"] if got["measurable"] else None  # type: ignore[assignment]
        measurable = [d for d in delays.values() if d is not None]
        median = float(statistics.median(measurable)) if measurable else None
        over = len(extinct) > cap
        passed = passed and not over
        if median is not None:
            delays_all.append(median)
        per_n[str(n)] = {
            "seeds": len(probes[n]),
            "extinct": extinct,
            "cap": cap,
            "cap_exceeded": over,
            "delays": delays,
            "fitness_delay": median,
        }
    horizon = max(HORIZON_FLOOR, math.ceil(max([1.0, 1.0, *delays_all])))
    if horizon > HORIZON_CAP:
        passed = False
    return {
        "per_n": per_n,
        "host_replacement": 1,
        "parasite_replacement": 1,
        "fitness_delay": max(delays_all) if delays_all else None,
        "horizon": horizon if horizon <= HORIZON_CAP else None,
        "horizon_uncapped": horizon,
        "passed": passed,
    }


def _horizon(ctx: ChainContext, runner: JobRunner, stored: Mapping[str, Any] | None) -> StageOutcome:
    seeds = ctx.seeds("horizon_pilot")
    jobs: list[dict[str, Any]] = []
    keys: dict[int, tuple[str, str]] = {}
    for n in (200, 50):
        pressured = next(c for c in e2_cells(n) if c.parasite == "copassaged" and c.virulence == "high")
        absent = next(c for c in e2_cells(n) if c.parasite == "none")
        keys[n] = (pressured.key, absent.key)
        for seed in seeds:
            for c in (pressured, absent):
                jobs.append(
                    {
                        "job_id": f"{c.key}__s{seed}",
                        "kind": "hp",
                        "cell": _cell_to(c),
                        "cell_key": c.key,
                        "seed": seed,
                        "horizon": HORIZON_PROBE_GENERATIONS,
                        "signs": True,
                    }
                )
    records = run_jobs(ctx, "horizon_pilot", jobs, runner, verify_only=stored is not None)
    probes = {n: {s: (records[f"{keys[n][0]}__s{s}"], records[f"{keys[n][1]}__s{s}"]) for s in seeds} for n in keys}
    decision = horizon_decision(probes, len(seeds))
    runs_digest = canonical_digest({k: records[k]["sha256"] for k in sorted(records)}, prefix="jr5_v2_horizon_runs")
    anchored = canonical_digest({"runs": runs_digest, "decision": decision}, prefix="jr5_v2_horizon")
    anchor = _Anchors(ctx, None if stored is None else {"block": stored.get("anchor_commit")})
    commit = anchor("horizon_pilot", anchored)
    out, _ = _finish(
        ctx,
        "horizon_pilot",
        {
            "seeds": list(seeds),
            "runs_digest": runs_digest,
            "anchored_digest": anchored,
            "anchor_commit": commit,
            **decision,
        },
        stored,
    )
    return StageOutcome(
        passed=bool(decision["passed"]), output=out, detail={"horizon": decision["horizon"], "jobs": len(jobs)}
    )


def horizon_stage(runner: JobRunner = real_job) -> Callable[[ChainContext], StageOutcome]:
    return lambda ctx: _horizon(ctx, runner, None)


def horizon_verify(runner: JobRunner = real_job) -> Callable[[ChainContext, Path], bool]:
    return lambda ctx, output: _horizon(ctx, runner, _stored(ctx, "horizon_pilot", output)).passed


# -------------------------------------------------------------------- E1


def e1_cell_key(m: float, n: int) -> str:
    """Commitment cell suffix of one E1 cell, e.g. ``m0.5-n200``."""

    return f"m{m}-n{n}"


def _e1(ctx: ChainContext, runner: JobRunner, stored: Mapping[str, Any] | None) -> StageOutcome:
    from codontrace.campaigns import jr5_e1_gate as gate
    from codontrace.campaigns.jr5_v2_hp import v2_design

    seeds = ctx.seeds("e1")
    split = {m: range(first, last + 1) for m, first, last in gate.v2_e1_seed_split()}
    if sorted(s for r in split.values() for s in r) != list(seeds):
        raise ConfigurationError("the v2 E1 seed split does not cover the E1 block.")
    plan = {
        e1_cell_key(m, n): {
            "m": m,
            "host_n": n,
            "generations": E1_GENERATIONS[m],
            "seeds": [split[m][0], split[m][-1]],
            "design_digest": v2_design(n).digest(),
        }
        for m, n in E1_CELLS
    }
    # Every cell's plan is anchored before the first seed runs. A restart
    # pushes the same digests again, which the commitments branch accepts as
    # idempotent and answers with the commit that first added each anchor.
    plan_anchor = _Anchors(ctx, None if stored is None else stored.get("plan_anchors", {}))
    anchors = {
        key: plan_anchor("e1_calibration", canonical_digest(entry, prefix="jr5_v2_e1_plan"), key)
        for key, entry in plan.items()
    }
    ctx.log("e1_plan_anchored", cells=sorted(anchors))
    jobs: list[dict[str, Any]] = [
        {
            "job_id": f"e1__{e1_cell_key(m, n)}__s{s}",
            "kind": "e1",
            "cell_key": e1_cell_key(m, n),
            "m": m,
            "host_n": n,
            "seed": s,
            "horizon": E1_GENERATIONS[m],
        }
        for m, n in E1_CELLS
        for s in split[m]
    ]
    records = run_jobs(ctx, "e1", jobs, runner, verify_only=stored is not None)
    fits_anchor = _Anchors(ctx, None if stored is None else stored.get("fits_anchors", {}))
    cells: dict[tuple[float, int], list[Any]] = {}
    fits_commits: dict[str, str] = {}
    withheld = ctx.stage_dir("e1") / "withheld"
    withheld.mkdir(mode=0o700, parents=True, exist_ok=True)
    for m, n in E1_CELLS:
        key = e1_cell_key(m, n)
        fits = {str(j["seed"]): records[j["job_id"]]["fit"] for j in jobs if j["cell_key"] == key}
        if stored is None:
            _atomic(withheld / f"{key}.json", fits)
        fits_commits[key] = fits_anchor(
            "e1_calibration", canonical_digest({"cell": key, "fits": fits}, prefix="jr5_v2_e1_fits"), f"{key}.fits"
        )
        cells[(m, n)] = [
            gate.E1Population(
                seed=int(s),
                log_w=f.get("log_w"),
                fixed_generation=f.get("fixed_generation"),
                lost_generation=f.get("lost_generation"),
                extinct_generation=f.get("population_lost_generation"),
            )
            for s, f in sorted(fits.items())
        ]
    fits_commits = {k.removesuffix(".fits"): v for k, v in fits_anchor.made.items()}
    spec = replace(gate.load_e1_gate_spec(), seed_split=gate.v2_e1_seed_split())
    result = gate.evaluate_e1_gate(spec, cells, v2=True)
    out, _ = _finish(
        ctx,
        "e1",
        {
            "plan": plan,
            "plan_anchors": anchors,
            "fits_anchors": {f"{k}.fits": v for k, v in fits_commits.items()},
            "gate": result.to_record(),
        },
        stored,
    )
    return StageOutcome(passed=not result.instrument_failure, output=out, detail={"jobs": len(jobs)})


def e1_stage(runner: JobRunner = real_job) -> Callable[[ChainContext], StageOutcome]:
    return lambda ctx: _e1(ctx, runner, None)


def e1_verify(runner: JobRunner = real_job) -> Callable[[ChainContext, Path], bool]:
    return lambda ctx, output: _e1(ctx, runner, _stored(ctx, "e1", output)).passed


# ------------------------------------------------------------------ main


def main_gate(ctx: ChainContext) -> int:
    """Refuse main unless the lock anchor is the one the chain was started with and every earlier gate passed.

    Returns the horizon the horizon stage anchored (its anchor is verified
    on the canonical branch).
    """

    from codontrace.campaigns.jr5_commitments import verify_remote_anchor

    expected = ctx.extra.get("lock_anchor_commit")
    if ctx.lock is None or not expected or ctx.lock.anchor_commit != expected:
        raise StageRefused("main refuses: the v2 lock anchor does not match the one the chain was started with.")
    for earlier in STAGE_ORDER[: STAGE_ORDER.index("main")]:
        marker = ctx.home / "state" / f"{earlier}.json"
        if not marker.is_file() or _load(marker).get("passed") is not True:
            raise StageRefused(f"main refuses: the {earlier} gate has not passed.")
    horizon_out = _load(ctx.stage_dir("horizon_pilot") / "result.json")
    if horizon_out.get("passed") is not True or not isinstance(horizon_out.get("horizon"), int):
        raise StageRefused("main refuses: the horizon gate has no passing horizon.")
    body = {k: v for k, v in horizon_out.items() if k != "digest"}
    if canonical_digest(body, prefix="jr5_v2_horizon_pilot") != horizon_out.get("digest"):
        raise StageRefused("main refuses: the horizon output does not match its digest.")
    repo, remote = ctx.extra.get("commitments_repo"), ctx.extra.get("commitments_remote")
    if not repo or not remote:
        raise StageRefused("main needs the commitments repo and remote.")
    verify_remote_anchor(
        repo,
        block=V2_SEED_BLOCKS["horizon_pilot"],
        attempt=1,
        digest=str(horizon_out["anchored_digest"]),
        remote=str(remote),
        recorded_tip=str(horizon_out["anchor_commit"]),
    )
    horizon = int(horizon_out["horizon"])
    if not HORIZON_FLOOR <= horizon <= HORIZON_CAP:
        raise StageRefused("main refuses: the anchored horizon is outside [100, 200].")
    return horizon


def registered_e2_family(
    records: Mapping[str, Mapping[str, Any]], horizon: int, seeds: Sequence[int]
) -> dict[str, Any]:
    """The E2 family on the final v2 rule, called with the registered paired t test and BCa interval.

    Contrast e2_N<N>_<v>: copassaged_<v> minus fixed_<v> at N, per seed on
    the v2 extinction path (jr5_v2_e2). Holm over the four contrasts ordered
    by the intersection-union p; at step k each analysis is called by the
    registered agreement rule (t test at alpha / (m - k) and the BCa interval
    at the step's level, both rejecting in the same direction).
    """

    from codontrace.claimgate import jr5_v2_e2 as e2
    from codontrace.claimgate.jr5_verdict import jr5_constants

    k = jr5_constants()
    cap = float(k["gate_e1"]["exclusion_cap_fraction"])
    boot = k["e2"]["bootstrap"]
    p_fn, call_at_level = e2.registered_calls(boot)
    contrasts: dict[str, Any] = {}
    reports: dict[str, Any] = {}
    for n in (200, 50):
        for v in ("low", "high"):

            def cell(name: str) -> Any:
                key = next(c.key for c in e2_cells(n) if c.levels[1][1] == name)
                runs = [_to_run(records[f"{key}__s{s}"]) for s in seeds]
                return e2.v2_e2_cell(runs, horizon=horizon, cap_fraction=cap)

            contrast = e2.v2_e2_contrast(cell(f"copassaged_{v}"), cell(f"fixed_{v}"))
            name = f"e2_N{n}_{v}"
            contrasts[name] = contrast
            reports[name] = {
                "extinction_discordance": e2.extinction_discordance(contrast),
                "report_same_score": contrast.get("report_same_score"),
            }
    holm = e2.v2_e2_holm(
        contrasts,
        p_fn=p_fn,
        call_at_level=call_at_level,
        family_alpha=float(k["multiplicity"]["family_alpha"]),
        levels=[float(x) for x in boot["ci_level_by_holm_step"]],
        cap_fraction=cap,
    )
    out: dict[str, Any] = json.loads(json.dumps({"holm": holm, "reports": reports}))
    return out


def _to_run(record: Mapping[str, Any]) -> Any:
    from codontrace.campaigns.jr5_v2_hp import to_v2_e2_run

    return to_v2_e2_run(record)


def _main(ctx: ChainContext, runner: JobRunner, stored: Mapping[str, Any] | None) -> StageOutcome:
    horizon = main_gate(ctx)
    seeds = ctx.seeds("main")
    cells = confirmatory_cells()
    first = [c for c in cells if c.parasite != "frozen_replay"]
    replay = [c for c in cells if c.parasite == "frozen_replay"]

    def jobs_for(group: Sequence[HPCell]) -> list[dict[str, Any]]:
        out = []
        for c in group:
            for s in seeds:
                job = {
                    "job_id": f"{c.key}__s{s}",
                    "kind": "hp",
                    "cell": _cell_to(c),
                    "cell_key": c.key,
                    "seed": s,
                    "horizon": horizon,
                }
                src = c.replay_source
                if src is not None:
                    job["source_path"] = str(ctx.stage_dir("main") / "runs" / f"{src.key}__s{s}.json")
                out.append(job)
        return out

    records = run_jobs(ctx, "main", jobs_for(first), runner, verify_only=stored is not None)
    records.update(run_jobs(ctx, "main", jobs_for(replay), runner, verify_only=stored is not None))
    expected = len(cells) * len(seeds)
    if len(records) != expected:
        raise ConfigurationError(f"main has {len(records)} run records, the grid needs {expected}.")
    for c in cells:
        got = sorted(r["seed"] for r in records.values() if r["cell_key"] == c.key)
        if got != list(seeds):
            raise ConfigurationError(f"cell {c.key} does not carry the one confirmatory seed vector.")
    runs_digest = canonical_digest({k: records[k]["sha256"] for k in sorted(records)}, prefix="jr5_v2_main_runs")
    # The records are anchored before any analysis reads them.
    commit = _Anchors(ctx, None if stored is None else {"block": stored.get("anchor_commit")})(
        "confirmatory", runs_digest
    )
    family = registered_e2_family(records, horizon, seeds)
    out, _ = _finish(
        ctx,
        "main",
        {
            "horizon": horizon,
            "seeds": list(seeds),
            "cells": len(cells),
            "runs": len(records),
            "runs_digest": runs_digest,
            "anchor_commit": commit,
            "e2": family,
        },
        stored,
    )
    return StageOutcome(passed=True, output=out, detail={"runs": len(records)})


def main_stage(runner: JobRunner = real_job) -> Callable[[ChainContext], StageOutcome]:
    return lambda ctx: _main(ctx, runner, None)


def main_verify(runner: JobRunner = real_job) -> Callable[[ChainContext, Path], bool]:
    return lambda ctx, output: _main(ctx, runner, _stored(ctx, "main", output)).passed
