"""Unit tests for Avida, MABE2, and external local-process adapters.

Scientific basis: an independent replicate is one run identified by its own
random seed, so rows of a within-run time series are repeated measures and
must not be counted as separate replicates. Requiring the external process to
echo the requested seed, and keeping only the terminal observation of each
run, keeps the replicate count equal to the number of distinct seeds and
prevents inflated evidence from pseudoreplication.

Post-run analysis: a passing suite confirms consistent Avida metric
extraction, strict (seed, update) replicate identity in MABE2, negative
seed rewriting, explicit --metric validation, and pinned LC_ALL/OMP
environments; any failure signals adapter drift or pseudoreplication risk.
"""

from __future__ import annotations

import json
import os
import stat
import sys
from pathlib import Path

import pytest

from codontrace.claimgate.adapters.avida import bundle_from_avida_runs
from codontrace.claimgate.adapters.external import execute, main
from codontrace.claimgate.adapters.mabe2 import bundle_from_mabe2_csv
from codontrace.errors import ConfigurationError


def _write_avida_dat(path: Path, metric_col: str, rows: list[tuple[int, float]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = ["# 1: update", f"# 2: {metric_col}"]
    lines.extend(f"{u} {v}" for u, v in rows)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def test_avida_rejects_inconsistent_metric_names_across_runs(tmp_path: Path) -> None:
    run_a = tmp_path / "seed_1"
    run_b = tmp_path / "seed_2"
    _write_avida_dat(run_a / "average.dat", "ave_fitness", [(10, 0.5), (20, 0.8)])
    _write_avida_dat(run_b / "average.dat", "mean_fitness", [(10, 0.4), (20, 0.7)])
    with pytest.raises(ConfigurationError, match="inconsistent metrics"):
        bundle_from_avida_runs(
            [run_a, run_b],
            {"seed_1": "treatment", "seed_2": "treatment"},
        )


def test_avida_accepts_consistent_metric_names_across_runs(tmp_path: Path) -> None:
    run_a = tmp_path / "seed_1"
    run_b = tmp_path / "seed_2"
    _write_avida_dat(run_a / "average.dat", "ave_fitness", [(10, 0.5), (20, 0.8)])
    _write_avida_dat(run_b / "average.dat", "ave_fitness", [(10, 0.4), (20, 0.7)])
    bundle = bundle_from_avida_runs(
        [run_a, run_b],
        {"seed_1": "treatment", "seed_2": "treatment"},
    )
    assert bundle.outcomes[0].metric == "ave_fitness"
    assert bundle.outcomes[0].values_by_arm["treatment"] == (0.8, 0.7)


def test_mabe2_rejects_counting_updates_as_independent_replicates(tmp_path: Path) -> None:
    csv_path = tmp_path / "fitness.csv"
    csv_path.write_text(
        "update,mean_score\n0,0.10\n10,0.20\n20,0.35\n",
        encoding="utf-8",
    )
    with pytest.raises(ConfigurationError, match="single seed"):
        bundle_from_mabe2_csv(
            csv_path,
            arm_name="treatment",
            arm_role="treatment",
            seeds=(1, 2, 3),
            metric="mean_score",
        )


def test_mabe2_collapses_single_seed_time_series_to_terminal_observation(tmp_path: Path) -> None:
    csv_path = tmp_path / "fitness.csv"
    csv_path.write_text(
        "update,mean_score\n0,0.10\n10,0.20\n20,0.35\n",
        encoding="utf-8",
    )
    bundle = bundle_from_mabe2_csv(
        csv_path,
        arm_name="treatment",
        arm_role="treatment",
        seeds=(7,),
        metric="mean_score",
    )
    assert bundle.arms[0].n == 1
    assert bundle.outcomes[0].values_by_arm["treatment"] == (0.35,)


def test_mabe2_collapses_multi_seed_time_series_by_seed_update_identity(tmp_path: Path) -> None:
    csv_path = tmp_path / "multi.csv"
    csv_path.write_text(
        "seed,update,mean_score\n"
        "11,0,0.10\n11,10,0.25\n11,20,0.40\n"
        "12,0,0.15\n12,10,0.30\n12,20,0.55\n",
        encoding="utf-8",
    )
    bundle = bundle_from_mabe2_csv(
        csv_path,
        arm_name="treatment",
        arm_role="treatment",
        seeds=(11, 12),
        metric="mean_score",
    )
    assert bundle.arms[0].n == 2
    assert bundle.outcomes[0].values_by_arm["treatment"] == (0.40, 0.55)


def test_mabe2_rejects_duplicate_seed_update_identity(tmp_path: Path) -> None:
    csv_path = tmp_path / "dup.csv"
    csv_path.write_text(
        "seed,update,mean_score\n11,10,0.25\n11,10,0.30\n",
        encoding="utf-8",
    )
    with pytest.raises(ConfigurationError, match=r"duplicate \(seed, update\)"):
        bundle_from_mabe2_csv(
            csv_path,
            arm_name="treatment",
            arm_role="treatment",
            seeds=(11,),
            metric="mean_score",
        )


def _make_executable(path: Path, body: str) -> Path:
    if os.name == "nt":
        script_path = path.with_suffix(".py")
        script_path.write_text(body, encoding="utf-8")
        wrapper_path = path.with_suffix(".cmd")
        wrapper_path.write_text(
            f'@echo off\r\n"{sys.executable}" "{script_path}" %*\r\n',
            encoding="utf-8",
        )
        return wrapper_path
    path.write_text(f"#!{sys.executable}\n{body}", encoding="utf-8")
    path.chmod(path.stat().st_mode | stat.S_IXUSR)
    return path


def test_external_mabe2_supports_negative_random_seed_and_pins_env(tmp_path: Path) -> None:
    inputs = tmp_path / "inputs"
    inputs.mkdir()
    (inputs / "run.mabe").write_text(
        "// MABE2 default time-based seed\nrandom_seed = -1;\n",
        encoding="utf-8",
    )
    binary = _make_executable(
        tmp_path / "fake_mabe2.py",
        r"""import os, pathlib, re
text = pathlib.Path("run.mabe").read_text(encoding="utf-8")
match = re.search(r"random_seed\s*=\s*(-?\d+)\s*;", text)
seed = int(match.group(1))
print(f"Setting Random Seed to {seed}")
print(f"ENV_LC_ALL={os.environ.get('LC_ALL')}")
print(f"ENV_OMP={os.environ.get('OMP_NUM_THREADS')}")
pathlib.Path("fitness.csv").write_text(
    "update,Average Fitness\n0,0.25\n10,0.75\n", encoding="utf-8"
)
""",
    )
    output = tmp_path / "out_mabe2"
    bundle = execute("mabe2", binary, inputs, output, seed=42)
    assert bundle.seeds == (42,)
    assert bundle.outcomes[0].metric == "Average Fitness"
    assert bundle.outcomes[0].values_by_arm["treatment"] == (0.75,)
    rewritten = (output / "work" / "run.mabe").read_text(encoding="utf-8")
    assert "random_seed = 42;" in rewritten
    log_text = (output / "process.log").read_text(encoding="utf-8")
    assert "ENV_LC_ALL=C" in log_text
    assert "ENV_OMP=1" in log_text
    plan = json.loads((output / "plan.json").read_text(encoding="utf-8"))
    assert plan["env"] == {"LC_ALL": "C", "OMP_NUM_THREADS": "1"}


def test_external_avida_rejects_unsupported_metric_explicitly(tmp_path: Path) -> None:
    inputs = tmp_path / "avida_in"
    inputs.mkdir()
    (inputs / "avida.cfg").write_text("RANDOM_SEED 1\n", encoding="utf-8")
    binary = _make_executable(tmp_path / "fake_avida.py", "print('should not run')\n")
    with pytest.raises(ValueError, match="unsupported Avida metric"):
        execute("avida", binary, inputs, tmp_path / "out_bad", seed=7, metric="max_fitness")
    assert not (tmp_path / "out_bad").exists()


def test_external_avida_runs_with_default_metric_and_pins_env(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    inputs = tmp_path / "avida_in"
    inputs.mkdir()
    (inputs / "avida.cfg").write_text("RANDOM_SEED 1\n", encoding="utf-8")
    binary = _make_executable(
        tmp_path / "fake_avida.py",
        r"""import os, pathlib, sys
seed = sys.argv[sys.argv.index("RANDOM_SEED") + 1]
print("Avida 2.14.0")
print(f"Random Seed: {seed}")
print(f"ENV_LC_ALL={os.environ.get('LC_ALL')}")
print(f"ENV_OMP={os.environ.get('OMP_NUM_THREADS')}")
data = pathlib.Path("data")
data.mkdir(exist_ok=True)
(data / "average.dat").write_text(
    "# 1: update\n# 2: ave_fitness\n0 0.5\n10 1.25\n", encoding="utf-8"
)
""",
    )
    monkeypatch.setenv("OMP_NUM_THREADS", "8")
    output = tmp_path / "out_avida"
    bundle = execute("avida", binary, inputs, output, seed=19)
    assert bundle.seeds == (19,)
    assert bundle.outcomes[0].metric == "ave_fitness"
    assert bundle.outcomes[0].values_by_arm["treatment"] == (1.25,)
    log_text = (output / "process.log").read_text(encoding="utf-8")
    assert "ENV_LC_ALL=C" in log_text
    assert "ENV_OMP=1" in log_text
    # CLI --metric with an unsupported metric must fail loudly rather than ignore it.
    monkeypatch.setattr(
        sys,
        "argv",
        ["external", "avida", str(binary), str(inputs), str(tmp_path / "out_cli_bad"), "--seed", "19", "--metric", "ave_merit"],
    )
    with pytest.raises(ValueError, match="unsupported Avida metric"):
        main()
