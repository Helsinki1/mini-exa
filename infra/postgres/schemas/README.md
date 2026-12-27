# Logical tables and ownership

These are minimum fields for the intended SQL contracts. IDs are stable across retries. Each group names the writer. Readers use scoped views.

## Corpus workers

| Table | Essential fields | Purpose |
| --- | --- | --- |
| `domains`, `documents` | `domain_id`, host, `document_id`, canonical URL, `work_id` | Filter by host and group mirrors or related revisions |
| `url_aliases`, `links` | Alias URL → document, source version → target URL | Resolve mirrors and preserve crawl provenance |
| `crawl_state` | URL, validators, last fetch, last change, next visit, status | Schedule work and distinguish an unchanged response from a removal |
| `document_versions` | `version_id`, `document_id`, title, language, publication and fetch dates, digest, raw and parsed URIs | Identify a specific source revision |
| `corpus_profiles` | Profile ID, approved quality model ID, extraction rules and cutoffs | Reproduce worker decisions across retries |
| `quality_decisions` | `version_id`, model ID, score, decision, reason | Audit routing and evaluate rejected sources |
| `chunks` | `chunk_id`, `version_id`, modality, text, `tsvector`, location, optional asset URI | Cite a passage, page region, table or figure |
| `snapshots` | `snapshot_id`, manifest URI, watermark | Reproduce a fixed set of versions |
| `index_builds` | `index_id`, `profile_id`, `snapshot_id`, state, applied watermark | Track coverage and isolate candidate builds |
| `publications` | `index_id`, `document_id`, `version_id`, visible from, visible until | Select current or historical evidence, with no overlapping intervals per document and index |
| `embedding_codes` | `index_id`, `chunk_id`, binary prefix | Compact approximate search for eligible profiles |
| `embedding_vectors` | `index_id`, `chunk_id`, full float vector | Exact scoring of shortlisted chunks |

Both embedding tables use the pair `(index_id, chunk_id)` as their key. Published chunks must have complete artifacts for their profile. A citation can resolve a previously published version after its visibility interval closes. Private drafts stay inaccessible.

## ML pipeline

| Table | Essential fields |
| --- | --- |
| `datasets`, `models` | Dataset ID, snapshot ID, model ID, recipe ID, artifact URIs and checksums |
| `index_profiles` | Profile ID, document model ID, chunking and preprocessing revisions, dimension, supported prefix, quantizer and IVF settings |
| `candidates` | Candidate ID, query model ID, index ID, optional reranker ID, search settings |
| `evaluations` | Evaluation ID, candidate ID, suite ID, snapshot ID, metrics, gate decision |
| `releases`, `release_aliases` | Release ID, approved evaluation ID, alias → active release ID, previous release ID |

## Search and workflow workers

| Table | Essential fields |
| --- | --- |
| `jobs` | Job ID, queue, owner, idempotency key, input reference, pinned release or profile where applicable, state, attempts, lease expiry, result or error |
| `agent_runs` | Run ID, owner, job ID, objective, budget, report and citations |
| `websets`, `webset_rows` | Set ID, owner, job ID, criteria, columns, row key, verified values and citations |

Scope each queue to its producer and workers. Keep each citation’s version ID, chunk ID and location alongside the result. Never use a mutable URL alone as evidence.
