# 06 · Post-training

Improve retrieval for questions with multiple constraints while preserving performance on established query types.

**Offline contract.** Register the trained checkpoint and compare the candidate with the deployed query model on the same document index. Hand the evaluation ID to the [release workflow](../).

## Reproduce first

Follow the [Sentence Transformers MS MARCO training script](https://github.com/huggingface/sentence-transformers/blob/127d1dea0ffe09097fcb08c57f71541c637e4e76/examples/sentence_transformer/training/ms_marco/train_bi_encoder_mnrl.py). Train DistilBERT for one epoch with 256 queries per device per batch, four hard negatives per query and `CachedMultipleNegativesRankingLoss`. Record before-and-after NanoBEIR scores on MS MARCO, NFCorpus and Natural Questions. Label shorter runs as partial reproductions.

## First experiment

Collect separate training examples where a plausible paper satisfies every constraint except one. Verify each negative manually. Keep [LitSearch evaluation queries](../../search-api/01-retrieval/) out of training.

Freeze document embeddings. Starting from the same query encoder, compare no update, new examples alone and a mix of new and previous examples. Match optimizer steps across training runs. Use [L²R](https://arxiv.org/abs/2308.11512) to study forgetting and index compatibility.

Apply the [retention and regression checks](../#learning-new-capabilities-without-losing-old-ones) to each query group. Report Recall@10 changes with paired confidence intervals. For each query, list labeled papers that left the top ten separately from those that entered. A gain on one paper can hide a loss on another even when recall stays flat.

Use recurring failures to select similar training examples for the next run. Keep evaluation cases held out and preserve the previous model and index together for rollback.
