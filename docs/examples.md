# Examples

The package includes two deterministic synthetic examples.

## `null-cluster`

This example creates a two-island map from alternating labels even though the
source coordinates do not support label-neighborhood structure. It is designed
to demonstrate why appearance alone is not evidence.

Run:

```bash
uv run claim-map-audit example null-cluster --output out/null-cluster
```

Expected decision: `unsupported` or `uncertain`, never `supported`.

## `supported-cluster`

This example creates two source-supported label clusters and a map that
preserves that structure.

Run:

```bash
uv run claim-map-audit example supported-cluster --output out/supported-cluster
```

Expected decision: `supported`.

## Output Files

Each example writes:

- `source.csv`
- `map.csv`
- `labels.csv`
- `claim.json`
- `certificate.json`
- `summary.json`
- `expected_summary.json`
- `map.svg`

The examples are intentionally small and deterministic so reviewers can run
them in seconds. The SVG file is generated directly from `map.csv` coordinates
by package code and is included only as a lightweight preview.
