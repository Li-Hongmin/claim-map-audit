"""Bundled synthetic examples for claim-map-audit."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

from .audit import certify_label_knn
from .certificates import write_certificate
from .summary import summarize_certificates


def _jitter(index: int, scale: float = 0.04) -> float:
    return ((index % 5) - 2) * scale


def build_example_inputs(name: str) -> tuple[list[list[float]], list[list[float]], list[str], dict[str, Any]]:
    if name == "null-cluster":
        source: list[list[float]] = []
        labels: list[str] = []
        for index in range(24):
            angle = index * 0.61803398875
            source.append([angle % 1.0, ((index * 7) % 23) / 23.0])
            labels.append("A" if index % 2 == 0 else "B")
        map_coordinates = [
            [(-2.0 if label == "A" else 2.0) + _jitter(index), _jitter(index // 2)]
            for index, label in enumerate(labels)
        ]
        claim = {
            "created_utc": "2026-07-14T00:00:00Z",
            "predeclared": True,
            "dataset": "synthetic null-cluster example",
            "claim_family": "cluster",
            "claim_statement": "The two map islands represent two source-supported biological clusters.",
            "visual_cue": "two separated map islands colored by label",
            "label_name": "synthetic_label",
            "label_definition": "alternating labels independent of source-space neighborhoods",
            "source_space": "two-dimensional synthetic source coordinates",
            "map_space": "constructed two-island map",
            "map_generator": "deterministic label-separated display",
        }
        return source, map_coordinates, labels, claim

    if name == "supported-cluster":
        source = []
        map_coordinates = []
        labels = []
        for index in range(12):
            source.append([-2.0 + _jitter(index), -0.2 + _jitter(index // 2)])
            map_coordinates.append([-2.0 + _jitter(index), -0.2 + _jitter(index // 2)])
            labels.append("A")
        for index in range(12):
            source.append([2.0 + _jitter(index), 0.2 + _jitter(index // 2)])
            map_coordinates.append([2.0 + _jitter(index), 0.2 + _jitter(index // 2)])
            labels.append("B")
        claim = {
            "created_utc": "2026-07-14T00:00:00Z",
            "predeclared": True,
            "dataset": "synthetic supported-cluster example",
            "claim_family": "cluster",
            "claim_statement": "The two map islands represent two source-supported label clusters.",
            "visual_cue": "two separated map islands colored by label",
            "label_name": "synthetic_label",
            "label_definition": "labels aligned with source-space neighborhoods",
            "source_space": "two-dimensional synthetic source coordinates",
            "map_space": "source-preserving two-dimensional map",
            "map_generator": "deterministic source-preserving display",
        }
        return source, map_coordinates, labels, claim

    raise ValueError(f"unsupported example '{name}'")


def _write_matrix_csv(path: Path, rows: list[list[float]]) -> None:
    width = len(rows[0])
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow([f"x{index}" for index in range(width)])
        writer.writerows(rows)


def _write_labels_csv(path: Path, labels: list[str]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["label"])
        for label in labels:
            writer.writerow([label])


def _write_map_svg(path: Path, coordinates: list[list[float]], labels: list[str]) -> None:
    width = 480
    height = 320
    padding = 32
    xs = [row[0] for row in coordinates]
    ys = [row[1] for row in coordinates]
    x_min, x_max = min(xs), max(xs)
    y_min, y_max = min(ys), max(ys)
    x_span = x_max - x_min or 1.0
    y_span = y_max - y_min or 1.0
    palette = {
        "A": "#1f77b4",
        "B": "#d62728",
        "C": "#2ca02c",
        "D": "#9467bd",
    }

    def project(point: list[float]) -> tuple[float, float]:
        x = padding + (point[0] - x_min) / x_span * (width - 2 * padding)
        y = height - padding - (point[1] - y_min) / y_span * (height - 2 * padding)
        return x, y

    circles = []
    for point, label in zip(coordinates, labels):
        x, y = project(point)
        fill = palette.get(label, "#4d4d4d")
        circles.append(
            f'<circle cx="{x:.2f}" cy="{y:.2f}" r="5.5" fill="{fill}" '
            'fill-opacity="0.82" stroke="#1f1f1f" stroke-width="0.7" />'
        )

    svg = "\n".join(
        [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
            '<rect width="100%" height="100%" fill="#ffffff" />',
            '<text x="24" y="26" font-family="Arial, sans-serif" font-size="14" fill="#222222">Map coordinates by label</text>',
            *circles,
            "</svg>",
            "",
        ]
    )
    path.write_text(svg, encoding="utf-8")


def run_example(name: str, output: Path | str) -> dict[str, Any]:
    output_path = Path(output)
    source, map_coordinates, labels, claim = build_example_inputs(name)
    output_path.mkdir(parents=True, exist_ok=True)

    _write_matrix_csv(output_path / "source.csv", source)
    _write_matrix_csv(output_path / "map.csv", map_coordinates)
    _write_labels_csv(output_path / "labels.csv", labels)
    _write_map_svg(output_path / "map.svg", map_coordinates, labels)
    (output_path / "claim.json").write_text(json.dumps(claim, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    certificate = certify_label_knn(
        source,
        map_coordinates,
        labels,
        claim,
        k=5,
        n_permutations=99,
        random_seed=13 if name == "null-cluster" else 17,
    )
    summary = summarize_certificates([certificate])

    write_certificate(certificate, output_path / "certificate.json")
    (output_path / "summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    (output_path / "expected_summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return certificate
