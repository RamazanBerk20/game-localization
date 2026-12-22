# Incremental game updates

## Save a baseline and detect changes

For each game, platform, edition, source locale, target locale and content scope, retain an immutable snapshot after the first successful localization and each accepted update. Store the build identifier, inventory and hashes of official source assets, complete source manifest with stable IDs, approved targets, glossary, style guide, decisions, mapping and extraction version. Keep older snapshots for rollback. Include approved manual edits. Never use a community mod as a baseline.

On each localization or update request, check official language coverage again, then compare the installed build, content inventory and source hashes with the last accepted snapshot. Include patches, DLC and context-bearing scripts. A build number alone cannot establish whether text changed. Detect silent edits even on the same version. If all relevant inputs match, resume any unfinished checkpoint or report no changes and stop if the job is complete. If only packaging changed, check mod compatibility and rebuild only as needed. No background monitoring is required.

Re-extract changed assets and affected dependencies, combining verified unchanged records into a complete current manifest. When the inventory is unreliable, re-extract the full source locally. Extraction alone never authorizes retranslating the game. Check that both manifests cover the same scope and stable ID scheme. Investigate mass removals, key churn, failed extraction and incomplete exports before merging.

For a first localization already in progress, resume its checkpoint. For a missing baseline from a completed release, recover the previous official export from project backups or version control and pair it with the user's approved translations and glossary. If unavailable, preserve existing work, isolate confidently new entries and flag uncertain matches. Request the specific missing snapshot if needed. Never treat an unknown baseline as permission to redo every line.

## Route by stable ID, per locale

| Comparison | Action |
|---|---|
| Same source, meaning and constraints | Copy the approved target exactly, including intentional spelling and punctuation. Skip translation. |
| New or newly translatable ID | Check for a verified key rename or a matching translation memory entry, then translate only unresolved entries. |
| Source changed | Show the previous source and approved target alongside the current context. Revise only what the change requires. Retain the approved target if still correct. |
| Same source, changed context or constraints | Review the old target for fit. Keep it unless the change requires a correction. |
| Removed, now protected or held | Exclude from the active translation. Retain the prior target in history. Report unresolved holds. |

Compare decoded text exactly, including significant whitespace, tags and placeholders. Ignore ordering, timestamps and file moves when stable identity and use survive. A rename may look like a removal plus an addition. Verify mapping, sense, speaker, branch and runtime behavior before transferring an approved target. Never merge on surface text or fuzzy similarity alone.

Provide translators the approved locale glossary, voice notes and relevant neighboring translations as read-only context. Match terms by concept, inflection and sense. Check new and revised lines against approved examples, including names, UI verbs and recurring phrases. Record new terms separately and reconcile conflicts before acceptance. Do not globally replace existing wording. For an approved terminology change, review only occurrences of the affected sense.

## Merge and advance

Allow edits only to queued IDs. Confirm each reviewed ID explicitly. Reject stale inputs, unknown or duplicate responses, missing targets, placeholder errors or changes to reused entries. Check the merged output against the complete current manifest and compare reused targets with the previous approved text. Test changed flows, adjacent lines and compatibility with the new build. If there are no translation candidates, skip translation calls even when review or retirement is needed.

Report the build and counts for new, changed, reused, review-only, removed, protected and held entries, plus actual translations performed. Save approved glossary additions and the complete merged state together as the next baseline only after validation and acceptance. On interruption keep the previous snapshot active and resume from verified pending IDs.

## Python helpers

Run the scanner on each relevant official resource directory with the game's updater idle. Keep snapshots outside the scanned tree. Exclude saves, custom mods and generated output by selecting a clean source directory. For mixed or linked files use a verified clean export. The scanner hashes regular files recursively and rejects symbolic links inside the directory.

```sh
# Initial accepted build
python3 scripts/scan_update.py Game/Data baseline.json --build 101
# Next run after a possible patch
python3 scripts/scan_update.py Game/Data candidate.json --build 102 --previous baseline.json
```

Use the actual build IDs or omit them when unknown. Inspect the reported additions, changes and removals separately from the build change. Check for new resource locations or DLC outside the scanned directories. File changes trigger an extraction check. Only the string comparison determines translation work.

Use the portable batch contract with one complete manifest per build and locale. Run from the skill folder with Python 3.9 or newer. Use a fresh plan folder for each update. Example paths are relative to the working directory.

```sh
python3 scripts/update.py plan old.jsonl approved.jsonl current.jsonl patch --glossary terms.tsv
# Review the plan and prepare only the applicable response files.
python3 scripts/update.py merge old.jsonl approved.jsonl current.jsonl patch --glossary terms.tsv
python3 scripts/check_batch.py current.jsonl patch/merged.jsonl
```

- Include stable context in `context`. The helper also compares `speaker`, `listener`, `branch`, `condition`, `intent`, `timing`, declared tokens and byte limits. Use optional `review_key` for other relevant dependencies, such as applicable term decisions or changed scene logic. Keep build numbers, offsets and global glossary versions out of semantic fields.
- Inspect `patch/plan.json` for IDs grouped by status and input fingerprints. Keep generated files immutable. `translate.jsonl` contains only new, newly translatable or source-changed records. Put reviewed targets for these IDs in `translations.jsonl`, including any verified transfers. Use `history.jsonl` for prior source and target evidence.
- For `review.jsonl`, provide `decisions.jsonl` with one confirmed old target or reviewed correction per ID. Both response files use the ordinary target format. Omit a response file when its queue is empty. Use a new plan if any source, approved target, pinned glossary or generated batch changes.
- The helper compares extracted records. The agent inspects the actual installation, checks scope, verifies renames and enforces term usage. The optional glossary argument pins file contents during the update. It does not judge linguistic consistency. Merge writes a new file and leaves the baseline untouched. A successful merge does not publish or install a patch.
