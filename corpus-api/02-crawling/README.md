# 02 · Crawling

Build a scheduler that decides which discovered URL to fetch next. The goal is to surface more relevant papers within a fixed fetch budget.

**Worker contract.** A [crawl job](../) consumes seed URLs and a fetch budget. Persist discovered links, fetch state and the raw snapshot for extraction.

## Reproduce first

Implement breadth-first and backlink ordering from [Cho, Garcia-Molina and Page](https://www.cse.iitb.ac.in/~soumen/readings/papers/ChoGP1998crawl.pdf). Replay the [LitSearch citation graph](https://huggingface.co/datasets/princeton-nlp/LitSearch) offline. Reveal references only after fetching a paper. Count links from distinct fetched papers, update the pending queue and fetch each ID once.

Select seeds without relevance labels. Use identical seeds, link order and budgets for both policies. Trace every non-seed fetch to a previously discovered link. For live crawling, honor [robots.txt](https://www.rfc-editor.org/rfc/rfc9309) and limit requests per host.

## First experiment

Can conference proceedings expose papers that citation links miss? Add a proceedings feed, charge its requests to the same budget and keep the ordering policy fixed.

Keep the [ranker](../../search-api/01-retrieval/) fixed. Plot labeled papers fetched and end-to-end recall against fetch count across several seed sets. Count undiscovered targets as misses. Break out papers with no incoming citations to separate discovery failures from ranking failures.
