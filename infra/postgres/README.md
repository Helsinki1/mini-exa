# PostgreSQL + pgvector

Use one managed PostgreSQL database as the durable source of truth. Each service connects under a scoped role. No separate data API is needed.

- [Schemas](schemas/) define identities, ownership and the fields that connect an answer to its evidence.
- [Indexes](indexes/) define SQL access paths, candidate retrieval and precision recovery.
- [Migrations](migrations/) define how to publish a build, switch releases and roll back safely.

## Consistency rules

A document has a stable identity across revisions. Each immutable version owns chunks with stable evidence locations. Publication records determine visibility. A release selects one index generation and a compatible set of models.

Resolve `search-prod` once per request or application job. Persist the release ID on long jobs. Read through published views for that generation and visibility time. Keep credentials for building candidate indexes separate from search credentials.

Use database transactions for visibility and queue transitions. Write large artifacts to [object storage](../object-storage/) first, verify checksums, then commit references. A failed upload must leave the old published version intact.
