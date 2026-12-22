# CLI and Markdown contract

`mddb --help` lists the installed commands. All file arguments refer to one UTF-8 Markdown file. JSON output uses real booleans and nulls.

| Command | Purpose |
| --- | --- |
| `init FILE` | Create a starter; refuse an existing file |
| `tables FILE` | Discover table names, columns and inferred types |
| `query FILE SQL --format json` | Read-only SQLite projection; also table, csv and md output |
| `exec FILE SQL --dry-run` | Diff for one-table INSERT/UPSERT, UPDATE, DELETE or ADD COLUMN |
| `inspect FILE --format json` | Discover namespace paths |
| `get FILE PATH --format json` | Read metadata, section, object, table or checklist projection |
| `set FILE PATH VALUE --json --dry-run` | Preview a JSON value at a writable metadata/section/object path |
| `list check FILE NAME TEXT` | Complete an exact named checklist item; also uncheck and add |
| `dump FILE` | Complete namespace projection as JSON |
| `render FILE --template TEMPLATE -o OUTPUT` | Embed a static data snapshot in HTML |
| `serve FILE --template TEMPLATE --port PORT` | Read-only live view, loopback by default |
| `workspace --directory DIRECTORY` | Local block UI and revision-bound write API |
| `skill path` / `skill install --target DIRECTORY` | Locate or install the bundled Skill |

Remove `--dry-run` to save. `set` defaults to a string; `--json` parses JSON. `list add` accepts `--done`. Exit codes are 0 success, 1 runtime/validation failure, 2 invalid arguments. The CLI takes a fresh snapshot for each invocation; a previous dry-run does not pin a later invocation's revision. Use the resource API when the write must be bound to a specific preview snapshot.

## Tables

Ordinary pipe tables work without markers. The nearest heading supplies a name; the CLI reports disambiguated names. A single table also has alias `t` and an alias based on the file stem. Quote identifiers with spaces. Explicit names, primary keys and types use an adjacent comment:

```markdown
<!-- mddb:table name=tasks pk=id schema="id:int,title:text,status:text" -->
| id | title | status |
| --- | --- | --- |
| 1 | Review | TODO |
```

Types: int/integer, real/float, text, bool/boolean. Otherwise infer from non-empty cells. Empty cells become SQL NULL; non-finite numbers, BLOB and NUL cannot be written. Escaped pipes/backslashes and line breaks round-trip through supported encodings. Updates preserve all bytes outside the target table, but reformat that table. SQL constraints added only in the temporary SQLite schema do not automatically persist to future reads.

## Other namespaces

- YAML Frontmatter is addressed as `meta.status` or `meta.release.version`.
- A section between `<!-- mddb:section name=summary -->` and `<!-- /mddb:section -->` is addressed as `sections.summary`.
- A fenced JSON/YAML block preceded by `<!-- mddb:object name=goals format=json -->` is addressed as `objects.goals`, including nested keys and numeric array indices such as `objects.goals.items.0.name`.
- A checklist preceded by `<!-- mddb:list name=signoff -->` is a named CLI checklist. Ordinary lists without that marker are managed through the workspace block API instead.

YAML is a documented subset for configuration data, not a full YAML implementation: mappings, sequences, scalar strings/numbers/booleans/null. Unsupported forms fail explicitly. A malformed optional namespace does not make the older table-only query interface parse that namespace.

## HTML snapshots

Templates must contain exactly one closed `<script id="mddb-data" type="application/json"></script>`. MDDB embeds the namespace as escaped JSON. Template code controls display; template scripts are trusted local code. Export refuses to overwrite the source/template, including hard-link aliases. Generated reports have snapshot data; live preview rereads the file.

## Composable read-only views

From the repository root, run the examples with the local CLI (or replace `python3 -m mddb` with an installed version that supports `--view`).

```sh
python3 -m mddb serve examples/attention/studio.md --view attention --port 8783
python3 -m mddb render examples/attention/studio.md --view attention -o focus.html
python3 -m mddb render examples/attention/studio.md --view attention --template examples/attention/brief.html -o brief.html
```

- Use `--view attention` for the bundled [contract](../mddb/assets/views/attention/contract.json) and its adjacent index.html. Use `--view path/to/contract.json` to supply a different contract. Use `--template other.html` alongside either to replace just the renderer. The template must be trusted and self-contained.
- The canonical tables are items (title, focus, action, goal) and goals (id, title, measure). Focus is one of now, next, waiting, review. The goal column must exist but may contain blank cells. Use stable text identifiers such as G1. An optional [Chinese mapping](../mddb/assets/views/attention/zh.json) is available with `--view attention --bind zh`. Supply `--bind file.json` for other names. Unspecified names map to themselves.
- Contract version 1 maps each logical table to a field/type object. Types are nonempty text (`text`), nullable text (`text?`) or an array of allowed text values. A binding maps each logical table to optional `table` (source name), `fields` (logical key to source column) and `values` (logical enum key to a map from source values to canonical values). Fields outside the contract are omitted. Only trust templates you have reviewed. Projection is not a sandbox.
- A live view uses the JSON from `GET /api/data`. An exported view uses the same payload embedded in the mddb-data script. The root contains only tables, with columns and rows. Missing tables, fields and invalid values fail at startup or return HTTP 422 if data changes. Refresh the page after Markdown edits. Restart after changing the contract or bindings. With no --view, existing --template calls still receive the full namespace.

See [design and verification](designs/composable-views.md).
