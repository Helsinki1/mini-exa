# 07 · Multimodal retrieval

Return the exact figure, table or passage supporting a claim, with a link to its paper version and page.

**Service contract.** Return [evidence](../) with a version ID, chunk ID, page and region. Keep the multi-vector reference experiment separate from the single-vector serving path. Compare both on the same evidence before adopting a new index format.

## Reproduce first

Evaluate [ColPali v1.3](https://huggingface.co/vidore/colpali-v1.3/tree/1b5c8929330df1a66de441a9b5409a878f0de5b0) using [MTEB 1.38.34](https://pypi.org/project/mteb/1.38.34/). Use the test splits and dataset revisions in the linked result files. Match the reference image processing and multi-vector scoring before changing either.

| Published MTEB run | nDCG@5 | Recall@5 |
| --- | ---: | ---: |
| [ArXivQA figures](https://github.com/embeddings-benchmark/results/blob/dbce14638f13459a3abc989a94343ad6f41d2c56/results/vidore__colpali-v1.3/1b5c8929330df1a66de441a9b5409a878f0de5b0/VidoreArxivQARetrieval.json) | 0.83251 | 0.87600 |
| [TabFQuAD tables](https://github.com/embeddings-benchmark/results/blob/dbce14638f13459a3abc989a94343ad6f41d2c56/results/vidore__colpali-v1.3/1b5c8929330df1a66de441a9b5409a878f0de5b0/VidoreTabfquadRetrieval.json) | 0.86749 | 0.91429 |

## First experiment

Use [SPIQA](https://github.com/google/spiqa) figure and table annotations. Add separately labeled passage questions. Compare extracted text plus captions, visual retrieval and [rank fusion](../01-retrieval/) over the same candidates. Keep papers disjoint across development and test sets.

Score evidence hits in the top five both within the correct paper and across the full evaluation collection. Break out figures, tables and passages. Report p95 latency and bytes indexed per page alongside quality.
