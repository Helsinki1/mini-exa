# crawler-api

One private worker consumes a scored frontier. For each URL it queues one result containing the source URL, HTTP status, title, text and outgoing links, or an error. Each link includes its absolute URL and anchor text. Redirect destinations also go through admission.

**corpus-api owns all admission decisions.** It reads pages from the queue, checks candidate links for duplicates and eligibility, and assigns a score to each approved URL. Only approved URLs enter the frontier. This lets a directory contribute useful links even when its own text is unsuitable for indexing.

## Run locally

From this directory, use Python 3.10+ and one Uvicorn process. Set the exact trusted origins you control, including any non-default ports. The default permits no outbound fetches.

```sh
python3 -m pip install -r requirements.txt
CRAWLER_ORIGINS=http://127.0.0.1:9000 uvicorn main:app --host 127.0.0.1 --port 8003
```

Serve an HTML directory you control on port 9000, for example with `python3 -m http.server 9000 --bind 127.0.0.1 --directory /path/to/site`. In another terminal, stand in for the missing policy service and scheduler.

```sh
api=http://127.0.0.1:8003/internal
curl -X POST "$api/frontier" -H 'Content-Type: application/json' \
  -d '{"url":"http://127.0.0.1:9000/","score":0.9}'
curl -X POST "$api/crawl?budget=1"
curl -X POST "$api/pages/pop"
```

Select a returned link and repeat the first request with its URL and a score to continue. Run `python3 -m unittest -v` for offline tests.

## Integration points

| Private endpoint | Intended caller | Behavior |
| --- | --- | --- |
| `POST /internal/frontier` | corpus-api | Insert one approved seed or discovery. Highest score first, arrival order for ties. Returns 202 or 503 when full. |
| `POST /internal/crawl?budget=1` | Scheduler | Pop and process up to 1–50 URLs synchronously. Each attempt counts even if blocked or failed. A concurrent run gets 409. |
| `POST /internal/pages/pop` | corpus-api | Remove the oldest result, or return 204 if empty. The original link order and repeated links are preserved. |

The two in-memory queues in [main.py](main.py) stand in for shared storage. The pop endpoint simulates a corpus worker consuming page and link batches. No live corpus service or database is required. A full 50-page queue stops new fetches before the next pop. The frontier holds up to 10,000 URLs.

## Limits

- This local API has no authentication. Keep it private. Restarting clears state. Production would need durable leases, acknowledgments and retry handling.
- [The fetcher](crawl.py) checks robots rules, caches them for an hour and spaces request starts per origin by at least one second. Robots lookups are extra requests outside the URL budget. A missing robots file (404 or 410) permits fetching. Other non-200 responses defer the page to the caller.
- HTML only, up to 1 MiB and 500 outgoing links per page. No JavaScript rendering, automatic redirects, retries, embeddings or indexing.
