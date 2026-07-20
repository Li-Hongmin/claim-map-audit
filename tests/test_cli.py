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


def test_cli_verifies_bundled_paper_snapshot():
    result = run_cli("verify-paper-snapshot")

    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    assert payload["pass"] is True
    assert payload["files_verified"] == 19
    assert payload["certificates_validated"] == 7
    assert payload["headline_results"]["heldout_agreement"] == "142/150"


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


def test_cli_audits_external_csv_inputs(tmp_path):
    source = tmp_path / "source.csv"
    map_coordinates = tmp_path / "map.csv"
    labels = tmp_path / "labels.csv"
    claim = tmp_path / "claim.json"
    output = tmp_path / "certificate.json"

    source.write_text(
        "feature_a,feature_b\n"
        "0.0,0.0\n0.1,0.0\n0.0,0.1\n0.1,0.1\n"
        "5.0,5.0\n5.1,5.0\n5.0,5.1\n5.1,5.1\n",
        encoding="utf-8",
    )
    map_coordinates.write_text(
        "x,y\n"
        "0.0,0.0\n0.1,0.0\n0.0,0.1\n0.1,0.1\n"
        "4.0,4.0\n4.1,4.0\n4.0,4.1\n4.1,4.1\n",
        encoding="utf-8",
    )
    labels.write_text(
        "sample,label\ns1,A\ns2,A\ns3,A\ns4,A\ns5,B\ns6,B\ns7,B\ns8,B\n",
        encoding="utf-8",
    )
    claim.write_text(
        json.dumps(
            {
                "project": "external-input smoke test",
                "claim_family": "cluster",
                "claim_statement": "The map separates the two supplied labels.",
                "dataset": "test CSV",
            }
        ),
        encoding="utf-8",
    )

    result = run_cli(
        "audit-label-knn",
        "--source",
        str(source),
        "--source-header",
        "--map",
        str(map_coordinates),
        "--map-header",
        "--labels",
        str(labels),
        "--labels-header",
        "--labels-column",
        "label",
        "--claim",
        str(claim),
        "--output",
        str(output),
        "--k",
        "2",
        "--permutations",
        "19",
        "--seed",
        "7",
    )

    assert result.returncode == 0, result.stderr
    certificate = json.loads(output.read_text(encoding="utf-8"))
    assert certificate["project"] == "external-input smoke test"
    assert certificate["decision"]["status"] == "supported"
    assert certificate["data"]["n_observations"] == 8
    assert certificate["reproducibility"]["base_seed"] == 7


def test_cli_rejects_external_inputs_with_mismatched_rows(tmp_path):
    source = tmp_path / "source.csv"
    map_coordinates = tmp_path / "map.csv"
    labels = tmp_path / "labels.csv"
    claim = tmp_path / "claim.json"
    source.write_text("0,0\n1,1\n2,2\n3,3\n", encoding="utf-8")
    map_coordinates.write_text("0,0\n1,1\n2,2\n3,3\n", encoding="utf-8")
    labels.write_text("A\nA\nB\n", encoding="utf-8")
    claim.write_text(
        json.dumps({"claim_family": "cluster", "claim_statement": "A bounded test claim."}),
        encoding="utf-8",
    )

    result = run_cli(
        "audit-label-knn",
        "--source",
        str(source),
        "--map",
        str(map_coordinates),
        "--labels",
        str(labels),
        "--claim",
        str(claim),
        "--output",
        str(tmp_path / "certificate.json"),
        "--k",
        "1",
    )

    assert result.returncode == 2
    assert "labels length does not match source rows" in result.stderr


def test_cli_rejects_non_two_dimensional_map(tmp_path):
    source = tmp_path / "source.csv"
    map_coordinates = tmp_path / "map.csv"
    labels = tmp_path / "labels.csv"
    claim = tmp_path / "claim.json"
    source.write_text("0,0\n1,1\n2,2\n", encoding="utf-8")
    map_coordinates.write_text("0,0,0\n1,1,1\n2,2,2\n", encoding="utf-8")
    labels.write_text("A\nA\nB\n", encoding="utf-8")
    claim.write_text(
        json.dumps({"claim_family": "cluster", "claim_statement": "A bounded test claim."}),
        encoding="utf-8",
    )

    result = run_cli(
        "audit-label-knn",
        "--source",
        str(source),
        "--map",
        str(map_coordinates),
        "--labels",
        str(labels),
        "--claim",
        str(claim),
        "--output",
        str(tmp_path / "certificate.json"),
        "--k",
        "1",
    )

    assert result.returncode == 2
    assert "exactly two coordinate columns" in result.stderr
