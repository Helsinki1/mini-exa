# Workflows and queues

Use durable PostgreSQL job records with separate claim permissions. Each submission commits its input and queued state before acknowledgment. Use one idempotency key per logical submission within the producer and queue.

| Queue | Producer → worker | Contract |
| --- | --- | --- |
| Application | [search-api](../../search-api/) → application worker | Run an investigation or build a Webset on a pinned release. Save progress and cited results under the owner’s ID. |
| Crawl | Scheduler → [crawler-api](../../crawler-api/) | Fetch approved URLs within a budget and queue results for review. The local worker runs synchronously. |
| Corpus | Scheduler → [corpus-api](../../corpus-api/) → corpus worker | Review candidate links, revisit due sources or build a private index from a snapshot and profile. |
| ML | Offline runner → [ml-infra](../../ml-infra/) | Train, request a candidate build through the scheduler when necessary, evaluate and promote the tested release. |

## Job lifecycle

- `queued → running → succeeded` or `failed`. Workers lease jobs and record progress. An expired lease or transient failure returns work to the queue within a bounded retry budget.
- Commit stage outputs by stable ID. A retry must preserve already published versions, verified rows and completed model artifacts. Record terminal errors for inspection.
- Application status is readable only by its owner through search-api. The scheduler reads private job states directly. Application jobs cannot enqueue corpus or ML work.
- Track queue age, retry rate, publication lag, failed jobs and cost per completed task.
