"""Offline import of already parsed JSON Lines from stdin, one row per URL."""

import argparse
import sys
from itertools import islice

from pydantic import AwareDatetime, BaseModel, Field

from backend import MODEL_ID, database, embed


class Document(BaseModel, extra="forbid", str_strip_whitespace=True):
    url: str = Field(min_length=1)
    title: str | None = None
    content: str = Field(min_length=1)
    published_at: AwareDatetime | None = None


UPSERT = """
    INSERT INTO documents (url, title, content, published_at, embedding, embedding_model_id)
    VALUES (%s, %s, %s, %s, %s::vector, %s)
    ON CONFLICT (url) DO UPDATE SET
        title = excluded.title, content = excluded.content,
        published_at = excluded.published_at, embedding = excluded.embedding,
        embedding_model_id = excluded.embedding_model_id
"""


def index_batch(docs, bm25_only):
    if bm25_only:
        vectors = [None] * len(docs)
    else:
        inputs = [f"{doc.title}\n{doc.content}" if doc.title else doc.content for doc in docs]
        vectors = embed("document", inputs)
    with database() as db:
        db.executemany(
            UPSERT,
            [
                (doc.url, doc.title, doc.content, doc.published_at, vec, MODEL_ID if vec else None)
                for doc, vec in zip(docs, vectors, strict=True)
            ],
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--bm25-only",
        action="store_true",
        help="Skip inference and clear embeddings for imported URLs",
    )
    args = parser.parse_args()
    documents = (Document.model_validate_json(line) for line in sys.stdin if line.strip())
    while batch := list(islice(documents, 32)):
        index_batch(batch, args.bm25_only)
