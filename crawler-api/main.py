"""Private, single-process frontier worker. Run with one Uvicorn worker."""

import os
from itertools import count
from queue import Empty, Full, PriorityQueue, Queue
from threading import Lock

from fastapi import FastAPI, HTTPException, Query, Response
from pydantic import BaseModel, FiniteFloat, HttpUrl

from crawl import Fetcher, resolve


class ApprovedURL(BaseModel, extra="forbid"):
    url: HttpUrl
    score: FiniteFloat


def create_app(fetcher):
    app = FastAPI(title="Mini-Exa crawler")
    # Local stand-ins for a shared scored frontier and a durable page queue.
    frontier = PriorityQueue(maxsize=10_000)
    pages = Queue(maxsize=50)
    sequence = count()
    worker = Lock()

    @app.post("/internal/frontier", status_code=202)
    def enqueue(item: ApprovedURL):
        """Called by corpus-api after it checks eligibility, deduplicates and scores."""
        url = resolve("", str(item.url))
        if not url:
            raise HTTPException(422, "Expected an HTTP(S) URL without credentials")
        try:
            frontier.put_nowait((-item.score, next(sequence), url))
        except Full:
            raise HTTPException(503, "Frontier full") from None
        return {"url": url, "score": item.score}

    @app.post("/internal/crawl")
    def crawl(budget: int = Query(1, ge=1, le=50)):
        """Spend at most one budget unit per popped URL, including failed attempts."""
        if not worker.acquire(blocking=False):
            raise HTTPException(409, "Worker busy")
        processed = 0
        try:
            while processed < budget:
                if pages.full():
                    return {"processed": processed, "stop": "pages_full"}
                try:
                    _, _, url = frontier.get_nowait()
                except Empty:
                    return {"processed": processed, "stop": "frontier_empty"}
                page = fetcher.fetch(url)
                # TODO(storage): persist the page and enqueue its ID atomically.
                # TODO(corpus-api): replace local polling with a page-ready
                # notification carrying that ID. Only corpus-api resubmits URLs.
                pages.put_nowait(page)
                processed += 1
            return {"processed": processed, "stop": "budget"}
        finally:
            worker.release()

    @app.post("/internal/pages/pop")
    def pop_page():
        """Local stand-in for corpus-api consuming the next page and its links."""
        try:
            return pages.get_nowait()
        except Empty:
            return Response(status_code=204)

    return app


origins = {
    s.strip().rstrip("/")
    for s in os.getenv("CRAWLER_ORIGINS", "").split(",")
    if s.strip()
}
app = create_app(Fetcher(origins))
