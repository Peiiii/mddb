# MDDB documentation site

Chinese documentation site for MDDB, built with [VitePress](https://vitepress.dev/) and served as a static-assets-only Cloudflare Worker (`mddb-docs`). It is isolated from the product: the root npm launcher stays dependency-free, the Python core stays standard-library-only, and nothing here is packaged into the npm archive or wheel.

Building the site, including canonical demo snapshots, requires Node.js 20+ and Python 3.10+ on macOS/Linux (Windows: use WSL). The published site and demos run in a modern browser on any platform.

## Layout

| Path | Purpose |
| --- | --- |
| `src/` | Page sources (Chinese). `src/public/` holds the logo and the Workers `_headers` file. |
| `.vitepress/config.mts` | Navigation, sidebar, local search and theme configuration |
| `.vitepress/search-tokenize.mjs` | CJK-aware search tokenizer, shared with the checker |
| `.vitepress/theme/` | Default theme with MDDB colors, AA brand buttons, always-visible copy buttons on touch/narrow screens, and `search-focus.ts` (returns focus to the search trigger when search is dismissed) |
| `scripts/check-site.mjs` | Post-build checks (see below) |
| `wrangler.jsonc` | Worker `mddb-docs`, assets from `.vitepress/dist`, real 404 page |
| `../.github/workflows/docs-site.yml` | Active GitHub Actions workflow: clean install, build, site checks and deploy dry run; separate from the npm release workflow. |

## Single source for contracts

Pages do not keep their own copy of the API or CLI contracts. They include repository files at build time:

- `docs/cli.md` → `/reference/cli` (with a Chinese command summary checked against `mddb/cli.py`)
- `docs/resource-api.md` → `/reference/resource-api`
- `skills/mddb/SKILL.md` and `skills/mddb/references/resources.md` → `/skill/…`
- `examples/README.md`, `mddb/assets/quickstart.md` and the three example data files → quickstart and example pages

When those files change, rebuild the site. `npm run check` fails if an include did not render, if a CLI command, flag or choice in `mddb/cli.py` or a resource action/endpoint in `mddb/workspace.py` is missing from the reference pages, or if the Chinese guide stops making the required statements (npm install command, Python 3.10+/Node 18+, no PyPI, no native Windows, 409 conflicts).

## Commands

Run from this `site/` directory:

```sh
npm ci                 # clean install from package-lock.json
npm run dev            # local preview with hot reload
npm run build          # production build into .vitepress/dist (fails on dead links)
npm run check          # links, anchors, includes, drift, search, copy buttons, privacy
npm run preview        # serve the production build at http://localhost:4173
npm run deploy:dry-run # validate wrangler.jsonc and the asset bundle without uploading
```

Restart `npm run preview` after each production rebuild so its asset manifest matches the new output.

Exercise the exact Worker behavior locally (deep links, redirects, 404, headers) with:

```sh
npx wrangler dev --port 8799
```

## Deploy

Deployment is done by the coordinator from an already authenticated Wrangler session; no credentials are stored in this repository.

```sh
npm ci && npm run build && npm run check
npm run deploy         # wrangler deploy → https://mddb.peiiii.com
```

Afterwards, check that `/`, a deep link such as `/guide/quickstart`, an asset under `/assets/` and an unknown path (expect HTTP 404 with the Chinese error page) behave as in `wrangler dev`.

## Online demos

`npm run build` calls `scripts/build-demos.py`: the real MDDB Namespace reads the canonical synthetic Markdown in `examples/`, and the existing example templates become independent `/demos/<name>/` pages. No private runtime data is copied. Board and expense demos are interactive read-only reports. The retrieval demo swaps only its transport for `demos/model.mjs`, a finite browser sandbox with preview, SHA-256 revisions, protected browser saves, replayable local history, reset and Markdown download. It is not a browser port of SQLite or the filesystem engine; the public resource API remains absent. Runtime assets are self-hosted and no additional npm runtime dependency is introduced.

Run `npm run test:demos` for finite-action, conflict, storage-failure and canonical-engine round-trip checks. Browser acceptance additionally exercises actual controls, persistence, reset confirmation, downloads and a narrow layout.

## Primary editable workspace and homepage AI handoff

`build-workspace.py` publishes the canonical `mddb/assets/workspace/index.html` and byte-identical Python modules at `/demos/workspace/`. A self-hosted, pinned Pyodide module worker runs the real `Workspace` handler and `BlockDocument` logic; it does not use a second Markdown parser. The browser adapter uses exclusive creation in MEMFS because hard links are unavailable there. Every request restores the latest browser Markdown map, and a successful mutation is acknowledged only after browser storage persists it. A same-origin Web Lock serializes tabs; stale storage is rejected rather than overwritten. No visitor files leave the browser. Limits are 50 documents, 1MB each, 4MB total; export important files. Native filesystem durability and external HTTP API access belong to installed MDDB, not this browser demo.

`workspace/engine.test.mjs` runs actual Pyodide CRUD and revision/resource checks. `transport.test.mjs` checks persistence failure and tab conflicts. `npm run typecheck` checks the Vue/TypeScript theme. The homepage's `AIOnboarding.vue` previews and copies the single prompt owned by `ai-onboarding.mjs`, so users can hand setup and Skill integration directly to their agents. Verify the actual clipboard in browser acceptance.
