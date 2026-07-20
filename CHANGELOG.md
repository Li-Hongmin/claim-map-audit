# Changelog

## 0.4.0 - 2026-07-20

- Bundle a compact, redistributable snapshot of derived paper results without
  third-party raw data or journal records.
- Add `verify-paper-snapshot` to check file hashes, 150 held-out rows, headline
  numerical identities and seven schema-valid certificates in seconds.
- Document three reproducibility tiers: frozen-result verification, public
  implementation reruns and full paper-workflow recomputation.

## 0.3.0 - 2026-07-16

- Add an explicit `--source-distance jaccard` option for binary molecular or
  other set-valued feature representations while retaining Euclidean distance
  as the default.
- Bind the selected source distance into the certificate specification hash,
  witness description and representation metadata.
- Keep the locked `label-knn-single-claim-v1` decision thresholds unchanged;
  the new distance option does not broaden the held-out validation claim.

## 0.2.0 - 2026-07-14

- Upgrade the public certificate contract to schema version `0.2.0`.
- Add `audit-label-knn` for arbitrary numeric source/map CSV files, labels and
  claim metadata.
- Require exactly two map-coordinate columns and validate malformed or
  mismatched external inputs with actionable CLI errors.
- Cache map-neighborhood indices during permutation tests, reducing the
  1,000-permutation Wine smoke test to a subsecond run.
- Generalize package-facing wording from biological maps to scientific maps.
- Add optional generic witness-level calibration records with source and map empirical values, null summaries and intervals.
- Retain legacy normalized `label_null_p` and `label_null_q` fields for benchmark compatibility.
- Add calibration validation tests and update all bundled examples and summaries.
- Exclude local virtual environments and build outputs from source
  distributions.
- Replace raw purity cutoffs with a versioned matched-permutation decision
  rule covering source support, map support and their enrichment gap.
- Define recall as exact source-to-map kNN overlap and local recall loss as
  `1 - recall`; leave claim-level precision unevaluated.
- Add content-addressed specification and input hashes, explicit predeclaration
  and multiplicity scope, finite-input checks and semantic-consistency tests.

## 0.1.1 - 2026-07-09

- Add explicit `created_utc` date-time validation for certificate JSON files.
- Clarify that the public package is released and is separate from the full
  manuscript evidence archive.
- Ignore transient pytest and uv scratch outputs.

## 0.1.0 - 2026-07-09

- Add certificate schema validation.
- Add decision summaries across certificate JSON files.
- Add lightweight label-neighborhood audit engine for cluster and separation
  claims.
- Add deterministic `null-cluster` and `supported-cluster` examples.
- Add code-generated SVG previews for example map coordinates.
- Add CLI commands: `validate`, `summarize` and `example`.
