import json


def test_example_writes_certificate_and_summary(tmp_path):
    from claim_map_audit.examples import run_example
    from claim_map_audit.certificates import load_certificate, validate_certificate

    output = tmp_path / "null-cluster"

    run_example("null-cluster", output)

    certificate_path = output / "certificate.json"
    summary_path = output / "summary.json"
    svg_path = output / "map.svg"
    assert certificate_path.exists()
    assert summary_path.exists()
    assert svg_path.exists()
    assert validate_certificate(load_certificate(certificate_path)) == []

    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    assert summary["total_certificates"] == 1
    assert "<svg" in svg_path.read_text(encoding="utf-8")


def test_unknown_example_fails(tmp_path):
    from claim_map_audit.examples import run_example
    import pytest

    with pytest.raises(ValueError, match="unsupported example"):
        run_example("trajectory", tmp_path / "trajectory")
