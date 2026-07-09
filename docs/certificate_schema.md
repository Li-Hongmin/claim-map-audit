# Certificate Schema

The schema file is:

```text
schema/semantic_fidelity_certificate.schema.json
```

The current public contract is schema version `0.1.0`.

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
`qualified` or `uncertain`.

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
