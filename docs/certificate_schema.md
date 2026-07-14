# Certificate Schema

The schema file is:

```text
schema/semantic_fidelity_certificate.schema.json
```

The current public contract is schema version `0.2.0`. It adds optional generic witness-level calibration records while retaining the legacy normalized `label_null_p` and `label_null_q` fields.

## Required Top-Level Fields

- `schema_version`
- `certificate_id`
- `created_utc`
- `project`
- `claim_family`
- `claim_statement`
- `data`
- `representations`
- `witnesses`
- `scores`
- `decision`
- `limitations`

## Decision Status

The allowed decision labels are:

- `supported`
- `unsupported`
- `qualified`
- `uncertain`
- `not_triggered`

The lightweight public engine currently emits `supported`, `unsupported`,
`uncertain` or `not_triggered`. It does not emit `qualified` under the narrow
label-kNN rule, although the shared schema retains that status for broader
certificate implementations.

## Specification and calibration

Generated version 0.2.0 certificates include a content-addressed
`specification` block. Its SHA-256 identifier covers the selected claim family,
reference and map representations, witnesses, k, trigger and decision
thresholds. Input-array hashes are reported separately. The `predeclared`
boolean is explicit because a content hash records the specification but does
not prove that it was chosen before inspecting the map.

The label-kNN engine applies each shuffled label vector to both fixed neighbor
graphs and reports empirical right-tail p-values for source purity, map purity
and the map-minus-source purity gap. Standalone certificates have a
single-claim multiplicity scope and leave `label_null_q` null.

## Validation

Validate one certificate:

```bash
uv run claim-map-audit validate examples/null_cluster/certificate.json
```

Validate multiple certificates:

```bash
uv run claim-map-audit validate examples/null_cluster/certificate.json examples/supported_cluster/certificate.json
```

The CLI exits with status `2` for malformed JSON, missing required fields,
invalid claim families and invalid decision labels.
