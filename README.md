# Mini-Exa

## 01 · How Mini-Exa fits together

```mermaid
flowchart TB
    web["mini-exa-web"] -->|Search requests| search["search-api"]
    scheduler["Workflow scheduler"] -->|Fetch budget| crawler["crawler-api"]
    crawler -->|Pages and links| queue[("Page queue")]
    queue -->|Review discoveries| corpus["corpus-api"]
    corpus -->|Approved URLs and scores| crawler
    search -->|Read| release["search-prod · active release"]
    corpus -->|Publish versions| index[("Published index")]
    ml["ml-infra"] -->|Promote or roll back| release
    release -->|Model IDs| models["models-api"]
    release -->|Index ID| index

    classDef publicApi fill:#edf3ff,stroke:#204eb8,color:#143271
    classDef privateApi fill:#e1f5ee,stroke:#08775e,color:#064d3e
    classDef training fill:#f2ecfc,stroke:#7045a0,color:#502e79
    class web,search publicApi
    class scheduler,crawler,queue,corpus privateApi
    class ml,release,models training
```

The [crawler worker](crawler-api/) runs locally. Its frontier and page queue live in memory. The scheduler, corpus decisions and release workflow shown here describe the planned integration.

![Public search-api endpoints for Search and Contents, Answer and Agent, and Websets](mini-exa-web/public/images/02-search-api.png)

## 03 · How links enter the frontier

```mermaid
sequenceDiagram
    participant S as Scheduler
    participant C as crawler-api
    participant Q as Page queue
    participant P as corpus-api
    P->>C: POST /internal/frontier · approved seed and score
    S->>C: POST /internal/crawl · fetch budget
    loop Within budget and capacity
        C->>C: Pop top URL and check fetch rules
        C->>C: Fetch HTML, extract text and links
        C->>Q: Stage one page or failure record
    end
    C-->>S: Attempts and stop reason
    P->>C: POST /internal/pages/pop
    C->>Q: Remove oldest result
    Q-->>C: Page and candidate links
    C-->>P: Result or 204 if empty
    loop For each link or redirect
        P->>P: Deduplicate, check eligibility and score
        opt Approved
            P->>C: POST /internal/frontier · URL and score
        end
    end
```

A proceedings page can supply valuable links even if its own text never enters the search index. The [local walkthrough](crawler-api/#run-locally) lets you play both the scheduler and corpus-api.

![PostgreSQL and pgvector retrieval from metadata filters and keyword matching to IVF candidates, full-vector scoring and reranking](mini-exa-web/public/images/04-indexing-and-retrieval.png)

![Private embedding and reranking endpoints and the workflow for releasing compatible models and indexes](mini-exa-web/public/images/05-model-releases.png)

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
| [crawler-api](crawler-api/) | Scored frontier, HTML fetches, link extraction and page queue | Scheduler and corpus-api |
| [corpus-api](corpus-api/) | URL eligibility, deduplication and priority scores, plus downstream corpus jobs | Private workflow scheduler |
| [models-api](models-api/) | Batched embeddings and optional neural reranking | Search and corpus backends |
| [ml-infra](ml-infra/) | Training, evaluation and promotion of compatible models and indexes | Offline pipeline |
| [infra](infra/) | Managed PostgreSQL with pgvector, S3 and workflow definitions | Service owners and operators |

**Read path.** The browser calls only search-api. Metadata and keyword searches use SQL alone. Semantic search embeds a query, retrieves a compressed shortlist and rescores it with full vectors. Citations keep the version and location of each source.

**Write path.** The scheduler gives crawler-api a budget. Corpus-api reviews discovered URLs before they can return to the frontier. Separate corpus jobs evaluate documents, encode accepted chunks and publish complete versions. Search reads the published index. A missing result never triggers a crawl.

**Model changes.** Resolve one [release](ml-infra/) per request or job. The release binds model IDs to a compatible index. Switch the release pointer to roll forward or back.

Start with the [retrieval baseline](search-api/01-retrieval/), then compare it with the [Exa-inspired storage and query plan](infra/postgres/indexes/). The seven numbered briefs describe reproducible experiments. The service READMEs distinguish local implementations from planned features.
