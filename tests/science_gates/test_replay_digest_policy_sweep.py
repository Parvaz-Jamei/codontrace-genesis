from __future__ import annotations

import ast
import json
import os
import subprocess
import sys
from pathlib import Path, PurePosixPath, PureWindowsPath

import pytest

import codontrace
import codontrace.genesis.replay_integrity as replay_integrity
from codontrace.genesis.replay_integrity import (
    STRICT_REPLAY_CRITICAL_DIGEST_CLASSES,
    audit_replay_digest_policy_registry,
    build_replay_digest_class_policy,
    import_codontrace_package,
    public_digest_dataclass_paths,
    replay_digest_class_policies,
)

# tests/science_gates/this_file.py -> parents[2] is the repository root.
_REPO_ROOT = Path(__file__).resolve().parents[2]
_CODONTRACE_SRC = _REPO_ROOT / "src" / "codontrace"

_JR5_EVIDENCE_PATH = "codontrace.claimgate.jr5_verdict.Jr5Evidence"
_JR5_VERDICT_PATH = "codontrace.claimgate.jr5_verdict.Jr5Verdict"
_JR5_EVIDENCE_DIGEST_FIELDS = ("prereg_record_digest",)
_JR5_VERDICT_DIGEST_FIELDS = ("evidence_digest", "prereg_record_digest")
_JR5_UNREGISTERED_FINDINGS = (
    f"unregistered_digest_class:{_JR5_EVIDENCE_PATH}",
    f"unregistered_digest_class:{_JR5_VERDICT_PATH}",
)


def test_module_path_from_source_is_cross_platform() -> None:
    posix_source = PurePosixPath("src/codontrace/genesis/artifacts.py")
    windows_source = PureWindowsPath("src/codontrace/genesis/artifacts.py")

    assert (
        ".".join(posix_source.relative_to("src").with_suffix("").parts)
        == "codontrace.genesis.artifacts"
    )
    assert (
        ".".join(windows_source.relative_to("src").with_suffix("").parts)
        == "codontrace.genesis.artifacts"
    )


KNOWN_STRICT_CLASSES = {
    "codontrace.genesis.translation_profile.TranslationProfile",
    "codontrace.genesis.structural_mutation.StructuralMutationRecord",
    "codontrace.genesis.causal_validation.PredictiveProbeResult",
    "codontrace.genesis.causal_validation.InterventionResult",
    "codontrace.genesis.innovation_protection.InnovationRecord",
    "codontrace.genesis.adf_runtime.MacroUtilityRecord",
    "codontrace.genesis.adf_runtime.MacroPruningDecision",
    "codontrace.genesis.qd_search.QDSchedulerState",
    "codontrace.genesis.qd_search.QDCandidate",
    "codontrace.genesis.statistical_protocol.OEEMetricsReport",
    "codontrace.genesis.multi_generation.MultiGenerationEvidencePack",
}


def test_source_digest_scan_root_is_resolved_from_the_repo_and_is_nonempty() -> None:
    """The digest-class scan is rooted at the repository, not the process cwd.

    Basis: ``Path("src/codontrace")`` follows the current working directory, so
    a caller that is not at the repo root would scan nothing and the
    completeness sweep could pass vacuously. The root is
    ``Path(__file__).resolve().parents[2] / "src" / "codontrace"``: this file
    lives at ``tests/science_gates/test_replay_digest_policy_sweep.py``, so
    two parents up is the repository root. ``public_digest_dataclass_paths``
    raises ``FileNotFoundError`` when that tree has no ``.py`` files.

    Expected: that path is a directory; the scan returns a non-empty set that
    includes ``codontrace.claimgate.jr5_verdict.Jr5Evidence`` and
    ``codontrace.claimgate.jr5_verdict.Jr5Verdict``, which are present as
    frozen dataclasses with ``*_digest`` fields in the source on this tree.
    """

    assert _CODONTRACE_SRC.is_dir()
    assert _REPO_ROOT.joinpath("src", "codontrace", "genesis", "replay_integrity.py").is_file()
    paths = public_digest_dataclass_paths(_CODONTRACE_SRC)
    assert paths, f"digest-class scan of {_CODONTRACE_SRC} must not be empty"
    assert _JR5_EVIDENCE_PATH in paths
    assert _JR5_VERDICT_PATH in paths


def test_public_digest_dataclass_scan_fails_when_zero_files_found(tmp_path: Path) -> None:
    """A wrong or empty scan root must fail, not return an empty set.

    Basis: ``public_digest_dataclass_paths`` lists ``*.py`` files under the
    given package root and refuses a tree with zero files, because an empty
    discovery set would make the completeness sweep and the unregistered-class
    audit pass vacuously.

    Expected: an empty temporary directory raises ``FileNotFoundError`` whose
    message contains ``no Python files found under`` and the resolved path of
    that directory.
    """

    empty = tmp_path / "empty_codontrace"
    empty.mkdir()
    with pytest.raises(FileNotFoundError, match="no Python files found under") as caught:
        public_digest_dataclass_paths(empty)
    assert str(empty.resolve()) in str(caught.value)


def test_replay_critical_digest_sweep_all_public_digest_objects() -> None:
    source_paths = public_digest_dataclass_paths(_CODONTRACE_SRC)
    import_codontrace_package()
    policy_paths = {policy.class_path for policy in replay_digest_class_policies()}
    assert source_paths - policy_paths == set()
    assert policy_paths >= source_paths
    assert audit_replay_digest_policy_registry() == ()


def test_isolated_package_walk_registers_existing_jr5_digest_policies() -> None:
    """In a fresh interpreter, only the package walk registers the JR5 classes.

    Basis: ``Jr5Evidence`` and ``Jr5Verdict`` call
    ``register_noncritical_digest_class`` from
    ``_register_digest_contracts`` when ``codontrace.claimgate.jr5_verdict``
    is imported (that module, lines 1308-1315). They are not named in
    ``replay_integrity.py``, so an isolated sweep that never imports the
    consumer leaves them out of ``replay_digest_class_policies()``.
    ``audit_replay_digest_policy_registry`` walks the package and then reports
    each AST-discovered class missing from the registry as
    ``unregistered_digest_class:<class_path>``. The pre-walk gap is the same
    finding, derived as the AST scan minus the policy set before any walk.
    ``import_codontrace_package`` walks the whole ``codontrace`` package
    with ``pkgutil.walk_packages``, which imports the consumer and runs the
    existing registration. The digest-like public fields are names equal to
    ``digest`` or containing ``_digest``: ``("prereg_record_digest",)`` on
    Jr5Evidence (a pin to the locked plan digest; the pack content address is
    a ``digest()`` method, not a field) and ``("evidence_digest",
    "prereg_record_digest")`` on Jr5Verdict (references). Neither class has
    ``__post_init__``, so the existing policy is ``non_replay_critical``.

    Expected: a subprocess that imports only ``replay_integrity`` reports
    both class paths absent from the policy set. The derived pre-walk
    findings are
    ``unregistered_digest_class:codontrace.claimgate.jr5_verdict.Jr5Evidence``
    and
    ``unregistered_digest_class:codontrace.claimgate.jr5_verdict.Jr5Verdict``.
    After ``import_codontrace_package()`` in that same process, both paths
    are in the policy set, each policy has ``replay_role="non_replay_critical"``
    and the derived digest fields above, the engine source still does not
    contain ``jr5_verdict``, and ``audit_replay_digest_policy_registry()``
    is empty.
    """

    script = r"""
import json
from pathlib import Path

from codontrace.genesis.replay_integrity import (
    audit_replay_digest_policy_registry,
    build_replay_digest_class_policy,
    import_codontrace_package,
    public_digest_dataclass_paths,
    replay_digest_class_policies,
)

evidence = "codontrace.claimgate.jr5_verdict.Jr5Evidence"
verdict = "codontrace.claimgate.jr5_verdict.Jr5Verdict"
root = Path("src/codontrace")
source = public_digest_dataclass_paths(root)
before_policies = {p.class_path for p in replay_digest_class_policies()}
before_unregistered = [
    f"unregistered_digest_class:{path}"
    for path in sorted(source - before_policies)
    if path.startswith("codontrace.claimgate.jr5_verdict.")
]
optional = list(import_codontrace_package())
after_policies = {p.class_path for p in replay_digest_class_policies()}
after_audit = list(audit_replay_digest_policy_registry())
engine = Path("src/codontrace/genesis/replay_integrity.py").read_text(encoding="utf-8")
payload = {
    "before_has_evidence": evidence in before_policies,
    "before_has_verdict": verdict in before_policies,
    "before_unregistered": before_unregistered,
    "optional_import_errors": optional,
    "after_has_evidence": evidence in after_policies,
    "after_has_verdict": verdict in after_policies,
    "evidence_role": build_replay_digest_class_policy(evidence).replay_role,
    "verdict_role": build_replay_digest_class_policy(verdict).replay_role,
    "evidence_fields": list(build_replay_digest_class_policy(evidence).digest_fields),
    "verdict_fields": list(build_replay_digest_class_policy(verdict).digest_fields),
    "after_unregistered": [
        item for item in after_audit if item.startswith("unregistered_digest_class:codontrace.claimgate.jr5_verdict.")
    ],
    "audit_empty": after_audit == [],
    "engine_names_jr5": "jr5_verdict" in engine,
}
print(json.dumps(payload, sort_keys=True))
"""
    env = os.environ.copy()
    src = str(_REPO_ROOT / "src")
    existing = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = src + (os.pathsep + existing if existing else "")
    proc = subprocess.run(
        [sys.executable, "-c", script],
        cwd=_REPO_ROOT,
        env=env,
        check=False,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    result = json.loads(proc.stdout.strip().splitlines()[-1])
    assert result["before_has_evidence"] is False
    assert result["before_has_verdict"] is False
    assert result["before_unregistered"] == list(_JR5_UNREGISTERED_FINDINGS)
    assert result["after_has_evidence"] is True
    assert result["after_has_verdict"] is True
    assert result["evidence_role"] == "non_replay_critical"
    assert result["verdict_role"] == "non_replay_critical"
    assert result["evidence_fields"] == list(_JR5_EVIDENCE_DIGEST_FIELDS)
    assert result["verdict_fields"] == list(_JR5_VERDICT_DIGEST_FIELDS)
    assert result["after_unregistered"] == []
    assert result["audit_empty"] is True
    assert result["engine_names_jr5"] is False
    assert result["optional_import_errors"] == []


def test_audit_reports_unregistered_digest_classes_found_by_ast(monkeypatch: pytest.MonkeyPatch) -> None:
    """The registry audit reports AST-discovered classes that have no policy.

    Basis: ``audit_replay_digest_policy_registry`` compares the AST scan of
    public digest-bearing dataclasses with the union of the strict and
    non-replay-critical registries. Each path in the scan but not in the
    registry is emitted as ``unregistered_digest_class:<class_path>``. The
    probe path is not a real class; it is unioned onto the live scan so the
    derived finding can be checked without deleting a registration.

    Expected: after ``import_codontrace_package()`` (so the real JR5 classes
    are registered), a scan that is the live set plus
    ``codontrace.testing._probe.ProbeDigest`` produces the finding
    ``unregistered_digest_class:codontrace.testing._probe.ProbeDigest``.
    The live JR5 unregistered findings are absent. The live audit, without
    the probe, does not contain the probe finding.
    """

    import_codontrace_package()
    probe = "codontrace.testing._probe.ProbeDigest"
    real = replay_integrity.public_digest_dataclass_paths

    def with_probe(package_root: Path) -> set[str]:
        return real(package_root) | {probe}

    monkeypatch.setattr(replay_integrity, "public_digest_dataclass_paths", with_probe)
    findings = audit_replay_digest_policy_registry()
    assert f"unregistered_digest_class:{probe}" in findings
    assert _JR5_UNREGISTERED_FINDINGS[0] not in findings
    assert _JR5_UNREGISTERED_FINDINGS[1] not in findings
    monkeypatch.undo()
    live = audit_replay_digest_policy_registry()
    assert f"unregistered_digest_class:{probe}" not in live
    assert audit_replay_digest_policy_registry() == ()


def test_digest_policy_marks_non_evidence_reference_classes_explicitly() -> None:
    policy = build_replay_digest_class_policy("codontrace.genesis.artifacts.RunManifest")
    assert policy.replay_role == "non_replay_critical"
    assert policy.evidence_role == "reference_or_summary_only_not_scientific_evidence"
    assert policy.validation_mode == "excluded_from_claim_granting_without_validated_artifact"


def test_known_replay_critical_digest_classes_are_strictly_registered() -> None:
    assert set(STRICT_REPLAY_CRITICAL_DIGEST_CLASSES) >= KNOWN_STRICT_CLASSES
    for path in KNOWN_STRICT_CLASSES:
        policy = build_replay_digest_class_policy(path)
        assert policy.replay_critical
        assert policy.validation_mode == "constructor_or_factory_must_validate_digest"


_PROBE_NAME = "codontrace.zz_probe"
_INTERNAL_MISSING = "codontrace.no_such_internal_module"
_THIRD_PARTY_MISSING = "paho_not_installed_zz"
_THIRD_PARTY_RECORD = (
    f"optional_import_error:{_PROBE_NAME}:ModuleNotFoundError:{_THIRD_PARTY_MISSING}"
)


def _inject_walk_probe(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, files: dict[str, str]) -> None:
    """Put a temporary ``codontrace.zz_probe`` package or module on the search path."""

    for rel, body in files.items():
        target = tmp_path / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(body, encoding="utf-8")
    monkeypatch.setattr(codontrace, "__path__", [*codontrace.__path__, str(tmp_path)])
    stale = [name for name in sys.modules if name == _PROBE_NAME or name.startswith(_PROBE_NAME + ".")]
    for name in stale:
        monkeypatch.delitem(sys.modules, name)


@pytest.mark.parametrize(
    ("files", "expected_exc"),
    [
        ({"zz_probe/__init__.py": "raise RuntimeError('boom')\n"}, RuntimeError),
        ({"zz_probe.py": "raise RuntimeError('boom')\n"}, RuntimeError),
        ({"zz_probe.py": "def (\n"}, SyntaxError),
        ({"zz_probe/__init__.py": f"import {_INTERNAL_MISSING}\n"}, ModuleNotFoundError),
        ({"zz_probe.py": f"import {_INTERNAL_MISSING}\n"}, ModuleNotFoundError),
    ],
    ids=(
        "package_runtime_error",
        "module_runtime_error",
        "module_syntax_error",
        "package_missing_internal",
        "module_missing_internal",
    ),
)
def test_package_walk_raises_on_real_import_errors(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    files: dict[str, str],
    expected_exc: type[BaseException],
) -> None:
    """A real import error in a discovered module is raised, not recorded.

    Basis: ``import_codontrace_package`` walks ``codontrace`` with
    ``pkgutil.walk_packages`` and imports every yielded name.
    ``RuntimeError`` and ``SyntaxError`` are not optional-extra failures.
    ``ModuleNotFoundError.name`` for ``import codontrace.no_such_internal_module``
    is ``codontrace.no_such_internal_module``, which starts with
    ``codontrace``, so ``_record_optional_import_error`` re-raises it.
    The probe is injected by appending a temporary directory to
    ``codontrace.__path__`` and removing any cached ``codontrace.zz_probe``
    modules, so the walk discovers ``codontrace.zz_probe``.

    Expected: ``import_codontrace_package()`` raises the parametrized
    exception. For the ``RuntimeError`` cases the message contains
    ``boom``. For the ``ModuleNotFoundError`` cases
    ``exception.name`` is ``codontrace.no_such_internal_module``.
    """

    _inject_walk_probe(monkeypatch, tmp_path, files)
    with pytest.raises(expected_exc) as caught:
        import_codontrace_package()
    if expected_exc is RuntimeError:
        assert "boom" in str(caught.value)
    if expected_exc is ModuleNotFoundError:
        assert caught.value.name == _INTERNAL_MISSING


def test_package_walk_records_a_missing_third_party_name_once(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """A missing optional-extra name is recorded once, not raised.

    Basis: ``import paho_not_installed_zz`` raises
    ``ModuleNotFoundError`` whose ``.name`` is ``paho_not_installed_zz``,
    which does not start with ``codontrace``. That is recorded as
    ``optional_import_error:<module>:<exc_class>:<missing>``. The probe
    is a package so both the explicit import loop and ``walk_packages``
    ``onerror`` see the same failure; the returned tuple must not list
    that record twice.

    Expected: ``import_codontrace_package()`` returns a tuple in which
    ``optional_import_error:codontrace.zz_probe:ModuleNotFoundError:paho_not_installed_zz``
    appears exactly once, and it is the only ``zz_probe`` record.
    """

    _inject_walk_probe(
        monkeypatch, tmp_path, {"zz_probe/__init__.py": f"import {_THIRD_PARTY_MISSING}\n"}
    )
    records = import_codontrace_package()
    assert records.count(_THIRD_PARTY_RECORD) == 1
    assert [item for item in records if "zz_probe" in item] == [_THIRD_PARTY_RECORD]


def test_live_package_walk_returns_no_optional_import_errors() -> None:
    """The committed package has no missing optional-extra imports.

    Basis: on this tree every ``codontrace`` module either imports or, for
    a missing third-party extra, would contribute an
    ``optional_import_error:...`` record. A complete walk of the live
    ``__path__`` (no probe directory) should therefore return an empty
    tuple.

    Expected: ``import_codontrace_package() == ()``.
    """

    assert import_codontrace_package() == ()


def test_audit_is_empty_after_chdir_to_an_empty_directory(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """The audit is rooted at the package file, not the process cwd, and walks itself.

    Basis: ``codontrace_package_root`` is
    ``Path(codontrace.__file__).resolve().parent``, not a cwd-relative
    ``src/codontrace``. ``audit_replay_digest_policy_registry`` calls
    ``import_codontrace_package()`` before the AST scan. A fresh interpreter
    whose cwd is an empty directory has not imported the JR5 consumer and
    cannot see ``src/codontrace`` via the cwd.

    Expected: after ``monkeypatch.chdir`` to an empty temporary directory,
    ``audit_replay_digest_policy_registry()`` returns ``()``. A subprocess
    started in that same directory, importing only the audit, also returns
    ``()``.
    """

    monkeypatch.chdir(tmp_path)
    assert audit_replay_digest_policy_registry() == ()
    env = os.environ.copy()
    src = str(_REPO_ROOT / "src")
    existing = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = src + (os.pathsep + existing if existing else "")
    script = (
        "from codontrace.genesis.replay_integrity import audit_replay_digest_policy_registry\n"
        "print(list(audit_replay_digest_policy_registry()))\n"
    )
    proc = subprocess.run(
        [sys.executable, "-c", script],
        cwd=tmp_path,
        env=env,
        check=False,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert proc.stdout.strip().splitlines()[-1] == "[]"


def test_audit_reports_unreadable_source_when_the_package_root_is_empty(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """An empty package root is a finding, not a vacuous empty scan.

    Basis: ``audit_replay_digest_policy_registry`` catches
    ``FileNotFoundError`` from ``public_digest_dataclass_paths`` and
    reports ``digest_source_unreadable:<exception>``. That exception's
    message is ``no Python files found under <resolved root>``.

    Expected: with ``codontrace_package_root`` patched to an empty
    temporary directory, the audit contains exactly one finding that
    starts with ``digest_source_unreadable:``, includes
    ``no Python files found under`` and the resolved empty path, and
    contains no ``unregistered_digest_class:`` entry.
    """

    empty = tmp_path / "empty_root"
    empty.mkdir()
    monkeypatch.setattr(replay_integrity, "codontrace_package_root", lambda: empty)
    findings = audit_replay_digest_policy_registry()
    unreadables = [item for item in findings if item.startswith("digest_source_unreadable:")]
    assert len(unreadables) == 1
    assert "no Python files found under" in unreadables[0]
    assert str(empty.resolve()) in unreadables[0]
    assert not any(item.startswith("unregistered_digest_class:") for item in findings)


def _write_utf8(path: Path, text: str) -> None:
    """Write ``text`` as UTF-8 bytes with no newline translation.

    ``Path.write_text`` in text mode turns ``\n`` into ``\r\n`` on
    Windows, so an on-disk size would no longer match
    ``len(text.encode("utf-8"))``. The production fingerprint hashes
    raw bytes; tests must write the same bytes on every OS.
    """

    path.write_bytes(text.encode("utf-8"))


def test_digest_scan_sees_a_new_dataclass_added_under_the_same_root(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """A cached AST scan is not reused after a new source file appears.

    Basis: L5 (tester delta on 013a453, case a). A new digest dataclass
    added under the same package root in the same process was hidden:
    ``audit_replay_digest_policy_registry()`` stayed empty, while a fresh
    process reported
    ``unregistered_digest_class:codontrace.zz_newdigest.ZzNew``.
    ``public_digest_dataclass_paths`` now keys the cache on the resolved
    root together with the content hash of each ``*.py`` file, so a new
    file is a cache miss.

    Expected: a temporary package root that starts with only
    ``__init__.py`` yields an empty set from
    ``public_digest_dataclass_paths``. After writing ``zz_newdigest.py``
    containing ``@dataclass(frozen=True) class ZzNew`` with field
    ``digest: str``, the same call returns exactly
    ``{"codontrace.zz_newdigest.ZzNew"}``. With
    ``codontrace_package_root`` patched to that directory,
    ``audit_replay_digest_policy_registry()`` includes
    ``unregistered_digest_class:codontrace.zz_newdigest.ZzNew``.
    """

    root = tmp_path / "package_root"
    root.mkdir()
    _write_utf8(root / "__init__.py", "")
    assert public_digest_dataclass_paths(root) == set()
    _write_utf8(
        root / "zz_newdigest.py",
        "from dataclasses import dataclass\n"
        "\n"
        "@dataclass(frozen=True)\n"
        "class ZzNew:\n"
        "    digest: str\n",
    )
    assert public_digest_dataclass_paths(root) == {"codontrace.zz_newdigest.ZzNew"}
    monkeypatch.setattr(replay_integrity, "codontrace_package_root", lambda: root)
    findings = audit_replay_digest_policy_registry()
    assert "unregistered_digest_class:codontrace.zz_newdigest.ZzNew" in findings


def test_package_walk_reraises_after_a_cached_success_when_the_tree_changes(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """A cached successful walk is not reused after files on the path change.

    Basis: L5 (tester delta on 013a453, case C4). A raised error is not
    cached. After a later successful walk is cached for that
    ``__path__``, breaking the same path again returned the cached empty
    tuple and hid the new error. The walk cache is now keyed on the
    ``__path__`` entries together with the content hash of each ``*.py``
    file under those entries, and ``importlib.invalidate_caches`` runs
    on a miss so a newly written module is importable.

    Expected: with a temporary directory already on ``codontrace.__path__``,
    the first walk returns ``()``. After writing ``zz_probe.py`` that
    raises ``RuntimeError('boom')`` into that same directory, the second
    walk raises ``RuntimeError`` whose message contains ``boom``.
    """

    monkeypatch.setattr(codontrace, "__path__", [*codontrace.__path__, str(tmp_path)])
    assert import_codontrace_package() == ()
    _write_utf8(tmp_path / "zz_probe.py", "raise RuntimeError('boom')\n")
    stale = [name for name in sys.modules if name == _PROBE_NAME or name.startswith(_PROBE_NAME + ".")]
    for name in stale:
        monkeypatch.delitem(sys.modules, name)
    with pytest.raises(RuntimeError) as caught:
        import_codontrace_package()
    assert "boom" in str(caught.value)


_DIGEST_V1 = (
    "from dataclasses import dataclass\n"
    "\n"
    "@dataclass(frozen=True)\n"
    "class ZzSame:\n"
    "    digest: str\n"
)
# Same byte length as _DIGEST_V1: the field is renamed so the class is
# no longer digest-bearing.
_DIGEST_V2_SAME_SIZE = _DIGEST_V1.replace("digest: str", "dxgest: str")
_DIGEST_V3_LONGER = (
    "from dataclasses import dataclass\n"
    "\n"
    "@dataclass(frozen=True)\n"
    "class ZzSame:\n"
    "    value: int\n"
)
_NESTED_MODULE = "codontrace.subpkg.zz_nested.ZzSame"


def test_digest_scan_sees_a_same_size_rewrite_with_a_later_mtime(tmp_path: Path) -> None:
    """A same-size in-place rewrite is a cache miss even when mtime moves.

    Basis: L5 F2 (tester review of c8d5dfb, mutant M2). A stamp that
    kept only mtime (no size, no content) could still miss this case if
    tests only added files, because the path set changed. An in-place
    rename of the ``digest`` field to ``dxgest`` keeps the path and the
    byte length (``len(_DIGEST_V1) == len(_DIGEST_V2_SAME_SIZE)``) and
    only the later mtime would have distinguished an mtime-only stamp.
    The content hash changes because the bytes changed.

    Expected: after a first scan returns
    ``{"codontrace.zz_same.ZzSame"}``, rewriting the file to
    ``_DIGEST_V2_SAME_SIZE`` and setting a later mtime makes the next
    ``public_digest_dataclass_paths`` call return an empty set.
    """

    root = tmp_path / "package_root"
    root.mkdir()
    _write_utf8(root / "__init__.py", "")
    target = root / "zz_same.py"
    _write_utf8(target, _DIGEST_V1)
    size_v1 = target.stat().st_size
    assert size_v1 == len(_DIGEST_V1.encode("utf-8"))
    assert len(_DIGEST_V1.encode("utf-8")) == len(_DIGEST_V2_SAME_SIZE.encode("utf-8"))
    assert public_digest_dataclass_paths(root) == {"codontrace.zz_same.ZzSame"}
    _write_utf8(target, _DIGEST_V2_SAME_SIZE)
    later = target.stat().st_mtime_ns + 10**9
    os.utime(target, ns=(later, later))
    assert target.stat().st_size == size_v1
    assert public_digest_dataclass_paths(root) == set()


def test_digest_scan_sees_a_same_size_rewrite_with_the_same_mtime(tmp_path: Path) -> None:
    """A same-size rewrite inside one mtime tick is not served stale.

    Basis: L5 F1 (tester review of c8d5dfb). A stamp of
    ``(path, mtime_ns, size)`` missed a same-size rewrite whose mtime
    was restored or that landed in the same filesystem tick. The
    content hash of the bytes changes even when path, length and mtime
    stay the same.

    Expected: after a first scan returns
    ``{"codontrace.zz_same.ZzSame"}``, rewriting the file to
    ``_DIGEST_V2_SAME_SIZE`` and restoring the previous mtime makes
    the next ``public_digest_dataclass_paths`` call return an empty
    set. The file's size and ``st_mtime_ns`` are unchanged.
    """

    root = tmp_path / "package_root"
    root.mkdir()
    _write_utf8(root / "__init__.py", "")
    target = root / "zz_same.py"
    _write_utf8(target, _DIGEST_V1)
    size_v1 = target.stat().st_size
    assert size_v1 == len(_DIGEST_V1.encode("utf-8"))
    old_mtime = target.stat().st_mtime_ns
    assert public_digest_dataclass_paths(root) == {"codontrace.zz_same.ZzSame"}
    _write_utf8(target, _DIGEST_V2_SAME_SIZE)
    os.utime(target, ns=(old_mtime, old_mtime))
    assert target.stat().st_size == size_v1
    assert target.stat().st_mtime_ns == old_mtime
    assert public_digest_dataclass_paths(root) == set()


def test_digest_scan_sees_a_content_only_rewrite_of_different_size(tmp_path: Path) -> None:
    """A rewrite that changes only the file bytes is a cache miss.

    Basis: L5 F2 (tester review of c8d5dfb, mutants M3 and M4). A stamp
    of the path set alone, or of path plus size with no content hash,
    still matches when tests only added files. Replacing the digest
    field with a longer non-digest body keeps the path and changes
    the length and the hash.

    Expected: after a first scan returns
    ``{"codontrace.zz_same.ZzSame"}``, rewriting the file to
    ``_DIGEST_V3_LONGER`` (a different byte length, no ``digest``
    field) makes the next call return an empty set.
    """

    root = tmp_path / "package_root"
    root.mkdir()
    _write_utf8(root / "__init__.py", "")
    target = root / "zz_same.py"
    _write_utf8(target, _DIGEST_V1)
    size_v1 = target.stat().st_size
    assert public_digest_dataclass_paths(root) == {"codontrace.zz_same.ZzSame"}
    _write_utf8(target, _DIGEST_V3_LONGER)
    assert len(_DIGEST_V3_LONGER.encode("utf-8")) != len(_DIGEST_V1.encode("utf-8"))
    assert target.stat().st_size != size_v1
    assert public_digest_dataclass_paths(root) == set()


def test_digest_scan_sees_a_dataclass_added_in_a_nested_package(tmp_path: Path) -> None:
    """A new file under a subdirectory is visible to the fingerprint and the scan.

    Basis: L5 F2 (tester review of c8d5dfb, mutant M10). A fingerprint
    that used ``glob("*.py")`` instead of ``rglob("*.py")`` would not
    see a nested path, so the stamp of the root would stay the same
    and a cached empty scan would hide the new class. The committed
    digest-bearing classes all live in nested packages.

    Expected: a root that starts with only ``__init__.py`` scans to an
    empty set. After writing ``subpkg/__init__.py`` and
    ``subpkg/zz_nested.py`` containing ``ZzSame`` with field
    ``digest: str``, the next scan returns exactly
    ``{"codontrace.subpkg.zz_nested.ZzSame"}``.
    """

    root = tmp_path / "package_root"
    root.mkdir()
    _write_utf8(root / "__init__.py", "")
    assert public_digest_dataclass_paths(root) == set()
    nested = root / "subpkg"
    nested.mkdir()
    _write_utf8(nested / "__init__.py", "")
    _write_utf8(nested / "zz_nested.py", _DIGEST_V1)
    assert public_digest_dataclass_paths(root) == {_NESTED_MODULE}


def test_digest_scan_reuses_a_cached_result_when_the_tree_is_unchanged(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """A second scan of an unchanged tree does not parse the sources again.

    Basis: L5 F2 (tester review of c8d5dfb, mutant M7). A cache that
    never hits would still pass every miss-path test, because each
    call would rescan and return the correct set. The second call with
    the same bytes must reuse the stored result.

    Expected: after the first ``public_digest_dataclass_paths`` call
    returns ``{"codontrace.zz_same.ZzSame"}`` and has invoked
    ``ast.parse`` at least once, a second call returns the same set
    and does not call ``ast.parse`` again.
    """

    root = tmp_path / "package_root"
    root.mkdir()
    _write_utf8(root / "__init__.py", "")
    _write_utf8(root / "zz_same.py", _DIGEST_V1)
    calls = {"n": 0}
    real_parse = replay_integrity.ast.parse

    def counted_parse(source: str, *args: object, **kwargs: object) -> ast.AST:
        calls["n"] += 1
        return real_parse(source, *args, **kwargs)

    monkeypatch.setattr(replay_integrity.ast, "parse", counted_parse)
    first = public_digest_dataclass_paths(root)
    assert first == {"codontrace.zz_same.ZzSame"}
    assert calls["n"] >= 1
    seen = calls["n"]
    second = public_digest_dataclass_paths(root)
    assert second == first
    assert calls["n"] == seen


def test_package_walk_calls_invalidate_caches_only_on_a_miss(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """``invalidate_caches`` runs on a walk miss, not on a cache hit.

    Basis: L5 F2 (tester review of c8d5dfb, mutant M5). Removing the
    ``invalidate_caches()`` call can still pass tests that only check
    the walk result, because some finders notice a new file without
    that call. A spy must see the call on a miss and not on a hit.

    Expected: the first walk of a temporary directory already on
    ``codontrace.__path__`` calls ``invalidate_caches`` at least once
    and returns ``()``. The second walk, with the tree unchanged,
    does not call it and still returns ``()``. After writing
    ``zz_probe.py`` (a no-op module), the third walk calls it again.
    """

    calls = {"n": 0}
    real_invalidate = replay_integrity.invalidate_caches

    def counted_invalidate() -> None:
        calls["n"] += 1
        real_invalidate()

    monkeypatch.setattr(replay_integrity, "invalidate_caches", counted_invalidate)
    monkeypatch.setattr(codontrace, "__path__", [*codontrace.__path__, str(tmp_path)])
    assert import_codontrace_package() == ()
    assert calls["n"] >= 1
    after_first = calls["n"]
    assert import_codontrace_package() == ()
    assert calls["n"] == after_first
    _write_utf8(tmp_path / "zz_probe.py", "x = 1\n")
    stale = [name for name in sys.modules if name == _PROBE_NAME or name.startswith(_PROBE_NAME + ".")]
    for name in stale:
        monkeypatch.delitem(sys.modules, name)
    assert import_codontrace_package() == ()
    assert calls["n"] > after_first


def test_python_tree_fingerprint_is_empty_for_a_missing_directory(tmp_path: Path) -> None:
    """A missing path yields the empty stamp, not an error.

    Basis: L5 L3 (tester review of c8d5dfb).
    ``_python_tree_fingerprint`` documents that a missing directory
    yields ``()``.

    Expected: ``_python_tree_fingerprint(tmp_path / "absent")`` is
    exactly ``()``.
    """

    assert replay_integrity._python_tree_fingerprint(tmp_path / "absent") == ()


def test_python_tree_fingerprint_does_not_walk_a_missing_directory(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """A missing root returns before any directory walk.

    Basis: L5 L7 (tester review of dc44cd3/80b2c6a). The empty-stamp test
    above passes even without the ``is_dir`` guard, because ``rglob`` on a
    missing directory yields nothing; it pins the result but not the
    guard. Background: a guard clause that returns early for a missing
    input is the usual way to make a function's behaviour independent of
    library edge cases (here, how a directory walk treats a missing path
    in a given Python version). Spying on the walk is the standard way to
    test that an early return happens.

    Expected: with ``Path.rglob`` replaced by a function that records the
    call and raises, ``_python_tree_fingerprint(tmp_path / "absent")`` is
    exactly ``()`` and ``rglob`` was never called. For an existing
    directory the same spy is called once (control).

    Result analysis (after running): passes on the shipped code. With the
    ``is_dir`` guard removed the spy is reached and raises, so the test
    fails; that mutant (N8 in the tester's table) is killed.
    """

    calls: list[str] = []

    def _spy(self: Path, pattern: str) -> object:
        calls.append(str(self))
        raise AssertionError("rglob reached for " + str(self))

    monkeypatch.setattr(Path, "rglob", _spy)
    assert replay_integrity._python_tree_fingerprint(tmp_path / "absent") == ()
    assert calls == []
    present = tmp_path / "present"
    present.mkdir()
    with pytest.raises(AssertionError, match="rglob reached"):
        replay_integrity._python_tree_fingerprint(present)
    assert calls == [str(present)]


def test_digest_scan_sees_a_rename_of_an_unchanged_file(tmp_path: Path) -> None:
    """Renaming a source file with identical bytes is a cache miss.

    Basis: L5 L1 (tester review of dc44cd3/80b2c6a, mutant N3). If the
    relative path were dropped from the stamp, a rename (same bytes, same
    length, same digest) would leave the stamp unchanged and the scan
    would return the old module name. Background: content-addressed caches
    key on content alone only when the result does not depend on the
    name; here the module path is part of the result, so the name must be
    part of the key.

    Expected: a root with ``a.py`` holding ``ZzSame`` yields
    ``{"codontrace.a.ZzSame"}``; after renaming it to ``b.py`` the same
    call yields exactly ``{"codontrace.b.ZzSame"}``. Each stamp entry's
    digest is 32 hex characters (16 bytes), which pins the digest size.

    Result analysis (after running): passes on the shipped code. Dropping
    the relpath from the stamp makes the second call return the stale
    ``a`` name, and a 1-byte digest or a 2-hex truncation fails the length
    assertion; those mutants (N3, N4, N5) are killed.
    """

    root = tmp_path / "package_root"
    root.mkdir()
    _write_utf8(root / "__init__.py", "")
    _write_utf8(root / "a.py", _DIGEST_V1)
    assert public_digest_dataclass_paths(root) == {"codontrace.a.ZzSame"}
    stamp = replay_integrity._python_tree_fingerprint(root)
    assert all(len(entry[2]) == 32 for entry in stamp)
    (root / "a.py").rename(root / "b.py")
    assert public_digest_dataclass_paths(root) == {"codontrace.b.ZzSame"}


def test_digest_scan_sees_a_last_byte_change_in_a_large_file(tmp_path: Path) -> None:
    """A change in the last byte of an 8 KB source file is a cache miss.

    Basis: L5 L1 (tester review of dc44cd3/80b2c6a, mutant N1b). The other
    tests use files under 100 bytes, so a stamp that hashed only a prefix
    (for example the first 4096 bytes) would pass them while missing an
    edit further in. Background: partial-content hashing is a common
    speed shortcut in change detectors and is unsafe whenever an edit can
    fall outside the hashed window; a test must place the edit past any
    plausible window and keep the length unchanged.

    Expected: a file of a comment line padded past 8192 bytes followed by
    ``ZzSame`` with field ``digest: str`` yields ``{"codontrace.a.ZzSame"}``.
    Rewriting it with the same length, changing only the field name in the
    last line (``digest`` to ``dxgest``), keeps the size equal and makes
    the same call return an empty set.

    Result analysis (after running): passes on the shipped code. Hashing
    only the first 4096 bytes leaves the stamp unchanged (same length,
    same prefix), the cached scan is served, and the test fails; the
    prefix-hash mutant is killed.
    """

    root = tmp_path / "package_root"
    root.mkdir()
    _write_utf8(root / "__init__.py", "")
    pad = "# " + "x" * 8200 + "\n"
    target = root / "a.py"
    _write_utf8(target, pad + _DIGEST_V1)
    size = target.stat().st_size
    assert size > 8192
    assert public_digest_dataclass_paths(root) == {"codontrace.a.ZzSame"}
    edited = pad + _DIGEST_V1.replace("digest: str", "dxgest: str")
    assert edited.endswith("dxgest: str\n")
    _write_utf8(target, edited)
    assert target.stat().st_size == size
    assert public_digest_dataclass_paths(root) == set()


def test_python_tree_fingerprint_skips_full_restore_files(tmp_path: Path) -> None:
    """``FULL_RESTORE`` sources are omitted from the stamp and the scan.

    Basis: L5 L3 (tester review of c8d5dfb). The fingerprint skips any
    ``*.py`` file whose name contains ``FULL_RESTORE``, matching
    ``public_digest_dataclass_paths``. Adding such a file must not
    change the stamp or surface a digest class.

    Expected: a root that contains only ``__init__.py`` has a stamp
    of one entry, for ``__init__.py``. After writing
    ``legacy_FULL_RESTORE.py`` with ``ZzSame`` and field ``digest: str``,
    the stamp is unchanged, it does not mention ``FULL_RESTORE``, and
    ``public_digest_dataclass_paths`` still returns an empty set.
    """

    root = tmp_path / "package_root"
    root.mkdir()
    _write_utf8(root / "__init__.py", "")
    before = replay_integrity._python_tree_fingerprint(root)
    assert len(before) == 1
    assert before[0][0] == "__init__.py"
    _write_utf8(root / "legacy_FULL_RESTORE.py", _DIGEST_V1)
    after = replay_integrity._python_tree_fingerprint(root)
    assert after == before
    assert all("FULL_RESTORE" not in item[0] for item in after)
    assert public_digest_dataclass_paths(root) == set()
