"""Command-line interface for claim-map-audit."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Sequence

from .certificates import load_certificate, validate_certificate
from .examples import run_example
from .summary import summarize_certificates


def _cmd_validate(paths: Sequence[Path]) -> int:
    errors: list[str] = []
    for path in paths:
        try:
            certificate = load_certificate(path)
        except (OSError, ValueError) as exc:
            errors.append(str(exc))
            continue
        errors.extend(validate_certificate(certificate))

    if errors:
        for error in errors:
            print(error, file=sys.stderr)
        return 2
    print(f"Validated {len(paths)} certificate file(s).")
    return 0


def _cmd_summarize(paths: Sequence[Path]) -> int:
    certificates = []
    for path in paths:
        try:
            certificate = load_certificate(path)
        except (OSError, ValueError) as exc:
            print(str(exc), file=sys.stderr)
            return 2
        errors = validate_certificate(certificate)
        if errors:
            for error in errors:
                print(error, file=sys.stderr)
            return 2
        certificates.append(certificate)
    print(json.dumps(summarize_certificates(certificates), indent=2, sort_keys=True))
    return 0


def _cmd_example(name: str, output: Path) -> int:
    try:
        run_example(name, output)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    print(f"Wrote example '{name}' to {output}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Validate and summarize claim-level audit certificates.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    validate = subparsers.add_parser("validate", help="Validate certificate JSON files.")
    validate.add_argument("certificates", nargs="+", type=Path)

    summarize = subparsers.add_parser("summarize", help="Summarize certificate decisions.")
    summarize.add_argument("certificates", nargs="+", type=Path)

    example = subparsers.add_parser("example", help="Write a bundled synthetic example.")
    example.add_argument("name", choices=["null-cluster", "supported-cluster"])
    example.add_argument("--output", required=True, type=Path)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "validate":
        return _cmd_validate(args.certificates)
    if args.command == "summarize":
        return _cmd_summarize(args.certificates)
    if args.command == "example":
        return _cmd_example(args.name, args.output)
    parser.error(f"unknown command {args.command}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
