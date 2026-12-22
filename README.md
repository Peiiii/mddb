# MDDB

**A Markdown file you can query, edit and give to an agent.**

Keep the original file in your editor and Git. MDDB projects tables into an in-memory SQLite database, applies narrow edits back to Markdown, and provides a local block workspace. There is no persistent side database.

**Documentation site (Chinese): <https://mddb.peiiii.com>**

[中文](README.zh-CN.md) · [CLI and format](docs/cli.md) · [Node.js / TypeScript SDK](docs/sdk.md) · [Resource API](docs/resource-api.md) · [Agent Skill](skills/mddb/SKILL.md) · [Examples](examples/README.md)

## Install

Requires **Python 3.10+ on macOS or Linux**. The npm launcher additionally requires Node.js 18+. Windows users can use WSL; native Windows is not supported in this release.

Install from npm:

```sh
npm install -g @peiiii/mddb
mddb --version
```

Or install the Python distribution from the same source:

```sh
pipx install 'git+https://github.com/Peiiii/mddb.git#v0.1.0'
```

Versioned wheel and npm archives are attached to [GitHub Releases](https://github.com/Peiiii/mddb/releases). The npm package name is `@peiiii/mddb`, and the Python distribution name is `mddb-agent`. Stable releases use npm’s default `latest` channel. Python wheels are available on GitHub Releases; PyPI publication has not occurred. Source installation is also available with `npm install -g git+https://github.com/Peiiii/mddb.git#v0.1.0`. This project is independent of the existing unscoped npm package named `mddb`.

## Try it in a minute

```sh
mddb init notebook.md
mddb tables notebook.md
mddb query notebook.md 'SELECT id,title,status FROM tasks' --format json

# Preview; this does not write the file.
mddb exec notebook.md "UPDATE tasks SET status='DONE' WHERE id=1" --dry-run
# Save and read back.
mddb exec notebook.md "UPDATE tasks SET status='DONE' WHERE id=1"
mddb query notebook.md 'SELECT status FROM tasks WHERE id=1' --format json

mddb get notebook.md objects.goals.limits.target_ms --format json
mddb list check notebook.md signoff 'Tests pass'
```

`init` refuses to overwrite an existing file. `exec` changes one table per statement, preserving text outside that table. You can also write Frontmatter values, named Markdown sections, JSON/YAML objects and named checklists. See [the CLI contract](docs/cli.md).

## Give your agent the Skill

The [MDDB Skill](skills/mddb/SKILL.md) ships with npm and wheel builds. Install once for data operations and custom views.

**Version note**  v0.1.0 includes only the data Skill. For early access in a fresh environment, run `pipx install 'git+https://github.com/Peiiii/mddb.git@main'`. Check what your build includes with `mddb views --help`.

```sh
# Install into this project's skill directory. Existing modified skills are protected.
mddb skill install --target .agents/skills
# Or inspect the bundled location:
mddb skill path
```

Replace `.agents/skills` with your agent's skill directory. For manual loading, ask it to read `SKILL.md` in the directory printed by `mddb skill path`. Upgrading MDDB leaves installed copies untouched. To update, install into a temporary directory and merge any local edits.

The same [skills/mddb](skills/mddb) directory can be copied into a supported agent's skill directory. The Skill teaches discovery, SQL and path operations, preview/write/read-back, list-versus-table semantics and revision-bound HTTP edits. Skill installation does not authorize unrelated file changes or network exposure.

Try: “Use MDDB to mark task 1 done in notebook.md. Preview the change first, then save and verify.”

## Local workspace and resource API

```sh
mddb workspace --directory ./notes --seed --port 8772
```

Open the printed loopback URL. `--seed` copies only missing sample documents; omit it to open a directory without adding examples. The current interface is in Chinese.

- Edit headings, paragraphs, managed list/task entries and Markdown tables.
- Lists have entry, detail and memo-card views. Tables independently have grid, board and card views.
- Unknown Markdown, nested lists, code and HTML remain read-only source. Code and HTML are not executed.
- Each managed block can have a stable standalone URL and resource API. The AI-prompt button first opens a preview, then offers an explicit copy action.
- Resource writes require the latest document revision; stale writes return HTTP 409. Read the [API contract](docs/resource-api.md).

The service binds to loopback and has no accounts or permissions system. It is intended for trusted local use, not internet hosting.

## Examples and reports

Clone the repository and run `python3 examples/serve.py` for a project board, expense report and simulated retrieval evaluation lab. All fixture data is synthetic. Use `mddb render FILE --template TEMPLATE -o report.html` to embed a data snapshot in a standalone HTML report, or `mddb serve FILE --template TEMPLATE` for a read-only live view.

## Boundaries

This release supports a single UTF-8 file, small datasets and low concurrency. SQL tables support inferred or explicit scalar types, primary-key validation, JOIN, INSERT/UPSERT, UPDATE, DELETE and ADD COLUMN. Empty cells become NULL. General SQLite schema changes are not all persistable in Markdown.

Writes check the source hash and inode, lock and atomically replace the file. An editor that ignores these locks can still race in the final check-to-replace window. There are no cross-file transactions, persistent indexes, multi-user permissions or complete CommonMark editing guarantees. Keep important files in version control.

## Development

Python runtime dependencies: **standard library only**. Build dependencies are isolated by the packaging tool. npm has no runtime npm dependencies and starts the bundled Python core; it does not download Python or install packages in a postinstall hook.

```sh
python3 -m unittest discover -s tests -v
bash tests/spec-smoke.sh
node --test tests/*.test.mjs
python3 scripts/check_release.py
uv build
npm pack --pack-destination dist
python3 scripts/verify_install.py
```

See [the release contract](docs/designs/alpha-release.md) and [contributing guide](CONTRIBUTING.md). Licensed under [MIT](LICENSE).

## Maintainer releases

Push a `v<package-version>` tag after updating the coordinated Python/npm versions. The [publish workflow](.github/workflows/publish.yml) runs the compatibility/build/install gates, then publishes with GitHub Actions OIDC, verifies a cold anonymous registry installation and creates the GitHub release. Normal releases require no interactive npm login and no stored personal npm publishing token. The one-time trust is restricted to this repository, `publish.yml` and the tag-only `npm-publish` environment. See [releasing](docs/releasing.md).

### Composable views (source checkout)

Try `mddb init sample.md`, `mddb views init demo`, then `mddb serve sample.md --view demo`. [Bind another schema or swap templates](docs/cli.md#composable-read-only-views) without editing the source document.

[View development guide](skills/mddb/references/views.md) · [Scaffold, discover and validate views](docs/cli.md#view-development)
