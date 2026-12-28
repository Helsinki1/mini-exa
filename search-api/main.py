"""Read-only document retrieval over one PostgreSQL snapshot per request."""

from collections import Counter
from pathlib import Path
from typing import Literal
from uuid import UUID

from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from backend import MODEL_ID, Unavailable, database, embed

app = FastAPI()
BM25 = Path(__file__).with_name("bm25.sql").read_text()
COSINE = """
    SELECT id, 1 - (embedding <=> %s::vector) AS score
    FROM documents
    ORDER BY score DESC, id LIMIT %s
"""


class Search(BaseModel, extra="forbid", str_strip_whitespace=True):
    query: str = Field(min_length=1, max_length=2048)
    mode: Literal["bm25", "embedding", "hybrid"] = "hybrid"
    limit: int = Field(default=10, ge=1, le=100)


class Contents(BaseModel, extra="forbid", str_strip_whitespace=True):
    id: UUID | None = None
    url: str | None = Field(default=None, min_length=1)


@app.exception_handler(Unavailable)
async def unavailable(request, exc):
    return JSONResponse(status_code=503, content={"detail": str(exc)})


def fuse(rankings):
    scores = Counter()
    for ranking in rankings:
        for rank, hit in enumerate(ranking, start=1):
            scores[hit["id"]] += 1 / (60 + rank)
    return sorted(scores.items(), key=lambda item: (-item[1], item[0]))


@app.post("/search")
def search(body: Search):
    vector = None if body.mode == "bm25" else embed("query", [body.query])[0]
    depth = 100 if body.mode == "hybrid" else body.limit
    rankings = []
    with database() as db:
        if vector is not None:
            db.execute(
                "SELECT 1 FROM documents WHERE embedding_model_id IS DISTINCT FROM %s LIMIT 1",
                (MODEL_ID,),
            )
            if db.fetchone():
                raise Unavailable("Re-embed all documents with the current model before comparison")
            db.execute(COSINE, (vector, depth))
            rankings.append(db.fetchall())
        if body.mode != "embedding":
            db.execute(BM25, {"query": body.query, "limit": depth})
            rankings.append(db.fetchall())

        if body.mode == "hybrid":
            ranked = fuse(rankings)[: body.limit]
        else:
            ranked = [(r["id"], r["score"]) for r in rankings[0]]
        if not ranked:
            return {"hits": []}
        db.execute(
            """
            SELECT id, url, title, published_at, left(content, 320) AS excerpt
            FROM documents WHERE id = ANY(%s::uuid[])
        """,
            ([doc_id for doc_id, _ in ranked],),
        )
        docs = {doc["id"]: doc for doc in db.fetchall()}
        return {"hits": [dict(docs[key], score=score) for key, score in ranked]}


@app.post("/contents")
def contents(body: Contents):
    if (body.id is None) == (body.url is None):
        raise HTTPException(400, "Supply exactly one of id or url")
    with database() as db:
        db.execute(
            """
            SELECT id, url, title, published_at, content
            FROM documents WHERE id = %s::uuid OR url = %s
        """,
            (str(body.id) if body.id else None, body.url),
        )
        doc = db.fetchone()
        if not doc:
            raise HTTPException(404, "Document not found")
        return doc
