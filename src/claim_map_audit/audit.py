"""Lightweight claim-level audit engine for label-structured map claims."""

from __future__ import annotations

import math
import random
from collections.abc import Mapping, Sequence
from datetime import datetime, timezone
from typing import Any


SUPPORTED_CLAIM_FAMILIES = {"cluster", "gap_separation"}


def _as_numeric_matrix(values: Sequence[Sequence[float]], name: str) -> list[list[float]]:
    matrix: list[list[float]] = []
    for row_index, row in enumerate(values):
        try:
            numeric_row = [float(value) for value in row]
        except (TypeError, ValueError) as exc:
            raise ValueError(f"{name} contains non-numeric values at row {row_index}") from exc
        if not numeric_row:
            raise ValueError(f"{name} contains an empty row at row {row_index}")
        matrix.append(numeric_row)
    if not matrix:
        raise ValueError(f"{name} must contain at least one row")
    width = len(matrix[0])
    if any(len(row) != width for row in matrix):
        raise ValueError(f"{name} rows must have a consistent number of columns")
    return matrix


def _validate_inputs(
    source: Sequence[Sequence[float]],
    map_coordinates: Sequence[Sequence[float]],
    labels: Sequence[str],
    claim: Mapping[str, Any],
    k: int,
) -> tuple[list[list[float]], list[list[float]], list[str], str, str]:
    source_matrix = _as_numeric_matrix(source, "source")
    map_matrix = _as_numeric_matrix(map_coordinates, "map")
    label_values = [str(label) for label in labels]

    if len(source_matrix) != len(map_matrix):
        raise ValueError("source and map row counts differ")
    if len(label_values) != len(source_matrix):
        raise ValueError("labels length does not match source rows")
    if k < 1 or k >= len(source_matrix):
        raise ValueError("k must be at least 1 and less than the sample count")

    claim_family = str(claim.get("claim_family", ""))
    if claim_family not in SUPPORTED_CLAIM_FAMILIES:
        raise ValueError(f"unsupported claim family '{claim_family}'")
    claim_statement = str(claim.get("claim_statement", "")).strip()
    if not claim_statement:
        raise ValueError("claim_statement is required")

    return source_matrix, map_matrix, label_values, claim_family, claim_statement


def _squared_distance(a: Sequence[float], b: Sequence[float]) -> float:
    return sum((left - right) ** 2 for left, right in zip(a, b))


def _knn_indices(matrix: Sequence[Sequence[float]], index: int, k: int) -> list[int]:
    distances = [
        (_squared_distance(matrix[index], point), point_index)
        for point_index, point in enumerate(matrix)
        if point_index != index
    ]
    distances.sort(key=lambda item: (item[0], item[1]))
    return [point_index for _, point_index in distances[:k]]


def _same_label_knn_purity(matrix: Sequence[Sequence[float]], labels: Sequence[str], k: int) -> float:
    same = 0
    total = len(matrix) * k
    for index, label in enumerate(labels):
        same += sum(1 for neighbor in _knn_indices(matrix, index, k) if labels[neighbor] == label)
    return same / total


def _permutation_p_value(
    matrix: Sequence[Sequence[float]],
    labels: Sequence[str],
    observed: float,
    k: int,
    n_permutations: int,
    random_seed: int,
) -> float:
    if n_permutations < 1:
        return math.nan
    rng = random.Random(random_seed)
    more_extreme = 1
    shuffled = list(labels)
    for _ in range(n_permutations):
        rng.shuffle(shuffled)
        if _same_label_knn_purity(matrix, shuffled, k) >= observed:
            more_extreme += 1
    return more_extreme / (n_permutations + 1)


def _score(value: float | None, metric: str, interpretation: str) -> dict[str, Any]:
    rounded = None if value is None else round(value, 6)
    return {"value": rounded, "metric": metric, "interpretation": interpretation}


def _decision(source_support: float, map_support: float) -> tuple[str, str]:
    gap = map_support - source_support
    if source_support >= 0.8 and map_support >= 0.8:
        return (
            "supported",
            "The label-structured visual claim is supported in both source and map neighborhoods.",
        )
    if map_support >= 0.75 and source_support < 0.65 and gap >= 0.2:
        return (
            "unsupported",
            "The map shows stronger label structure than the source representation supports.",
        )
    if source_support >= 0.65 and map_support >= 0.65:
        return (
            "qualified",
            "The claim has source and map support but should be reported with qualification.",
        )
    return (
        "uncertain",
        "The available source and map witnesses do not justify a supported decision.",
    )


def certify_label_knn(
    source: Sequence[Sequence[float]],
    map_coordinates: Sequence[Sequence[float]],
    labels: Sequence[str],
    claim: Mapping[str, Any],
    *,
    k: int = 15,
    n_permutations: int = 199,
    random_seed: int = 0,
) -> dict[str, Any]:
    source_matrix, map_matrix, label_values, claim_family, claim_statement = _validate_inputs(
        source,
        map_coordinates,
        labels,
        claim,
        k,
    )

    source_support = _same_label_knn_purity(source_matrix, label_values, k)
    map_support = _same_label_knn_purity(map_matrix, label_values, k)
    label_null_p = _permutation_p_value(
        map_matrix,
        label_values,
        map_support,
        k,
        n_permutations,
        random_seed,
    )
    status, rationale = _decision(source_support, map_support)
    now = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    certificate_id = f"claim-map-audit-{claim_family}-{random_seed}-{len(source_matrix)}"

    return {
        "schema_version": "0.1.0",
        "certificate_id": certificate_id,
        "created_utc": now,
        "project": "claim-map-audit public example",
        "claim_family": claim_family,
        "claim_statement": claim_statement,
        "visual_cue": str(claim.get("visual_cue", "label-structured two-dimensional map pattern")),
        "data": {
            "source": str(claim.get("source", "provided source.csv")),
            "n_observations": len(source_matrix),
            "n_features": len(source_matrix[0]),
            "labels": {
                "name": str(claim.get("label_name", "label")),
                "definition": str(claim.get("label_definition", "categorical labels supplied with the example")),
            },
        },
        "representations": {
            "source_space": {
                "name": str(claim.get("source_space", "source feature space")),
                "distance": "Euclidean",
            },
            "map_space": {
                "name": str(claim.get("map_space", "two-dimensional map")),
                "generator": str(claim.get("map_generator", "provided coordinates")),
                "distance": "Euclidean",
            },
        },
        "reproducibility": {
            "seed_manifest": "embedded in certificate",
            "base_seed": random_seed,
            "rng_policy": {"permutation_test": "Python random.Random with fixed seed"},
            "random_variables": {"n_permutations": n_permutations},
            "deterministic_variables": {"k": k},
        },
        "witnesses": {
            "source_witness": f"same-label {k}-nearest-neighbor purity in source space",
            "map_witness": f"same-label {k}-nearest-neighbor purity in map space",
            "support_rule": "supported only when source and map neighborhoods both support the label claim",
        },
        "scores": {
            "source_support": _score(source_support, "source same-label kNN purity", "higher values indicate source-space support"),
            "map_support": _score(map_support, "map same-label kNN purity", "higher values indicate map-space visual support"),
            "precision": _score(map_support, "map same-label kNN purity", "used as a lightweight precision proxy"),
            "recall": _score(source_support, "source same-label kNN purity", "used as a lightweight source-recall proxy"),
            "null_calibration": _score(label_null_p, "label-permutation p-value", "small values indicate label structure exceeds random-label nulls"),
            "stability": _score(None, "not evaluated", "the lightweight public example does not run embedding stability checks"),
            "intrinsic_ceiling": _score(None, "not evaluated", "the lightweight public example does not estimate a two-dimensional ceiling"),
        },
        "decision": {"status": status, "rationale": rationale},
        "normalized_fields": {
            "dataset": str(claim.get("dataset", "synthetic example")),
            "claim_family": claim_family,
            "claim_text": claim_statement,
            "reference_representation": str(claim.get("source_space", "source feature space")),
            "map_representation": str(claim.get("map_space", "two-dimensional map")),
            "source_witness_set": f"source same-label {k}-nearest-neighbor purity",
            "map_decoded_witness_set": f"map same-label {k}-nearest-neighbor purity",
            "source_support": round(source_support, 6),
            "map_support": round(map_support, 6),
            "local_recall_loss": round(max(source_support - map_support, 0.0), 6),
            "label_null_p": round(label_null_p, 6) if not math.isnan(label_null_p) else None,
            "label_null_q": None,
            "visual_claim_triggered": map_support >= 0.75,
            "unsupported_screen_flag": status == "unsupported",
            "claim_decision_status": status,
            "decision_reason": rationale,
            "scope_note": "lightweight label-neighborhood audit; not a full embedding benchmark",
        },
        "limitations": [
            "This public implementation covers label-structured cluster or separation claims only.",
            "It does not run UMAP, t-SNE, PaCMAP, PHATE, scVelo or AnnData workflows.",
        ],
    }
