# Schema and index changes

Plan changes so an in-flight search can still read its pinned release. Keep schema changes and index builds independently reversible.

1. **Expand.** Add compatible fields or a new generation while existing readers continue using the current one. Record the source snapshot, profile and publication watermark.
2. **Backfill.** Have the scheduler request [reindexing](../../../corpus-api/). Write resumable batches keyed by index and chunk. Reuse full vectors only when their document representation is unchanged.
3. **Validate.** Check unique keys, vector dimensions, required artifacts, coverage, visibility intervals and citation resolution. Compare the candidate with production on a frozen suite.
4. **Switch.** Replay intervening changes and keep both generations updated. Check the watermark under the publication lock. Once models are warm and [evaluation](../../../ml-infra/) passes, switch the release pointer in one transaction.
5. **Recover or retire.** Revert to the previous release on regression. Retire obsolete structures only after pinned jobs drain and the rollback window closes. Preserve referenced source versions and evidence.

Future migrations belong here. This brief creates no database objects.
