# models-api

Serve versioned models privately. Only search-api and corpus workers call this service. Reserve capacity for online queries when embedding large document batches. Load immutable artifacts from [object storage](../infra/object-storage/), check their digests and batch inputs by model and role.

| Request | Callers | Required input | Successful response |
| --- | --- | --- | --- |
| `POST /embed` | Search and corpus | `model_id`, `role` (query or document), `inputs[]` | `model_id`, `dimensions`, ordered `vectors[]` |
| `POST /rerank` | Search | `model_id`, `query`, `documents[]` with `chunk_id` and `text` | `model_id` and `scores[]` keyed by `chunk_id` |

Each embedding input contains text or an authorized internal asset ID supported by that model. Apply the model’s role-specific preprocessing. Return one full-length normalized float vector per input for the single-vector index. The [index builder](../infra/postgres/indexes/) owns compression. Reranking scores an already retrieved shortlist. SQL handles exact vector rescoring independently.

Callers pass immutable model IDs from a pinned release or authorized candidate build. Reject invalid shapes, unsupported modalities or incompatible roles with 400. Return 503 for unavailable weights. Never silently substitute another model.

Track latency, batch size, memory and failures by model ID. Keep models for active and draining releases loaded. [ml-infra](../ml-infra/) owns training and promotion. Page-quality decisions stay in the [corpus worker](../corpus-api/).
