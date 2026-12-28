"""Shared by the search service and offline document importer."""

import math
import os
from contextlib import closing, contextmanager

import httpx
import psycopg2
from psycopg2.extras import RealDictCursor

MODEL_ID = "text-embedding-3-small"


class Unavailable(RuntimeError):
    pass


@contextmanager
def database():
    url = os.getenv("DATABASE_URL")
    if not url:
        raise Unavailable("Set DATABASE_URL to the Mini-Exa database")
    try:
        with closing(psycopg2.connect(url, connect_timeout=5)) as conn:
            conn.set_session(isolation_level="REPEATABLE READ")
            with conn, conn.cursor(cursor_factory=RealDictCursor) as cursor:
                yield cursor
    except psycopg2.OperationalError as exc:
        raise Unavailable("Database unavailable") from exc


def embed(role, inputs):
    base = os.getenv("MODELS_URL", "http://127.0.0.1:8001")
    try:
        response = httpx.post(
            base.rstrip("/") + "/embed",
            json={"model_id": MODEL_ID, "role": role, "inputs": inputs},
            timeout=60,
        )
        response.raise_for_status()
        payload = response.json()
        vectors = payload["vectors"]
        if (
            payload["model_id"] != MODEL_ID
            or payload["dimensions"] != 1024
            or len(vectors) != len(inputs)
        ):
            raise ValueError("Unexpected model or batch size")
        for vector in vectors:
            if len(vector) != 1024 or not all(map(math.isfinite, vector)) or not any(vector):
                raise ValueError("Invalid embedding")
        return vectors
    except (httpx.HTTPError, KeyError, ValueError, TypeError) as exc:
        raise Unavailable(
            "Embedding unavailable. Check models-api and its OpenAI API access."
        ) from exc
