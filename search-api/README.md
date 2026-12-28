# search-api

**Implemented now** — [Single-table retrieval](RETRIEVAL.md) covers BM25, embedding search, hybrid search and current document lookup. The contracts below describe the longer-term design.

The only public backend owns validation, authorization, [retrieval](01-retrieval/), [multimodal evidence](07-multimodal/), answer generation and durable application jobs.

## Public HTTP contract

| Request | Minimum input | Successful response |
| --- | --- | --- |
| `POST /search` | `query`, or `mode=metadata` with nonempty `filters` | `hits[]` with `title`, `url`, `published_at`, `excerpt`, `version_id`, `chunk_id` and `location` |
| `POST /contents` | Exactly one of `version_id` or `url` | `version_id`, `title`, `url`, `text` and `evidence[]` with chunk IDs, locations and authorized media links |
| `POST /answer` | `question` | `answer` and `citations[]`, or `insufficient_evidence` |
| `POST /agent/runs` | `objective` | 202 with `run_id` |
| `GET /agent/runs/{run_id}` | Path ID | `status` and, on success, `report` and `citations[]` |
| `POST /websets` | `criteria`, `columns` | 202 with `webset_id` |
| `GET /websets/{webset_id}` | Path ID | `status` and `rows[]` with verified values and their citations |

## Retrieval

`mode` defaults to `hybrid`. `metadata` returns newest matching records. `keyword` uses PostgreSQL text search. Both skip model calls. `semantic` uses [embeddings](../models-api/) and the [two-stage vector index](../infra/postgres/indexes/). `hybrid` fuses keyword and semantic ranks. The release controls optional neural reranking. `limit` defaults to 10.

Apply optional `filters` for domain, language, publication dates and modality. Use the optional `as_of` timestamp to select versions visible at a historical time. Each citation carries `version_id`, `chunk_id` and `location`. A version lookup reads that exact published copy. A URL lookup reads the latest published copy. Missing content returns 404 without fetching. Invalid inputs return 400. The release ID and internal index parameters stay server-side.

## Application workers

Pin the active release at request or job start. A quick answer uses one retrieval pass and a configured generator within search-api. An agent iterates over search and contents within a tool budget. A Webset verifies matching rows against cited evidence. Unsupported claims stay out of results.

Persist the owner, inputs and queued job before returning 202. Only the owner can read the result. [Workers](../infra/workflows/) save progress and reuse the same ID on retries. Search has no path to submit corpus jobs.
