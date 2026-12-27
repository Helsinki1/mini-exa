# Mini-Exa

Build one research API with three services over a persistent index of papers, project pages and revisions. Start with **Search & Contents** so users can find a paper and inspect the exact evidence behind each result.

## Services in build order

| Service | What the user gets | How we measure it |
| --- | --- | --- |
| 1. [Search](https://exa.ai/docs/search/quickstart) & [Contents](https://exa.ai/docs/contents/quickstart) | Search by natural language for ranked, deduplicated sources with URLs, dates and excerpts. Supply a URL or result ID to read a specific version’s text, highlights, tables and figures. | Recall@10, p95 latency, extraction accuracy and stale response rate |
| 2. [Answer](https://exa.ai/docs/reference/answer) & [Agent](https://exa.ai/docs/agent/quickstart) | Choose a quick answer from one search pass or a background investigation that follows leads and checks sources within a tool budget. Both modes cite evidence and flag unsupported claims. | Answer accuracy, citation support, task success and cost per successful run |
| 3. [Websets](https://exa.ai/docs/websets/quickstart) | Criteria and requested columns produce a saved, verified list. For example, track retrieval papers with public code, datasets and reported scores. Add [monitors](https://exa.ai/docs/monitors/quickstart) to surface new matches. | Verified matches, field accuracy and duplicate rate |

## How the projects fit together

[Crawling](../02-crawling/) discovers sources. [Quality](../03-quality/) extracts usable content, [deduplication](../04-deduplication/) groups copies and [freshness](../05-freshness/) tracks revisions. [Retrieval](../01-retrieval/) ranks the resulting index. [Post-training](../06-post-training/) supplies evaluated model updates. [Multimodal retrieval](../07-multimodal/) links results to precise visual evidence.

Use managed PostgreSQL with pgvector for metadata, embeddings, job state and saved sets. Store raw files, parsed artifacts and model checkpoints in S3. Pass document and version IDs between services so a citation still opens the same evidence after a refresh.
