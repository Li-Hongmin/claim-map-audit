# claim-map-audit

`claim-map-audit` is a small public software surface for claim-level audit
certificates for two-dimensional biological maps.

It lets readers validate certificate JSON files, summarize certificate
decisions and run seconds-scale synthetic examples that generate reproducible
claim-level certificates and small code-generated SVG map previews.

## Install

From this subproject:

```bash
uv sync
```

For an editable local run:

```bash
uv run claim-map-audit --help
```

## Quickstart

Generate a visually convincing but source-unsupported cluster example:

```bash
uv run claim-map-audit example null-cluster --output out/null-cluster
```

Validate the generated certificate:

```bash
uv run claim-map-audit validate out/null-cluster/certificate.json
```

Summarize one or more certificates:

```bash
uv run claim-map-audit summarize out/null-cluster/certificate.json
```

The example directory also contains `map.svg`, a simple code-generated preview
of the example map coordinates.

## Python API

```python
from pathlib import Path

from claim_map_audit.certificates import load_certificate, validate_certificate
from claim_map_audit.examples import build_example_inputs
from claim_map_audit.audit import certify_label_knn

source, map_coordinates, labels, claim = build_example_inputs("supported-cluster")
certificate = certify_label_knn(source, map_coordinates, labels, claim, k=5)

errors = validate_certificate(certificate)
assert errors == []

loaded = load_certificate(Path("examples/null_cluster/certificate.json"))
```

## Certificate Fields

The public certificate schema is stored in
`schema/semantic_fidelity_certificate.schema.json`. The main fields are:

- `claim_family` and `claim_statement`: the named visual claim being audited.
- `representations`: the source representation and the two-dimensional map.
- `witnesses`: the source-space and map-space checks used for the claim.
- `scores`: source support, map support, null calibration and other reporting
  slots.
- `decision`: one of `supported`, `unsupported`, `qualified`, `uncertain` or
  `not_triggered`.
- `limitations`: scope notes that prevent over-reading the certificate.

## Scope

This package is intentionally narrow. Version `0.1.0` supports only
label-structured cluster or separation claims through a same-label k-nearest
neighbor witness in source and map space. It does not run UMAP, t-SNE, PaCMAP,
PHATE, scVelo, AnnData workflows, spatial-omics pipelines or graphical review
interfaces. The bundled SVG previews are static example artifacts generated
from the provided coordinates, not manuscript figures.

The package is the reusable method surface. Full paper reproduction artifacts,
large biological data, internal review material and journal submission records
belong in separate review or archive packages.

## Citation

Formal DOI-bearing citation metadata will be added after the manuscript or
software archive has a citable DOI or equivalent archival record.

## License

This repository is released under the MIT License.
