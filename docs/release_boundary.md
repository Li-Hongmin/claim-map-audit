# Release Boundary

This directory is intended to become a standalone public software repository.
It is not the full research workspace and not the full paper-reproduction
archive.

## Included

- Public README and documentation.
- Python package under `src/claim_map_audit/`.
- Certificate schema under `schema/`.
- Small deterministic synthetic examples.
- Tests that run without network access and without large biological data.

## Excluded

- Manuscript source files and manuscript PDFs.
- Journal tracking-system records, enquiry packets and internal editorial
  simulations.
- Full paper-reproduction outputs and large generated staging archives.
- AnnData, loom, HDF5, RDS, MTX, FASTQ, BAM, CRAM or similar large biological
  data files.
- Legacy project archives and prior exploratory tracks.
- Local absolute paths, private submission links, manuscript tracking keys and
  other operator-only material.

## Release Blockers

The local public package is implemented and can be published as a standalone
software repository. Remaining submission-facing release decisions are:

- public GitHub destination,
- whether to release before full manuscript submission or keep the repository
  private for reviewer access first.

The standalone software package uses the MIT License. The full manuscript
evidence archive still needs its own code, generated-data and derived-data
rights review before upload.
