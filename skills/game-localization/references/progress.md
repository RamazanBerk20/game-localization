# Save and resume

Use persistent project storage from the first batch. Keep checkpoints outside the game installation, the skill folder and temporary sessions. Separate by game, source and target locale, content scope and job. Keep the manifest, glossary snapshot, style decisions, work assignments, quota ledger and progress together. Never store credentials. For a host with no persistent storage, return a portable progress file after each batch and request the latest one on resume. Disclose unsaved work.

## Work by ID and stage

1. Before sending a request, record a unique assignment, stage, exact IDs, worker, input revision and quota reservation. Give workers disjoint IDs. Send only necessary context and glossary excerpts. Short, coherent batches reduce losses when a service buffers a whole reply.
2. Validate each complete result against the assigned ID, source and protected syntax. Commit it immediately to durable storage. Use one transaction per result or an append-only journal with a single writer. Keep the raw response locally until committed, where permitted. Never rely on chat history, a final batch save or the last line number.
3. A saved draft needs review only. Save the reviewer's confirmed or corrected target separately. An approved target needs neither translation nor another review unless affected inputs change. Keep unresolved issues and term proposals linked to IDs. A malformed or truncated result stays unfinished. Preserve valid siblings even when a response ends early. Accept identical replays once and investigate conflicting results.
4. At a quota limit or interruption, stop new calls on that service. Record remaining assignments, balance or uncertainty, reset time, pending decisions and checkpoint location. On confirmed exhaustion, apply the automatic failover procedure to the remaining IDs. Keep the claim reserved during an automatic handoff. Preserve the last accepted build. A sudden crash may prevent this final note, so write the assignment and quota ledger before dispatch.

## Resume before any model call

- Locate the matching job. Check the live game revision, immutable manifest, glossary, decisions and locale. Recover valid saved responses or completed provider jobs first. Reconcile in-flight usage conservatively. Never retry a whole batch because one response was lost.
- Identify active workers before releasing abandoned assignments. A lost response is recoverable only if it was saved somewhere. Retry only unresolved IDs when permitted by quota. Respect existing model choices and reset times. Never assume a new chat resets the budget.
- Compute work from saved records. Translation gets eligible IDs with no valid draft or approval. Review gets drafts without approval. Exclude live assignments from both. Skip empty queues. If only validation or packaging remains, continue there. Report counts and the next unfinished step.
- If inputs changed during the pause, compare them using the incremental update rules. Carry over compatible drafts and approvals. Route changed context or affected terminology to review and changed source to translation. Preserve the old checkpoint. Avoid editing the pinned glossary in place. Record proposals separately and reconcile them at acceptance.
- Verify full coverage and approved output before export. Keep a completion note for validation, merge, installation and testing so a later session can resume those steps without repeating successful actions.

## Python helper

Use Python 3.9+ with SQLite on a local filesystem. Run the example from the skill folder, replacing paths with durable project paths. Create each checkpoint once. The project label should include the game, edition, source locale and scope. Pin an existing glossary with `--glossary PATH` when available.

```sh
python3 scripts/progress.py init job.db scene.jsonl --project game-en-base --locale es-ES --glossary terms.tsv
python3 scripts/progress.py status job.db
python3 scripts/progress.py resume job.db --limit 20 --claim t01 > pending-t01.jsonl
# Feed only pending-t01.jsonl to the translator with relevant read-only context.
python3 scripts/progress.py save job.db replies-t01.jsonl --claim t01
python3 scripts/progress.py review job.db --limit 20 --claim r01 > review-r01.jsonl
python3 scripts/progress.py approve job.db reviewed-r01.jsonl --claim r01
# Repeat for remaining work. Export only when all eligible IDs are approved.
python3 scripts/progress.py export job.db approved.jsonl
python3 scripts/check_batch.py scene.jsonl approved.jsonl
```

- On restart, run `status` on the existing database. Counts include claimed rows. Inspect the claim tags before redispatch. Run `resume` for unsaved translations or `review` for unapproved drafts. Without a claim these commands preview unassigned work. Use fresh claim tags and output filenames for each assignment. An empty output may mean other workers still own the remaining rows.
- Both `save` and `approve` accept ordinary target JSONL, one complete object per line. Omit the file argument to stream rows on standard input and flush each line from the producer. A reviewer receives `source_record` and `draft` and returns a full target even when unchanged. An approval requires a saved draft. A failed import can still commit valid rows. Check status and errors. Replaying the same file is safe.
- After recovering all available replies, use `python3 scripts/progress.py release job.db t01` only if that assignment is inactive. Release clears the remaining reservation. Saved work remains intact. The coordinator tracks provider requests, usage, workers and pause reasons separately in the project ledger.
- For an incremental patch, initialize against the nonempty `patch/translate.jsonl` queue and export to `patch/translations.jsonl`. For `patch/review.jsonl`, use a separate job. Seed it with matching previous targets from history via `save` and send them directly to review. Manually resolve prior targets that fail current constraints before saving them. Export to `patch/decisions.jsonl`. Skip empty queues. Resume the original plan until the underlying inputs change.
- For revised inputs, verify the same ID scheme and project, stop old workers and reconcile outstanding replies. Initialize a fresh file using the new manifest, same project and locale, and `--carry job.db`. Unchanged approved strings remain approved. A changed pinned glossary conservatively flags saved wording for review. Changed source returns to the pending queue. The old file stays intact.
- Keep the database with its input files in their original relative locations. Close workers before copying the job. The helper does not run models, monitor quotas or schedule retries. It checks the pinned inputs on command startup. Use immutable files and recheck the actual build before importing.
