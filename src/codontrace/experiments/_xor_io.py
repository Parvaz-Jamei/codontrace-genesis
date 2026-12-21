"""Preserve original measurements and reject ambiguous replay inputs."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from codontrace.errors import ConfigurationError


def _unique(items: list[tuple[str, Any]]) -> dict[str, Any]:
    obj = dict(items)
    if len(obj) != len(items):
        raise ConfigurationError("duplicate key in XOR report")
    return obj


def read_report(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_unique)
    if not isinstance(data, dict):
        raise ConfigurationError("expected an XOR report object")
    return data


def write_report(path: Path, data: dict[str, Any]) -> None:
    encoded = json.dumps(data, sort_keys=True, allow_nan=False, separators=(",", ":"))
    with path.open("x", encoding="utf-8") as out:
        out.write(encoded + "\n")
