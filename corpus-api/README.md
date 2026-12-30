# corpus-api

## Frontier admission

The planned corpus worker consumes [crawler-api](../crawler-api/) results through `POST /internal/pages/pop`. For every discovered link, check duplicates and eligibility, score the survivors and submit each approved URL to `POST /internal/frontier`. Apply the same policy to seeds and redirects. Page indexing is a separate decision.

## Planned corpus jobs

The private workflow scheduler submits jobs. Each accepted job returns 202 with `job_id` after a durable write. The scheduler reads status from the [job record](../infra/workflows/). Neither the browser nor search-api submits jobs here.

| Request | Required input | Result recorded by the worker |
| --- | --- | --- |
| `POST /internal/refresh` | `budget` | Unchanged, updated and retired counts |
| `POST /internal/reindex` | `snapshot_id`, `profile_id` | Private candidate `index_id` with coverage and validation results |

`budget` caps fetch attempts. A profile pins the document model, preprocessing, dimensions and compression policy. Every submission carries an `Idempotency-Key` header. Retries reuse that key.

## From URL to publication

1. [Crawling](02-crawling/) assigns scores to approved URLs. The scheduler calls crawler-api to fetch them. [Freshness](05-freshness/) schedules conditional revisits. An unchanged page only updates crawl state. Confirmed removals leave current results while preserving citation history.
2. Save the raw snapshot in [object storage](../infra/object-storage/). [Quality](03-quality/) extracts evidence and runs an approved classifier inside the worker. Record the score, model ID and decision to keep, retry or review.
3. [Deduplication](04-deduplication/) attaches aliases to mirrors and preserves revisions with changed evidence. Save versioned passages, table cells and figure locations.
4. Batch accepted chunks through [models-api](../models-api/) with the document role. Store full vectors and derive the [compact search codes](../infra/postgres/indexes/) for eligible models.
5. In one transaction, close the previous visibility interval and publish the complete replacement. Retry by source revision and artifact digest so a replay creates no duplicate version.

Reindex from a frozen manifest of stored versions without recrawling. Record a change watermark and catch up subsequent publications before promotion. Keep this build isolated from live reads until [release checks](../ml-infra/) pass.
