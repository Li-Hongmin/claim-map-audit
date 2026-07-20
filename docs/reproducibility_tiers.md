# Reproducibility tiers

The software and paper use three deliberately different verification levels.
They answer different questions and should not be presented as interchangeable.

## Tier 0: verify frozen results in seconds

```bash
uv run claim-map-audit verify-paper-snapshot
```

The package includes compact, derived JSON/CSV records for the controlled
examples, simplex-hub construction, all 150 held-out outcomes, post-hoc module
removal, the molecular boundary case and the three single-cell case roles. The
command checks SHA-256 hashes, row counts, headline identities and seven
certificate files against the public schema.

This tier verifies that reported intermediate records are present, internally
consistent and unchanged. It does not independently recompute embeddings or
third-party biological preprocessing.

## Tier 1: rerun the reusable implementation in minutes

```bash
uv sync
uv run pytest
uv run claim-map-audit example null-cluster --output out/null-cluster
uv run claim-map-audit example supported-cluster --output out/supported-cluster
```

This tier runs the public tests and deterministic synthetic examples. Users can
also run `audit-label-knn` on their own numeric source/map matrices and labels.
It tests the released label-neighbourhood implementation, not the paper's
ordered-continuity or geometric-theorem research workflows.

## Tier 2: reproduce the paper workflows

The full reviewer archive contains the locked environment, source manifests,
analysis scripts, generated figure data and end-to-end reproduction entry
point. It may require substantial CPU time, memory, network downloads and
third-party data whose redistribution is restricted. The archive authenticates
distributed files with SHA-256 and records checksum-verified download routes for
excluded inputs.

Tier 2 is the route for recomputation. Tier 0 is the route for quickly checking
what the frozen computation produced. Publishing both avoids forcing readers to
repeat an expensive run merely to inspect intermediate evidence.
