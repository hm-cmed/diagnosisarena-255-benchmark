# Release history

## v1.0.1 (6 December 2026)

First packaged GitHub release. Normalize text-file line endings before calculating
file hashes so verification succeeds after a Git checkout or archive download.
Scientific data, scoring values and analysis results are unchanged.

## v1.0.0 (6 December 2026)

Initial repository tag. Superseded by v1.0.1 because its manifest hashes were
calculated before Git normalized line endings. Use v1.0.1 for reproducibility.
