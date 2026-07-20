# claim-map-audit

`claim-map-audit` is a small public software surface for claim-level audit
certificates for two-dimensional scientific maps.

It lets readers validate certificate JSON files, summarize certificate
decisions and run seconds-scale synthetic examples that generate reproducible
claim-level certificates and small code-generated SVG map previews.

It also bundles a compact snapshot of the paper's derived intermediate results.
Readers can verify its file hashes, headline values and example certificates
without downloading third-party data or recomputing every embedding.

## Install

From this subproject:

```bash
uv sync
```

For an editable local run:

```bash
uv run claim-map-audit --help
```

Verify the bundled paper-results snapshot in seconds:

```bash
uv run claim-map-audit verify-paper-snapshot
```

The command checks 19 derived JSON/CSV artifacts, all 150 held-out records and
seven certificates. See [reproducibility tiers](docs/reproducibility_tiers.md)
for the boundary between this frozen-result check, public implementation reruns
and the full paper-workflow archive.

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

Audit externally supplied source features, two-dimensional coordinates and
labels:

```bash
uv run claim-map-audit audit-label-knn \
  --source source.csv --source-header \
  --map map.csv --map-header \
  --labels labels.csv --labels-header --labels-column label \
  --claim claim.json \
  --output certificate.json \
  --k 15 --permutations 199 --seed 0
```

`source.csv` and `map.csv` must contain numeric rows in the same observation
order; the map must have two columns. `labels.csv` may be a one-column file
without a header or a headed file selected with `--labels-column`. The claim
JSON must contain `claim_family` (`cluster` or `gap_separation`) and a non-empty
`claim_statement`; optional fields such as `project`, `dataset`, `source_space`
and `map_generator` are copied into the certificate.

Binary source matrices can use Jaccard/Tanimoto neighbourhoods by adding
`--source-distance jaccard`. The option changes the source-neighbour witness
and is recorded in the specification hash; it does not by itself establish a
domain-specific validation claim.

The engine fixes source and map neighborhoods, applies the same shuffled labels
to both spaces, and reports source, map and map-minus-source empirical
permutation results. A standalone certificate uses single-claim p-values; it
does not silently report Benjamini--Hochberg q-values for a family that was
never supplied.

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
- `specification`: a content-addressed record of the selected reference,
  witness, k and decision rule, plus hashes of the supplied arrays.
- `limitations`: scope notes that prevent over-reading the certificate.

## Scope

This package is intentionally narrow. Version `0.3.0` supports arbitrary
CSV inputs but only label-structured cluster or separation claims through a
same-label k-nearest-neighbor witness in source and map space. Euclidean
source distance remains the default; binary inputs may instead use the
explicit Jaccard/Tanimoto branch. It does not run UMAP, t-SNE, PaCMAP,
PHATE, scVelo, AnnData workflows, spatial-omics pipelines or graphical review
interfaces. The bundled SVG previews are static example artifacts generated
from the provided coordinates, not manuscript figures.

For this label-neighborhood implementation, `recall` is exact source-to-map
kNN overlap and `local_recall_loss` is exactly `1 - recall`. Claim-level
precision is left unevaluated rather than being replaced by label purity. The
`predeclared` flag records whether the caller declares that the specification
was fixed before inspecting the map; the hash alone records choices but cannot
prove when they were made.

The package is the reusable method surface. It includes only a compact derived
paper-results snapshot for fast verification. Full paper reproduction outputs,
large biological data, internal review material and journal submission records
belong in separate review or archive packages.

## Citation

Formal DOI-bearing citation metadata will be added after the manuscript or
software archive has a citable DOI or equivalent archival record.

## License

This repository is released under the MIT License.
