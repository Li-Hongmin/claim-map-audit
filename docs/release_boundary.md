# Release Boundary

This directory is the local source for the standalone public software
repository `https://github.com/Li-Hongmin/claim-map-audit`. The manuscript-facing
source and exact public software release are versioned as `v0.3.0`. This is not
the full research workspace and not the full paper-reproduction archive.

## Included

- Public README and documentation.
- Python package under `src/claim_map_audit/`.
- Certificate schema under `schema/`.
- Small deterministic synthetic examples.
- A compact derived paper-results snapshot with per-file SHA-256 hashes and a
  seconds-scale verifier; no third-party raw data are included.
- Tests that run without network access and without large biological data.

## Excluded

- Manuscript source files and manuscript PDFs.
- Journal tracking-system records, enquiry packets and internal editorial
  simulations.
- Full paper-reproduction outputs and large generated staging archives. The
  compact snapshot is an explicit derived-record exception, not a full archive.
- AnnData, loom, HDF5, RDS, MTX, FASTQ, BAM, CRAM or similar large biological
  data files.
- Legacy project archives and prior exploratory tracks.
- Local absolute paths, private submission links, manuscript tracking keys and
  other operator-only material.

## Remaining Submission-Facing Decisions

Remaining submission-facing release decisions are:

- reviewer-accessible full evidence archive route;
- DOI or reserved archive route;
- derived-data rights for the full manuscript evidence package.

The standalone software package uses the MIT License. The full manuscript
evidence archive still needs its own code, generated-data and derived-data
rights review before upload.
