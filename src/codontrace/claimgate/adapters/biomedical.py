"""Biomedical port: a DomainProfile, not a second engine."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from typing import cast

from codontrace._types import JsonValue
from codontrace.claimgate.domain import (
    BIOMEDICAL,
    DEVICE_SOFTWARE_KINDS,
    FDA_2023_EVIDENCE_CATEGORIES,
    IEC_62304_CLASSES,
    IMDRF_N12_CATEGORIES,
    bundle_from_declared_scores,
)
from codontrace.claimgate.schema import (
    ARM_ROLES,
    SCHEMA_VERSION_V2,
    ClaimgateArm,
    ClaimgateArtifact,
    ClaimgateBundle,
    ClaimgateComparison,
    ClaimgateOutcome,
    ClaimgateReplay,
    ClaimgateSoftware,
    parse_claimgate_bundle,
)
from codontrace.errors import ConfigurationError

BLOCKED_BIOMEDICAL_CLAIMS = BIOMEDICAL.blocked_claims

_IMPORTANCE = frozenset({"low", "medium", "high"})
_KNOWLEDGE = frozenset({"none", "partial", "adequate"})
_SUBMODEL_ROLES = frozenset(
    {
        "device",
        "patient",
        "coupled",
        "cohort",
        "clinician",
        "outcome_map",
        "full",
        "campaign",
    }
)
# FDA 2023 cats that are comparator or calculation evidence, not support-only.
_VALIDATING_CATEGORIES = frozenset({1, 3, 4, 5, 8})
_WORKSHEET_NOTE = "Credibility worksheet does not raise the claim ladder."


@dataclass(frozen=True, slots=True)
class CredibilityWorksheet:
    """Executable PIRT plus a weakest-submodel cap.

    PIRT ranking is the nuclear-safety table (importance × knowledge).
    The cap is building-block VVUQ: a coupled model stays at its weakest
    recorded submodel. Neither number is a ClaimGate public grade.
    """

    open_gaps: tuple[str, ...]
    limiting_submodel: str
    limiting_level: int | None
    coupled_ceiling: int | None

    def to_dict(self) -> dict[str, object]:
        return {
            "open_gaps": list(self.open_gaps),
            "limiting_submodel": self.limiting_submodel,
            "limiting_level": self.limiting_level,
            "coupled_ceiling": self.coupled_ceiling,
            "raises_claim_ladder": False,
            "sources": ["oecd_nea_pirt", "building_block_vvuq"],
        }


def bundle_from_biomedical_cou(
    *,
    question_of_interest: str,
    context_of_use: str,
    model_influence: int,
    decision_consequence: int,
    treatment_scores: Sequence[float],
    control_scores: Sequence[float],
    metric: str = "declared_score",
    software_name: str = "external-biomedical-table",
    software_version: str = "unspecified",
    claimed: str = "runtime_observation",
    device_software_kind: str = "analog_table",
    iec_62304_class: str = "undeclared",
    imdrf_n12_category: str = "undeclared",
    fda_2023_evidence: Sequence[int] = (),
    physics_based: bool = False,
) -> ClaimgateBundle:
    return bundle_from_declared_scores(
        profile=BIOMEDICAL,
        question_of_interest=question_of_interest,
        context_of_use=context_of_use,
        model_influence=model_influence,
        decision_consequence=decision_consequence,
        treatment_scores=treatment_scores,
        control_scores=control_scores,
        metric=metric,
        software_name=software_name,
        software_version=software_version,
        claimed=claimed,
        device_software_kind=device_software_kind,
        iec_62304_class=iec_62304_class,
        imdrf_n12_category=imdrf_n12_category,
        fda_2023_evidence=fda_2023_evidence,
        physics_based=physics_based,
    )


def bundle_from_device_model_cou(
    *,
    question_of_interest: str,
    context_of_use: str,
    model_influence: int,
    decision_consequence: int,
    treatment_scores: Sequence[float],
    control_scores: Sequence[float],
    device_software_kind: str,
    iec_62304_class: str = "undeclared",
    imdrf_n12_category: str = "undeclared",
    fda_2023_evidence: Sequence[int] = (),
    physics_based: bool = False,
    metric: str = "declared_score",
    software_name: str = "external-device-model-table",
    software_version: str = "unspecified",
    claimed: str = "runtime_observation",
) -> ClaimgateBundle:
    """Equipment-adjacent analog: SiMD/SaMD *labels*, not a device file.

    ``device_software_kind`` must be declared. Declaring ``simd_declared``
    records IMDRF medical-device-software language; it does not classify
    a product or invoke IEC 62304.
    """

    kind = device_software_kind.strip().lower()
    if kind not in {"simd_declared", "samd_declared", "analog_table"}:
        raise ConfigurationError(
            "bundle_from_device_model_cou requires analog_table, simd_declared, or samd_declared;"
            f" got {device_software_kind!r}."
        )
    return bundle_from_biomedical_cou(
        question_of_interest=question_of_interest,
        context_of_use=context_of_use,
        model_influence=model_influence,
        decision_consequence=decision_consequence,
        treatment_scores=treatment_scores,
        control_scores=control_scores,
        metric=metric,
        software_name=software_name,
        software_version=software_version,
        claimed=claimed,
        device_software_kind=kind,
        iec_62304_class=iec_62304_class,
        imdrf_n12_category=imdrf_n12_category,
        fda_2023_evidence=fda_2023_evidence,
        physics_based=physics_based,
    )


def bundle_from_hil_study(
    *,
    question_of_interest: str,
    context_of_use: str,
    model_influence: int,
    decision_consequence: int,
    mcu_provenance: object,
    seeds: Sequence[int],
    arm_outcomes: Mapping[str, Sequence[float]],
    arm_roles: Mapping[str, str],
    metric: str,
    treatment_arm: str,
    baseline_arm: str,
    comparison: Mapping[str, object] | None = None,
    comparisons: Sequence[Mapping[str, object]] | None = None,
    multiplicity_method: str | None = None,
    raw_p_values: Sequence[float] | None = None,
    preregistered_family_size: int | None = None,
    negative_controls: Sequence[Mapping[str, object]] | Mapping[str, Mapping[str, object]] | None = None,
    limitations: Sequence[str] = (),
    replay_verified: bool = False,
    replay_digests: Sequence[str] = (),
    artifacts: Sequence[Mapping[str, str]] = (),
    preregistration_digest: str | None = None,
    doi: str | None = None,
    software_name: str = "external-hil-study",
    software_version: str = "unspecified",
    software_commit: str = "",
    claimed: str = "runtime_observation",
    device_software_kind: str = "simd_declared",
    iec_62304_class: str = "undeclared",
    imdrf_n12_category: str = "undeclared",
    fda_2023_evidence: Sequence[int] = (),
    physics_based: bool = False,
    decision_rule_passed: bool | None = None,
    engine: str = "external_hil_bridge",
) -> ClaimgateBundle:
    """Wrap a general biomedical PCLC hardware-in-the-loop study into a ClaimGate bundle.

    This helper is strictly a domain adapter over externally supplied paired arm
    outcomes and generic ``McuProvenance`` metadata; it embeds no physiological
    model equations and never raises the ClaimGate ladder on its own. It emits
    ``claimgate_bundle_v2`` so omitted ``negative_controls``,
    ``decision_rule_passed``, or multi-comparison ``raw_p_values`` fail closed
    under ``audit_bundle``. ``physics_based`` defaults to ``False`` to match
    ``bundle_from_biomedical_cou`` and ``bundle_from_device_model_cou``.
    """

    from codontrace.claimgate.auditor import SUPPORTED_MULTIPLICITY_CORRECTIONS
    from codontrace.genesis.canonical import canonical_digest, canonical_payload, require_finite_float
    from codontrace.swarm.devices.esp32 import McuProvenance, parse_mcu_provenance

    claim = claimed.strip().lower()
    if claim in BIOMEDICAL.blocked_claims:
        raise ConfigurationError(f"{claimed!r} is blocked on the biomedical profile.")
    qoi = question_of_interest.strip()
    cou = context_of_use.strip()
    metric_name = metric.strip()
    if not qoi or not cou or not metric_name:
        raise ConfigurationError("question_of_interest, context_of_use, and metric are required.")
    influence = _risk_int(model_influence, "model_influence")
    consequence = _risk_int(decision_consequence, "decision_consequence")
    kind = device_software_kind.strip().lower()
    if kind not in DEVICE_SOFTWARE_KINDS:
        raise ConfigurationError(
            "device_software_kind must be none, analog_table, simd_declared, or samd_declared."
        )
    iec = iec_62304_class.strip()
    if iec not in IEC_62304_CLASSES:
        raise ConfigurationError("iec_62304_class must be undeclared, A, B, or C.")
    imdrf = imdrf_n12_category.strip()
    if imdrf not in IMDRF_N12_CATEGORIES:
        raise ConfigurationError("imdrf_n12_category must be undeclared or I–IV.")
    if type(physics_based) is not bool:
        raise ConfigurationError("physics_based must be a boolean.")
    if isinstance(fda_2023_evidence, (str, bytes)) or not isinstance(fda_2023_evidence, Sequence):
        raise ConfigurationError("fda_2023_evidence must be a sequence of integers 1–8.")
    evidence: list[int] = []
    for item in fda_2023_evidence:
        if isinstance(item, bool) or not isinstance(item, int) or item not in FDA_2023_EVIDENCE_CATEGORIES:
            raise ConfigurationError("fda_2023_evidence items must be integers 1–8.")
        evidence.append(item)

    if isinstance(mcu_provenance, McuProvenance):
        parsed_mcu = parse_mcu_provenance(mcu_provenance.to_dict())
    elif isinstance(mcu_provenance, Mapping):
        parsed_mcu = parse_mcu_provenance(mcu_provenance)
    else:
        raise ConfigurationError("mcu_provenance must be an McuProvenance record or mapping.")

    if isinstance(seeds, (str, bytes)) or not isinstance(seeds, Sequence) or not seeds:
        raise ConfigurationError("seeds must be a non-empty sequence of unique integers.")
    seed_tuple: list[int] = []
    for idx, seed in enumerate(seeds):
        if isinstance(seed, bool) or not isinstance(seed, int):
            raise ConfigurationError(f"seeds[{idx}] must be an integer.")
        seed_tuple.append(seed)
    if len(set(seed_tuple)) != len(seed_tuple):
        raise ConfigurationError("seeds must be unique.")

    if not isinstance(arm_outcomes, Mapping) or not arm_outcomes:
        raise ConfigurationError("arm_outcomes must be a non-empty mapping.")
    if not isinstance(arm_roles, Mapping) or set(arm_roles.keys()) != set(arm_outcomes.keys()):
        raise ConfigurationError("arm_roles must define a role for every arm in arm_outcomes.")
    if treatment_arm not in arm_outcomes or baseline_arm not in arm_outcomes or treatment_arm == baseline_arm:
        raise ConfigurationError("treatment_arm and baseline_arm must be distinct keys in arm_outcomes.")
    if arm_roles[treatment_arm] != "treatment":
        raise ConfigurationError(f"treatment_arm {treatment_arm!r} must have role 'treatment'.")
    if arm_roles[baseline_arm] == "treatment":
        raise ConfigurationError(f"baseline_arm {baseline_arm!r} must not have role 'treatment'.")

    arms: list[ClaimgateArm] = []
    values_by_arm: dict[str, tuple[float, ...]] = {}
    for arm_name in sorted(arm_outcomes):
        role = arm_roles[arm_name]
        if role not in ARM_ROLES:
            raise ConfigurationError(f"arm_roles[{arm_name!r}] must be one of {sorted(ARM_ROLES)}.")
        raw_series = arm_outcomes[arm_name]
        if isinstance(raw_series, (str, bytes)) or not isinstance(raw_series, Sequence):
            raise ConfigurationError(f"arm_outcomes[{arm_name!r}] must be a sequence of finite numbers.")
        if len(raw_series) != len(seed_tuple):
            raise ConfigurationError(
                f"arm_outcomes[{arm_name!r}] length ({len(raw_series)}) must match seeds ({len(seed_tuple)})."
            )
        series = tuple(require_finite_float(f"arm_outcomes[{arm_name!r}]", val) for val in raw_series)
        arms.append(ClaimgateArm(name=arm_name, role=role, n=len(series)))
        values_by_arm[arm_name] = series

    if comparison is not None and comparisons is not None:
        raise ConfigurationError("Pass either comparison or comparisons, not both.")

    method_norm: str | None = None
    if multiplicity_method is not None:
        if not isinstance(multiplicity_method, str) or not multiplicity_method.strip():
            raise ConfigurationError("multiplicity_method must be a non-empty string.")
        method_norm = multiplicity_method.strip().lower()
        if method_norm not in SUPPORTED_MULTIPLICITY_CORRECTIONS:
            raise ConfigurationError(
                f"multiplicity_method must be one of {sorted(SUPPORTED_MULTIPLICITY_CORRECTIONS)}; "
                f"got {multiplicity_method!r}."
            )

    def _build_comparison(
        entry: object,
        label: str,
        *,
        allow_arm_override: bool,
        require_arms: bool,
    ) -> ClaimgateComparison:
        if not isinstance(entry, Mapping):
            raise ConfigurationError(f"{label} must be a mapping.")
        if allow_arm_override:
            if "a" in entry and entry["a"] is not None:
                a_raw = entry["a"]
                if not isinstance(a_raw, str) or not a_raw.strip():
                    raise ConfigurationError(f"{label}.a must be a non-empty string.")
                arm_a = a_raw.strip()
            elif require_arms:
                raise ConfigurationError(f"{label}.a is required when multiple comparisons are provided.")
            else:
                arm_a = treatment_arm
            if "b" in entry and entry["b"] is not None:
                b_raw = entry["b"]
                if not isinstance(b_raw, str) or not b_raw.strip():
                    raise ConfigurationError(f"{label}.b must be a non-empty string.")
                arm_b = b_raw.strip()
            elif require_arms:
                raise ConfigurationError(f"{label}.b is required when multiple comparisons are provided.")
            else:
                arm_b = baseline_arm
        else:
            arm_a = treatment_arm
            arm_b = baseline_arm
        if arm_a == arm_b or arm_a not in arm_outcomes or arm_b not in arm_outcomes:
            raise ConfigurationError(f"{label} arms must be distinct keys in arm_outcomes.")
        ci_low = (
            None
            if entry.get("ci_low") is None
            else require_finite_float(f"{label}.ci_low", entry["ci_low"])
        )
        ci_high = (
            None
            if entry.get("ci_high") is None
            else require_finite_float(f"{label}.ci_high", entry["ci_high"])
        )
        if ci_low is not None and ci_high is not None and ci_low > ci_high:
            raise ConfigurationError(f"{label}.ci_low must be <= {label}.ci_high.")
        test_raw = entry.get("test")
        if not isinstance(test_raw, str) or not test_raw.strip():
            raise ConfigurationError(f"{label}.test must be a non-empty string.")
        if "correction" in entry:
            correction_raw = entry["correction"]
            if not isinstance(correction_raw, str):
                raise ConfigurationError(f"{label}.correction must be a string.")
            corr_clean = correction_raw.strip()
        else:
            corr_clean = ""
        if not corr_clean and method_norm is not None:
            corr_final = method_norm
        elif corr_clean and method_norm is not None and corr_clean.lower() != method_norm:
            raise ConfigurationError(
                f"{label}.correction ({corr_clean!r}) disagrees with multiplicity_method ({method_norm!r})."
            )
        else:
            corr_final = corr_clean
        return ClaimgateComparison(
            a=arm_a,
            b=arm_b,
            effect_size=(
                None
                if entry.get("effect_size") is None
                else require_finite_float(f"{label}.effect_size", entry["effect_size"])
            ),
            ci_low=ci_low,
            ci_high=ci_high,
            p=(
                None
                if entry.get("p") is None
                else require_finite_float(f"{label}.p", entry["p"], probability=True)
            ),
            test=test_raw.strip(),
            correction=corr_final,
        )

    parsed_comparisons: list[ClaimgateComparison]
    if comparisons is not None:
        if isinstance(comparisons, (str, bytes)) or not isinstance(comparisons, Sequence) or not comparisons:
            raise ConfigurationError("comparisons must be a non-empty sequence of mappings.")
        require_arms = len(comparisons) > 1
        parsed_comparisons = [
            _build_comparison(
                entry,
                f"comparisons[{idx}]",
                allow_arm_override=True,
                require_arms=require_arms,
            )
            for idx, entry in enumerate(comparisons)
        ]
    elif comparison is not None:
        parsed_comparisons = [
            _build_comparison(
                comparison,
                "comparison",
                allow_arm_override=False,
                require_arms=False,
            )
        ]
    else:
        parsed_comparisons = [
            ClaimgateComparison(
                a=treatment_arm,
                b=baseline_arm,
                effect_size=None,
                ci_low=None,
                ci_high=None,
                p=None,
                test="",
                correction=method_norm or "",
            )
        ]

    raw_p_list: list[float] | None = None
    if raw_p_values is not None:
        if isinstance(raw_p_values, (str, bytes)) or not isinstance(raw_p_values, Sequence):
            raise ConfigurationError("raw_p_values must be a sequence of finite floats in [0, 1].")
        if len(raw_p_values) != len(parsed_comparisons):
            raise ConfigurationError(
                f"raw_p_values length ({len(raw_p_values)}) must match comparisons ({len(parsed_comparisons)})."
            )
        raw_p_list = [
            require_finite_float(f"raw_p_values[{idx}]", val, probability=True)
            for idx, val in enumerate(raw_p_values)
        ]

    if preregistered_family_size is not None:
        if isinstance(preregistered_family_size, bool) or not isinstance(preregistered_family_size, int):
            raise ConfigurationError("preregistered_family_size must be an integer.")
        if preregistered_family_size < len(parsed_comparisons) or preregistered_family_size < 1:
            raise ConfigurationError(
                f"preregistered_family_size ({preregistered_family_size}) must be >= comparisons ({len(parsed_comparisons)})."
            )

    if type(replay_verified) is not bool:
        raise ConfigurationError("replay_verified must be a boolean.")
    if isinstance(replay_digests, (str, bytes)) or not isinstance(replay_digests, Sequence):
        raise ConfigurationError("replay_digests must be a sequence of digest strings.")
    if replay_verified and not replay_digests:
        raise ConfigurationError("replay_verified=True requires at least one replay digest.")
    if not isinstance(engine, str) or not engine.strip():
        raise ConfigurationError("engine must be a non-empty string.")
    engine_name = engine.strip()
    if isinstance(artifacts, (str, bytes)) or not isinstance(artifacts, Sequence):
        raise ConfigurationError("artifacts must be a sequence of path/sha256 mappings.")
    artifact_items: list[ClaimgateArtifact] = []
    for idx, entry in enumerate(artifacts):
        if not isinstance(entry, Mapping):
            raise ConfigurationError(f"artifacts[{idx}] must be a mapping.")
        path_val = entry.get("path")
        sha_val = entry.get("sha256")
        if not isinstance(path_val, str) or not isinstance(sha_val, str):
            raise ConfigurationError(f"artifacts[{idx}] requires string path and sha256.")
        artifact_items.append(ClaimgateArtifact(path=path_val, sha256=sha_val))

    if negative_controls is not None:
        if isinstance(negative_controls, Mapping):
            if not negative_controls:
                raise ConfigurationError("negative_controls mapping must not be empty.")
        elif isinstance(negative_controls, Sequence) and not isinstance(negative_controls, (str, bytes)):
            if not negative_controls:
                raise ConfigurationError("negative_controls list must not be empty.")
        else:
            raise ConfigurationError("negative_controls must be a non-empty list or mapping.")

    if decision_rule_passed is not None and type(decision_rule_passed) is not bool:
        raise ConfigurationError("decision_rule_passed must be a boolean or None.")
    if doi is not None and (not isinstance(doi, str) or not doi.strip()):
        raise ConfigurationError("doi must be a non-empty string or None.")
    if isinstance(limitations, (str, bytes)) or not isinstance(limitations, Sequence):
        raise ConfigurationError("limitations must be a sequence of non-empty strings.")

    merged_limitations: list[str] = [
        *BIOMEDICAL.limitations,
        f"Requested claim stays {claim!r}.",
        "HIL provenance is recorded as metadata and does not raise the claim ladder or certify a device.",
    ]
    if parsed_mcu.loopback_mode:
        merged_limitations.append("MCU provenance reflects loopback mode, not a physical bench run.")
    if kind in {"simd_declared", "samd_declared"}:
        merged_limitations.append("Device-software kind is a user-declared analog, not a regulatory class.")
    if evidence and not physics_based:
        merged_limitations.append(
            "Declared FDA 2023 evidence categories do not bring standalone ML into guidance scope."
        )
    for idx, note in enumerate(limitations):
        if not isinstance(note, str) or not note.strip():
            raise ConfigurationError(f"limitations[{idx}] must be a non-empty string.")
        cleaned = note.strip()
        if cleaned not in merged_limitations:
            merged_limitations.append(cleaned)

    extra: dict[str, object] = {
        "domain": BIOMEDICAL.name,
        "study_kind": "hil_pclc",
        "primary_outcome": metric_name,
        "question_of_interest": qoi,
        "context_of_use": cou,
        "model_influence": influence,
        "decision_consequence": consequence,
        "model_risk": max(influence, consequence),
        "requested_claim": claim,
        "device_software_kind": kind,
        "iec_62304_class": iec,
        "imdrf_n12_category": imdrf,
        "fda_2023_evidence": evidence,
        "fda_2023_evidence_names": [FDA_2023_EVIDENCE_CATEGORIES[item] for item in evidence],
        "physics_based": physics_based,
        "fda_2023_scope": "physics_mechanistic" if physics_based else "out_of_scope_standalone_ml",
        "mcu_provenance": parsed_mcu.to_dict(),
        **dict(BIOMEDICAL.extra_defaults),
        "engine": engine_name,
    }
    if method_norm is not None:
        extra["multiplicity_method"] = method_norm
    if raw_p_list is not None:
        extra["raw_p_values"] = raw_p_list
    if preregistered_family_size is not None:
        extra["preregistered_family_size"] = preregistered_family_size
    if negative_controls is not None:
        extra["negative_controls"] = negative_controls
    if decision_rule_passed is not None:
        extra["decision_rule_passed"] = decision_rule_passed

    canonical_extra = canonical_payload(extra)
    bundle = ClaimgateBundle(
        software=ClaimgateSoftware(
            name=software_name,
            version=software_version,
            commit=software_commit,
        ),
        seeds=tuple(seed_tuple),
        config_digest=canonical_digest(canonical_extra),
        arms=tuple(arms),
        outcomes=(ClaimgateOutcome(metric=metric_name, values_by_arm=values_by_arm),),
        comparisons=tuple(parsed_comparisons),
        replay=ClaimgateReplay(verified=replay_verified, digests=tuple(replay_digests)),
        artifacts=tuple(artifact_items),
        limitations=tuple(merged_limitations),
        preregistration_digest=preregistration_digest,
        doi=doi.strip() if doi is not None else None,
        extra=cast(Mapping[str, JsonValue], canonical_extra),
        schema=SCHEMA_VERSION_V2,
    )
    return parse_claimgate_bundle(bundle)


def _label(raw: object, allowed: frozenset[str], field: str) -> str:
    if not isinstance(raw, str):
        raise ConfigurationError(f"{field} must be one of {sorted(allowed)}.")
    value = raw.strip().lower()
    if value not in allowed:
        raise ConfigurationError(f"{field} must be one of {sorted(allowed)}; got {raw!r}.")
    return value


def _row_name(raw: Mapping[str, object], kind: str, index: int) -> str:
    name = raw.get("name")
    if not isinstance(name, str) or not name.strip():
        raise ConfigurationError(f"{kind}[{index}].name is required.")
    return name.strip()


def _level(raw: object, index: int) -> int:
    if isinstance(raw, bool) or not isinstance(raw, int) or raw not in range(6):
        raise ConfigurationError(f"submodels[{index}].level must be an integer 0–5.")
    return raw


def credibility_worksheet(
    phenomena: Sequence[Mapping[str, object]] = (),
    submodels: Sequence[Mapping[str, object]] = (),
) -> CredibilityWorksheet:
    """Rank phenomena and cap a coupled model at its weakest submodel.

    A high-importance phenomenon stays open until knowledge is ``adequate``
    and the row is marked ``measured``. A typed rank alone does not measure it.
    Medium importance is a gap only when knowledge is ``none``. Low importance
    is screened out, as in a PIRT.

    A submodel declared non-identifiable cannot contribute above 1.
    Evidence limited to calibration, plausibility, or emergent behaviour
    (FDA categories 2, 6, 7) cannot contribute above 2. The ceiling is
    the minimum of those usable levels. It does not call the auditor
    and cannot promote a claim.
    """

    if not phenomena and not submodels:
        raise ConfigurationError("credibility_worksheet needs a phenomenon or a submodel.")
    gaps: list[str] = []
    seen: set[str] = set()
    for index, raw in enumerate(phenomena):
        if not isinstance(raw, Mapping):
            raise ConfigurationError(f"phenomena[{index}] must be a mapping.")
        name = _row_name(raw, "phenomena", index)
        if name in seen:
            raise ConfigurationError(f"duplicate worksheet name {name!r}.")
        seen.add(name)
        importance = _label(raw.get("importance"), _IMPORTANCE, f"phenomena[{index}].importance")
        knowledge = _label(raw.get("knowledge"), _KNOWLEDGE, f"phenomena[{index}].knowledge")
        measured = raw.get("measured") is True
        high_open = importance == "high" and (knowledge != "adequate" or not measured)
        medium_open = importance == "medium" and knowledge == "none"
        if high_open or medium_open:
            gaps.append(f"pirt:{name}")

    usable: list[tuple[str, int]] = []
    for index, raw in enumerate(submodels):
        if not isinstance(raw, Mapping):
            raise ConfigurationError(f"submodels[{index}] must be a mapping.")
        name = _row_name(raw, "submodels", index)
        if name in seen:
            raise ConfigurationError(f"duplicate worksheet name {name!r}.")
        seen.add(name)
        _label(raw.get("role"), _SUBMODEL_ROLES, f"submodels[{index}].role")
        level = _level(raw.get("level"), index)
        identifiable = raw.get("identifiable", True)
        if not isinstance(identifiable, bool):
            raise ConfigurationError(f"submodels[{index}].identifiable must be true or false.")
        categories = raw.get("evidence_categories", ())
        if isinstance(categories, (str, bytes)) or not isinstance(categories, Sequence):
            raise ConfigurationError(f"submodels[{index}].evidence_categories must be a list.")
        cats: list[int] = []
        for item in categories:
            if isinstance(item, bool) or not isinstance(item, int):
                raise ConfigurationError("fda evidence categories must be integers 1–8.")
            if item not in FDA_2023_EVIDENCE_CATEGORIES:
                raise ConfigurationError("fda evidence categories must be integers 1–8.")
            cats.append(item)
        usable_level = level
        if not identifiable:
            usable_level = min(usable_level, 1)
            gaps.append(f"nonidentifiable:{name}")
        if cats and not _VALIDATING_CATEGORIES.intersection(cats):
            usable_level = min(usable_level, 2)
            gaps.append(f"supporting_evidence_only:{name}")
        usable.append((name, usable_level))

    if not usable:
        return CredibilityWorksheet(tuple(gaps), "", None, None)
    limiting_name, limiting_level = min(usable, key=lambda item: (item[1], item[0]))
    ceiling = limiting_level if len(usable) >= 2 else None
    return CredibilityWorksheet(tuple(gaps), limiting_name, limiting_level, ceiling)


def attach_credibility_worksheet(
    bundle: ClaimgateBundle,
    phenomena: Sequence[Mapping[str, object]] = (),
    submodels: Sequence[Mapping[str, object]] = (),
) -> ClaimgateBundle:
    """Store the worksheet on the bundle. The public ladder is unchanged."""

    sheet = credibility_worksheet(phenomena, submodels)
    extra = dict(bundle.extra or {})
    extra["credibility_worksheet"] = cast(JsonValue, sheet.to_dict())
    limitations = bundle.limitations
    if _WORKSHEET_NOTE not in limitations:
        limitations = limitations + (_WORKSHEET_NOTE,)
    return replace(bundle, extra=extra, limitations=limitations)


_PORT_REQUIRED_LEVEL = {1: 2, 2: 3, 3: 4}


@dataclass(frozen=True, slots=True)
class RiskBar:
    """This port's bar for a declared model risk. Not an FDA score.

    Risk is ``max(influence, consequence)`` on the 1–3 labels already stored
    on a bundle. The required public level is 2, 3, or 4 for risk 1, 2, or 3.
    From risk 2 up, an open high-importance PIRT gap also blocks. Nothing
    here calls the auditor or changes a claim level.
    """

    model_influence: int
    decision_consequence: int
    model_risk: int
    required_level: int
    achieved_level: int | None
    blocking_gaps: tuple[str, ...]
    met: bool

    def to_dict(self) -> dict[str, object]:
        return {
            "model_influence": self.model_influence,
            "decision_consequence": self.decision_consequence,
            "model_risk": self.model_risk,
            "required_level": self.required_level,
            "achieved_level": self.achieved_level,
            "blocking_gaps": list(self.blocking_gaps),
            "met": self.met,
            "raises_claim_ladder": False,
            "source": "port_bar_not_an_fda_score",
        }


def _risk_int(raw: object, field: str) -> int:
    if isinstance(raw, bool) or not isinstance(raw, int) or raw not in (1, 2, 3):
        raise ConfigurationError(f"{field} must be an integer 1–3.")
    return raw


def assess_risk_bar(
    *,
    model_influence: object,
    decision_consequence: object,
    achieved_level: int | None,
    open_gaps: Sequence[str] = (),
) -> RiskBar:
    """Compare a declared risk with a level that was already audited.

    ``achieved_level`` is an input. This function does not grade a bundle.
    """

    influence = _risk_int(model_influence, "model_influence")
    consequence = _risk_int(decision_consequence, "decision_consequence")
    if achieved_level is not None and (
        isinstance(achieved_level, bool) or not isinstance(achieved_level, int) or achieved_level not in range(6)
    ):
        raise ConfigurationError("achieved_level must be an integer 0–5.")
    risk = max(influence, consequence)
    required = _PORT_REQUIRED_LEVEL[risk]
    blocking: list[str] = []
    if achieved_level is None or achieved_level < required:
        blocking.append("achieved_below_bar")
    if risk >= 2:
        for gap in open_gaps:
            if not isinstance(gap, str):
                raise ConfigurationError("open_gaps must be strings.")
            if gap.startswith("pirt:"):
                blocking.append(gap)
    return RiskBar(
        influence,
        consequence,
        risk,
        required,
        achieved_level,
        tuple(blocking),
        not blocking,
    )


@dataclass(frozen=True, slots=True)
class BiomedicalStudy:
    """A worksheet bound to executed bundles, plus the rows still only declared."""

    claim_level: int | None
    worksheet: CredibilityWorksheet
    executed: tuple[str, ...]
    declared_only: tuple[str, ...]
    not_closed: tuple[str, ...]
    submodel_sources: tuple[tuple[str, int, str], ...]
    question_of_interest: str
    context_of_use: str
    ceiling_measured: bool
    risk_bar: RiskBar | None = None

    def to_dict(self) -> dict[str, object]:
        return {
            "claim_level": self.claim_level,
            "question_of_interest": self.question_of_interest,
            "context_of_use": self.context_of_use,
            "worksheet": self.worksheet.to_dict(),
            "executed": list(self.executed),
            "not_closed": list(self.not_closed),
            "declared_only": list(self.declared_only),
            "submodel_sources": [
                {"name": name, "level": level, "source": source}
                for name, level, source in self.submodel_sources
            ],
            "ceiling_measured": self.ceiling_measured,
            "risk_bar": None if self.risk_bar is None else self.risk_bar.to_dict(),
            "raises_claim_ladder": False,
        }


def _text(raw: object) -> str:
    return raw.strip() if isinstance(raw, str) else ""


def _treatment_width(bundle: ClaimgateBundle, arm_name: str) -> float | None:
    """Width of the first contrast that names this arm as treatment.

    A missing, zero-width, or inverted interval is not uncertainty information
    and must not close the phenomenon.
    """

    for item in bundle.comparisons:
        if item.a == arm_name and item.ci_low is not None and item.ci_high is not None:
            width = item.ci_high - item.ci_low
            if width <= 0.0:
                return None
            return width
    return None


def _max_width(raw: Mapping[str, object], label: str) -> float | None:
    if "max_interval_width" not in raw:
        return None
    value = raw.get("max_interval_width")
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ConfigurationError(f"{label} max_interval_width must be a positive finite number.")
    number = float(value)
    if number <= 0 or number != number or number in (float("inf"), float("-inf")):
        raise ConfigurationError(f"{label} max_interval_width must be a positive finite number.")
    return number


def _as_rows(raw: object, field: str) -> tuple[Mapping[str, object], ...]:
    if raw is None:
        return ()
    if isinstance(raw, (str, bytes)) or not isinstance(raw, Sequence):
        raise ConfigurationError(f"{field} must be a list.")
    rows: list[Mapping[str, object]] = []
    for index, item in enumerate(raw):
        if not isinstance(item, Mapping):
            raise ConfigurationError(f"{field}[{index}] must be a mapping.")
        rows.append(item)
    return tuple(rows)


def audit_biomedical_study(
    study: Mapping[str, object],
    *,
    experiment: ClaimgateBundle | None = None,
    bundles: Mapping[str, ClaimgateBundle] | None = None,
) -> BiomedicalStudy:
    """Bind the worksheet to runs. A declared rank cannot close a gap.

    A phenomenon closes only when its arm is the treatment side of a
    comparison that has an interval, the audit is at least 4, and replay
    is verified. If ``max_interval_width`` is set, that interval must be
    no wider. One arm can close only one phenomenon. A present arm that
    fails those checks is ``not_closed``. Two submodels that share a
    config digest are not independent, so they do not make a measured
    coupled ceiling.

    A submodel is ``executed`` only at level >= 4 with replay. Otherwise
    a bound bundle is ``recorded`` and an unbound level is capped at 2.
    ``coupled_ceiling`` is set only when every submodel is executed.
    If ``model_influence`` and ``decision_consequence`` are both set, a
    risk bar is attached. It does not change ``claim_level``. One without
    the other is an error. Omitting both leaves the bar unset.
    """

    from codontrace.claimgate.auditor import audit_bundle

    claimed = study.get("claimed")
    if isinstance(claimed, str) and claimed.strip().lower() in BIOMEDICAL.blocked_claims:
        raise ConfigurationError(f"{claimed!r} is blocked on the biomedical study.")
    question = _text(study.get("question_of_interest"))
    context = _text(study.get("context_of_use"))
    library = dict(bundles or {})
    run_level: int | None = None
    replay = False
    arms: dict[str, str] = {}
    if experiment is not None:
        run_level = audit_bundle(experiment).achieved_level
        replay = experiment.replay.verified
        arms = {arm.name: arm.role for arm in experiment.arms}

    phenomena_out: list[dict[str, object]] = []
    executed: list[str] = []
    declared_only: list[str] = []
    not_closed: list[str] = []
    used_arms: set[str] = set()
    shared: list[str] = []
    too_wide: list[str] = []
    for raw in _as_rows(study.get("phenomena"), "phenomena"):
        name = raw.get("name")
        if not isinstance(name, str) or not name.strip():
            raise ConfigurationError("phenomena need a name.")
        label = name.strip()
        arm = raw.get("arm")
        row = dict(raw)
        if isinstance(arm, str) and arm.strip():
            if experiment is None or run_level is None:
                raise ConfigurationError(f"phenomenon {label!r} names an arm but no experiment was given.")
            if arm not in arms:
                raise ConfigurationError(f"arm {arm!r} is not in the experiment.")
            width = _treatment_width(experiment, arm)
            limit = _max_width(raw, label)
            wide = limit is not None and (width is None or width > limit)
            if wide:
                too_wide.append(label)
            closes = (
                run_level >= 4
                and replay
                and arms[arm] == "treatment"
                and arm not in used_arms
                and width is not None
                and not wide
            )
            if arm in used_arms:
                shared.append(label)
            if closes:
                used_arms.add(arm)
                row["knowledge"] = "adequate"
                row["measured"] = True
                executed.append(label)
            else:
                not_closed.append(label)
                row["knowledge"] = "partial" if run_level >= 3 else "none"
                row["measured"] = False
        else:
            declared_only.append(label)
            if row.get("knowledge") == "adequate":
                row["knowledge"] = "partial"
            elif "knowledge" not in row:
                row["knowledge"] = "none"
            row["measured"] = False
        phenomena_out.append(row)

    submodels_out: list[dict[str, object]] = []
    sources: list[tuple[str, int, str]] = []
    seen_digests: set[str] = set()
    repeated: list[str] = []
    for raw in _as_rows(study.get("submodels"), "submodels"):
        name = raw.get("name")
        if not isinstance(name, str) or not name.strip():
            raise ConfigurationError("submodels need a name.")
        label = name.strip()
        row = dict(raw)
        if row.get("use_experiment") is True and isinstance(row.get("bundle"), str):
            raise ConfigurationError(f"submodel {label!r} cannot both use the experiment and name a bundle.")
        bound: ClaimgateBundle | None = None
        if row.get("use_experiment") is True:
            if experiment is None:
                raise ConfigurationError(f"submodel {label!r} requested the experiment, and none was given.")
            bound = experiment
        bundle_key = row.get("bundle")
        if isinstance(bundle_key, str):
            if bundle_key not in library:
                raise ConfigurationError(f"submodel bundle {bundle_key!r} was not provided.")
            bound = library[bundle_key]
        if bound is not None:
            measured = audit_bundle(bound).achieved_level
            typed = row.get("level")
            if isinstance(typed, bool) or not isinstance(typed, int):
                typed = measured
            used = min(typed, measured)
            row["level"] = used
            duplicate = bound.config_digest in seen_digests
            seen_digests.add(bound.config_digest)
            if duplicate:
                sources.append((label, used, "repeated"))
                not_closed.append(label)
                repeated.append(label)
            elif measured >= 4 and bound.replay.verified:
                sources.append((label, used, "executed"))
                executed.append(label)
            else:
                sources.append((label, used, "recorded"))
                not_closed.append(label)
        else:
            typed = row.get("level", 0)
            if isinstance(typed, bool) or not isinstance(typed, int) or typed not in range(6):
                raise ConfigurationError(f"submodel {label!r} needs a level 0–5 or a bundle.")
            used = min(typed, 2)
            row["level"] = used
            sources.append((label, used, "declared"))
            declared_only.append(label)
        submodels_out.append(row)

    sheet = credibility_worksheet(phenomena_out, submodels_out)
    extra_gaps = list(sheet.open_gaps)
    for name in declared_only:
        extra_gaps.append(f"declared_only:{name}")
    for name in shared:
        extra_gaps.append(f"shared_arm:{name}")
    for name in too_wide:
        extra_gaps.append(f"interval_too_wide:{name}")
    for name in repeated:
        extra_gaps.append(f"not_independent:{name}")
    every_executed = bool(sources) and all(source == "executed" for _, _, source in sources)
    ceiling_measured = every_executed and len(sources) >= 2
    ceiling = sheet.coupled_ceiling if ceiling_measured else None
    sheet = CredibilityWorksheet(tuple(extra_gaps), sheet.limiting_submodel, sheet.limiting_level, ceiling)
    has_influence = "model_influence" in study
    has_consequence = "decision_consequence" in study
    risk_bar = None
    if has_influence or has_consequence:
        if not (has_influence and has_consequence):
            raise ConfigurationError("model_influence and decision_consequence must both be set, or neither.")
        risk_bar = assess_risk_bar(
            model_influence=study.get("model_influence"),
            decision_consequence=study.get("decision_consequence"),
            achieved_level=run_level,
            open_gaps=sheet.open_gaps,
        )
    return BiomedicalStudy(
        run_level,
        sheet,
        tuple(executed),
        tuple(declared_only),
        tuple(not_closed),
        tuple(sources),
        question,
        context,
        ceiling_measured,
        risk_bar,
    )


def audit_biomedical_study_file(path: str) -> BiomedicalStudy:
    """Read a study JSON. ``experiment`` is an HE01 campaign path, not a certificate."""

    import json
    from pathlib import Path

    from codontrace.claimgate.adapters.codontrace import bundle_from_hard_experiment_01

    study_path = Path(path)
    if not study_path.is_file():
        raise ConfigurationError(f"study file not found: {path}")
    loaded = json.loads(study_path.read_text(encoding="utf-8"))
    if not isinstance(loaded, dict):
        raise ConfigurationError("study JSON must be an object.")
    experiment_raw = loaded.get("experiment")
    experiment = None
    if isinstance(experiment_raw, str) and experiment_raw.strip():
        candidate = Path(experiment_raw)
        if not candidate.is_file():
            for parent in study_path.parents:
                hit = parent / experiment_raw
                if hit.is_file():
                    candidate = hit
                    break
        if not candidate.is_file():
            raise ConfigurationError(f"study experiment not found: {experiment_raw}")
        experiment = bundle_from_hard_experiment_01(candidate)
    return audit_biomedical_study(loaded, experiment=experiment)


def biomedical_study_payload(
    path: str = "examples/studies/he01_phenomena.json",
) -> dict[str, object]:
    """Live result of the committed study. Not a device certificate."""

    from codontrace.genesis.canonical import canonical_digest, canonical_payload

    study = audit_biomedical_study_file(path)
    body: dict[str, object] = {
        "schema": "biomedical_study_result_v1",
        "study": path,
        "claim_level": study.claim_level,
        "question_of_interest": study.question_of_interest,
        "context_of_use": study.context_of_use,
        "executed": list(study.executed),
        "not_closed": list(study.not_closed),
        "declared_only": list(study.declared_only),
        "open_gaps": list(study.worksheet.open_gaps),
        "coupled_ceiling": study.worksheet.coupled_ceiling,
        "limiting_submodel": study.worksheet.limiting_submodel,
        "limiting_level": study.worksheet.limiting_level,
        "ceiling_measured": study.ceiling_measured,
        "submodel_sources": [
            {"name": name, "level": level, "source": source}
            for name, level, source in study.submodel_sources
        ],
        "raises_claim_ladder": False,
        "not_a_device_certificate": True,
    }
    body["digest"] = canonical_digest(canonical_payload({key: body[key] for key in body if key != "digest"}))
    return body


def _risk_row(name: str, claim_level: int | None, bar: RiskBar) -> dict[str, object]:
    return {
        "name": name,
        "claim_level": claim_level,
        "model_influence": bar.model_influence,
        "decision_consequence": bar.decision_consequence,
        "model_risk": bar.model_risk,
        "required_level": bar.required_level,
        "blocking_gaps": list(bar.blocking_gaps),
        "met": bar.met,
        "raises_claim_ladder": False,
    }


def biomedical_risk_bar_payload() -> dict[str, object]:
    """Three live rows. The bar does not move the claim level.

    The device table is the negative control (level 0, declared risk 3).
    HE01 with only the executed phenomenon meets risk 3 and stays at 4.
    The same campaign plus a high phenomenon that has no arm stays at 4
    and does not meet the bar. Not an FDA score and not a device certificate.
    """

    from pathlib import Path

    from codontrace.claimgate.adapters.codontrace import bundle_from_hard_experiment_01
    from codontrace.claimgate.auditor import audit_bundle
    from codontrace.genesis.canonical import canonical_digest, canonical_payload

    he01 = bundle_from_hard_experiment_01(Path("docs/hard_experiment_01/results_v7.json"))
    device = bundle_from_device_model_cou(
        question_of_interest="Would a declared score table license a worst-case size pick?",
        context_of_use="Declared labels only. No replay. No intervention. No implant.",
        model_influence=2,
        decision_consequence=3,
        treatment_scores=(0.12, 0.11, 0.13),
        control_scores=(0.20, 0.19, 0.21),
        device_software_kind="simd_declared",
        iec_62304_class="B",
        imdrf_n12_category="II",
        fda_2023_evidence=(1, 3, 8),
        physics_based=True,
        metric="declared_peak_stress",
    )
    device_level = audit_bundle(device).achieved_level
    device_bar = assess_risk_bar(
        model_influence=2,
        decision_consequence=3,
        achieved_level=device_level,
        open_gaps=(),
    )
    closed = audit_biomedical_study(
        {
            "model_influence": 3,
            "decision_consequence": 3,
            "phenomena": (
                {"name": "source_fitness_bias", "importance": "high", "arm": "source_bias_on"},
            ),
        },
        experiment=he01,
    )
    opened = audit_biomedical_study(
        {
            "model_influence": 3,
            "decision_consequence": 3,
            "phenomena": (
                {"name": "source_fitness_bias", "importance": "high", "arm": "source_bias_on"},
                {"name": "contact_stress", "importance": "high", "knowledge": "adequate"},
            ),
        },
        experiment=he01,
    )
    if closed.risk_bar is None or opened.risk_bar is None:
        raise ConfigurationError("risk bar rows require both risk fields.")
    body: dict[str, object] = {
        "schema": "biomedical_risk_bar_v1",
        "required_level_by_risk": [
            {"model_risk": 1, "required_level": 2},
            {"model_risk": 2, "required_level": 3},
            {"model_risk": 3, "required_level": 4},
        ],
        "high_pirt_blocks_from_risk": 2,
        "raises_claim_ladder": False,
        "not_an_fda_score": True,
        "not_a_device_certificate": True,
        "rows": [
            _risk_row("device_table", device_level, device_bar),
            _risk_row("he01_executed_phenomenon", closed.claim_level, closed.risk_bar),
            _risk_row("he01_plus_declared_phenomenon", opened.claim_level, opened.risk_bar),
        ],
    }
    body["digest"] = canonical_digest(canonical_payload({key: body[key] for key in body if key != "digest"}))
    return body