# Pitfalls from finished projects

Failures met while building full Turkish localizations of two large PC games. Read the first three sections before building, the audit before calling a translation complete and the last before scanning large archives. For container and engine details, see [Engine notes](engines.md).

## Replacing an existing language slot

A game rarely lets you add a language. The usual route is to replace the text of an officially supported one.

- Agree on the slot with the user. Prefer one whose fonts and regional rules are close to the target locale, that the user does not need, and that can be combined with the wanted audio language.
- Rename the slot in the language menu to the target language. Tell the user what the entry is called **before** the patch is active, because they must pick it from the unpatched menu.
- Subtitles may have their own language setting and their own table. Cover both the replaced slot and English, or state which one to select.
- Compare the key sets. The slot can hold keys that English lacks, and the reverse. Those rows never enter a batch built from English and stay in the slot's original language. Duplicate keys need the same target in every row.
- Some labels are drawn before the language switches. Ask for a restart before treating one as untranslated.

## Automatic capitals

**Symptom** — The text is correct in the file but appears as `SEÇENEKLERI` or `GIRIŞ` in game. The UI upper-cases it with the rules of English or of the replaced slot. Turkish and Azerbaijani need `i → İ` and `ı → I`. Check Greek accents, German `ß` and Dutch `ij` in the same way.

1. Find the transform in the UI code instead of guessing from key names or screenshots. Look for `text-transform: uppercase` and `toUpperCase()` in web-based UI, or the text transform property on widgets in Unreal.
2. Follow each affected element to its keys. Include labels passed through a reusable component, option lists and text set from code. Item, objective and chapter names often arrive from game data, so map those as key families.
3. Store the capitals already converted for the target locale. Keep the resulting key list in the project so a rebuild repeats it.
4. Leave tags, placeholders, format tokens and entities untouched. `&rarr;` must not become `&RARR;`.
5. Keep retained foreign names in their own casing rules: `BRIGHT FALLS`, not `BRİGHT FALLS`. A word that exists in both languages, such as *video* or *film*, follows the target locale. Suffixes on a name also follow the target locale.
6. Exclude descriptions and body text shown in normal case. If one key feeds both kinds of element, correct capitals everywhere are usually better than a wrong letter. Report that choice.

Test the function with one string that contains a name, a suffix, a tag, a placeholder, an entity and a dotted letter.

## An override the game ignores

**Symptom** — Files are in place, yet the official text of the slot appears. The language selection works and the patch was never loaded.

- Read the configuration file again after the game has run and exited. If the game removed the lines, the location is wrong or saving overwrote them. If it wrote them back unchanged but had no effect, it read them as unknown settings, so check the syntax.
- Compare with entries the game wrote in the same folder. Packaged and user configuration can use different syntax in one engine.
- A game can rewrite the file on exit and drop comments. An installer that finds its block through comment markers then leaves old lines behind. Match the setting lines themselves.
- The configuration folder may not exist until the first launch. Have the installer detect this and explain the next step instead of reporting success.
- File checks prove that the patch is installed. Only the game proves that it is loaded. Ask for one screenshot of the main menu before continuing with finer checks.

## Whole-game audit

Batches prove that every *extracted* string has a result. They do not find text that extraction missed. Run this separately before reporting completion.

1. **Compare built targets with the source.** Group identical values and read every unique one. Expect names, exclamations, codes and developer placeholders. Anything else is a miss. Also compare with the original text of the replaced slot to find leftovers in that language.
2. **Look for partly translated lines.** Search targets for common source-language function words, then exclude retained names and titles.
3. **Compare every table with the package listing.** Search asset names for subtitles, captions, string tables, credits, recap videos and DLC. A recap video can keep its subtitles in a separate table that the main localization file never mentions.
4. **Check unusual values against other official languages.** If all of them keep the same placeholder or English text, the line is probably unused or deliberately retained.
5. **Separate text drawn as an image.** Signs, posters and graffiti are often textures and explain many reports that a game is only partly translated. Look for an option that subtitles them, since it may be off by default.

Do not count a string as translated because it differs from the source, or as missed because it matches. Report which groups were left in the source language and why. Do not reproduce or translate copyrighted song lyrics. Legal agreements should normally stay in an official language, with only their titles and buttons localized.

## Install and remove

- Keep the original files with their hashes. Before writing, accept only the known original or a build this project installed earlier. Stop if the hash is unknown, since the game may have been updated.
- Write to a temporary name, verify it and then rename. Confirm that the game is closed.
- Test install, repeated install, install after the game rewrote its configuration, and removal on a temporary copy. Removal must restore the initial state byte for byte.
- Tell the user which launcher action, such as verify or repair, removes the patch and how to install it again.

## Large archives and memory

A wrong record size once turned random bytes into huge string lengths, and one script used 23 GB of memory.

- Set a memory limit before running any parser on game data, for example `ulimit -v 3000000` on Linux. Some prebuilt tools need a higher limit to start.
- Check every length and offset against the file size before allocating. Assert that parsing ends exactly at the expected offset.
- Search multi-gigabyte files in fixed-size chunks with a small overlap. Never load them whole.
- A search with no result in a compressed archive proves nothing. LZ4 literals can still show fragments such as `uppercase` in raw data, which helps locate the right block. Decompress it before drawing conclusions.
- Confirm a guessed structure with an unchanged round trip that reproduces the original bytes.
