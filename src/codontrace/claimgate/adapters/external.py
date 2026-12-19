"""Execute one trusted local digital evolution configuration per independent seed."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

from codontrace.claimgate.adapters.avida import (
    PREFERRED_METRICS as AVIDA_SUPPORTED_METRICS,
)
from codontrace.claimgate.adapters.avida import (
    bundle_from_avida_runs,
    parse_avida_dat,
)
from codontrace.claimgate.adapters.mabe2 import bundle_from_mabe2_csv, parse_mabe2_csv
from codontrace.claimgate.auditor import audit_bundle
from codontrace.claimgate.schema import ARM_ROLES, ClaimgateBundle, ClaimgateOutcome
from codontrace.genesis.canonical import canonical_digest

DEFAULT_MABE2_METRIC = "Average Fitness"
DEFAULT_AVIDA_METRIC = "ave_fitness"


def _sha(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _resolve_metric(engine: str, metric: str | None) -> str:
    if engine == "mabe2":
        resolved = DEFAULT_MABE2_METRIC if metric is None else metric
        if not resolved or not resolved.strip():
            raise ValueError("MABE2 metric must be a non-empty column name")
        return resolved
    if metric is None:
        return DEFAULT_AVIDA_METRIC
    normalized = "_".join(metric.strip().lower().replace("-", "_").split())
    if normalized not in AVIDA_SUPPORTED_METRICS:
        raise ValueError(
            f"unsupported Avida metric {metric!r}; supported default fitness metrics: "
            f"{', '.join(AVIDA_SUPPORTED_METRICS)}"
        )
    return normalized


def _pinned_subprocess_env() -> dict[str, str]:
    env = os.environ.copy()
    env["LC_ALL"] = "C"
    env["OMP_NUM_THREADS"] = "1"
    return env


def execute(
    engine: str,
    binary: Path,
    inputs: Path,
    output: Path,
    *,
    seed: int,
    role: str = "treatment",
    metric: str | None = None,
    timeout: float = 120,
) -> ClaimgateBundle:
    """Inputs contain avida.cfg or run.mabe plus dependencies. No shell or shared run directory."""
    if engine not in ("avida", "mabe2") or role not in ARM_ROLES:
        raise ValueError("invalid backend or arm")
    if type(seed) is not int or not 1 <= seed < 2**31 or not math.isfinite(timeout) or timeout <= 0:
        raise ValueError("positive seed and finite positive timeout required")
    resolved_metric = _resolve_metric(engine, metric)
    binary = binary.resolve(strict=True)
    inputs = inputs.resolve(strict=True)
    output = output.resolve()
    if not binary.is_file() or not inputs.is_dir() or output.is_relative_to(inputs):
        raise ValueError("use a separate input directory and a local executable")
    for path in inputs.rglob("*"):
        if path.is_symlink() or not (path.is_dir() or path.is_file()):
            raise ValueError("input tree must contain ordinary files only")
    output.mkdir(parents=True, exist_ok=False)
    work = shutil.copytree(inputs, output / "work")
    if engine == "avida":
        if (work / "data").exists() or not (work / "avida.cfg").is_file():
            raise ValueError("require a clean Avida configuration without a data directory")
        args = ["-c", "avida.cfg", "-set", "RANDOM_SEED", str(seed)]
    else:
        if (work / "fitness.csv").exists():
            raise ValueError("pre-existing MABE2 data")
        config = work / "run.mabe"
        script = config.read_text(encoding="utf-8")
        script, n = re.subn(
            r"(?m)^[ \t]*random_seed\s*=\s*-?\d+\s*;",
            f"random_seed = {seed};",
            script,
        )
        if n != 1 or len(re.findall(r"(?m)^[ \t]*random_seed\s*=", re.sub(r"//[^\n]*", "", script))) != 1:
            raise ValueError("require one literal random_seed assignment")
        config.write_text(script, encoding="utf-8")
        args = ["-f", "run.mabe"]
    inputs_sha = {p.relative_to(work).as_posix(): _sha(p) for p in sorted(work.rglob("*")) if p.is_file()}
    plan = dict(
        engine=engine,
        executable_sha256=_sha(binary),
        inputs=inputs_sha,
        arguments=args,
        requested_seed=seed,
        role=role,
        metric=resolved_metric,
        env={"LC_ALL": "C", "OMP_NUM_THREADS": "1"},
    )
    digest = canonical_digest(plan)
    (output / "plan.json").write_text(json.dumps(plan, sort_keys=True), encoding="utf-8")
    with (output / "process.log").open("xb") as log:
        subprocess.run(
            [str(binary), *args],
            cwd=work,
            env=_pinned_subprocess_env(),
            stdout=log,
            stderr=subprocess.STDOUT,
            stdin=subprocess.DEVNULL,
            check=True,
            timeout=timeout,
        )
    # Require an explicit seed echo from the tested console backends.
    echoes: set[int] = set()
    version = "unknown"
    with (output / "process.log").open(encoding="utf-8", errors="replace") as log:
        for line in log:
            if engine == "avida" and line.startswith("Avida "):
                version = line.strip().split(maxsplit=1)[-1]
            pattern = (
                r"Random Seed:\s*(-?\d+)"
                if engine == "avida"
                else r"(?:Setting Random Seed to|random_seed\s*=)\s*(-?\d+)"
            )
            match = re.fullmatch(pattern, line.strip())
            if match:
                echoes.add(int(match[1]))
    if echoes != {seed}:
        raise ValueError("missing or inconsistent process seed echo")
    data = work / ("data/average.dat" if engine == "avida" else "fitness.csv")
    if not data.resolve(strict=True).is_relative_to(work) or data.is_symlink() or data.parent.is_symlink():
        raise ValueError("output must be a local result")
    raw = data.read_text(encoding="utf-8")
    rows: tuple[tuple[float, ...], ...] | tuple[tuple[str, ...], ...]
    if engine == "avida":
        columns, rows = parse_avida_dat(raw)
        if any(p.is_symlink() for p in data.parent.glob("*.dat")):
            raise ValueError("unexpected linked data")
        bundle = bundle_from_avida_runs([data.parent], {"data": role}, config_digest=digest)
        if "update" not in columns or any(not math.isfinite(x) for row in rows for x in row):
            raise ValueError("invalid Avida timeline")
        time_index = columns.index("update")
        if any(len(row) != len(columns) for row in rows) or any(
            a[time_index] >= b[time_index] for a, b in zip(rows, rows[1:], strict=False)
        ):
            raise ValueError("ragged or unordered Avida updates")
        if bundle.outcomes[0].metric not in AVIDA_SUPPORTED_METRICS:
            raise ValueError("Avida average fitness unavailable")
        if metric is not None and bundle.outcomes[0].metric != resolved_metric:
            raise ValueError(
                f"requested Avida metric {resolved_metric!r} does not match "
                f"available outcome metric {bundle.outcomes[0].metric!r}"
            )
    else:
        columns, rows = parse_mabe2_csv(raw)
        bundle = bundle_from_mabe2_csv(
            data,
            arm_name=role,
            arm_role=role,
            seeds=[seed],
            metric=resolved_metric,
            config_digest=digest,
        )
    if not rows or len(set(columns)) != len(columns) or any(len(row) != len(columns) for row in rows):
        raise ValueError("empty, ambiguous or ragged result")
    outcome = bundle.outcomes[0]
    # Time-series rows within one run are not independent replicates.
    last = outcome.values_by_arm[role][-1]
    result = replace(
        bundle,
        software=replace(bundle.software, name=engine, version=version),
        seeds=(seed,),
        outcomes=(ClaimgateOutcome(outcome.metric, {role: (last,)}),),
        limitations=(
            "single_terminal_observation",
            "seed_echo_not_independent_replay",
            "no_replay_or_full_backend_validation",
        ),
        extra={
            "adapter": engine + "_local_process",
            "full_" + engine + "_support": False,
            "rows": len(rows),
            "log_sha256": _sha(output / "process.log"),
            "executable_sha256": str(plan["executable_sha256"]),
        },
    )
    report = audit_bundle(result)
    (output / "audit.json").write_text(json.dumps(report.to_dict(), allow_nan=False), encoding="utf-8")
    (output / "bundle.json").write_text(json.dumps(result.to_dict(), allow_nan=False), encoding="utf-8")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("engine", choices=("avida", "mabe2"))
    for name in ("binary", "inputs", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--seed", required=True, type=int)
    parser.add_argument("--role", choices=sorted(ARM_ROLES), default="treatment")
    parser.add_argument("--metric", default=None)
    parser.add_argument("--timeout", type=float, default=120)
    # Command-line output goes through the stream directly; library modules
    # under src/codontrace do not call print.
    sys.stdout.write(f"{execute(**vars(parser.parse_args())).digest()}\n")
    sys.stdout.flush()


if __name__ == "__main__":
    main()
