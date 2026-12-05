# MDDB documentation site

Chinese documentation site for MDDB, built with [VitePress](https://vitepress.dev/) and served as a static-assets-only Cloudflare Worker (`mddb-docs`). It is isolated from the product: the root npm launcher stays dependency-free, the Python core stays standard-library-only, and nothing here is packaged into the npm archive or wheel.

The site works on Windows, macOS and Linux (Node.js 20+). The MDDB engine it documents runs on macOS/Linux only.

## Layout

| Path | Purpose |
| --- | --- |
| `src/` | Page sources (Chinese). `src/public/` holds the logo and the Workers `_headers` file. |
| `.vitepress/config.mts` | Navigation, sidebar, local search and theme configuration |
| `.vitepress/search-tokenize.mjs` | CJK-aware search tokenizer, shared with the checker |
| `.vitepress/theme/` | Default theme with MDDB colors, AA brand buttons, always-visible copy buttons on touch/narrow screens, and `search-focus.ts` (returns focus to the search trigger when search is dismissed) |
| `scripts/check-site.mjs` | Post-build checks (see below) |
| `wrangler.jsonc` | Worker `mddb-docs`, assets from `.vitepress/dist`, real 404 page |
| `ci/docs-site.yml` | GitHub Actions workflow (clean install, build, check, deploy dry run). Install it with `git mv site/ci/docs-site.yml .github/workflows/docs-site.yml` using a credential that has the `workflow` scope; the release workflows are unaffected. |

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

Exercise the exact Worker behavior locally (deep links, redirects, 404, headers) with:

```sh
npx wrangler dev --port 8799
```

## Deploy

Deployment is done by the coordinator from an already authenticated Wrangler session; no credentials are stored in this repository.

```sh
npm ci && npm run build && npm run check
npm run deploy         # wrangler deploy → https://mddb-docs.15353764479037.workers.dev
```

Afterwards, check that `/`, a deep link such as `/guide/quickstart`, an asset under `/assets/` and an unknown path (expect HTTP 404 with the Chinese error page) behave as in `wrangler dev`.
