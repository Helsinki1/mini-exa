# Object storage

Use private, deployed S3 storage for large immutable payloads. [PostgreSQL](../postgres/schemas/) stores their IDs, versioned URIs, sizes and checksums.

| Logical prefix | Writer | Contents and allowed readers |
| --- | --- | --- |
| `sources/{version_id}/` | Corpus | Original HTML or PDF and extraction artifacts for corpus processing |
| `evidence/{version_id}/{chunk_id}/` | Corpus | Published images, crops and tables for authorized search reads and embedding jobs |
| `snapshots/{snapshot_id}/` | Corpus | Version manifests for reindexing and reproducible evaluation |
| `datasets/{dataset_id}/` | ML | Frozen examples, splits and provenance for offline jobs |
| `models/{model_id}/` | ML | Weights, tokenizer, preprocessing and digest for approved inference or candidate evaluation |
| `evaluations/{evaluation_id}/` | ML | Per-query rankings, regression cases and reports |

Write, checksum and verify objects before publishing their database references. Serve media through short-lived links after access checks. Model inputs use internal asset IDs. Retain artifacts referenced by citations, active jobs, reproducibility records or rollback releases. Clean up unreferenced failed uploads separately.
