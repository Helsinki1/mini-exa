# ml-infra

Own datasets, [post-training](06-post-training/), evaluation and release decisions. Offline jobs exchange immutable IDs. Store large artifacts in [S3](../infra/object-storage/) and lineage, configuration and metrics in [PostgreSQL](../infra/postgres/schemas/).

| Job | Minimum input | Output |
| --- | --- | --- |
| `train` | `dataset_id`, `recipe_id` | `model_id` with weights, preprocessing and artifact digest |
| `evaluate` | `candidate_id`, `suite_id` | `evaluation_id` with metrics against the incumbent on the same frozen snapshot |
| `promote` | `evaluation_id` | Approved `release_id` and previous release for rollback |

## Learning new capabilities without losing old ones

- **Continual learning.** Compare training on new examples alone with mixing in earlier training examples (replay). Use the same starting checkpoint and training budget. Measure gains on the new skill and retention on each established skill using held-out examples.
- **Behavioral regressions.** Compare each candidate with the current model on the same examples. Count previously correct predictions that become incorrect separately from fixes. Before training, set a maximum regression rate per skill and identify critical cases. Block promotion if a limit is exceeded or a critical case regresses.

## What can change independently?

| Change | Before promotion |
| --- | --- |
| Reranker or query encoder | Test against the existing document index. Reuse it only if the query and document spaces remain compatible. |
| Document encoder, chunking or document preprocessing | Have the scheduler request a new [corpus build](../corpus-api/). Re-encode affected chunks. |
| Prefix size, quantizer or IVF settings | Rebuild the affected index from stored full vectors when the encoder is unchanged. Query-time probe counts can be tuned without a rebuild. |
| Page-quality classifier | Test on held-out domains and measure lost usable pages. Pin the approved artifact in a corpus job profile. |

## Retrieval release

A candidate binds a query model, an index with its document profile, optional reranker and search settings. Compare labeled Recall@10 by query group, approximate recall against exhaustive search, p95 latency and index bytes per chunk. Fix acceptance thresholds before evaluation.

Promote only the evaluated bundle. Verify coverage, catch up writes and warm the required models in [models-api](../models-api/). Atomically update `search-prod` to the new release ID. Preserve the previous bundle and keep it current during the rollback window. Revert the pointer if regressions appear. In-flight jobs finish on their pinned release.
