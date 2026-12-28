# Single-table retrieval

The runnable skeleton uses one current row per URL. The architecture diagrams and numbered briefs describe later experiments.

| Route | Request | Result | Internal model calls |
| --- | --- | --- | --- |
| Public `POST /search` | `query`, `mode` (default `hybrid`), `limit` (1–100, default 10) | Ranked `hits` with ID, URL, title, date, excerpt and score | 0 for `bm25`, 1 for `embedding` or `hybrid` |
| Public `POST /contents` | Exactly one of `id` or `url` | Current stored document or 404 | 0 |
| Private `POST /embed` | `model_id`, `role` (`query` or `document`), `inputs` (1–32 strings) | Vectors in input order | One OpenAI embeddings request per batch |

## Local setup

Use Python 3.10+ and an empty PostgreSQL database with pgvector available. Run from the repository root. The [migration](../infra/postgres/migrations/001_documents.sql) enables the extension and creates the table and GIN index. Apply it once.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r search-api/requirements.txt
export DATABASE_URL='postgresql://localhost/mini_exa'
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f infra/postgres/migrations/001_documents.sql
python -m uvicorn main:app --app-dir search-api --host 127.0.0.1 --port 8000
```

BM25 and Contents work locally. For embedding and hybrid search, use a second terminal with the virtual environment active. Only the private model service needs an [OpenAI API key](https://platform.openai.com/api-keys). It reads `OPENAI_API_KEY` from its environment first, then the desktop keyring. Use the masked prompt below if the key has not already been saved. Restart the service after rotating a key.

```sh
python -m pip install -r models-api/requirements.txt
python -m keyring set mini-exa OPENAI_API_KEY
python -m uvicorn main:app --app-dir models-api --host 127.0.0.1 --port 8001
```

Search defaults to `MODELS_URL=http://127.0.0.1:8001`. The private service forwards the query or document inputs to OpenAI for billable embedding. It returns 503 if no key is configured. Keep both services on loopback.

## When the corpus is ready

The [offline importer](index_documents.py) accepts one JSON object per line on stdin. Supply a canonical `url` and parsed `content`, optionally `title` and a timezone-aware `published_at`. Each batch commits up to 32 documents. An exact URL match replaces the row's contents and keeps the ID.

```sh
python search-api/index_documents.py < documents.jsonl
```

Use `--bm25-only` to skip inference. This clears any previous embedding for each imported URL. Rerun the full import with the encoder to restore coverage. Embedding and hybrid requests return 503 if any row lacks a compatible embedding, so comparisons use the same corpus. Pause writes during benchmarking.

## What the scores mean

- **BM25** uses a stored English `search_vector` generated from title and content. GIN finds matches. [SQL](bm25.sql) calculates BM25 with k1 = 1.2 and b = 0.75, recomputing length statistics on each query. PostgreSQL [limits recorded term positions](https://www.postgresql.org/docs/14/textsearch-limitations.html), so counts can saturate on long documents.
- **Embedding** uses exhaustive cosine similarity over one vector per document. The temporary [text-embedding-3-small](https://developers.openai.com/api/docs/guides/embeddings) adapter requests 1,024 dimensions to match the existing database column. It sends up to 8,192 tokens per input, starting with the title for documents. The complete text stays available through `/contents`. Re-embed existing rows if switching models, even at the same dimension.
- **Hybrid** sums `1 / (60 + rank)` across the top 100 from each branch. Ranks start at one. Compare ranks across modes because each mode uses a different score scale.

This is a local baseline. It has no authentication, crawler, history, chunking, vector compression, neural reranker or benchmark harness.
