"""MABE2 DataFile CSV skeleton adapter.

Format notes:

- MABE2 ``DataFile`` uses ``ADD_COLUMN(name, expr)`` then ``WRITE``.
- A ``.csv`` filename is written as CSV.
- Rows from the same seed across multiple updates form one time-series
  trajectory and are collapsed to a single terminal observation per seed
  so updates are never counted as independent replicates.

This is a skeleton. It does **not** claim full MABE2 support,
literature compatibility, or audited published DataFile CSV parity.
Do not cite this adapter as evidence until a real published CSV
export is ingested and reviewed.
"""

from __future__ import annotations

import csv
import io
import math
from collections.abc import Mapping, Sequence
from pathlib import Path

from codontrace.claimgate.schema import (
    ARM_ROLES,
    ClaimgateArm,
    ClaimgateArtifact,
    ClaimgateBundle,
    ClaimgateOutcome,
    ClaimgateReplay,
    ClaimgateSoftware,
    parse_claimgate_bundle,
)
from codontrace.errors import ConfigurationError
from codontrace.genesis.canonical import canonical_digest
from codontrace.genesis.text_digest import sha256_text_file

PRODUCT_NAME = "MABE2 (ClaimGate skeleton)"
_SEED_COLUMNS = frozenset({"seed", "random_seed"})
_UPDATE_COLUMNS = frozenset({"update", "updates", "generation", "step", "timestep"})


def parse_mabe2_csv(text: str) -> tuple[tuple[str, ...], tuple[tuple[str, ...], ...]]:
    """Parse a MABE2 DataFile CSV export."""

    reader = csv.reader(io.StringIO(text))
    try:
        header = next(reader)
    except StopIteration as exc:
        raise ConfigurationError("MABE2 CSV is empty.") from exc
    columns = tuple(item.strip() for item in header if item.strip())
    if not columns:
        raise ConfigurationError("MABE2 CSV requires a header row.")
    if len(set(columns)) != len(columns):
        raise ConfigurationError("MABE2 CSV header contains duplicate column names.")
    rows: list[tuple[str, ...]] = []
    for raw in reader:
        if not raw or all(not cell.strip() for cell in raw):
            continue
        rows.append(tuple(cell.strip() for cell in raw))
    return columns, tuple(rows)


def _find_column_index(columns: tuple[str, ...], candidates: frozenset[str]) -> int | None:
    for idx, col in enumerate(columns):
        if col.strip().lower() in candidates:
            return idx
    return None


def _parse_int_cell(raw: str, label: str) -> int:
    try:
        return int(raw)
    except ValueError as exc:
        try:
            as_float = float(raw)
        except ValueError:
            raise ConfigurationError(f"MABE2 {label} column must be integer.") from exc
        if not math.isfinite(as_float) or not as_float.is_integer():
            raise ConfigurationError(f"MABE2 {label} column must be integer.") from exc
        return int(as_float)


def _parse_float_cell(raw: str, label: str) -> float:
    try:
        value = float(raw)
    except ValueError as exc:
        raise ConfigurationError(f"MABE2 {label} column must be numeric.") from exc
    if not math.isfinite(value):
        raise ConfigurationError(f"MABE2 {label} column must be finite.")
    return value


def _extract_replicate_values(
    columns: tuple[str, ...],
    rows: tuple[tuple[str, ...], ...],
    *,
    metric: str,
    seeds: tuple[int, ...],
) -> tuple[float, ...]:
    if not rows:
        raise ConfigurationError("MABE2 CSV contains no data rows.")
    metric_index = columns.index(metric)
    seed_index = _find_column_index(columns, _SEED_COLUMNS)
    update_index = _find_column_index(columns, _UPDATE_COLUMNS)

    if seed_index is not None:
        seen_keys: set[tuple[int, float | None]] = set()
        terminal_by_seed: dict[int, tuple[float, float]] = {}
        for row in rows:
            if len(row) != len(columns):
                raise ConfigurationError("MABE2 CSV contains a ragged row.")
            row_seed = _parse_int_cell(row[seed_index], "seed")
            row_update = (
                _parse_float_cell(row[update_index], "update")
                if update_index is not None
                else None
            )
            key = (row_seed, row_update)
            if key in seen_keys:
                raise ConfigurationError(
                    f"MABE2 CSV contains duplicate (seed, update) identity: {key}."
                )
            seen_keys.add(key)
            metric_val = _parse_float_cell(row[metric_index], "metric")
            order_key = row_update if row_update is not None else 0.0
            prev = terminal_by_seed.get(row_seed)
            if prev is None or order_key > prev[0]:
                terminal_by_seed[row_seed] = (order_key, metric_val)
        missing = [seed for seed in seeds if seed not in terminal_by_seed]
        if missing:
            raise ConfigurationError(
                f"MABE2 CSV is missing requested seeds: {missing}."
            )
        return tuple(terminal_by_seed[seed][1] for seed in seeds)

    if update_index is not None:
        if len(seeds) != 1:
            raise ConfigurationError(
                "MABE2 time-series CSV without a seed column represents a single seed; "
                "pass one seed or include a seed column so updates are not counted as "
                "independent replicates."
            )
        seen_updates: set[float] = set()
        terminal_update: float | None = None
        terminal_value: float | None = None
        for row in rows:
            if len(row) != len(columns):
                raise ConfigurationError("MABE2 CSV contains a ragged row.")
            row_update = _parse_float_cell(row[update_index], "update")
            if row_update in seen_updates:
                raise ConfigurationError(
                    f"MABE2 CSV contains duplicate update value: {row_update}."
                )
            seen_updates.add(row_update)
            metric_val = _parse_float_cell(row[metric_index], "metric")
            if terminal_update is None or row_update > terminal_update:
                terminal_update = row_update
                terminal_value = metric_val
        assert terminal_value is not None
        return (terminal_value,)

    if len(rows) != len(seeds):
        raise ConfigurationError(
            f"MABE2 CSV without seed/update columns must have one row per seed "
            f"(got {len(rows)} rows for {len(seeds)} seeds)."
        )
    values: list[float] = []
    for row in rows:
        if len(row) != len(columns):
            raise ConfigurationError("MABE2 CSV contains a ragged row.")
        values.append(_parse_float_cell(row[metric_index], "metric"))
    return tuple(values)


def bundle_from_mabe2_csv(
    path: Path | str,
    *,
    arm_name: str,
    arm_role: str,
    seeds: Sequence[int],
    metric: str,
    software_version: str = "unknown",
    commit: str = "",
    config_digest: str | None = None,
    extra_arm_map: Mapping[str, str] | None = None,
) -> ClaimgateBundle:
    """Skeleton bundle from one MABE2 DataFile CSV.

    ``extra_arm_map`` is accepted for multi-file campaigns later. Full MABE2
    support is **not** claimed.
    """

    if arm_role not in ARM_ROLES:
        raise ConfigurationError("MABE2 arm_role must be a ClaimGate arm role.")
    if extra_arm_map:
        for role in extra_arm_map.values():
            if role not in ARM_ROLES:
                raise ConfigurationError("MABE2 extra_arm_map roles must be ClaimGate roles.")
    file_path = Path(path)
    if file_path.suffix.lower() != ".csv":
        raise ConfigurationError("MABE2 DataFile CSV adapter expects a .csv filename.")
    if not file_path.is_file():
        raise ConfigurationError(f"MABE2 CSV not found: {file_path}")
    if not seeds:
        raise ConfigurationError("MABE2 adapter requires a user-supplied seed list.")
    if any(type(item) is not int for item in seeds):
        raise ConfigurationError("MABE2 seeds must be integers.")
    normalized_seeds = tuple(seeds)
    if len(set(normalized_seeds)) != len(normalized_seeds):
        raise ConfigurationError("MABE2 seeds must be unique.")
    columns, rows = parse_mabe2_csv(file_path.read_text(encoding="utf-8"))
    if metric not in columns:
        raise ConfigurationError(f"MABE2 CSV has no column {metric!r}.")
    values = _extract_replicate_values(
        columns,
        rows,
        metric=metric,
        seeds=normalized_seeds,
    )
    digest_source = {
        "adapter": "mabe2_skeleton",
        "path": str(file_path),
        "metric": metric,
        "arm": arm_name,
    }
    bundle = ClaimgateBundle(
        software=ClaimgateSoftware(
            name=PRODUCT_NAME, version=software_version, commit=commit
        ),
        seeds=normalized_seeds,
        config_digest=config_digest or canonical_digest(digest_source),
        arms=(ClaimgateArm(name=arm_name, role=arm_role, n=len(values)),),
        outcomes=(
            ClaimgateOutcome(metric=metric, values_by_arm={arm_name: values}),
        ),
        comparisons=(),
        replay=ClaimgateReplay(verified=False, digests=()),
        artifacts=(
            ClaimgateArtifact(
                path=str(file_path.as_posix()),
                sha256=sha256_text_file(file_path),
            ),
        ),
        limitations=(
            "mabe2_csv_skeleton_only",
            "datafile_add_column_write_not_executed",
            "not_full_mabe2_support",
            "not_avida_or_mabe_replacement",
        ),
        extra={
            "adapter": "mabe2_skeleton",
            "full_mabe2_support": False,
            "tokyo_type1_passed": False,
            "avida_replacement": False,
            "replicate_identity": "seed_update_terminal",
        },
    )
    return parse_claimgate_bundle(bundle)
