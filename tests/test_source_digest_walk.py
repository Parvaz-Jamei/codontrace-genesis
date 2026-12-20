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


def test_default_walk_stays_inside_the_source_trees(tmp_path: Path) -> None:
    from codontrace.genesis.artifacts import _digest_candidates

    root = tmp_path / "repo"
    (root / "src" / "codontrace").mkdir(parents=True)
    (root / "src" / "codontrace" / "a.py").write_text("x = 1\n", encoding="utf-8")
    (root / "docs").mkdir()
    (root / "docs" / "a.md").write_text("doc\n", encoding="utf-8")
    (root / "pyproject.toml").write_text("[project]\n", encoding="utf-8")
    (root / "README.md").write_text("r\n", encoding="utf-8")
    (root / "tests").mkdir()
    (root / "tests" / "secret.py").write_text("nope\n", encoding="utf-8")
    cache = root / ".hypothesis" / "tmp"
    cache.mkdir(parents=True)
    (cache / "x").write_text("gone\n", encoding="utf-8")
    excluded = {
        ".hypothesis",
        "__pycache__",
        ".pytest_cache",
        ".mypy_cache",
        ".ruff_cache",
        "build",
        "dist",
        "htmlcov",
    }
    rels = {
        path.relative_to(root).as_posix()
        for path in _digest_candidates(root, excluded, explicit_root=False)
        if path.is_file()
    }
    assert "src/codontrace/a.py" in rels
    assert "docs/a.md" in rels
    assert "pyproject.toml" in rels
    assert "tests/secret.py" not in rels
    assert not any(name.startswith(".hypothesis/") for name in rels)
