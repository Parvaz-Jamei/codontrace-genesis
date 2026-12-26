"""Phase 1 hardening regression tests for ClaimGate, Zenodo, RO-Crate CLI, and ESP32."""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from statistics import mean, stdev

import pytest

from codontrace.claimgate.__main__ import main as claimgate_main
from codontrace.claimgate.adapters.biomedical import bundle_from_hil_study
from codontrace.claimgate.auditor import _is_below_sign_flip_floor, audit_bundle
from codontrace.claimgate.schema import parse_claimgate_bundle
from codontrace.errors import ConfigurationError
from codontrace.preregistration import hash_plan
from codontrace.preregistration._network import HttpResponse
from codontrace.preregistration.zenodo import ZenodoClient
from codontrace.swarm.devices.esp32 import (
    McuProvenance,
    MoveCommand,
    SensorReading,
    TransportEsp32Bridge,
    parse_mcu_provenance,
)

_FIXTURES_PREREG = Path(__file__).resolve().parent / "preregistration" / "fixtures"
_LEVEL2_FIXTURE = Path(__file__).resolve().parent / "fixtures" / "claimgate" / "level2_difference.json"


def _valid_mcu() -> McuProvenance:
    return McuProvenance(
        mcu_arch="xtensa-lx7",
        board_id="esp32s3-devkitc-1",
        flash_bytes=16_777_216,
        psram_bytes=8_388_608,
        firmware_sha256="b" * 64,
        reset_reason="power_on",
        cpu_mhz=240.0,
        transport_mode="loopback",
        loopback_mode=True,
        capture_metric_name="tracking_rmse",
        capture_error=0.02,
        median_latency_us=35.0,
        p99_latency_us=92.0,
    )


def _sign_flip_bundle(
    *,
    treat: list[float],
    abl: list[float],
    ctrl: list[float] | None = None,
    p: float,
    raw_p_values: list[float] | None = None,
    second_comparison: bool = False,
    include_outcomes: bool = True,
    schema: str = "claimgate_bundle_v1",
    test: str = "paired_sign_flip_bca",
    correction: str = "holm",
) -> dict[str, object]:
    n = len(treat)
    ctrl_vals = ctrl if ctrl is not None else [5.0 + 0.02 * i for i in range(n)]
    deltas = [a - b for a, b in zip(treat, abl, strict=True)]
    sd1 = stdev(deltas) if len(deltas) > 1 else 0.0
    dz1 = mean(deltas) / sd1 if sd1 > 0.0 else 0.0
    comparisons: list[dict[str, object]] = [
        {
            "a": "treat",
            "b": "abl",
            "effect_size": dz1 if test == "paired_sign_flip_bca" else mean(deltas),
            "ci_low": min(deltas) if deltas else 0.0,
            "ci_high": max(deltas) if deltas else 0.0,
            "p": p,
            "test": test,
            "correction": correction,
        }
    ]
    if second_comparison:
        deltas2 = [a - b for a, b in zip(treat, ctrl_vals, strict=True)]
        sd2 = stdev(deltas2) if len(deltas2) > 1 else 0.0
        dz2 = mean(deltas2) / sd2 if sd2 > 0.0 else 0.0
        comparisons.append(
            {
                "a": "treat",
                "b": "ctrl",
                "effect_size": dz2 if test == "paired_sign_flip_bca" else mean(deltas2),
                "ci_low": min(deltas2) if deltas2 else 0.0,
                "ci_high": max(deltas2) if deltas2 else 0.0,
                "p": p,
                "test": test,
                "correction": correction,
            }
        )
    extra: dict[str, object] = {}
    if raw_p_values is not None:
        extra["raw_p_values"] = raw_p_values
    outcomes = (
        [{"metric": "score", "values_by_arm": {"treat": treat, "abl": abl, "ctrl": ctrl_vals}}]
        if include_outcomes
        else []
    )
    return {
        "schema": schema,
        "software": {"name": "codontrace-test", "version": "0.1.0", "commit": "abc1234"},
        "seeds": list(range(1, n + 1)),
        "config_digest": hashlib.sha256(b"cfg").hexdigest(),
        "arms": [
            {"name": "treat", "role": "treatment", "n": n},
            {"name": "abl", "role": "channel_off", "n": n},
            {"name": "ctrl", "role": "negative_control", "n": n},
        ],
        "outcomes": outcomes,
        "comparisons": comparisons,
        "replay": {"verified": True, "digests": [hashlib.sha256(b"replay").hexdigest()]},
        "artifacts": [{"path": "results.json", "sha256": hashlib.sha256(b"artifact").hexdigest()}],
        "limitations": ["Synthetic hardening regression bundle."],
        "extra": extra,
    }


def test_exact_sign_flip_floor_uses_nonzero_paired_deltas_and_handles_ties() -> None:
    """Zero paired differences are invariant under sign flips (Phipson & Smyth 2010), so effective k excludes ties."""
    # n=10 replicates, 5 tied pairs -> k=5 nonzero deltas, so exact two-sided floor is 2 / 2**5 = 0.0625.
    treat = [10.0, 10.0, 10.0, 10.0, 10.0, 11.0, 12.0, 13.0, 14.0, 15.0]
    abl = [10.0, 10.0, 10.0, 10.0, 10.0, 6.0, 6.5, 7.0, 7.5, 8.0]
    tied_fail = audit_bundle(_sign_flip_bundle(treat=treat, abl=abl, p=0.01))
    assert tied_fail.achieved_level == 1
    assert "p_below_exact_sign_flip_floor" in tied_fail.warnings
    assert "paired_deltas_unavailable_using_seed_count" not in tied_fail.warnings

    tied_boundary = audit_bundle(_sign_flip_bundle(treat=treat, abl=abl, p=0.0625))
    assert "p_below_exact_sign_flip_floor" not in tied_boundary.warnings

    # All pairs tied (k == 0): exact two-sided floor collapses to 1.0.
    same = [3.0, 4.0, 5.0, 6.0, 7.0, 8.0]
    all_tied_fail = audit_bundle(_sign_flip_bundle(treat=same, abl=same, p=0.5))
    assert all_tied_fail.achieved_level == 1
    assert "p_below_exact_sign_flip_floor" in all_tied_fail.warnings

    all_tied_one = audit_bundle(_sign_flip_bundle(treat=same, abl=same, p=1.0))
    assert "p_below_exact_sign_flip_floor" not in all_tied_one.warnings


def test_exact_sign_flip_floor_enforced_for_large_n_and_frexp_boundaries() -> None:
    """Exact permutation floors never vanish above n=20 and must avoid floating-point underflow or absolute-tol masking."""
    # n=21 exact floor is 2 / 2**21 = 9.5367e-7; p=1e-12 is strictly impossible.
    treat_21 = [10.0 + 0.1 * i for i in range(21)]
    abl_21 = [5.0 + 0.02 * i for i in range(21)]
    rep_21 = audit_bundle(_sign_flip_bundle(treat=treat_21, abl=abl_21, p=1e-12))
    assert rep_21.achieved_level == 1
    assert "p_below_exact_sign_flip_floor" in rep_21.warnings

    # n=40 with p=0.0 violates Phipson & Smyth (2010) positive exact permutation floor.
    treat_40 = [10.0 + 0.1 * i for i in range(40)]
    abl_40 = [5.0 + 0.02 * i for i in range(40)]
    rep_40 = audit_bundle(_sign_flip_bundle(treat=treat_40, abl=abl_40, p=0.0))
    assert rep_40.achieved_level == 1
    assert "p_below_exact_sign_flip_floor" in rep_40.warnings

    # Overflow/underflow-free boundary checks at k=5, 55, 1025, 1075 (including 1-ULP rounding vs 1e-10 drop).
    for k in (5, 55, 1025):
        exact = math.ldexp(1.0, 1 - k)
        one_ulp_below = math.nextafter(exact, 0.0)
        rel_below = exact * (1.0 - 1e-10)
        assert _is_below_sign_flip_floor(exact, k) is False
        assert _is_below_sign_flip_floor(one_ulp_below, k) is False
        assert _is_below_sign_flip_floor(rel_below, k) is True
        assert _is_below_sign_flip_floor(0.0, k) is True
        assert _is_below_sign_flip_floor(math.nan, k) is True

    smallest_subnormal = math.ldexp(1.0, -1074)
    assert _is_below_sign_flip_floor(smallest_subnormal, 1075) is False
    assert _is_below_sign_flip_floor(0.0, 1075) is True

    # End-to-end k=55 audit check where old absolute tolerance (1e-15) masked 2**-54.
    treat_55 = [10.0 + 0.1 * i for i in range(55)]
    abl_55 = [5.0 + 0.02 * i for i in range(55)]
    floor_55 = math.ldexp(1.0, -54)
    assert "p_below_exact_sign_flip_floor" not in audit_bundle(
        _sign_flip_bundle(treat=treat_55, abl=abl_55, p=floor_55)
    ).warnings
    assert "p_below_exact_sign_flip_floor" in audit_bundle(
        _sign_flip_bundle(treat=treat_55, abl=abl_55, p=floor_55 * (1.0 - 1e-10))
    ).warnings


def test_legacy_v1_multi_comparison_without_raw_p_still_checks_sign_flip_floor() -> None:
    """Holm/Bonferroni/BH adjusted p-values satisfy p_adj >= p_raw, so impossible floors remain detectable without raw inputs."""
    treat = [10.0 + 0.1 * i for i in range(5)]
    abl = [5.0 + 0.02 * i for i in range(5)]
    ctrl = [6.0 + 0.03 * i for i in range(5)]

    with_outcomes = audit_bundle(
        _sign_flip_bundle(
            treat=treat,
            abl=abl,
            ctrl=ctrl,
            p=0.01,
            second_comparison=True,
            include_outcomes=True,
            test="sign_flip",
        )
    )
    assert with_outcomes.achieved_level == 1
    assert "p_below_exact_sign_flip_floor" in with_outcomes.warnings
    assert "paired_deltas_unavailable_using_seed_count" not in with_outcomes.warnings

    without_outcomes = audit_bundle(
        _sign_flip_bundle(
            treat=treat,
            abl=abl,
            ctrl=ctrl,
            p=0.01,
            second_comparison=True,
            include_outcomes=False,
            test="sign_flip",
        )
    )
    assert without_outcomes.achieved_level <= 1
    assert "p_below_exact_sign_flip_floor" in without_outcomes.warnings
    assert "paired_deltas_unavailable_using_seed_count" in without_outcomes.warnings


def test_strict_v2_without_negative_control_arm_stays_blocked_above_level_2() -> None:
    """Under ASME V&V 40 credibility expectations, omitting a negative-control arm blocks advancement past candidate evidence."""
    n = 16
    treat = [10.0 + 0.1 * i for i in range(n)]
    abl = [5.0 + 0.02 * i for i in range(n)]
    deltas = [a - b for a, b in zip(treat, abl, strict=True)]
    payload = _sign_flip_bundle(
        treat=treat,
        abl=abl,
        p=0.001,
        schema="claimgate_bundle_v2",
        test="paired_t",
    )
    payload["arms"] = [
        {"name": "treat", "role": "treatment", "n": n},
        {"name": "abl", "role": "channel_off", "n": n},
    ]
    payload["outcomes"] = [{"metric": "score", "values_by_arm": {"treat": treat, "abl": abl}}]
    payload["comparisons"][0]["effect_size"] = mean(deltas)  # type: ignore[index]
    payload["extra"] = {"decision_rule_passed": True}
    report = audit_bundle(payload)
    assert report.achieved_level == 2
    assert "negative_control" in report.missing_for_next


def test_hil_adapter_v2_defaults_fail_closed_and_strict_physics_based() -> None:
    """FDA 2023 CM&S covers physics-based mechanistic models only, so physics_based defaults False and rejects non-bools."""
    mcu = _valid_mcu()
    seeds = tuple(range(1, 17))
    treat = tuple(0.2 + 0.01 * i for i in range(16))
    base = tuple(0.5 + 0.005 * i for i in range(16))
    sham = tuple(0.5 + 0.001 * i for i in range(16))
    deltas = [a - b for a, b in zip(treat, base, strict=True)]
    common = dict(
        question_of_interest="Does controller A reduce RMSE?",
        context_of_use="HIL loopback bench only.",
        model_influence=2,
        decision_consequence=3,
        mcu_provenance=mcu,
        seeds=seeds,
        arm_outcomes={"controller_a": treat, "baseline_b": base, "sham_null": sham},
        arm_roles={
            "controller_a": "treatment",
            "baseline_b": "channel_off",
            "sham_null": "negative_control",
        },
        metric="tracking_rmse",
        treatment_arm="controller_a",
        baseline_arm="baseline_b",
        comparison={
            "effect_size": mean(deltas),
            "ci_low": min(deltas),
            "ci_high": max(deltas),
            "p": 0.001,
            "test": "paired_t",
        },
        replay_verified=True,
        replay_digests=(hashlib.sha256(b"replay").hexdigest(),),
        artifacts=({"path": "hil.json", "sha256": hashlib.sha256(b"hil").hexdigest()},),
    )

    bundle = bundle_from_hil_study(**common)
    assert bundle.schema == "claimgate_bundle_v2"
    extra = bundle.extra or {}
    assert extra["physics_based"] is False
    assert extra["fda_2023_scope"] == "out_of_scope_standalone_ml"
    assert extra["primary_outcome"] == "tracking_rmse"

    # Omitting negative_controls and decision_rule_passed fails closed at Level 1.
    report = audit_bundle(bundle)
    assert report.achieved_level == 1
    assert "negative_control_missing:sham_null" in report.warnings
    assert "decision_rule_not_declared" in report.warnings

    for bad_flag in ("false", 1, 0, None):
        with pytest.raises(ConfigurationError, match="physics_based"):
            bundle_from_hil_study(**common, physics_based=bad_flag)  # type: ignore[arg-type]


def test_hil_adapter_multi_comparison_holm_reaches_level_4_and_rejects_conflicts() -> None:
    """Multi-contrast biomedical studies require unified multiplicity adjustments and raw p-values before reaching Level 4/5."""
    mcu = _valid_mcu()
    seeds = tuple(range(1, 17))
    treat = tuple(10.0 + 0.1 * i for i in range(16))
    abl = tuple(5.0 + 0.02 * i for i in range(16))
    sham = tuple(6.0 + 0.03 * i for i in range(16))
    d1 = [a - b for a, b in zip(treat, abl, strict=True)]
    d2 = [a - b for a, b in zip(treat, sham, strict=True)]
    raw_ps = (0.001, 0.004)
    # Holm step-down for (0.001, 0.004): (0.002, 0.004).
    common = dict(
        question_of_interest="Do ablation and sham contrasts both differ?",
        context_of_use="HIL loopback multi-contrast study.",
        model_influence=2,
        decision_consequence=3,
        mcu_provenance=mcu,
        seeds=seeds,
        arm_outcomes={"treat": treat, "abl": abl, "sham": sham},
        arm_roles={"treat": "treatment", "abl": "channel_off", "sham": "negative_control"},
        metric="tracking_score",
        treatment_arm="treat",
        baseline_arm="abl",
        negative_controls=[{"arm": "sham", "status": "null", "p": 0.65}],
        replay_verified=True,
        replay_digests=(hashlib.sha256(b"rep").hexdigest(),),
        artifacts=({"path": "out.json", "sha256": hashlib.sha256(b"art").hexdigest()},),
        decision_rule_passed=True,
        physics_based=False,
    )
    comps = (
        {"a": "treat", "b": "abl", "effect_size": mean(d1), "ci_low": min(d1), "ci_high": max(d1), "p": 0.002, "test": "paired_t"},
        {"a": "treat", "b": "sham", "effect_size": mean(d2), "ci_low": min(d2), "ci_high": max(d2), "p": 0.004, "test": "paired_t"},
    )
    bundle = bundle_from_hil_study(
        **common,
        comparisons=comps,
        multiplicity_method="holm",
        raw_p_values=raw_ps,
        preregistered_family_size=2,
    )
    extra = bundle.extra or {}
    assert extra["multiplicity_method"] == "holm"
    assert extra["raw_p_values"] == [0.001, 0.004]
    assert extra["preregistered_family_size"] == 2
    assert [c.correction for c in bundle.comparisons] == ["holm", "holm"]
    report = audit_bundle(bundle)
    assert report.achieved_level == 4

    with_doi = bundle_from_hil_study(
        **common,
        comparisons=comps,
        multiplicity_method="holm",
        raw_p_values=raw_ps,
        preregistered_family_size=2,
        doi="10.5072/zenodo.123456",
    )
    assert audit_bundle(with_doi).achieved_level == 5

    with pytest.raises(ConfigurationError, match="not both"):
        bundle_from_hil_study(
            **common,
            comparison={"test": "paired_t"},
            comparisons=comps,
        )
    with pytest.raises(ConfigurationError, match="raw_p_values length"):
        bundle_from_hil_study(**common, comparisons=comps, multiplicity_method="holm", raw_p_values=(0.001,))
    with pytest.raises(ConfigurationError, match="multiplicity_method"):
        bundle_from_hil_study(**common, comparisons=comps, multiplicity_method="uncorrected")
    with pytest.raises(ConfigurationError, match="disagrees"):
        bundle_from_hil_study(
            **common,
            comparisons=({**comps[0], "correction": "bonferroni"}, comps[1]),
            multiplicity_method="holm",
        )


def test_schema_rejects_padded_digests_without_stripping() -> None:
    """Fixity and preregistration identifiers must reject leading/trailing whitespace rather than silently normalizing it."""
    base = json.loads(_LEVEL2_FIXTURE.read_text(encoding="utf-8"))
    good_hex = "a" * 64

    bad_cfg = {**base, "config_digest": f" {good_hex}"}
    with pytest.raises(ConfigurationError, match="config_digest"):
        parse_claimgate_bundle(bad_cfg)

    bad_art = {**base, "artifacts": [{"path": "r.json", "sha256": f"{good_hex}\n"}]}
    with pytest.raises(ConfigurationError, match="sha256"):
        parse_claimgate_bundle(bad_art)

    bad_replay = {**base, "replay": {"verified": True, "digests": [f"\t{good_hex}"]}}
    with pytest.raises(ConfigurationError, match="replay.digests"):
        parse_claimgate_bundle(bad_replay)

    for bad_prereg in (f" {good_hex}", f"{good_hex} ", "   "):
        with pytest.raises(ConfigurationError, match="preregistration_digest"):
            parse_claimgate_bundle({**base, "preregistration_digest": bad_prereg})


def test_zenodo_hides_token_blocks_symlinks_and_validates_links(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Archival clients must not leak bearer tokens, follow symlinks, send creds to foreign/HTTP hosts, or orphan drafts."""
    secret = "super-secret-zenodo-token"
    client = ZenodoClient(token=secret)
    assert secret not in repr(client)

    real_file = tmp_path / "real.json"
    real_file.write_bytes(b"{}")
    link_path = tmp_path / "link.json"
    try:
        link_path.symlink_to(real_file)
    except OSError:
        real_is_symlink = Path.is_symlink
        monkeypatch.setattr(Path, "is_symlink", lambda self: True if self == real_file else real_is_symlink(self))
        target_for_symlink = real_file
    else:
        target_for_symlink = link_path
    with pytest.raises(ConfigurationError, match="symlink"):
        ZenodoClient(token=secret, transport=lambda *_: pytest.fail("must not call transport")).deposit_bundle(
            [target_for_symlink],
            {"title": "Symlink refusal"},
        )

    for bad_url in (
        "http://sandbox.zenodo.org/api/files/b",
        "https://evil.example/api/files/b",
        "https://user:pass@sandbox.zenodo.org/api/files/b",
        "https://sandbox.zenodo.org:8443/api/files/b",
    ):
        def _bad_bucket(method: str, url: str, body: bytes | None, headers: dict[str, str], u: str = bad_url):
            return HttpResponse(
                201,
                json.dumps(
                    {
                        "id": 777,
                        "state": "unsubmitted",
                        "submitted": False,
                        "links": {
                            "bucket": u,
                            "publish": "https://sandbox.zenodo.org/api/deposit/depositions/777/actions/publish",
                        },
                    }
                ).encode(),
                {},
            )

        with pytest.raises(ConfigurationError, match="deposition_id=777"):
            ZenodoClient(token=secret, transport=_bad_bucket).deposit_bundle(
                {"a.bin": b"x"},
                {"title": "Bad bucket"},
            )

    # deposit(publish=True) must reject missing/invalid publish link BEFORE any PUT upload occurs.
    calls: list[str] = []

    def _bad_publish_before_upload(method: str, url: str, body: bytes | None, headers: dict[str, str]):
        calls.append(method)
        if method == "POST":
            return HttpResponse(
                201,
                json.dumps(
                    {
                        "id": 888,
                        "state": "unsubmitted",
                        "submitted": False,
                        "links": {
                            "bucket": "https://sandbox.zenodo.org/api/files/b",
                            "publish": "http://sandbox.zenodo.org/api/deposit/depositions/888/actions/publish",
                        },
                    }
                ).encode(),
                {},
            )
        raise AssertionError("PUT upload must not happen before publish link validation")

    manifest = hash_plan(["plan_fixture.md"], root=_FIXTURES_PREREG)
    with pytest.raises(ConfigurationError, match="deposition_id=888"):
        ZenodoClient(token=secret, transport=_bad_publish_before_upload).deposit(
            manifest,
            title="Publish precheck",
            creators=[],
            publish=True,
        )
    assert calls == ["POST"]

    # Non-bool submitted="false" must be rejected rather than coerced to True.
    def _string_submitted(method: str, url: str, body: bytes | None, headers: dict[str, str]):
        if method == "POST":
            return HttpResponse(
                201,
                json.dumps(
                    {
                        "id": 999,
                        "state": "unsubmitted",
                        "submitted": "false",
                        "links": {"bucket": "https://sandbox.zenodo.org/api/files/b"},
                    }
                ).encode(),
                {},
            )
        return HttpResponse(
            201,
            json.dumps({"key": "a.bin", "checksum": "md5:" + hashlib.md5(b"x", usedforsecurity=False).hexdigest()}).encode(),
            {},
        )

    with pytest.raises(ConfigurationError, match="boolean.*deposition_id=999"):
        ZenodoClient(token=secret, transport=_string_submitted).deposit_bundle(
            {"a.bin": b"x"},
            {"title": "String submitted"},
        )


def test_cli_export_jsonld_refuses_overwriting_input_bundle(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """RO-Crate metadata export must never clobber the immutable input evidence bundle it documents."""
    raw = _LEVEL2_FIXTURE.read_text(encoding="utf-8")
    bundle_path = tmp_path / "bundle.json"
    bundle_path.write_text(raw, encoding="utf-8")
    assert claimgate_main(["audit", str(bundle_path), "--export-jsonld", str(bundle_path)]) == 2
    assert "must not overwrite input bundle" in capsys.readouterr().err
    assert bundle_path.read_text(encoding="utf-8") == raw

    crate_named = tmp_path / "ro-crate-metadata.json"
    crate_named.write_text(raw, encoding="utf-8")
    assert claimgate_main(["audit", str(crate_named), "--export-jsonld", str(crate_named)]) == 2
    assert "must not overwrite input bundle" in capsys.readouterr().err
    assert crate_named.read_text(encoding="utf-8") == raw


def test_esp32_blocks_control_chars_overlong_fields_overflow_and_nan() -> None:
    """Serial JSON-line protocols require bounded printable tokens, overflow-safe numerics, and strict JSON numbers."""
    base = _valid_mcu().to_dict()
    for bad_field, bad_val in (
        ("board_id", "esp32\n{\"cmd\":\"arm\"}"),
        ("reset_reason", "power_on\x00"),
        ("mcu_arch", "x" * 257),
        ("cpu_mhz", 10**400),
        ("capture_error", 10**400),
    ):
        with pytest.raises(ConfigurationError):
            parse_mcu_provenance({**base, bad_field: bad_val})

    with pytest.raises(ConfigurationError):
        SensorReading(distance=10**400, light=0.5, bump=False)
    with pytest.raises(ConfigurationError):
        SensorReading(distance=1.0, light=10**400, bump=False)
    with pytest.raises(ConfigurationError, match="boolean"):
        SensorReading(distance=1.0, light=0.5, bump=1)  # type: ignore[arg-type]
    with pytest.raises(ConfigurationError):
        MoveCommand(left=10**400, right=0.0, duration=1.0)
    with pytest.raises(ConfigurationError):
        MoveCommand(left=0.0, right=0.0, duration=10**400)

    class _NeverCalledTransport:
        def connect(self) -> None:
            raise AssertionError("must not connect")

        def transact(self, request_line: str) -> str:
            raise AssertionError("must not transact")

    bridge = TransportEsp32Bridge(transport=_NeverCalledTransport())
    for bad_token in ("tok\n", "tok\r\n", "tok\x7f", "t" * 129):
        with pytest.raises(ConfigurationError):
            bridge.arm(bad_token)
    with pytest.raises(ConfigurationError, match="strictly JSON-serializable"):
        bridge._transact_json({"cmd": "sense", "bad": float("nan")})
