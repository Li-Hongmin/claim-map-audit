"""Command-line interface for claim-map-audit."""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from typing import Sequence

from .audit import certify_label_knn
from .certificates import load_certificate, validate_certificate, write_certificate
from .examples import run_example
from .paper_snapshot import verify_paper_snapshot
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


def _cmd_verify_paper_snapshot(snapshot: Path | None) -> int:
    result = verify_paper_snapshot(snapshot)
    stream = sys.stdout if result["pass"] else sys.stderr
    print(json.dumps(result, indent=2, sort_keys=True), file=stream)
    return 0 if result["pass"] else 2


def _read_numeric_csv(path: Path, *, has_header: bool, name: str) -> list[list[float]]:
    try:
        with path.open(newline="", encoding="utf-8-sig") as handle:
            reader = csv.reader(handle)
            if has_header:
                next(reader, None)
            raw_rows = [row for row in reader if row and any(cell.strip() for cell in row)]
    except OSError as exc:
        raise ValueError(f"could not read {name} CSV {path}: {exc}") from exc

    if not raw_rows:
        raise ValueError(f"{name} CSV contains no data rows: {path}")

    width = len(raw_rows[0])
    matrix: list[list[float]] = []
    for row_index, row in enumerate(raw_rows, start=1):
        if len(row) != width:
            raise ValueError(
                f"{name} CSV rows must have a consistent number of columns; "
                f"data row {row_index} has {len(row)}, expected {width}"
            )
        try:
            matrix.append([float(value.strip()) for value in row])
        except ValueError as exc:
            raise ValueError(f"{name} CSV contains a non-numeric value at data row {row_index}") from exc
    return matrix


def _read_labels_csv(
    path: Path,
    *,
    has_header: bool,
    column: str | None,
) -> list[str]:
    if column and not has_header:
        raise ValueError("--labels-column requires --labels-header")
    try:
        with path.open(newline="", encoding="utf-8-sig") as handle:
            if has_header:
                reader = csv.DictReader(handle)
                if not reader.fieldnames:
                    raise ValueError(f"labels CSV has no header: {path}")
                selected = column or reader.fieldnames[0]
                if selected not in reader.fieldnames:
                    raise ValueError(
                        f"labels column {selected!r} not found in {path}; "
                        f"available columns: {', '.join(reader.fieldnames)}"
                    )
                labels = [str(row[selected]).strip() for row in reader if row.get(selected) not in (None, "")]
            else:
                reader = csv.reader(handle)
                rows = [row for row in reader if row and any(cell.strip() for cell in row)]
                if any(len(row) != 1 for row in rows):
                    raise ValueError(
                        "labels CSV without a header must contain exactly one column; "
                        "use --labels-header and --labels-column for a multi-column file"
                    )
                labels = [row[0].strip() for row in rows]
    except OSError as exc:
        raise ValueError(f"could not read labels CSV {path}: {exc}") from exc

    if not labels:
        raise ValueError(f"labels CSV contains no labels: {path}")
    return labels


def _read_claim(path: Path) -> dict:
    try:
        with path.open(encoding="utf-8") as handle:
            claim = json.load(handle)
    except OSError as exc:
        raise ValueError(f"could not read claim JSON {path}: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"malformed claim JSON: {path}") from exc
    if not isinstance(claim, dict):
        raise ValueError(f"claim JSON must contain an object: {path}")
    return claim


def _cmd_audit_label_knn(
    source: Path,
    map_coordinates: Path,
    labels: Path,
    claim: Path,
    output: Path,
    *,
    k: int,
    permutations: int,
    seed: int,
    source_header: bool,
    map_header: bool,
    labels_header: bool,
    labels_column: str | None,
    source_distance: str,
) -> int:
    try:
        certificate = certify_label_knn(
            _read_numeric_csv(source, has_header=source_header, name="source"),
            _read_numeric_csv(map_coordinates, has_header=map_header, name="map"),
            _read_labels_csv(labels, has_header=labels_header, column=labels_column),
            _read_claim(claim),
            k=k,
            n_permutations=permutations,
            random_seed=seed,
            source_distance=source_distance,
        )
        errors = validate_certificate(certificate)
        if errors:
            raise ValueError("generated certificate failed validation: " + "; ".join(errors))
        write_certificate(certificate, output)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    print(f"Wrote audit certificate to {output}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Generate, validate and summarize claim-level audit certificates.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    validate = subparsers.add_parser("validate", help="Validate certificate JSON files.")
    validate.add_argument("certificates", nargs="+", type=Path)

    summarize = subparsers.add_parser("summarize", help="Summarize certificate decisions.")
    summarize.add_argument("certificates", nargs="+", type=Path)

    example = subparsers.add_parser("example", help="Write a bundled synthetic example.")
    example.add_argument("name", choices=["null-cluster", "supported-cluster"])
    example.add_argument("--output", required=True, type=Path)

    snapshot = subparsers.add_parser(
        "verify-paper-snapshot",
        help="Verify the bundled compact paper-results snapshot and headline values.",
    )
    snapshot.add_argument(
        "--snapshot",
        type=Path,
        help="Optional snapshot directory; defaults to the copy bundled with the package.",
    )

    audit = subparsers.add_parser(
        "audit-label-knn",
        help="Audit a label-structured claim from source, map and label CSV files.",
    )
    audit.add_argument("--source", required=True, type=Path, help="Numeric source-space CSV.")
    audit.add_argument("--map", required=True, type=Path, dest="map_coordinates", help="Numeric 2D map CSV.")
    audit.add_argument("--labels", required=True, type=Path, help="Label CSV.")
    audit.add_argument("--claim", required=True, type=Path, help="Claim metadata JSON.")
    audit.add_argument("--output", required=True, type=Path, help="Output certificate JSON.")
    audit.add_argument("--k", type=int, default=15)
    audit.add_argument("--permutations", type=int, default=199)
    audit.add_argument("--seed", type=int, default=0)
    audit.add_argument(
        "--source-distance",
        choices=["euclidean", "jaccard"],
        default="euclidean",
        help="Source-space distance. Jaccard requires binary 0/1 features.",
    )
    audit.add_argument("--source-header", action="store_true")
    audit.add_argument("--map-header", action="store_true")
    audit.add_argument("--labels-header", action="store_true")
    audit.add_argument("--labels-column")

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
    if args.command == "verify-paper-snapshot":
        return _cmd_verify_paper_snapshot(args.snapshot)
    if args.command == "audit-label-knn":
        return _cmd_audit_label_knn(
            args.source,
            args.map_coordinates,
            args.labels,
            args.claim,
            args.output,
            k=args.k,
            permutations=args.permutations,
            seed=args.seed,
            source_header=args.source_header,
            map_header=args.map_header,
            labels_header=args.labels_header,
            labels_column=args.labels_column,
            source_distance=args.source_distance,
        )
    parser.error(f"unknown command {args.command}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
