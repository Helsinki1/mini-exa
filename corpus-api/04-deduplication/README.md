# 04 · Deduplication

Group mirrors of the same work under one search result while keeping revisions with changed evidence independently retrievable.

**Worker contract.** Use parsed versions and fingerprints to assign a work ID and record URL aliases. Retain stable [version and chunk IDs](../../infra/postgres/schemas/) for citations.

## Reproduce first

Group identical text by content hash. Then run [DataTrove’s FineWeb MinHash pipeline](https://github.com/huggingface/datatrove/blob/441859a817523971db38ced2612b08f80b194d76/examples/fineweb.py) on a fixed snapshot of [parsed documents](../03-quality/). Preserve its normalization, five-word shingles, 14 buckets of eight hashes and 64-bit precision. Check that Mini-Exa produces the same candidate pairs and cluster membership before tuning.

## First experiment

A corrected table can change the conclusion of an otherwise identical paper. Collect mirrors, distinct papers sharing templates and [originals paired with revisions](https://aclanthology.org/info/corrections/). Label which versions a reader could safely substitute.

Test whether checking changed tables and numeric claims before merging reduces false merges. Keep original IDs and URLs as aliases so merges are reversible.

Report duplicate precision and recall, distinct revisions lost, index bytes saved and unique relevant works in the top ten. Audit whole clusters for accidental merges through a shared neighbor.
