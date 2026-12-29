# Game Localization

A portable AI agent skill for translating games in context, maintaining translations across updates and resuming interrupted work.

The skill starts by checking official language support for the requested platform, build and locale. When the game already supports the language, it enables the relevant settings and skips translation. For missing content, it guides agents through an original localization using the game's own resources.

## Get started

- **Skill-compatible agents** — [Download the skill ZIP](https://github.com/RamazanBerk20/game-localization/releases/latest/download/game-localization.zip) and extract the `game-localization` folder into your agent's skills directory. Keep its subfolders together. The [source folder](skills/game-localization) contains the same files.
- **Chat or instruction-based agents** — [Download the standalone Markdown](https://github.com/RamazanBerk20/game-localization/releases/latest/download/game-localization.md) and attach it to your session or load it as project instructions. This version includes the workflow and manual checks. The Python tools are in the ZIP.

For Codex, the skill can be invoked with `$game-localization`. For example, try this with your game project or resource export open.

> Use $game-localization to localize this game from English to Spanish for Spain. Check official support first. If translation is needed, use my approved glossary and save progress after each string. Ask which agents and cloud quotas are available before delegating.

## How it works

The same English label can have very different meanings. In the included [game export](skills/game-localization/assets/scene.jsonl), **Charge** orders a cavalry attack on one screen and restores a drone's battery on another. The [Spanish targets](skills/game-localization/assets/target.jsonl) use **Cargar** and **Recargar**. An internal event ID stays untouched, and a possible puzzle password waits for confirmation.

| Task | Behavior |
| --- | --- |
| [Prepare context](skills/game-localization/references/context.md) | Trace strings to their screens and story branches. Record speaker, audience, constraints and protected syntax. |
| [Update a localization](skills/game-localization/references/updates.md) | Compare official assets and source records with the last accepted build. Reuse approved text and translate only new or changed strings. |
| [Save and resume](skills/game-localization/references/progress.md) | Save each valid result in SQLite. Resume unfinished IDs and send saved drafts directly to review. |
| [Manage quotas](skills/game-localization/references/models.md) | Choose approved models for the language pair, budget by role and preserve review capacity. |
| [Switch agents](skills/game-localization/references/failover.md) | On confirmed quota exhaustion, try another approved agent with independent capacity, then a qualified local model. Carry the same scene context, glossary and style across the handoff. |
| [Validate translations](skills/game-localization/references/batches.md) | Check IDs, placeholders, protected text and declared byte limits before import. Verify meaning and layout in context. |
| [Avoid known pitfalls](skills/game-localization/references/pitfalls.md) | Find text the parser skipped, fix automatic capitals, diagnose ignored patches and handle large archives safely. |
| [Use engine notes](skills/game-localization/references/engines.md) | Start from verified file formats and loading paths for Unreal Engine 4.27, Northlight and Disrupt. |

## Run the example

From the repository root, run the following commands with Python 3.9 or newer. The bundled tools use the standard library.

```sh
cd skills/game-localization
python3 scripts/check_batch.py assets/scene.jsonl assets/target.jsonl
```

The example should report three translated records, one kept and one held.

## Integration notes

One agent can perform the stages in separate passes. Automatic switching between models requires an active host with delegation tools or a trusted adapter connected to your providers. The model names are configurable preferences. No API keys, provider connections, game files or third-party language mods are bundled.

Game-specific extraction, import and in-game testing depend on the tools and access available to your agent. Keep game content, checkpoints, credentials and quota records in a private project directory outside this repository.
