"""Verification for the compact paper-results snapshot bundled with the package."""

from __future__ import annotations

import csv
import hashlib
import json
import math
from importlib.resources import files
from pathlib import Path
from typing import Any

from .certificates import validate_certificate


def _root(override: Path | None = None):
    return override if override is not None else files("claim_map_audit").joinpath("data", "paper_results_snapshot")


def _read_json(root, name: str) -> dict[str, Any]:
    return json.loads(root.joinpath(name).read_text(encoding="utf-8"))


def _digest(resource) -> str:
    digest = hashlib.sha256()
    with resource.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _assert_equal(errors: list[str], name: str, observed: Any, expected: Any) -> None:
    if observed != expected:
        errors.append(f"{name}: expected {expected!r}, observed {observed!r}")


def _assert_close(errors: list[str], name: str, observed: float, expected: float, tolerance: float = 1e-9) -> None:
    if not math.isclose(float(observed), float(expected), abs_tol=tolerance, rel_tol=tolerance):
        errors.append(f"{name}: expected {expected}, observed {observed}")


def verify_paper_snapshot(snapshot_dir: Path | None = None) -> dict[str, Any]:
    root = _root(snapshot_dir)
    errors: list[str] = []
    try:
        manifest = _read_json(root, "manifest.json")
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        return {"pass": False, "errors": [f"could not load snapshot manifest: {exc}"]}

    for entry in manifest.get("files", []):
        resource = root.joinpath(entry["path"])
        try:
            observed_digest = _digest(resource)
            observed_size = len(resource.read_bytes())
        except OSError as exc:
            errors.append(f"{entry['path']}: {exc}")
            continue
        _assert_equal(errors, f"{entry['path']} sha256", observed_digest, entry["sha256"])
        _assert_equal(errors, f"{entry['path']} bytes", observed_size, entry["bytes"])

    null = _read_json(root, "controlled/null_cloud_summary.json")["diagnostics"]
    _assert_equal(errors, "null-cloud n", null["n_points"], 480)
    _assert_close(errors, "null-cloud source purity", null["source_knn_purity"], 0.25458333333333333)
    _assert_close(errors, "null-cloud map purity", null["map_knn_purity"], 1.0)

    gradient = _read_json(root, "controlled/continuous_gradient_summary.json")["diagnostics"]
    _assert_close(errors, "gradient source purity", gradient["source_same_band_purity"], 0.9092013888888888)
    _assert_close(errors, "gradient map purity", gradient["map_same_band_purity"], 1.0)
    _assert_close(errors, "gradient source crossing", gradient["source_boundary_crossing"], 0.2748842592592592)
    _assert_close(errors, "gradient map crossing", gradient["map_boundary_crossing"], 0.0)

    simplex = _read_json(root, "theory/simplex_hub_summary.json")["metrics"]
    _assert_equal(errors, "simplex recovered relations", simplex["recovered_semantic_edges"], 7)
    _assert_equal(errors, "simplex total relations", simplex["total_semantic_edges"], 19)
    _assert_close(errors, "simplex upper bound", simplex["theorem_upper_bound"], 7 / 19)
    _assert_close(errors, "simplex realized fidelity", simplex["realized_fidelity"], 7 / 19)

    heldout = _read_json(root, "heldout/label_knn_summary.json")
    _assert_equal(errors, "held-out records", heldout["overall"]["n"], 150)
    _assert_equal(errors, "held-out exact agreements", heldout["overall"]["correct"], 142)
    _assert_equal(errors, "held-out uncertain", heldout["overall"]["uncertain"], 8)
    with root.joinpath("heldout/label_knn_records.csv").open("r", encoding="utf-8", newline="") as handle:
        _assert_equal(errors, "held-out CSV rows", sum(1 for _ in csv.DictReader(handle)), 150)

    ablation = _read_json(root, "heldout/module_removal_summary.json")["variants"]
    map_only = next(row for row in ablation if row["variant"] == "map_label_evidence_only")
    _assert_equal(errors, "map-only false supported", map_only["false_support"], 58)

    molecular = _read_json(root, "molecular/molecular_scaffold_summary.json")
    _assert_equal(errors, "molecular status", molecular["primary_decision"]["status"], "uncertain")
    primary_seed = molecular["seed_runs"][0]
    _assert_close(errors, "molecular source purity", primary_seed["source_purity"], 0.885849, 1e-6)
    _assert_close(errors, "molecular map purity", primary_seed["map_purity"], 0.892689, 1e-6)
    _assert_close(errors, "molecular locality loss", primary_seed["local_recall_loss"], 0.35684, 1e-6)
    _assert_close(
        errors,
        "molecular loss/recall identity",
        primary_seed["local_recall_loss"],
        1.0 - primary_seed["source_map_knn_recall"],
        1e-6,
    )

    biology = _read_json(root, "single_cell/pancreas_kang_pilot_summary.json")["metrics"]
    pancreas = next(row for row in biology if row["dataset"] == "scvelo_pancreas")
    _assert_equal(errors, "pancreas decision", pancreas["decision_status"], "qualified")
    kang = _read_json(root, "single_cell/kang_claim_specificity_summary.json")
    _assert_equal(errors, "Kang case status", kang["status"], "real_claim_specific_unsupported_case")
    pbmc = _read_json(root, "single_cell/pbmc3k_positive_control_summary.json")
    _assert_equal(errors, "PBMC3k case status", pbmc["status"], "real_supported_positive_control")

    certificate_names = [
        "heldout/certificates/source_preserving_seed_20264017.json",
        "heldout/certificates/label_constructed_seed_20265001.json",
        "heldout/certificates/no_cue_seed_20266001.json",
        "molecular/molecular_scaffold_certificate.json",
        "single_cell/pancreas_certificate.json",
        "single_cell/kang_celltype_certificate.json",
        "single_cell/pbmc3k_certificate.json",
    ]
    for name in certificate_names:
        certificate_errors = validate_certificate(_read_json(root, name))
        errors.extend(f"{name}: {error}" for error in certificate_errors)

    return {
        "pass": not errors,
        "snapshot_version": manifest.get("snapshot_version"),
        "files_verified": len(manifest.get("files", [])),
        "certificates_validated": len(certificate_names),
        "headline_results": {
            "controlled_cases": 2,
            "simplex_recovery": "7/19",
            "heldout_agreement": "142/150",
            "heldout_uncertain": 8,
            "map_only_false_supported": 58,
            "molecular_status": "uncertain",
            "single_cell_statuses": ["qualified", "unsupported", "supported"],
        },
        "errors": errors,
    }
