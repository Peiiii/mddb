# MDDB documentation site

Status: in progress. Contract ID: `mddb-documentation-site`, revision 2. Source: the owner's 2026-12-05 request for a documentation site on the existing Cloudflare subdomain, implemented by remote Claude Code using the remote machine's existing GitHub login. The owner confirmed Git repository collaboration is allowed; manual source-file transfer is not the collaboration mechanism.

Result: a publicly usable documentation site for the normal MDDB release, with accurate installation and human/agent workflows. The remote Claude Code session implements and pushes a dedicated `codex/mddb-docs-site` branch. The local coordinator independently reviews, builds, integrates and deploys it. Use Git for source movement; keep credentials and machine/session details out of the public repository.

## Design and boundaries

- Keep the site in an isolated subdirectory with its own dependencies and build output. The root npm launcher remains dependency-free and Python remains standard-library-only. Do not change engine behavior for this task.
- Chinese is the primary reading path. Provide a clear introduction, quickstart, local workspace, structured lists/tasks versus tables, CLI/Markdown reference, resource API, Agent Skill and the three synthetic example applications. Use the existing README, `docs/cli.md`, `docs/resource-api.md`, `skills/mddb` and actual source as authorities. Avoid an independently drifting copy of the API/CLI contract.
- Choose a maintainable static documentation framework and usable visual design. Provide navigation, local search, readable code blocks, mobile navigation, external repository/npm links and honest error pages. The implementer owns framework and visual choices within these outcomes.
- Explain Python 3.10+, Node 18+ for the npm launcher, macOS/Linux, the normal `npm install -g @peiiii/mddb` command and the existing GitHub Python distribution. Do not claim PyPI publication or native Windows engine support.
- The public site serves documentation only. The workspace/resource API remains local to the reader's machine. Stable resource IDs, list entry versus table record actions, explicit preview/save/read-back and revision conflicts must be described correctly. Do not publish private exploration specs, user documents or real workspace data.
- Deployment target: `mddb.peiiii.com`, new Worker `mddb-docs`, using the coordinator's existing Cloudflare login. No new login, domain purchase or replacement of other Workers is planned. Keep deployment reproducible with a checked-in static-assets configuration and documented commands.

## User clarification (2026-12-05)

The owner corrected the coordinator’s default workers.dev interpretation: use the personal domain `peiiii.com`, with `mddb.peiiii.com` as this site’s hostname. The owner also required AI/Skill use to be considered. Raw Skill and reference files, canonical CLI/API Markdown, AI discovery and usable installation instructions are required; HTML presentation alone is insufficient. The workspace API remains local.

## Active acceptance

| ID | Required | Status | Observable gate |
| --- | --- | --- | --- |
| DOCS-01 | true | not-run | Introduction and quickstart let a new reader install stable MDDB, initialize/query/preview/save/read-back, and start the local workspace. |
| DOCS-02 | true | not-run | Human workspace and Agent/Skill guides accurately separate lists/tasks from tables and explain local resource URLs, preview and revision conflicts. |
| DOCS-03 | true | not-run | CLI/API reference and three synthetic examples agree with canonical repository content; internal navigation and cross-links resolve. |
| DOCS-04 | true | not-run | Search finds real documentation, code copying works, and desktop/mobile navigation and reading are usable. |
| DOCS-05 | true | not-run | Clean dependency install, production build and appropriate site checks pass without changing engine/package dependency contracts. |
| DOCS-06 | true | not-run | Public HTTPS serves the expected site, assets and deep links on the target Worker; unknown paths return a real 404. |
| DOCS-08 | true | not-run | Public llms.txt discovers raw Skill/references and CLI/API files; raw bytes match canonical sources, text content types are correct, and protected Skill installation plus use succeeds. |
| DOCS-07 | true | not-run | Implementation arrives through the remote author's Git branch, independent review has no blocking finding, and the local main checkout is synchronized with origin/main. |

## Remote implementation handoff

Implemented on `codex/mddb-docs-site` as an isolated VitePress 1.6.4 site in `site/` (see [site/README.md](../../site/README.md)). Canonical contracts are included at build time from `docs/cli.md`, `docs/resource-api.md`, `skills/mddb`, `examples/` and `mddb/assets/quickstart.md`; `npm run check` guards includes, CLI commands/flags/choices against `mddb/cli.py`, resource actions/endpoints against `mddb/workspace.py`, internal links and anchors, Chinese search results, copy buttons, mobile navigation markup and privacy patterns. `site/ci/docs-site.yml` is a ready workflow (clean install, build, check, `wrangler deploy --dry-run`) for the coordinator to move into `.github/workflows/`, because the remote push credential lacks the GitHub `workflow` scope; the release workflows are unchanged. `docs/cli.md` was corrected to describe the dotted numeric array indices the engine actually accepts. Remote evidence: clean `npm ci`, production build, `npm run check`, `wrangler deploy --dry-run`, and `wrangler dev` probes of deep links, redirects, asset headers and real 404 responses. Example commands were checked against the engine for reads and dry-runs. DOCS-06 (public deployment) and DOCS-07 (independent review and main synchronization) remain for the coordinator.

Remote completion is a handoff for independent acceptance, not the final completion gate. Findings go back to the same remote session. Record final evidence and deployment outcomes here; retain private session/log/host checkpoints only under ignored `.local/`.
