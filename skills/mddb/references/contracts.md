# View recipes

A directory is registered by containing contract.json and index.html under the chosen parent. There is no global registration write. Select by explicit directory path. The bare name attention always selects the packaged version. Use ./attention for a local folder of that name.

## Attention

The built-in contract has items(title, focus, action, goal) and goals(id, title, measure). Focus values are now, next, waiting, review. A blank goal is valid. Map goal to goals.id. A task can be important without being in progress. Do not derive focus from status or creation time. Group unlinked entries explicitly, and flag dangling and duplicate identifiers.

`--from attention` copies contract.json and zh.json with a neutral HTML starter. `--bind zh` uses the adjacent zh.json. It maps 关注事项(事项, 关注, 下一步或重看条件, 目标) and 目标(编号, 希望实现的结果, 怎样知道有进展). Other input columns are omitted. `--from /path/to/view` copies only its contract and the neutral starter. Supply the original binding by path when appropriate.

## A different domain

Save a separate contract file, for example books.json, then run `mddb views init "$DIR" --from books.json`. Required columns are logical, text must be a nonempty string and text? allows null cells. Numeric-looking IDs may infer as numbers. Choose a text identifier column or document the incompatibility without silently changing the source.

```json
{"version":1,"tables":{"books":{"title":"text","stage":["reading","later"],"note":"text?"}}}
```

For a document with a 书单 table, save this separate binding as names.json and supply --bind names.json. Bindings point from logical names to source names. Value translations run from source values to logical values.

```json
{"books":{"table":"书单","fields":{"title":"书名","stage":"进度","note":"笔记"},"values":{"stage":{"在读":"reading","待看":"later"}}}}
```

Read tables.books.rows in the starter. The viewer gets only the declared tables and columns. Preserve the slot `<script id="mddb-data" type="application/json"></script>`. Export to a fresh private path with `mddb render "$FILE" --view "$DIR" --bind names.json -o "$OUTPUT"`. Never publish a private snapshot or use an unreviewed template. Switching the --view path changes the application without editing Markdown.

## Relationships

For advisory checks, add a top-level field such as `"references":[{"from":["items","goal"],"to":["goals","id"]}]` to a v1 contract. Use logical names. Check reports missing targets, empty target keys and duplicates by row number. Null source references are allowed. Use --strict for automated acceptance. Live pages must still handle inconsistencies.
