import json
import subprocess
import sys


def run_cli(*args):
    return subprocess.run(
        [sys.executable, "-m", "claim_map_audit.cli", *args],
        text=True,
        capture_output=True,
        check=False,
    )


def test_cli_example_and_validate(tmp_path):
    output = tmp_path / "null-cluster"

    example = run_cli("example", "null-cluster", "--output", str(output))

    assert example.returncode == 0, example.stderr
    assert (output / "certificate.json").exists()
    assert (output / "summary.json").exists()

    validate = run_cli("validate", str(output / "certificate.json"))

    assert validate.returncode == 0, validate.stderr
    assert "Validated 1 certificate file(s)." in validate.stdout


def test_cli_validate_rejects_malformed_certificate(tmp_path):
    malformed = tmp_path / "malformed.json"
    malformed.write_text(json.dumps({"decision": {"status": "supported"}}), encoding="utf-8")

    result = run_cli("validate", str(malformed))

    assert result.returncode == 2
    assert "schema_version" in result.stderr
    assert "required property" in result.stderr


def test_cli_summarize_reports_decision_counts(tmp_path):
    output = tmp_path / "supported-cluster"
    run_cli("example", "supported-cluster", "--output", str(output))

    result = run_cli("summarize", str(output / "certificate.json"))

    assert result.returncode == 0, result.stderr
    summary = json.loads(result.stdout)
    assert summary["total_certificates"] == 1
    assert summary["decision_counts"]["supported"] == 1
