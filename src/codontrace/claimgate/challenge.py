"""Small deterministic HE01 diagnostic. These are related probes, not a population sample."""
from __future__ import annotations

from copy import deepcopy
from typing import Any

from codontrace.claimgate.auditor import audit_bundle
from codontrace.claimgate.paired_replay import METRIC, replay_family
from codontrace.claimgate.schema import ClaimgateBundle, parse_claimgate_bundle
from codontrace.errors import ConfigurationError


def challenge(bundle: ClaimgateBundle) -> dict[str, Any]:
    source: dict[str, Any] = dict(bundle.to_dict())
    baseline = audit_bundle(bundle).achieved_level
    if (replay_family(bundle)["status"] != "consistent" or baseline < 4
            or source["comparisons"][0]["a"] != "source_bias_on"):
        raise ConfigurationError("challenge needs a consistent HE01 lock at level 4 or higher")
    cases = []
    for case in ("unchanged", "reverse_family", "translate_both", "same_sign_ci", "coherent_false_p",
                 "omit_contrast", "duplicate_contrast", "reverse_effect", "short_arm", "remove_ci"):
        data = deepcopy(source)
        comparisons = data["comparisons"]
        first = comparisons[0]
        raw = data["extra"]["raw_p_values"]
        vectors = next(o["values_by_arm"] for o in data["outcomes"] if o["metric"] == METRIC)
        valid = case in ("unchanged", "reverse_family", "translate_both")
        if case == "reverse_family":
            comparisons.reverse()
            raw.reverse()
        elif case == "translate_both":
            for key, values in vectors.items():
                vectors[key] = [v + 1 for v in values]
        elif case == "same_sign_ci":
            first["ci_low"] *= 0.9
        elif case == "coherent_false_p":
            for i, c in enumerate(comparisons):
                raw[i] = 0.001
                c["p"] = 0.003
        elif case == "omit_contrast":
            comparisons.pop()
            raw.pop()
            for c in comparisons:
                c["p"] = 2 * raw[0]
        elif case == "duplicate_contrast":
            comparisons[-1] = deepcopy(first)
        elif case == "reverse_effect":
            first["effect_size"] *= -1
        elif case == "short_arm":
            vectors[first["a"]].pop()
        elif case == "remove_ci":
            first["ci_high"] = first["ci_low"] = None
        modified = parse_claimgate_bundle(data)
        result = audit_bundle(modified)
        check = replay_family(modified)
        correct = (result.achieved_level == baseline and check["status"] == "consistent") if valid else (
            result.achieved_level <= 1 and check["status"] == "inconsistent")
        cases.append(dict(case=case, expected_consistent=valid, level=result.achieved_level,
                          errors=check["errors"], passed=correct))
    return dict(schema="he01_challenge_v1", cases=cases, passed=all(c["passed"] for c in cases),
                source_digest=bundle.digest(), population_error_rate_estimated=False)
