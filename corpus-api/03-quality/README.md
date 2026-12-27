# 03 · Quality

Build a parser and classifier that route a page to indexing, a second extraction attempt or review. Preserve the source URL and evidence behind each decision.

**Worker contract.** Run scoring inside the [corpus job](../). Save the version ID, score, model ID and routing decision. Only accepted versions continue to deduplication.

## Reproduce first

Extract HTML with [Trafilatura](https://trafilatura.readthedocs.io/en/latest/corefunctions.html) and paper PDFs with [GROBID](https://grobid.readthedocs.io/en/latest/Grobid-service/). Save raw and parsed versions side by side.

Run the [FineWeb-Edu classifier](https://huggingface.co/HuggingFaceFW/fineweb-edu-classifier) on [annotated web text](https://huggingface.co/datasets/HuggingFaceFW/fineweb-edu-llama3-annotations). Match the model card’s example, clamp scores to 0–5, round and keep scores of at least 3. Measure F1 against annotations at the same cutoff. This measures educational value. Credibility needs separate evidence.

## First experiment

Have two reviewers independently label extraction completeness, original contribution and whether the cited source supports a sampled claim. Resolve disagreements and record examples in a rubric. Use [ml-infra](../../ml-infra/) to adapt the [frozen-encoder training recipe](https://github.com/huggingface/cosmopedia/tree/653acad4f6146ce1043e2ca8792c671947e83ce0/classification) to predict extraction failures.

Compare learned routing with a minimum-text-length rule at equal parsing cost. Hold out entire domains. Report reviewer agreement, missed usable pages, recovery after reparsing and [retrieval recall](../../search-api/01-retrieval/). Inspect rejected pages that previously answered a query.
