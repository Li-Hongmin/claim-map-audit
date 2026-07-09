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

    assert "invalid decision status 'visually_plausible'" in validate_certificate(loaded)


def test_decision_summary_counts_certificates():
    from claim_map_audit.certificates import load_certificate
    from claim_map_audit.summary import summarize_certificates

    certificate = load_certificate(Path("examples/null_cluster/certificate.json"))

    summary = summarize_certificates([certificate])

    assert summary["total_certificates"] == 1
    assert summary["decision_counts"][certificate["decision"]["status"]] == 1
    assert summary["schema_versions"] == ["0.1.0"]
