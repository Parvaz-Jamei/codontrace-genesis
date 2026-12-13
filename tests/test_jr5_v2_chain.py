"""End-to-end tests of the JR5 v2 run chain with a local bare commitments remote and a fake engine.

Basis and background. Pilot progression criteria are fixed in advance and the
run proceeds only when every criterion passes; a preregistered stopping rule
names its decision points in advance; a staged preregistration is checked at
run time against the frozen record. For a chained run that means: the stages
run in the registered order, a later stage never starts after a failed or
missing gate, a failed gate stays failed on restart, a restart resumes without
re-running a finished stage, and nothing at all starts without the lock and its
anchor. The real lock check runs here against a local bare repository standing
in for the canonical remote (the record re-hash is stubbed so a temporary
checkout can carry a locked status); the stages are fakes that boot no engine
and run no seed, so the chain logic is tested without any registered or
reserved seed being used. The post-run analysis is in
docs/prereg/jr5/notes/V2_CODE_TESTS.md.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

import pytest

from codontrace.campaigns import jr5_commitments, jr5_v2_lock
from codontrace.campaigns import jr5_v2_chain as chain
from codontrace.errors import ConfigurationError
from codontrace.genesis.canonical import canonical_digest

ROOT = Path(__file__).resolve().parents[1]
FAKE_DIGEST = "d" * 64


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True).stdout.strip()


def _write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


@pytest.fixture
def env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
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
    monkeypatch.setattr(jr5_commitments, "CANONICAL_REMOTE_URL", str(bare))
    monkeypatch.setattr(jr5_v2_lock, "verify_v2_record", lambda root: FAKE_DIGEST)
    return {"work": work, "lock_sha": _git(work, "rev-parse", "HEAD"), "tmp": tmp_path}


def _anchor(env: dict[str, Any]) -> str:
    info = jr5_commitments.record_and_push(
        env["work"],
        block=jr5_v2_lock.V2_LOCK_BLOCK,
        attempt=jr5_v2_lock.V2_LOCK_ATTEMPT,
        digest=jr5_v2_lock.lock_anchor_digest(FAKE_DIGEST),
        pinned_code_sha=env["lock_sha"],
        remote="origin",
    )
    return str(info["commit"])


def _ctx(env: dict[str, Any], tip: str, workers: int = 7) -> chain.ChainContext:
    tmp: Path = env["tmp"]
    return chain.ChainContext(
        root=env["work"],
        home=tmp / "home",
        results=tmp / "Desktop" / "genesis-results" / "jr5-v2",
        log_path=tmp / "coder-logs" / "progress.log",
        workers=workers,
        lock_check=chain.lock_checker(env["work"], commitments_repo=env["work"], remote="origin", recorded_tip=tip),
    )


class Fake:
    """Fake stages: each checks its seeds under the lock, writes one output file and reports a set gate."""

    def __init__(self, results: dict[str, bool], crash: str | None = None) -> None:
        self.results = results
        self.crash = crash
        self.calls: list[str] = []
        self.verified: list[str] = []

    def stage(self, name: str) -> chain.Stage:
        def run(ctx: chain.ChainContext) -> chain.StageOutcome:
            self.calls.append(name)
            seeds = ctx.seeds(name)
            if name == self.crash:
                raise RuntimeError(f"killed during {name}")
            out = ctx.stage_dir(name) / "result.json"
            passed = self.results.get(name, True)
            _write(out, json.dumps({"stage": name, "seeds": len(seeds), "passed": passed}).encode())
            return chain.StageOutcome(passed=passed, output=out)

        def verify(ctx: chain.ChainContext, output: Path) -> bool:
            self.verified.append(name)
            return bool(json.loads(output.read_bytes())["passed"])

        return chain.Stage(name, run, verify)

    def stages(self) -> list[chain.Stage]:
        return [self.stage(n) for n in chain.STAGE_ORDER]


def test_chain_runs_every_stage_in_order_and_writes_each_output(env: dict[str, Any]) -> None:
    """Expected: all four stages run once, in the registered order, each on its whole v2 block, each with a marker,
    a copy in the results folder and log lines; the summary says complete."""

    fake = Fake({})
    ctx = _ctx(env, _anchor(env))
    summary = chain.run_chain(ctx, fake.stages())
    assert fake.calls == list(chain.STAGE_ORDER)
    assert summary["complete"] is True
    sizes = {n: json.loads((ctx.results / f"{n}.json").read_bytes())["seeds"] for n in chain.STAGE_ORDER}
    assert sizes == {"realised_w_pilot": 40, "horizon_pilot": 30, "e1": 80, "main": 60}
    events = [json.loads(line)["event"] for line in ctx.log_path.read_text(encoding="utf-8").splitlines()]
    assert events[0] == "lock_ok" and events[-1] == "chain_complete"


def test_a_failed_gate_stops_the_chain_and_stays_failed(env: dict[str, Any]) -> None:
    """Expected: the horizon gate fails, so E1 and main never start; a restart stops at the same failed gate and
    calls no stage at all."""

    tip = _anchor(env)
    fake = Fake({"horizon_pilot": False})
    summary = chain.run_chain(_ctx(env, tip), fake.stages())
    assert fake.calls == ["realised_w_pilot", "horizon_pilot"]
    assert summary["stopped_at"] == "horizon_pilot" and summary["complete"] is False
    again = Fake({})
    summary2 = chain.run_chain(_ctx(env, tip), again.stages())
    assert again.calls == []
    assert summary2["stopped_at"] == "horizon_pilot"


def test_a_killed_chain_resumes_without_rerunning_finished_stages(env: dict[str, Any]) -> None:
    """Expected: a crash inside E1 leaves the first two markers; the restart skips them, runs E1 and main once."""

    tip = _anchor(env)
    first = Fake({}, crash="e1")
    with pytest.raises(RuntimeError, match="killed during e1"):
        chain.run_chain(_ctx(env, tip), first.stages())
    assert first.calls == ["realised_w_pilot", "horizon_pilot", "e1"]
    second = Fake({})
    assert chain.run_chain(_ctx(env, tip), second.stages())["complete"] is True
    assert second.calls == ["e1", "main"]


def test_no_anchor_refuses_before_any_stage(env: dict[str, Any]) -> None:
    """Expected: refused with no stage called and no marker written, because the lock has no anchor."""

    fake = Fake({})
    ctx = _ctx(env, "c" * 40)
    with pytest.raises(ConfigurationError, match="no official commitment anchors"):
        chain.run_chain(ctx, fake.stages())
    assert fake.calls == []
    assert not (ctx.home / "state").exists()


def test_an_unlocked_record_refuses_even_with_an_anchor(env: dict[str, Any]) -> None:
    """Expected: refused before any stage, because the checkout's constants are not the locked ones."""

    tip = _anchor(env)
    _write(env["work"] / jr5_v2_lock.V2_CONSTANTS_RELPATH, b'{"status": "draft_not_locked"}\n')
    fake = Fake({})
    with pytest.raises(ConfigurationError, match="not locked"):
        chain.run_chain(_ctx(env, tip), fake.stages())
    assert fake.calls == []


def test_a_tampered_stage_output_stops_the_chain(env: dict[str, Any]) -> None:
    """Expected: an output edited after its marker was written makes the restart refuse."""

    tip = _anchor(env)
    fake = Fake({"e1": False})
    ctx = _ctx(env, tip)
    chain.run_chain(ctx, fake.stages())
    _write(ctx.stage_dir("realised_w_pilot") / "result.json", b"{}")
    with pytest.raises(ConfigurationError, match="output changed"):
        chain.run_chain(_ctx(env, tip), Fake({}).stages())


def test_main_refuses_without_the_earlier_gates(env: dict[str, Any]) -> None:
    """Expected: with the E1 marker removed by hand, main refuses even though the chain tries to reach it, and the
    stages may only be given in the registered order."""

    tip = _anchor(env)
    ctx = _ctx(env, tip)
    chain.run_chain(ctx, Fake({}).stages())
    (ctx.home / "state" / "main.json").unlink()
    (ctx.home / "state" / "e1.json").unlink()
    fake = Fake({})
    stages = fake.stages()
    stages[2] = chain.Stage("e1", lambda c: (_ for _ in ()).throw(chain.StageRefused("no E1 runner")))
    summary = chain.run_chain(_ctx(env, tip), stages)
    assert summary["stopped_at"] == "e1" and "main" not in fake.calls
    with pytest.raises(ConfigurationError, match="in that order"):
        chain.run_chain(_ctx(env, tip), list(reversed(Fake({}).stages())))


def test_a_forged_done_marker_is_not_trusted_on_resume(env: dict[str, Any]) -> None:
    """Regression for a hand-written "passed" marker (review L1).

    Basis: a resumed staged run must re-derive every gate from its committed records, never from a local flag;
    a marker is a cache, not evidence. Expected: a marker whose output lies outside home/stages/<stage> stops the
    chain before any stage runs; a marker inside the stage directory whose re-verified gate disagrees stops it too;
    a stage without a verifier cannot be kept.
    """

    import hashlib

    tip = _anchor(env)
    ctx = _ctx(env, tip)
    out = env["tmp"] / "forged.json"
    out.write_bytes(b'{"pilot_passed": true, "passed": true}')
    marker = {"schema": chain.CHAIN_SCHEMA, "stage": "realised_w_pilot", "passed": True, "output": str(out),
              "output_sha256": hashlib.sha256(out.read_bytes()).hexdigest(), "lock_record_digest": FAKE_DIGEST}
    _write(ctx.home / "state" / "realised_w_pilot.json", json.dumps(marker).encode())
    fake = Fake({})
    with pytest.raises(ConfigurationError, match="outside home/stages"):
        chain.run_chain(ctx, fake.stages())
    assert fake.calls == []
    inside = ctx.stage_dir("realised_w_pilot") / "result.json"
    _write(inside, b'{"passed": false}')
    marker.update(output=str(inside), output_sha256=hashlib.sha256(inside.read_bytes()).hexdigest())
    _write(ctx.home / "state" / "realised_w_pilot.json", json.dumps(marker).encode())
    with pytest.raises(ConfigurationError, match="disagrees with its re-verified gate"):
        chain.run_chain(_ctx(env, tip), fake.stages())
    stages = fake.stages()
    stages[0] = chain.Stage("realised_w_pilot", stages[0].run)
    with pytest.raises(ConfigurationError, match="no verifier"):
        chain.run_chain(_ctx(env, tip), stages)
    assert fake.calls == []


class FakeEngine:
    """A fake engine job for the real horizon, E1 and main stages: sealed records, no engine boot, no seed run.

    Horizon probes carry sign series whose first disagreement is at generation 4 (so H = 100, the floor) and two
    extinct pressured probes at N = 50 (under the cap of 6). E1 fits sit near log 1/(1 - m). The fake checks the two
    ordering rules the runners promise: every E1 plan anchor is on the remote before the first E1 job, and a frozen
    replay job never starts before its copassaged source record exists.
    """

    def __init__(self, work: Path) -> None:
        self.work = work
        self.calls: list[str] = []

    def __call__(self, job: dict[str, Any]) -> dict[str, Any]:
        import math

        from codontrace.campaigns import jr5_v2_hp as hp
        from codontrace.campaigns import jr5_v2_runners as runners

        self.calls.append(str(job["job_id"]))
        if job["kind"] == "e1":
            if sum(1 for c in self.calls if c.startswith("e1__")) == 1:
                listing = _git(self.work, "ls-tree", "-r", "--name-only", "refs/remotes/origin/jr5/commitments")
                plans = [p for p in listing.split() if p.startswith("anchors/14101-14180/") and ".fits/" not in p]
                assert len(plans) == 4, plans
            m = float(job["m"])
            fit = {"kind": "fit", "seed": job["seed"], "log_w": math.log(1 / (1 - m)) + ((job["seed"] % 7) - 3) * 0.004,
                   "blinded": False, "fixed_generation": None, "lost_generation": None, "converged": True,
                   "population_lost_generation": None}
            return runners._seal({"schema": runners.E1_RUN_SCHEMA, "cell_key": job["cell_key"], "seed": job["seed"],
                                  "host_n": job["host_n"], "m": m, "horizon": job["horizon"], "fit": fit,
                                  "rows_digest": "x"})
        cell = runners._cell_from(job["cell"])
        if job.get("source_path"):
            assert Path(job["source_path"]).is_file(), "a replay ran before its copassaged source"
        rec: dict[str, Any] = {"schema": hp.HP_RUN_SCHEMA, "experiment": cell.experiment, "cell": dict(cell.levels),
                               "cell_key": cell.key, "host_n": cell.host_n, "seed": job["seed"],
                               "horizon": job["horizon"], "replay_source_extinct_at": None,
                               "contact_archive_digest": None, **hp._empty_outcome()}
        gone = bool(job.get("signs")) and cell.parasite == "copassaged" and cell.host_n == 50 and job["seed"] < 14903
        rec["extinct"] = gone
        if gone:
            rec.update(extinction_generation=7, last_census_generation=6, last_census_size=3, last_census_frequency=0.0)
        else:
            # Copassaged runs keep the mutant a little more often than fixed runs, seed by seed.
            bump = 0.05 if cell.parasite == "copassaged" else 0.0
            rec.update(terminal_census=cell.host_n,
                       terminal_uniparental_frequency=0.2 + bump + (job["seed"] % 5) * 0.01)
        if job.get("signs"):
            rec["signs"] = [1] * job["horizon"] if cell.parasite == "none" else [1, 1, 1] + [-1] * (job["horizon"] - 3)
        if cell.parasite == "copassaged":
            sched = hp.PoolSchedule(cell.host_n, ("000000" * cell.host_n,) * int(job["horizon"]), None)
            rec["contact_archive_digest"] = sched.digest
            rec["contact_archive"] = sched.to_record()
        return hp._seal(rec)


def test_the_real_stages_run_end_to_end_on_a_fake_engine_and_resume(env: dict[str, Any]) -> None:
    """Expected: with the realised-w stage replaced by a passing fake and the engine by FakeEngine, the real
    horizon, E1 and main stages run: horizon anchors H = 100 with the two extinct N = 50 seeds excluded and
    reported; E1 pushes its four plan anchors before the first seed and four fits anchors after, and its gate passes
    on the v2 seed split; main runs 3600 records on one 60-seed vector, anchors them and then computes the E2 family
    with the registered calls (all four contrasts directional, +1). A restart re-verifies every kept gate against its
    records and remote anchors and runs no job again; a tampered kept record stops the restart."""

    tip = _anchor(env)
    engine = FakeEngine(env["work"])
    stages = list(chain.default_stages(engine))
    fake = Fake({})
    stages[0] = fake.stage("realised_w_pilot")
    ctx = _ctx(env, tip, workers=1)
    ctx.extra.update(commitments_repo=env["work"], commitments_remote="origin", pinned_code_sha=env["lock_sha"],
                     lock_anchor_commit=tip)
    summary = chain.run_chain(ctx, stages)
    assert summary["complete"] is True, summary
    horizon = json.loads((ctx.results / "horizon_pilot.json").read_bytes())
    assert horizon["horizon"] == 100 and horizon["passed"] is True
    assert [e["seed"] for e in horizon["per_n"]["50"]["extinct"]] == [14901, 14902]
    assert horizon["per_n"]["200"]["fitness_delay"] == 4.0
    e1 = json.loads((ctx.results / "e1.json").read_bytes())
    assert e1["gate"]["passed"] is True and len(e1["plan_anchors"]) == 4 and len(e1["fits_anchors"]) == 4
    main = json.loads((ctx.results / "main.json").read_bytes())
    assert main["runs"] == 3600 and main["horizon"] == 100 and main["seeds"] == list(range(14001, 14061))
    holm = main["e2"]["holm"]
    assert holm["family_status"] == "ok"
    assert {c["outcome"] for c in holm["contrasts"].values()} == {"directional"}
    # Review L-A: the fake engine makes copassaged runs keep the mutant more often, so every
    # copassaged-minus-fixed contrast is positive; a swapped contrast would give -1.
    assert {c["direction"] for c in holm["contrasts"].values()} == {1}  # Post-run analysis: passes on the real code.
    n_calls = len(engine.calls)
    assert n_calls == 120 + 160 + 3600
    again = chain.run_chain(ctx, stages)
    assert again["complete"] is True and len(engine.calls) == n_calls
    assert fake.verified == ["realised_w_pilot"]
    kept = sorted((ctx.stage_dir("e1") / "runs").iterdir())[0]
    record = json.loads(kept.read_bytes())
    record["fit"]["log_w"] = 0.0
    kept.write_bytes(json.dumps(record).encode())
    with pytest.raises(ConfigurationError):
        chain.run_chain(ctx, stages)


def test_main_gate_refuses_another_lock_anchor_or_a_missing_gate(env: dict[str, Any]) -> None:
    """Basis: a confirmatory stage may read a measured design value (H) only from a record that the append-only
    commitments branch holds, so H cannot be changed locally after the horizon pilot. Expected: main_gate refuses
    when the lock anchor the chain was started with differs from the verified one, and when an earlier gate has no
    passing marker; nothing runs. Review L-C: with every earlier gate marked passed and a well-formed horizon result,
    main refuses while no horizon anchor exists on the remote, returns H = 100 once the anchor is pushed, and refuses
    again when the result names a digest the anchor does not hold. Post-run analysis: all three held."""

    from codontrace.campaigns import jr5_v2_runners as runners

    tip = _anchor(env)
    ctx = _ctx(env, tip)
    ctx.lock = ctx.lock_check()
    ctx.extra.update(lock_anchor_commit="0" * 40, commitments_repo=env["work"], commitments_remote="origin")
    with pytest.raises(chain.StageRefused, match="lock anchor"):
        runners.main_gate(ctx)
    ctx.extra["lock_anchor_commit"] = tip
    with pytest.raises(chain.StageRefused, match="realised_w_pilot gate"):
        runners.main_gate(ctx)
    for name in ("realised_w_pilot", "horizon_pilot"):
        _write(ctx.home / "state" / f"{name}.json", b'{"passed": true}')
    _write(ctx.home / "state" / "e1.json", b'{"passed": false}')
    with pytest.raises(chain.StageRefused, match="e1 gate"):
        runners.main_gate(ctx)
    # Review L-C: with every earlier gate marked passed, main reads H only from a horizon result whose digest
    # matches and whose anchor is the one the commitments branch holds.
    _write(ctx.home / "state" / "e1.json", b'{"passed": true}')
    body = {"schema": runners.STAGE_SCHEMA, "stage": "horizon_pilot", "lock_record_digest": FAKE_DIGEST,
            "passed": True, "horizon": 100, "anchored_digest": "jr5_v2_horizon:" + "e" * 64, "anchor_commit": tip}
    body["digest"] = canonical_digest(body, prefix="jr5_v2_horizon_pilot")
    path = ctx.stage_dir("horizon_pilot") / "result.json"
    _write(path, json.dumps(body).encode())
    with pytest.raises(ConfigurationError):
        runners.main_gate(ctx)  # no horizon anchor on the remote
    pushed = jr5_commitments.record_and_push(env["work"], block=(14901, 14930), attempt=1,
                                             digest=body["anchored_digest"], pinned_code_sha=env["lock_sha"],
                                             remote="origin")
    body["anchor_commit"] = pushed["commit"]
    body["digest"] = canonical_digest({k: v for k, v in body.items() if k != "digest"}, prefix="jr5_v2_horizon_pilot")
    _write(path, json.dumps(body).encode())
    assert runners.main_gate(ctx) == 100
    body["anchored_digest"] = "jr5_v2_horizon:" + "f" * 64
    body["digest"] = canonical_digest({k: v for k, v in body.items() if k != "digest"}, prefix="jr5_v2_horizon_pilot")
    _write(path, json.dumps(body).encode())
    with pytest.raises(ConfigurationError):
        runners.main_gate(ctx)  # the anchor holds another digest


@pytest.mark.parametrize("workers", [0, 8, True])
def test_workers_must_be_one_to_seven(env: dict[str, Any], workers: Any) -> None:
    """Expected: refused; the chain uses at most 7 workers, as the run queue does."""

    with pytest.raises(ConfigurationError, match="workers"):
        chain.run_chain(_ctx(env, _anchor(env), workers=workers), Fake({}).stages())


def test_the_command_has_no_seed_option_and_refuses_a_checkout_off_main(tmp_path: Path) -> None:
    """Expected: the help lists no seed option, and the real command refuses here because this checkout's HEAD is
    not a reviewed main commit holding a v2 lock (it never reaches a stage)."""

    import sys

    script = ROOT / "scripts" / "jr5_v2_chain.py"
    shown = subprocess.run([sys.executable, str(script), "--help"], capture_output=True, text=True, check=True)
    assert "--seed" not in shown.stdout
    done = subprocess.run(
        [
            sys.executable,
            str(script),
            "--lock-anchor-commit",
            "0" * 40,
            "--home",
            str(tmp_path / "home"),
            "--results",
            str(tmp_path / "results"),
            "--log-dir",
            str(tmp_path / "logs"),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode == 2 and done.stderr.startswith("refused:")
    assert not (tmp_path / "home" / "state").exists()


def test_main_rechecks_the_lock_and_refuses_if_it_changed(env: dict[str, Any]) -> None:
    """Expected: main refuses when the lock check right before it returns another lock than the one the chain
    started with (for example a new anchor or record mid-run); the three earlier stages ran, main did not."""

    tip = _anchor(env)
    ctx = _ctx(env, tip)
    real = ctx.lock_check
    calls = {"n": 0}

    def changing() -> jr5_v2_lock.V2Lock:
        calls["n"] += 1
        lock = real()
        if calls["n"] == 1:
            return lock
        return jr5_v2_lock.V2Lock(record_digest="e" * 64, anchor_commit=lock.anchor_commit, pinned_code_sha="f" * 40)

    ctx.lock_check = changing
    fake = Fake({})
    with pytest.raises(ConfigurationError, match="lock changed"):
        chain.run_chain(ctx, fake.stages())
    assert fake.calls == ["realised_w_pilot", "horizon_pilot", "e1"]


def test_resume_verification_needs_every_record_and_the_recorded_remote_anchor(env: dict[str, Any]) -> None:
    """Expected: in verify mode run_jobs runs nothing and refuses when a record is missing; the anchor helper
    accepts the commit that added the anchor and refuses another commit or another digest (remote required)."""

    from codontrace.campaigns import jr5_v2_runners as runners

    tip = _anchor(env)
    ctx = _ctx(env, tip, workers=1)
    ctx.lock = ctx.lock_check()
    ctx.extra.update(commitments_repo=env["work"], commitments_remote="origin", pinned_code_sha=env["lock_sha"])
    job = {"job_id": "x__s14901", "kind": "hp", "cell_key": "x", "seed": 14901, "horizon": 200}
    with pytest.raises(ConfigurationError, match="missing 1 run records"):
        runners.run_jobs(ctx, "horizon_pilot", [job], lambda j: {}, verify_only=True)
    pushed = runners._Anchors(ctx, None)("horizon_pilot", "jr5_v2_horizon:" + "e" * 64)
    assert runners._Anchors(ctx, {"block": pushed})("horizon_pilot", "jr5_v2_horizon:" + "e" * 64) == pushed
    with pytest.raises(ConfigurationError):
        runners._Anchors(ctx, {"block": tip})("horizon_pilot", "jr5_v2_horizon:" + "e" * 64)
    with pytest.raises(ConfigurationError):
        runners._Anchors(ctx, {"block": pushed})("horizon_pilot", "jr5_v2_horizon:" + "f" * 64)
