# View recipes

A directory is registered by containing contract.json and index.html under the chosen parent. There is no global registration write. Select by explicit directory path. There are no reserved application names. Init copies the selected contract and supplies neutral HTML. Pass the original binding by path. The shorthand --bind zh reads zh.json next to the selected contract.

## Example contract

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

For advisory checks, add a top-level field such as `"references":[{"from":["books","author"],"to":["authors","id"]}]` to a v1 contract. Declare books.author and authors.id in the tables first. Use logical names. Check reports missing targets, empty target keys and duplicates by row number. Null source references are allowed. Use --strict for automated acceptance. Live pages must still handle inconsistencies.
