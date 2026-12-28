"""Private OpenAI embedding adapter for the single-table retrieval baseline."""

import os
from functools import lru_cache
from typing import Annotated, Literal

import keyring
import tiktoken
from fastapi import FastAPI, HTTPException
from keyring.errors import KeyringError
from openai import AuthenticationError, OpenAI, OpenAIError, RateLimitError
from pydantic import BaseModel, Field, StringConstraints

MODEL_ID = "text-embedding-3-small"
DIMENSIONS = 1024
TOKEN_LIMIT = 8192
app = FastAPI()
Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


@lru_cache(maxsize=1)
def client() -> OpenAI:
    key = os.getenv("OPENAI_API_KEY")
    if not key:
        try:
            key = keyring.get_password("mini-exa", "OPENAI_API_KEY")
        except KeyringError:
            key = None
    if not key:
        raise HTTPException(503, "Configure OPENAI_API_KEY for models-api")
    return OpenAI(api_key=key, base_url="https://api.openai.com/v1", timeout=45, max_retries=0)


class Batch(BaseModel, extra="forbid"):
    model_id: str
    role: Literal["query", "document"]
    inputs: list[Text] = Field(min_length=1, max_length=32)


@app.post("/embed")
def embed(batch: Batch):
    if batch.model_id != MODEL_ID:
        raise HTTPException(400, "Unsupported model_id")
    api = client()
    encoding = tiktoken.get_encoding("cl100k_base")
    # The same input format applies to queries and documents. Keep one vector per row.
    tokens = [encoding.encode_ordinary(text)[:TOKEN_LIMIT] for text in batch.inputs]
    try:
        response = api.embeddings.create(
            model=MODEL_ID, input=tokens, dimensions=DIMENSIONS, encoding_format="float"
        )
    except AuthenticationError:
        raise HTTPException(503, "OpenAI rejected the configured API key") from None
    except RateLimitError:
        raise HTTPException(503, "OpenAI rate limit or quota reached") from None
    except OpenAIError:
        raise HTTPException(502, "OpenAI embedding request failed") from None

    rows = sorted(response.data, key=lambda row: row.index)
    if [row.index for row in rows] != list(range(len(tokens))) or any(
        len(row.embedding) != DIMENSIONS for row in rows
    ):
        raise HTTPException(502, "Invalid OpenAI embedding batch")
    return {"model_id": MODEL_ID, "dimensions": DIMENSIONS, "vectors": [r.embedding for r in rows]}
