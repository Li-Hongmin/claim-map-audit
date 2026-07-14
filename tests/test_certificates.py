import json
from pathlib import Path


def test_validate_existing_example_certificate():
    from claim_map_audit.certificates import load_certificate, validate_certificate

    certificate = load_certificate(Path("examples/null_cluster/certificate.json"))

    assert validate_certificate(certificate) == []


def test_invalid_decision_status_is_rejected(tmp_path):
    from claim_map_audit.certificates import load_certificate, validate_certificate, write_certificate

    certificate = load_certificate(Path("examples/null_cluster/certificate.json"))
    certificate["decision"]["status"] = "visually_plausible"
    out = tmp_path / "invalid.json"

    write_certificate(certificate, out)
    loaded = json.loads(out.read_text(encoding="utf-8"))

    assert any("visually_plausible" in error for error in validate_certificate(loaded))


def test_schema_validation_rejects_extra_top_level_field():
    from claim_map_audit.certificates import load_certificate, validate_certificate

    certificate = load_certificate(Path("examples/null_cluster/certificate.json"))
    certificate["unexpected"] = "not allowed"

    errors = validate_certificate(certificate)

    assert any("Additional properties are not allowed" in error for error in errors)


def test_schema_validation_rejects_missing_nested_required_field():
    from claim_map_audit.certificates import load_certificate, validate_certificate

    certificate = load_certificate(Path("examples/null_cluster/certificate.json"))
    del certificate["data"]["n_observations"]

    errors = validate_certificate(certificate)

    assert any("certificate.data" in error and "n_observations" in error for error in errors)


def test_schema_validation_rejects_invalid_created_utc_format():
    from claim_map_audit.certificates import load_certificate, validate_certificate

    certificate = load_certificate(Path("examples/null_cluster/certificate.json"))
    certificate["created_utc"] = "not-a-date"

    errors = validate_certificate(certificate)

    assert any("certificate.created_utc" in error and "date-time" in error for error in errors)


def test_generic_calibration_record_is_validated():
    from claim_map_audit.certificates import load_certificate, validate_certificate

    certificate = load_certificate(Path("examples/null_cluster/certificate.json"))
    certificate["calibration"] = [{
        "witness": "dpt_continuity",
        "method": "within_stage_permutation",
        "n_resamples": 1000,
        "source_observed": 0.98,
        "map_observed": 0.97,
        "source_p": 0.001,
        "map_p": 0.001,
        "null_mean": {"source": 0.90, "map": 0.89},
        "null_interval_95": {"source": [0.88, 0.92], "map": [0.87, 0.91]},
    }]
    assert validate_certificate(certificate) == []
    certificate["calibration"][0]["n_resamples"] = 0
    assert any("n_resamples" in error for error in validate_certificate(certificate))


def test_decision_summary_counts_certificates():
    from claim_map_audit.certificates import load_certificate
    from claim_map_audit.summary import summarize_certificates

    certificate = load_certificate(Path("examples/null_cluster/certificate.json"))

    summary = summarize_certificates([certificate])

    assert summary["total_certificates"] == 1
    assert summary["decision_counts"][certificate["decision"]["status"]] == 1
    assert summary["schema_versions"] == ["0.2.0"]


def test_validator_rejects_semantically_inconsistent_generated_certificate():
    from claim_map_audit.audit import certify_label_knn
    from claim_map_audit.certificates import validate_certificate
    from claim_map_audit.examples import build_example_inputs

    source, map_coordinates, labels, claim = build_example_inputs("supported-cluster")
    certificate = certify_label_knn(
        source, map_coordinates, labels, claim, k=5, n_permutations=19, random_seed=7
    )
    certificate["normalized_fields"]["visual_claim_triggered"] = False
    certificate["normalized_fields"]["local_recall_loss"] = 0.5
    certificate["specification"]["rule"]["k"] = 999

    errors = validate_certificate(certificate)
    assert any("visual_claim_triggered" in error for error in errors)
    assert any("local_recall_loss" in error for error in errors)
    assert any("canonical rule hash" in error for error in errors)
