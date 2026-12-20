"""Source digest must ignore cache directories and survive one that disappears."""

from __future__ import annotations

import shutil
from pathlib import Path

from codontrace.genesis.artifacts import compute_source_digest


def _tree(root: Path) -> None:
    src = root / "src" / "codontrace"
    src.mkdir(parents=True)
    (src / "module.py").write_text("x = 1\n", encoding="utf-8")


def test_hypothesis_cache_does_not_change_the_digest(tmp_path: Path) -> None:
    root = tmp_path / "project"
    _tree(root)
    before = compute_source_digest(str(root))
    cache = root / ".hypothesis" / "tmp"
    cache.mkdir(parents=True)
    (cache / "example").write_text("ephemeral", encoding="utf-8")
    assert compute_source_digest(str(root)) == before


def test_a_vanished_directory_does_not_abort_the_digest(tmp_path: Path, monkeypatch) -> None:
    root = tmp_path / "project"
    _tree(root)
    expected = compute_source_digest(str(root))
    gone = root / "gone"
    gone.mkdir()
    (gone / "z.py").write_text("z = 1\n", encoding="utf-8")
    real_iterdir = Path.iterdir

    def flaky(self: Path):
        if self == gone:
            shutil.rmtree(gone)
            raise FileNotFoundError(self)
        return real_iterdir(self)

    monkeypatch.setattr(Path, "iterdir", flaky)
    assert compute_source_digest(str(root)) == expected
