# Mini-Exa

Build three research products behind one public API over a persistent index of papers, project pages and revisions. Start with **Search & Contents** so users can find a paper and inspect the exact evidence behind each result.

## Product workflows

| Service | What the user gets | How we measure it |
| --- | --- | --- |
| 1. [Search](https://exa.ai/docs/search/quickstart) & [Contents](https://exa.ai/docs/contents/quickstart) | Search by natural language for ranked, deduplicated sources with URLs, dates and excerpts. Use a URL for the latest indexed copy or a version ID to reopen specific text, highlights, tables and figures. | Recall@10, p95 latency, extraction accuracy and stale response rate |
| 2. [Answer](https://exa.ai/docs/reference/answer) & [Agent](https://exa.ai/docs/agent/quickstart) | Choose a quick answer from one search pass or a background investigation that follows leads and checks sources within a tool budget. Both modes cite evidence and flag unsupported claims. | Answer accuracy, citation support, task success and cost per successful run |
| 3. [Websets](https://exa.ai/docs/websets/quickstart) | Criteria and requested columns produce a saved, verified list. For example, track retrieval papers with public code, datasets and reported scores. Later, add [monitors](https://exa.ai/docs/monitors/quickstart) to surface new matches. | Verified matches, field accuracy and duplicate rate |

## System design

| Folder | Owns | Caller |
| --- | --- | --- |
| [mini-exa-web](mini-exa-web/) | Search, evidence views, run progress and saved sets | Browser user |
| [search-api](search-api/) | Public HTTP contracts, retrieval, answers and application workers | Web client |
| [corpus-api](corpus-api/) | Discovery, quality, deduplication, refresh and index builds | Private workflow scheduler |
| [models-api](models-api/) | Batched embeddings and optional neural reranking | Search and corpus backends |
| [ml-infra](ml-infra/) | Training, evaluation and promotion of compatible models and indexes | Offline pipeline |
| [infra](infra/) | Managed PostgreSQL with pgvector, S3 and workflow definitions | Service owners and operators |

**Read path.** The browser calls only search-api. Metadata and keyword searches use SQL alone. Semantic search embeds a query, retrieves a compressed shortlist and rescores it with full vectors. Citations keep the version and location of each source.

**Write path.** A scheduler submits corpus jobs. Workers fetch and evaluate pages, encode accepted chunks and publish complete versions. Search reads the published index. A missing result never triggers a crawl.

**Model changes.** Resolve one [release](ml-infra/) per request or job. The release binds model IDs to a compatible index. Switch the release pointer to roll forward or back.

Start with the [retrieval baseline](search-api/01-retrieval/), then compare it with the [Exa-inspired storage and query plan](infra/postgres/indexes/). The seven numbered briefs describe reproducible experiments. All contracts here are proposals. Nothing is deployed.
