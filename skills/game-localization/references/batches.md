# Portable batch contract

Use this exchange when native project tooling lacks an equivalent. Store separate UTF-8 JSON Lines files for each locale, source revision and batch. Keep their mapping, source fingerprint and glossary version in the project workspace. Never merge stale batches. Each nonblank line is one JSON object. Keep the input immutable and use JSON escaping, not spreadsheet substitutions.

**Tooling input** requires a unique string `id`, string `source`, `action` (`translate`, `keep` or `hold`) and a useful string `context`. Include other fields such as speaker, branch, timing, screenshot, evidence or a reason for a hold as needed. Use playable order. Give each distinct variant its own ID.

- For every translation, supply `locked`, an array listing each distinct literal that must keep its count and relative order, such as tags, escapes and unnumbered format tokens. Use an empty array only after checking the syntax. Optional `movable` lists distinct literals that can move but must retain their counts. Put each token in one list only. Repetition is inferred from the source. Match exact decoded characters. For overlapping syntax use a native parser or split into unambiguous spans first.
- Optional `max_utf8_bytes` is a positive integer for a real UTF-8 field limit excluding terminators. Test other encodings, glyph widths and rendered strings separately.
- Keep a complex message's syntax tree with tooling. Export editable leaves with surrounding context. Use project validators for nested selectors, tag scope, control codes, new tokens and escape semantics.

**Translator output** contains exactly one `{"id":"…","target":"…"}` per translate ID. Optional string `note` is for review only. Omit keep and hold IDs. If evidence is insufficient, send the ID and question back to tooling for reclassification. A missing target stays incomplete until resolved. No Markdown or source edits in the output file. Merge by ID, never by order. Only the reviewed `target` goes into the game.

**Example** in `assets/scene.jsonl` and `assets/target.jsonl` uses English to Spanish for Spain. Two buttons share a source word and perform different actions. Use each project's actual languages and constraints.

From the skill folder with Python 3.9 or newer, run

```sh
python3 scripts/check_batch.py assets/scene.jsonl assets/target.jsonl
```

Replace the example paths with the immutable manifest and returned targets. Exit 0 means all declared checks passed, 1 means rejected records or mismatches and 2 means a command or file error. The checker reads only. It checks IDs, fields, counts, declared literal order, empty translations and declared UTF-8 limits. It cannot detect undeclared syntax, stale source, wrong meaning, misplaced formatting scope or layout issues. Holds are counted, never released by a passing check.

Without Python, apply the same checks using project tools or compare ID sets and protected spans manually. Report actual coverage. Recheck the imported output with the game's parser.
