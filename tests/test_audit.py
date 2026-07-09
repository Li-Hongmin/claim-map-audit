import pytest


def test_null_cluster_example_is_not_supported():
    from claim_map_audit.examples import build_example_inputs
    from claim_map_audit.audit import certify_label_knn

    source, map_coordinates, labels, claim = build_example_inputs("null-cluster")

    certificate = certify_label_knn(
        source,
        map_coordinates,
        labels,
        claim,
        k=5,
        n_permutations=49,
        random_seed=7,
    )

    assert certificate["decision"]["status"] in {"unsupported", "uncertain"}
    assert certificate["decision"]["status"] != "supported"


def test_supported_cluster_example_is_supported():
    from claim_map_audit.examples import build_example_inputs
    from claim_map_audit.audit import certify_label_knn

    source, map_coordinates, labels, claim = build_example_inputs("supported-cluster")

    certificate = certify_label_knn(
        source,
        map_coordinates,
        labels,
        claim,
        k=5,
        n_permutations=49,
        random_seed=7,
    )

    assert certificate["decision"]["status"] == "supported"
    assert certificate["scores"]["source_support"]["value"] >= 0.9
    assert certificate["scores"]["map_support"]["value"] >= 0.9


def test_dimension_mismatch_fails():
    from claim_map_audit.audit import certify_label_knn

    with pytest.raises(ValueError, match="source and map row counts differ"):
        certify_label_knn(
            [[0.0, 0.0], [1.0, 1.0]],
            [[0.0, 0.0]],
            ["A", "B"],
            {"claim_family": "cluster", "claim_statement": "A and B form clusters"},
            k=1,
        )
