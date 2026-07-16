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
    assert certificate["scores"]["recall"]["metric"] == "exact source-to-map kNN recall"
    assert certificate["normalized_fields"]["local_recall_loss"] == pytest.approx(
        1.0 - certificate["scores"]["recall"]["value"]
    )


def test_matched_permutation_calibrates_source_map_and_gap():
    from claim_map_audit.examples import build_example_inputs
    from claim_map_audit.audit import certify_label_knn

    source, map_coordinates, labels, claim = build_example_inputs("null-cluster")
    certificate = certify_label_knn(
        source, map_coordinates, labels, claim, k=5, n_permutations=49, random_seed=7
    )

    calibration = certificate["calibration"][0]
    assert calibration["method"] == "matched_label_permutation_single_claim"
    assert 0.0 <= calibration["source_p"] <= 1.0
    assert 0.0 <= calibration["map_p"] <= 1.0
    assert 0.0 <= calibration["null_mean"]["map_minus_source_p"] <= 1.0
    assert certificate["normalized_fields"]["label_null_q"] is None
    assert certificate["decision"]["multiplicity_scope"] == "single_claim_no_bh_adjustment"


def test_certificate_and_specification_ids_are_content_addressed():
    from claim_map_audit.examples import build_example_inputs
    from claim_map_audit.audit import certify_label_knn

    source, map_coordinates, labels, claim = build_example_inputs("supported-cluster")
    first = certify_label_knn(source, map_coordinates, labels, claim, k=5, n_permutations=19, random_seed=7)
    changed_map = [row[:] for row in map_coordinates]
    changed_map[0][0] += 0.01
    second = certify_label_knn(source, changed_map, labels, claim, k=5, n_permutations=19, random_seed=7)
    changed_rule = certify_label_knn(source, map_coordinates, labels, claim, k=4, n_permutations=19, random_seed=7)

    assert first["certificate_id"] != second["certificate_id"]
    assert first["specification"]["specification_id"] == second["specification"]["specification_id"]
    assert first["specification"]["specification_id"] != changed_rule["specification"]["specification_id"]


def test_decision_and_trigger_are_semantically_consistent():
    from claim_map_audit.examples import build_example_inputs
    from claim_map_audit.audit import certify_label_knn

    for name in ("null-cluster", "supported-cluster"):
        source, map_coordinates, labels, claim = build_example_inputs(name)
        certificate = certify_label_knn(
            source, map_coordinates, labels, claim, k=5, n_permutations=49, random_seed=7
        )
        status = certificate["decision"]["status"]
        triggered = certificate["normalized_fields"]["visual_claim_triggered"]
        assert triggered == (status != "not_triggered")
        assert certificate["normalized_fields"]["claim_decision_status"] == status
        assert certificate["normalized_fields"]["unsupported_screen_flag"] == (status == "unsupported")


def test_non_finite_input_fails():
    from claim_map_audit.audit import certify_label_knn

    with pytest.raises(ValueError, match="non-finite"):
        certify_label_knn(
            [[0.0, 0.0], [1.0, float("nan")], [2.0, 2.0]],
            [[0.0, 0.0], [1.0, 1.0], [2.0, 2.0]],
            ["A", "A", "B"],
            {"claim_family": "cluster", "claim_statement": "A bounded claim."},
            k=1,
        )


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


def test_jaccard_source_distance_is_recorded_and_content_addressed():
    from claim_map_audit.audit import certify_label_knn

    source = [
        [1, 1, 0, 0, 0, 0],
        [1, 1, 1, 0, 0, 0],
        [1, 0, 1, 0, 0, 0],
        [1, 1, 0, 1, 0, 0],
        [0, 0, 0, 1, 1, 0],
        [0, 0, 0, 1, 1, 1],
        [0, 0, 0, 1, 0, 1],
        [0, 0, 1, 1, 1, 0],
    ]
    map_coordinates = [
        [0.0, 0.0], [0.2, 0.0], [0.0, 0.2], [0.2, 0.2],
        [4.0, 4.0], [4.2, 4.0], [4.0, 4.2], [4.2, 4.2],
    ]
    labels = ["A"] * 4 + ["B"] * 4
    claim = {"claim_family": "cluster", "claim_statement": "Two binary-feature groups form map clusters."}

    jaccard = certify_label_knn(
        source,
        map_coordinates,
        labels,
        claim,
        k=2,
        n_permutations=19,
        random_seed=7,
        source_distance="jaccard",
    )
    euclidean = certify_label_knn(
        source,
        map_coordinates,
        labels,
        claim,
        k=2,
        n_permutations=19,
        random_seed=7,
    )

    assert jaccard["representations"]["source_space"]["distance"] == "Jaccard/Tanimoto"
    assert "jaccard distance" in jaccard["witnesses"]["source_witness"]
    assert jaccard["specification"]["specification_id"] != euclidean["specification"]["specification_id"]


def test_jaccard_source_distance_rejects_nonbinary_features():
    from claim_map_audit.audit import certify_label_knn

    with pytest.raises(ValueError, match="requires binary 0/1 features"):
        certify_label_knn(
            [[0.0, 0.2], [1.0, 0.0], [0.0, 1.0]],
            [[0.0, 0.0], [1.0, 0.0], [0.0, 1.0]],
            ["A", "A", "B"],
            {"claim_family": "cluster", "claim_statement": "A bounded claim."},
            k=1,
            source_distance="jaccard",
        )
