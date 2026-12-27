# Shared infrastructure

Document the persistent resources that let one search application, corpus jobs and offline training share published data. This directory owns provisioning plans and contracts. It adds no HTTP service.

| Resource | Purpose | Access boundary |
| --- | --- | --- |
| [PostgreSQL + pgvector](postgres/) | Versions, evidence, filters, vector indexes, jobs and release pointers | Separate writer roles. Search reads only published corpus data. |
| [Object storage](object-storage/) | Source snapshots, media, datasets and immutable model artifacts | Private buckets with access scoped by prefix and role |
| [Workflows](workflows/) | Durable queues, scheduling, retries, promotion and rollback | Application, corpus and training workers claim different queues |

Keep production data, weights and secrets outside Git. A local process can restart without losing the active index, saved sets or in-progress jobs.
