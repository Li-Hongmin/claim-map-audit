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


def test_decision_summary_counts_certificates():
    from claim_map_audit.certificates import load_certificate
    from claim_map_audit.summary import summarize_certificates

    certificate = load_certificate(Path("examples/null_cluster/certificate.json"))

    summary = summarize_certificates([certificate])

    assert summary["total_certificates"] == 1
    assert summary["decision_counts"][certificate["decision"]["status"]] == 1
    assert summary["schema_versions"] == ["0.1.0"]
