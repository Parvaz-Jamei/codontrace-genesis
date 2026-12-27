"""CLI: ``python -m codontrace.claimgate audit bundle.json``."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

from codontrace.claimgate.auditor import audit_bundle
from codontrace.claimgate.schema import ClaimgateBundle, parse_claimgate_bundle
from codontrace.errors import ConfigurationError

# Subset of RFC 3986 Section 3.5 fragment characters (unreserved set) so
# `#<run_id>` needs no percent-encoding and never embeds `#`, `%`, spaces, or
# control characters. Clean stems like `claimgate_bundle` remain unchanged.
_RUN_ID_UNSAFE_RE = re.compile(r"[^A-Za-z0-9._~-]+")


def _sanitize_run_id(raw_stem: str) -> str:
    slug = _RUN_ID_UNSAFE_RE.sub("-", raw_stem.strip()).strip("-")
    return slug or "campaign-run"


def _load_bundle(path: Path) -> ClaimgateBundle:
    if not path.is_file():
        raise ConfigurationError(f"bundle file not found: {path}")
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ConfigurationError("bundle JSON must be an object.")
    return parse_claimgate_bundle(payload)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m codontrace.claimgate",
        description=(
            "CodonTrace Genesis ClaimGate auditor. Grades claims given evidence. "
            "Does not grant OEE / Tokyo Type 1 or loosen forbidden aliases."
        ),
    )
    sub = parser.add_subparsers(dest="command", required=True)
    audit = sub.add_parser("audit", help="audit a claimgate_bundle_v1 JSON file")
    audit.add_argument("bundle", type=Path, help="path to bundle.json")
    audit.add_argument(
        "--export-jsonld",
        type=Path,
        default=None,
        help="optional path to write RO-Crate 1.1 / W3C PROV-DM JSON-LD metadata",
    )
    verify = sub.add_parser("verify-he", help="replay paired HE01 lock or HE02 statistics from a campaign")
    verify.add_argument("campaign", type=Path)
    verify.add_argument("--exact-sensitivity", action="store_true", help="secondary exact sign flips up to 32 pairs")
    verify.add_argument("--experiment", required=True, choices=["he01", "he02"])
    probes = sub.add_parser("challenge-he01", help="run deterministic HE01 measurement probes")
    probes.add_argument("campaign", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command in {"verify-he", "challenge-he01"}:
            from codontrace.claimgate.adapters.codontrace import bundle_from_hard_experiment_01
            from codontrace.claimgate.adapters.codontrace_he02 import bundle_from_hard_experiment_02
            from codontrace.claimgate.challenge import challenge
            from codontrace.claimgate.paired_replay import exact_sensitivity, replay_family

            if args.command == "challenge-he01":
                probes_report = challenge(bundle_from_hard_experiment_01(args.campaign))
                sys.stdout.write(json.dumps(probes_report, sort_keys=True, indent=2, allow_nan=False) + "\n")
                return 0 if probes_report["passed"] else 1
            adapter = bundle_from_hard_experiment_01 if args.experiment == "he01" else bundle_from_hard_experiment_02
            bundle = adapter(args.campaign)
            replay = replay_family(bundle)
            output = dict(bundle_digest=bundle.digest(), replay=replay, audit=audit_bundle(bundle).to_dict())
            if args.exact_sensitivity and replay["status"] == "consistent":
                output["sensitivity"] = exact_sensitivity(bundle)
            sys.stdout.write(json.dumps(output, sort_keys=True, indent=2, allow_nan=False) + "\n")
            return 0 if replay["status"] == "consistent" else 1
        bundle = _load_bundle(args.bundle)
        report = audit_bundle(bundle)
        if args.export_jsonld is not None:
            from codontrace.provenance.rocrate import (
                ROCRATE_METADATA_FILENAME,
                CampaignProvenanceRecord,
                build_rocrate_metadata,
                validate_rocrate_metadata,
                write_rocrate_metadata,
            )

            out_path: Path = args.export_jsonld
            if out_path.exists() and out_path.is_dir():
                raise ConfigurationError(f"export-jsonld path must be a file, got directory: {out_path}")
            target = (
                out_path.parent / ROCRATE_METADATA_FILENAME
                if out_path.name == ROCRATE_METADATA_FILENAME
                else out_path
            )
            if target.resolve() == args.bundle.resolve() or (
                target.exists() and args.bundle.exists() and os.path.samefile(target, args.bundle)
            ):
                raise ConfigurationError(
                    f"export-jsonld target must not overwrite input bundle: {target}"
                )
            record = CampaignProvenanceRecord.from_bundle(
                bundle,
                run_id=_sanitize_run_id(args.bundle.stem),
                report=report,
            )
            if out_path.name == ROCRATE_METADATA_FILENAME:
                write_rocrate_metadata(out_path.parent, record)
            else:
                payload = build_rocrate_metadata(record)
                validate_rocrate_metadata(payload)
                out_path.parent.mkdir(parents=True, exist_ok=True)
                tmp = out_path.parent / f".{out_path.name}.tmp.{os.getpid()}"
                try:
                    serialized = json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=True) + "\n"
                    tmp.write_text(serialized, encoding="utf-8")
                    os.replace(tmp, out_path)
                except OSError:
                    tmp.unlink(missing_ok=True)
                    raise
    except (OSError, ValueError, KeyError, TypeError, ArithmeticError) as exc:
        sys.stderr.write(f"claimgate-audit-error: {exc}\n")
        return 2
    sys.stdout.write(json.dumps(report.to_dict(), indent=2, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
