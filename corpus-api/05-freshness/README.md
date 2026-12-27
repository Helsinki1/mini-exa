# 05 · Freshness

Decide when to revisit a URL, replace its indexed content or remove it from current results. Keep previous versions available to date-specific queries.

**Worker contract.** A [refresh job](../) consumes a fetch budget and the due URL queue. Update visit state, publish changed versions or end a removed version’s visibility interval.

## Reproduce first

Follow [Microsoft’s crawl scheduling experiments](https://github.com/microsoft/Optimal-Freshness-Crawl-Scheduling/tree/0ed8343d42b204a44c77b329a7b207e0e0c87867). Run `ProcessRawData` on the Bing traces and `Experiment1` in `LambdaCrawlExps.py`. Compare uniform, change-rate-proportional and LambdaCrawl scheduling at the same budget. Record the reference implementation’s binary and harmonic costs. This experiment assumes known change rates.

## First experiment

Replay [publication revisions and corrections](https://aclanthology.org/info/corrections/) in timestamp order. Estimate change rates from observations available at each decision. Compare periodic refresh with prioritizing frequently requested pages likely to have changed.

Store last fetch, last meaningful change, validators and next visit. Follow [HTTP conditional request semantics](https://www.rfc-editor.org/rfc/rfc9110#section-13). Retain content on `304`, retry temporary failures and suppress confirmed removals from current results.

At equal requests per day, measure stale top-ten results, time until corrections become searchable and useful updates per 1,000 requests.
