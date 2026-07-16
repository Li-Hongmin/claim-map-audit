"""Lightweight claim-level audit engine for label-structured map claims."""

from __future__ import annotations

import hashlib
import json
import math
import random
from collections.abc import Mapping, Sequence
from datetime import datetime, timezone
from typing import Any


SUPPORTED_CLAIM_FAMILIES = {"cluster", "gap_separation"}
SUPPORTED_SOURCE_DISTANCES = {"euclidean", "jaccard"}

# This rule is deliberately narrow and versioned.  It is a standalone
# single-certificate rule, not the broader multi-witness rule used by every
# experiment in the accompanying paper.
LABEL_KNN_RULE = {
    "rule_id": "label-knn-single-claim-v1",
    "permutation_alpha": 0.10,
    "minimum_enrichment_gap": 0.10,
    "maximum_supported_local_recall_loss": 0.35,
    "multiplicity_scope": "single_claim_no_bh_adjustment",
    "trigger": "map_p <= alpha or map_purity - label_null_purity >= minimum_enrichment_gap",
}


def _as_numeric_matrix(values: Sequence[Sequence[float]], name: str) -> list[list[float]]:
    matrix: list[list[float]] = []
    for row_index, row in enumerate(values):
        try:
            numeric_row = [float(value) for value in row]
        except (TypeError, ValueError) as exc:
            raise ValueError(f"{name} contains non-numeric values at row {row_index}") from exc
        if not numeric_row:
            raise ValueError(f"{name} contains an empty row at row {row_index}")
        if any(not math.isfinite(value) for value in numeric_row):
            raise ValueError(f"{name} contains non-finite values at row {row_index}")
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
    if len(map_matrix[0]) != 2:
        raise ValueError("map must contain exactly two coordinate columns")
    if len(set(label_values)) < 2:
        raise ValueError("labels must contain at least two distinct values")
    if any(not label for label in label_values):
        raise ValueError("labels must not contain empty values")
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


def _jaccard_distance(a: Sequence[float], b: Sequence[float]) -> float:
    intersection = 0
    union = 0
    for left, right in zip(a, b):
        if left not in (0.0, 1.0) or right not in (0.0, 1.0):
            raise ValueError("jaccard source distance requires binary 0/1 features")
        left_on = left == 1.0
        right_on = right == 1.0
        intersection += int(left_on and right_on)
        union += int(left_on or right_on)
    return 0.0 if union == 0 else 1.0 - intersection / union


def _distance(a: Sequence[float], b: Sequence[float], metric: str) -> float:
    if metric == "euclidean":
        return _squared_distance(a, b)
    if metric == "jaccard":
        return _jaccard_distance(a, b)
    raise ValueError(f"unsupported source distance '{metric}'")


def _knn_indices(
    matrix: Sequence[Sequence[float]],
    index: int,
    k: int,
    *,
    metric: str = "euclidean",
) -> list[int]:
    distances = [
        (_distance(matrix[index], point, metric), point_index)
        for point_index, point in enumerate(matrix)
        if point_index != index
    ]
    distances.sort(key=lambda item: (item[0], item[1]))
    return [point_index for _, point_index in distances[:k]]


def _knn_index_matrix(
    matrix: Sequence[Sequence[float]],
    k: int,
    *,
    metric: str = "euclidean",
) -> list[list[int]]:
    return [_knn_indices(matrix, index, k, metric=metric) for index in range(len(matrix))]


def _same_label_knn_purity_from_indices(
    neighbor_indices: Sequence[Sequence[int]],
    labels: Sequence[str],
) -> float:
    same = 0
    total = sum(len(row) for row in neighbor_indices)
    for index, label in enumerate(labels):
        same += sum(1 for neighbor in neighbor_indices[index] if labels[neighbor] == label)
    return same / total


def _knn_recall(
    source_indices: Sequence[Sequence[int]],
    map_indices: Sequence[Sequence[int]],
) -> float:
    recall_sum = 0.0
    for source_row, map_row in zip(source_indices, map_indices):
        recall_sum += len(set(source_row).intersection(map_row)) / max(len(source_row), 1)
    return recall_sum / len(source_indices)


def _empirical_right_tail_p(observed: float, values: Sequence[float]) -> float:
    return (1 + sum(value >= observed for value in values)) / (len(values) + 1)


def _percentile(values: Sequence[float], probability: float) -> float:
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    position = probability * (len(ordered) - 1)
    lower = math.floor(position)
    upper = math.ceil(position)
    if lower == upper:
        return ordered[lower]
    fraction = position - lower
    return ordered[lower] * (1.0 - fraction) + ordered[upper] * fraction


def _null_summary(values: Sequence[float]) -> dict[str, Any]:
    return {
        "mean": sum(values) / len(values),
        "interval_95": [_percentile(values, 0.025), _percentile(values, 0.975)],
    }


def _matched_permutation_null(
    source_indices: Sequence[Sequence[int]],
    map_indices: Sequence[Sequence[int]],
    labels: Sequence[str],
    source_observed: float,
    map_observed: float,
    n_permutations: int,
    random_seed: int,
) -> dict[str, Any]:
    rng = random.Random(random_seed)
    source_values: list[float] = []
    map_values: list[float] = []
    gap_values: list[float] = []
    for _ in range(n_permutations):
        shuffled = list(labels)
        rng.shuffle(shuffled)
        source_value = _same_label_knn_purity_from_indices(source_indices, shuffled)
        map_value = _same_label_knn_purity_from_indices(map_indices, shuffled)
        source_values.append(source_value)
        map_values.append(map_value)
        gap_values.append(map_value - source_value)
    observed_gap = map_observed - source_observed
    return {
        "source_p": _empirical_right_tail_p(source_observed, source_values),
        "map_p": _empirical_right_tail_p(map_observed, map_values),
        "gap_p": _empirical_right_tail_p(observed_gap, gap_values),
        "source_null": _null_summary(source_values),
        "map_null": _null_summary(map_values),
        "gap_null": _null_summary(gap_values),
    }


def _label_null_purity(labels: Sequence[str]) -> float:
    counts: dict[str, int] = {}
    for label in labels:
        counts[label] = counts.get(label, 0) + 1
    total = len(labels)
    return sum((count / total) ** 2 for count in counts.values())


def _score(value: float | None, metric: str, interpretation: str) -> dict[str, Any]:
    rounded = None if value is None else round(value, 6)
    return {"value": rounded, "metric": metric, "interpretation": interpretation}


def _decision(
    source_support: float,
    map_support: float,
    local_recall_loss: float,
    label_null: float,
    calibration: Mapping[str, Any],
) -> tuple[str, str, bool]:
    alpha = float(LABEL_KNN_RULE["permutation_alpha"])
    minimum_gap = float(LABEL_KNN_RULE["minimum_enrichment_gap"])
    supported_local_loss = float(LABEL_KNN_RULE["maximum_supported_local_recall_loss"])
    enrichment_gap = map_support - source_support
    map_enrichment = map_support - label_null
    source_p = float(calibration["source_p"])
    map_p = float(calibration["map_p"])
    gap_p = float(calibration["gap_p"])
    triggered = map_p <= alpha or map_enrichment >= minimum_gap

    if not triggered:
        return (
            "not_triggered",
            "The map does not trigger the prespecified label-structure claim rule.",
            False,
        )
    if map_p <= alpha and source_p > alpha and enrichment_gap >= minimum_gap:
        return (
            "unsupported",
            "Matched permutations support map-space label structure but not source-space label structure, with a prespecified positive support gap.",
            True,
        )
    if map_p <= alpha and gap_p <= alpha and enrichment_gap >= minimum_gap:
        return (
            "unsupported",
            "Matched permutations support a prespecified positive map-minus-source label-support gap.",
            True,
        )
    if (
        source_p <= alpha
        and map_p <= alpha
        and (gap_p > alpha or abs(enrichment_gap) <= minimum_gap)
        and local_recall_loss <= supported_local_loss
    ):
        return (
            "supported",
            "Source and map label structure pass the single-claim permutation rule without a decisive positive support gap, and local recall loss is within the prespecified bound.",
            True,
        )
    return (
        "uncertain",
        "The triggered claim does not satisfy the prespecified supported or unsupported rule.",
        True,
    )


def _canonical_hash(value: Any) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def certify_label_knn(
    source: Sequence[Sequence[float]],
    map_coordinates: Sequence[Sequence[float]],
    labels: Sequence[str],
    claim: Mapping[str, Any],
    *,
    k: int = 15,
    n_permutations: int = 199,
    random_seed: int = 0,
    source_distance: str = "euclidean",
) -> dict[str, Any]:
    if n_permutations < 1:
        raise ValueError("n_permutations must be at least 1")
    source_matrix, map_matrix, label_values, claim_family, claim_statement = _validate_inputs(
        source, map_coordinates, labels, claim, k
    )

    if source_distance not in SUPPORTED_SOURCE_DISTANCES:
        choices = ", ".join(sorted(SUPPORTED_SOURCE_DISTANCES))
        raise ValueError(f"source_distance must be one of: {choices}")
    source_neighbors = _knn_index_matrix(source_matrix, k, metric=source_distance)
    map_neighbors = _knn_index_matrix(map_matrix, k)
    source_support = _same_label_knn_purity_from_indices(source_neighbors, label_values)
    map_support = _same_label_knn_purity_from_indices(map_neighbors, label_values)
    recall = _knn_recall(source_neighbors, map_neighbors)
    local_recall_loss = 1.0 - recall
    label_null = _label_null_purity(label_values)
    calibration = _matched_permutation_null(
        source_neighbors,
        map_neighbors,
        label_values,
        source_support,
        map_support,
        n_permutations,
        random_seed,
    )
    status, rationale, triggered = _decision(
        source_support, map_support, local_recall_loss, label_null, calibration
    )
    now = str(
        claim.get(
            "created_utc",
            datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        )
    )
    specification = {
        **LABEL_KNN_RULE,
        "claim_family": claim_family,
        "k": k,
        "source_representation": str(claim.get("source_space", "source feature space")),
        "source_distance": source_distance,
        "map_representation": str(claim.get("map_space", "two-dimensional map")),
        "source_witness": f"same-label {k}-nearest-neighbor purity in source space ({source_distance} distance)",
        "map_witness": f"same-label {k}-nearest-neighbor purity in map space",
    }
    specification_id = f"sha256:{_canonical_hash(specification)}"
    input_hashes = {
        "source_sha256": _canonical_hash(source_matrix),
        "map_sha256": _canonical_hash(map_matrix),
        "labels_sha256": _canonical_hash(label_values),
    }
    certificate_content = {
        "specification_id": specification_id,
        "claim_statement": claim_statement,
        "input_hashes": input_hashes,
        "random_seed": random_seed,
        "n_permutations": n_permutations,
    }
    certificate_id = f"claim-map-audit-{_canonical_hash(certificate_content)[:20]}"

    source_null = calibration["source_null"]
    map_null = calibration["map_null"]
    gap_null = calibration["gap_null"]
    return {
        "schema_version": "0.2.0",
        "certificate_id": certificate_id,
        "created_utc": now,
        "project": str(claim.get("project", "claim-map-audit")),
        "claim_family": claim_family,
        "claim_statement": claim_statement,
        "visual_cue": str(claim.get("visual_cue", "label-structured two-dimensional map pattern")),
        "specification": {
            "specification_id": specification_id,
            "predeclared": bool(claim.get("predeclared", False)),
            "rule": specification,
            "input_hashes": input_hashes,
        },
        "data": {
            "source": str(claim.get("source", "provided source.csv")),
            "n_observations": len(source_matrix),
            "n_features": len(source_matrix[0]),
            "labels": {
                "name": str(claim.get("label_name", "label")),
                "definition": str(claim.get("label_definition", "categorical labels supplied with the input")),
            },
        },
        "representations": {
            "source_space": {
                "name": str(claim.get("source_space", "source feature space")),
                "distance": "Jaccard/Tanimoto" if source_distance == "jaccard" else "Euclidean",
            },
            "map_space": {
                "name": str(claim.get("map_space", "two-dimensional map")),
                "generator": str(claim.get("map_generator", "provided coordinates")),
                "distance": "Euclidean",
            },
        },
        "reproducibility": {
            "seed_manifest": str(claim.get("seed_manifest", "embedded in certificate")),
            "base_seed": random_seed,
            "rng_policy": {"permutation_test": "Python random.Random with fixed seed"},
            "random_variables": {"n_permutations": n_permutations},
            "deterministic_variables": {"k": k, "tie_breaking": "smallest row index"},
        },
        "witnesses": {
            "source_witness": specification["source_witness"],
            "map_witness": specification["map_witness"],
            "support_rule": "single-claim matched-permutation rule plus exact source-to-map kNN recall",
        },
        "scores": {
            "source_support": _score(source_support, "source same-label kNN purity", "higher values indicate source-space support"),
            "map_support": _score(map_support, "map same-label kNN purity", "higher values indicate map-space visual support"),
            "precision": _score(None, "not evaluated", "claim-level precision is not inferred from label purity"),
            "recall": _score(recall, "exact source-to-map kNN recall", "fraction of source-space neighbors recovered in the map"),
            "null_calibration": _score(calibration["map_p"], "single-claim matched label-permutation p-value", "no BH adjustment is applied to a standalone certificate"),
            "stability": _score(None, "not evaluated", "the lightweight audit does not run embedding stability checks"),
            "intrinsic_ceiling": _score(None, "not evaluated", "the lightweight audit does not estimate a two-dimensional ceiling"),
        },
        "calibration": [
            {
                "witness": "same-label kNN purity and map-minus-source purity gap",
                "method": "matched_label_permutation_single_claim",
                "n_resamples": n_permutations,
                "source_observed": round(source_support, 6),
                "map_observed": round(map_support, 6),
                "source_p": round(calibration["source_p"], 6),
                "map_p": round(calibration["map_p"], 6),
                "null_mean": {
                    "source": round(source_null["mean"], 6),
                    "map": round(map_null["mean"], 6),
                    "map_minus_source": round(gap_null["mean"], 6),
                    "map_minus_source_p": round(calibration["gap_p"], 6),
                },
                "null_interval_95": {
                    "source": [round(value, 6) for value in source_null["interval_95"]],
                    "map": [round(value, 6) for value in map_null["interval_95"]],
                    "map_minus_source": [round(value, 6) for value in gap_null["interval_95"]],
                },
                "source_null_mean": round(source_null["mean"], 6),
                "map_null_mean": round(map_null["mean"], 6),
                "source_null_interval_95": [round(value, 6) for value in source_null["interval_95"]],
                "map_null_interval_95": [round(value, 6) for value in map_null["interval_95"]],
                "seed": random_seed,
                "interpretation": "The same shuffled labels are evaluated on fixed source and map neighborhoods; p-values are scoped to this one claim.",
            }
        ],
        "decision": {
            "status": status,
            "rationale": rationale,
            "visual_claim_triggered": triggered,
            "rule_id": LABEL_KNN_RULE["rule_id"],
            "multiplicity_scope": LABEL_KNN_RULE["multiplicity_scope"],
        },
        "normalized_fields": {
            "dataset": str(claim.get("dataset", "synthetic example")),
            "claim_family": claim_family,
            "claim_text": claim_statement,
            "reference_representation": str(claim.get("source_space", "source feature space")),
            "map_representation": str(claim.get("map_space", "two-dimensional map")),
            "source_witness_set": specification["source_witness"],
            "map_decoded_witness_set": specification["map_witness"],
            "source_support": round(source_support, 6),
            "map_support": round(map_support, 6),
            "local_recall_loss": round(local_recall_loss, 6),
            "label_null_p": round(calibration["map_p"], 6),
            "label_null_q": None,
            "visual_claim_triggered": triggered,
            "unsupported_screen_flag": status == "unsupported",
            "claim_decision_status": status,
            "decision_reason": rationale,
            "scope_note": "label-neighborhood audit for one prespecified claim; p-values are not a multi-certificate false-discovery guarantee",
        },
        "limitations": [
            "This public implementation covers label-structured cluster or separation claims only.",
            "It does not run UMAP, t-SNE, PaCMAP, PHATE, scVelo or AnnData workflows.",
            "A standalone certificate uses unadjusted matched-permutation p-values; callers auditing a family of claims must define and apply their own multiplicity correction.",
            "The specification hash records the selected representation, witnesses and rule but does not prove that they were chosen before inspecting the map unless predeclared is true.",
        ]
        + [str(item) for item in claim.get("limitations", [])],
    }
