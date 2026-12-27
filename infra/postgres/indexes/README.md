# Indexing and retrieval

Reproduce the [LitSearch BM25 and E5 baselines](../../../search-api/01-retrieval/) before testing this serving plan. Compare each shortcut with exhaustive full-vector search on the same eligible chunks.

## Build the index

1. Use B-tree indexes for canonical URL, domain, language, dates, modality and lookup IDs. Build a [GIN text index](https://www.postgresql.org/docs/current/textsearch-indexes.html) over stored chunk terms. PostgreSQL text ranking and the published BM25 baseline are separate measurements.
2. Save normalized, full-dimensional chunk vectors. Only use a truncated prefix with a model trained and evaluated for Matryoshka representations. Start with 256 supported dimensions. Convert each sign to one bit. The raw code is 32 bytes before row and index overhead.
3. Isolate each generation by `index_id`. Build a [pgvector IVFFlat index](https://github.com/pgvector/pgvector#ivfflat) over `bit(256)` with `bit_hamming_ops` after loading representative data. SQL partitions isolate generations. IVF lists group similar codes within one generation.
4. Keep full floats separate from the compact candidate table. Join them by index and chunk only for exact scoring. Models without a validated prefix use exact full-vector search.

## Execute a query

| Stage | Work | Stop or continue |
| --- | --- | --- |
| Eligibility | Select the pinned generation, visibility time, domain, language, publication dates and modality | Metadata mode stops here, ordered newest first |
| Keyword | Fetch matching chunks with GIN and rank them using [PostgreSQL text ranking](https://www.postgresql.org/docs/current/textsearch-controls.html) | Keyword mode stops here |
| Semantic | Embed once, retain the full query and derive the same binary prefix. Probe nearby IVF lists by Hamming distance. | Collect up to 1,000 eligible candidates initially |
| Exact scoring | Compute cosine similarity between the full query and each shortlisted float vector | Keep the best 50 initially |
| Final ranking | Hybrid combines the two ranked lists by reciprocal rank fusion. Optionally call [neural reranking](../../../models-api/). Collapse mirrors and return cited hits. | Default to 10 results |

Keyword and semantic retrieval are independent branches. Skip unused stages. [Approximate index filtering](https://github.com/pgvector/pgvector#filtering) can discard candidates after scanning. For restrictive filters, score the small eligible set exactly. Otherwise widen probes within a budget when results fall short. Always enforce filters on returned hits.

## What to prove

[Exa’s published design](https://exa.ai/blog/building-web-scale-vector-db) uses clustered, compressed document vectors and rescoring with uncompressed data. Exa scores floating-point queries against binary documents using a custom kernel. Our [binary pgvector baseline](https://github.com/pgvector/pgvector#binary-quantization) quantizes both sides for Hamming search. Measure that difference before exploring custom kernels.

Sweep prefix size, list count, probes and shortlist depth. Report candidate coverage of the exact top 10, labeled Recall@10, p95 latency, underfilled results and total index bytes per chunk by filter selectivity. The counts above are starting points for experiments.
