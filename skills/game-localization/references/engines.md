# Engine notes

Facts verified on specific builds. Treat them as starting points and confirm them with a no-change round trip. Versions and custom forks differ. Do not disable signature checks, DRM or other protections to load a patch. Use a path the game supports.

## Unreal Engine 4.27

Verified on *The Callisto Protocol* for Windows, running under Proton.

**Where text lives**

- `Content/Localization/<Target>/<culture>/<Target>.locres` holds menus and interface. `.locmeta` lists the cultures. Plugins can have their own target.
- DataTables hold subtitles with a namespace and key per `FText`. Those entries can be absent from the locres. List assets with `DT_` and `Subtitle` in their names, including DLC folders and video subtitle tables. One table can hold every language in separate rows with suffixes such as `_en` and `_pl`.
- String tables are assets whose keys are normally present in the locres. Compare both sets. A table with an empty namespace can look entirely missing if the parser skips empty strings.

**Locres version 3**

- Namespace and key hashes come from CityHash64 of the UTF-16LE bytes, reduced to `low32 + high32 * 23` in 32 bits.
- The source hash is Unreal's `FCrc::StrCrc32` of the source string. It processes each character as four bytes. The engine uses it to detect stale translations and can silently fall back to the source text on a mismatch, so copy existing hashes and calculate only those of added entries.
- To translate DataTable text without editing the asset, add its namespace, key and source hash to the locres. *This was built and checked at file level only.*

**Loading without repacking**

Signed archives (`.sig` files next to `.pak`) are designed to reject an unsigned replacement, so none was attempted. A loose folder worked instead and showed the translated main menu in game. Place a complete localization target, with all cultures and the `.locmeta`, in a new folder under `Content` and point the user's saved `Game.ini` to it. In a Proton prefix the file is under `AppData/Local/<Project>/Saved/Config/WindowsNoEditor/`.

```ini
[Internationalization]
LocalizationPaths=%GAMEDIR%Content/MyPatch/Game
LocalizationPaths=%GAMEDIR%Plugins/SomePlugin/Content/Localization/SomePlugin
```

- Write plain repeated lines. In the saved file `+LocalizationPaths=` and `!LocalizationPaths=ClearArray` are treated as unknown keys and ignored. That syntax belongs to packaged and default configuration files.
- These lines replace the packaged list, so repeat every other path from it, such as plugins.
- The game rewrites this file on exit and removes comments.

**Capitals** — Widgets can set `TextTransformPolicy` to `ToUpper` on a text block. Extract the widget assets, list those blocks, then follow label properties passed from parent widgets, string table references and text constants in Blueprint code. Tooltips and item descriptions can be affected too.

**Tools** — `repak` reads `.pak`. `retoc` lists `.utoc` and `.ucas` containers and converts assets to the older `.uasset` and `.uexp` format for reading.

## Northlight

Verified on *Alan Wake 2* for Windows.

- Each `data_pack2/pc/base-<language>.rmdtoc` index has matching `.rmdblob` data. The language archives inspected held a single `string_table.bin`.
- The string table is a 32-bit row count, then for each row a 32-bit key length, the key, a 32-bit length in UTF-16 units and the UTF-16LE text. Keys can repeat.
- Data is stored in LZ4 blocks of up to 1 MiB. File records in the index are 32 bytes. Assuming 28 seemed plausible at first and produced corrupt names and enormous lengths.
- Preserve block alignment and the size fields in the index. Before editing, repack the original data and compare it byte for byte.
- Spoken lines contain timing tags such as `[0.45-1.75]`. Protect them and restore them in the same order.
- The interface is web based. Its stylesheets and scripts are in the main `base-generic` archives and link keys to elements through names such as `ui_loc_<KEY>`. Use them to find capitals and to see where a key is shown.
- In-world signs are textures. A game option can show subtitles for them.
- A launcher repair or game update restores the original archives. Check hashes before installing again.

## Disrupt

Verified on *Watch_Dogs* (2014) for Windows. These notes cover only the `.loc` text files.

- Text is split into blocks, sub-blocks and groups of 64 consecutive IDs, compressed with a dictionary of character pairs. Each sub-block gives its first ID and span.
- A sub-block starts with a table of 16-bit group offsets for every group **except the first**, which begins right after the table. In that table, zero means an empty group. A sub-block with a single group has no table, so its first group starts at offset zero and is valid. Treating that zero as empty drops the whole sub-block. This caused the failure described in [Pitfalls](pitfalls.md#a-reader-that-silently-skips-text).
- Each language divides its IDs into different sub-blocks, so a skipping reader loses different IDs in each one.
- After decoding a group, the position must reach the start of the next group. The last code may run one byte past it.
