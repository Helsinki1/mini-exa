# 01 · Retrieval

Build a hybrid search API that returns ranked papers. For every missed paper, distinguish a failure to retrieve it from a failure to rank it highly.

**Service contract.** [Search](../) takes a query and filters and returns ranked version and chunk IDs. Use the [index plan](../../infra/postgres/indexes/) for serving experiments after reproducing the reference scores.

## Reproduce first

Run the [LitSearch evaluators](https://github.com/princeton-nlp/LitSearch/tree/f194db48ab8e1180bf6be09ac33034d9265f5fd4) on [64,183 papers and 597 questions](https://huggingface.co/datasets/princeton-nlp/LitSearch). Use `title_abstract`, the authors’ BM25 preprocessing and E5’s `query:` and `passage:` prefixes. Check the averages against [Table 3](https://aclanthology.org/2024.emnlp-main.840.pdf#page=5).

| Published baseline | Broad questions, Recall@20 | Specific questions, Recall@5 |
| --- | ---: | ---: |
| BM25 | 39.9% | 50.0% |
| E5-large-v2 | 55.4% | 56.2% |

Save the code, model and data revisions, command, seed and ranked IDs per query. Explain any discrepancy before tuning. Reuse this record for every project.

## First experiment

Combine the top 100 from each system with [reciprocal rank fusion](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/reciprocal-rank-fusion). Sum `1 / (60 + rank)` across lists containing the paper, starting at rank one.

Keep questions sharing a target paper together when splitting development and final evaluation. Compare fusion with the stronger baseline on identical held-out queries. Report paired recall differences with bootstrap confidence intervals, p95 latency and examples of lost hits.
