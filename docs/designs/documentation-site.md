# MDDB documentation site

Status: completed (2026-12-05, Asia/Shanghai). Contract ID: `mddb-documentation-site`, revision 2. Source: the owner's 2026-12-05 request for a documentation site on the existing Cloudflare subdomain, implemented by remote Claude Code using the remote machine's existing GitHub login. The owner confirmed Git repository collaboration is allowed; manual source-file transfer is not the collaboration mechanism.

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
| DOCS-01 | true | passed | Introduction and quickstart let a new reader install stable MDDB, initialize/query/preview/save/read-back, and start the local workspace. |
| DOCS-02 | true | passed | Human workspace and Agent/Skill guides accurately separate lists/tasks from tables and explain local resource URLs, preview and revision conflicts. |
| DOCS-03 | true | passed | CLI/API reference and three synthetic examples agree with canonical repository content; internal navigation and cross-links resolve. |
| DOCS-04 | true | passed | Search finds real documentation, code copying works, and desktop/mobile navigation and reading are usable. |
| DOCS-05 | true | passed | Clean dependency install, production build and appropriate site checks pass without changing engine/package dependency contracts. |
| DOCS-06 | true | passed | Public HTTPS serves the expected site, assets and deep links on the target Worker; unknown paths return a real 404. |
| DOCS-08 | true | passed | Public llms.txt discovers raw Skill/references and CLI/API files; raw bytes match canonical sources, text content types are correct, and protected Skill installation plus use succeeds. |
| DOCS-07 | true | passed | Implementation arrives through the remote author's Git branch, independent review has no blocking finding, and the local main checkout is synchronized with origin/main. |

## Remote implementation handoff

Implemented on `codex/mddb-docs-site` as an isolated VitePress 1.6.4 site in `site/` (see [site/README.md](../../site/README.md)). Canonical contracts are included at build time from `docs/cli.md`, `docs/resource-api.md`, `skills/mddb`, `examples/` and `mddb/assets/quickstart.md`; `npm run check` guards includes, CLI commands/flags/choices against `mddb/cli.py`, resource actions/endpoints against `mddb/workspace.py`, internal links and anchors, Chinese search results, copy buttons, mobile navigation markup and privacy patterns. `.github/workflows/docs-site.yml` is active (clean install, build, check, `wrangler deploy --dry-run`); the coordinator activated the remote-authored workflow because the scoped remote push credential cannot update GitHub workflows. The release workflows are unchanged. `docs/cli.md` was corrected to describe the dotted numeric array indices the engine actually accepts. Remote evidence: clean `npm ci`, production build, `npm run check`, `wrangler deploy --dry-run`, and `wrangler dev` probes of deep links, redirects, asset headers and real 404 responses. Example commands were checked against the engine for reads and dry-runs. Public deployment and independent acceptance are complete; evidence follows.

Remote completion is a handoff for independent acceptance, not the final completion gate. Findings go back to the same remote session. Record final evidence and deployment outcomes here; retain private session/log/host checkpoints only under ignored `.local/`.

## Final independent acceptance

Published at [mddb.peiiii.com](https://mddb.peiiii.com), Cloudflare Worker `mddb-docs`, deployment version `be15c128-9876-471a-9329-9e41ddb13b99`. The personal-domain route serves static documentation; workers.dev and preview URLs are disabled. Existing applications and local user data were not changed. Deployment used the existing login.

- **DOCS-01–03:** Ran the 13 quickstart commands against a fresh temporary notebook on macOS, checked nonwriting previews and persisted/read-back changes. Ran the exact resource-API example against a fresh loopback workspace: declining preserved the file, confirming saved the intended task and read-back agreed. Canonical includes and the three synthetic examples passed the site checks.
- **DOCS-04:** Independently exercised desktop and 390px mobile navigation, Chinese search and result navigation, clipboard read-back, light/dark themes and search focus restoration. Review findings were returned to the original remote session and fixed: primary-button contrast, revision-consistent API snapshots, Escape focus restoration and visible mobile copy controls. No blocking review finding remains.
- **DOCS-05:** Clean install, production build and 437 site assertions passed: 20 pages, 655 internal links, 13 CLI commands, 12 flags and 9 resource actions. [Docs CI](https://github.com/Peiiii/mddb/actions/runs/47530750174) and [core compatibility CI](https://github.com/Peiiii/mddb/actions/runs/47530750225) passed for integration commit `893e94d6f83e6a9ee98fc896f2990880e9626277`. The root launcher and Python engine dependency contracts are unchanged.
- **DOCS-06:** Fetched all 20 published pages and six generated assets and matched them to the accepted local build. Verified HTTPS, deep links, sitemap hostname, real unknown-path 404 and public `/api/resources` 404. The public site was also opened and used in the browser.
- **DOCS-08:** Verified `/llms.txt` and five raw AI files against canonical local bytes, their content types and CORS headers. Executed the guide's download commands for all three Skill files; identical CLI reinstall succeeded, and both the guide and CLI preserved an existing customized Skill. The separate resource-API execution above verified the documented read/preview/confirm/write/read-back workflow.
- **DOCS-07:** Feature implementation arrived through the remote author's Git branch, including final AI-access checkpoint `3183360cec8636dea2252d460fae169ee420c21b`. The remote quota was reached after those files were written; the coordinator saved that checkpoint through Git and independently built, tested, integrated and deployed it. The only local checker correction accepts Windows CRLF frontmatter. Final acceptance documentation is committed and synchronized through the normal main push/fetch check.

## Review and retrospective

Git-only source collaboration worked without manual source-file transfer or another user login. Production build checks were supplemented by actual browser and command execution; the four observed interaction/documentation issues were closed by the original remote author. The site checker now accepts canonical Skill frontmatter on both Windows and Unix line endings. Restart a production preview after rebuilding so it serves the new asset manifest; this operating note belongs in the site maintainer instructions. No unresolved required gate remains.

## Online demo extension (2026-12-05)

Status: delivered and verified on 2026-12-05 (Asia/Shanghai). The owner requested several independently addressable demos usable directly online. Reuse the canonical three example templates and synthetic data at `/demos/project-board/`, `/demos/expense-report/` and `/demos/retrieval-lab/`, linked from the home and example pages. Read-only board/expense reports are built by the real MDDB engine; the lab uses finite browser actions, per-browser persistence, preview, revision checking, reset confirmation and Markdown download. It does not expose a writable server or claim to implement SQLite/filesystem semantics. Build requires Python 3.10+, without adding runtime dependencies to the released product.

Acceptance: all three HTTPS pages and assets must load independently; report filters and empty/reset states must work; lab case/gate/review/check edits must preview/save/read-back, survive refresh, download engine-readable Markdown and reset only after confirmation; failed browser storage must not report saved; mobile navigation must fit; existing docs/AI raw files and the loopback-only API boundary must remain valid. Source is implemented locally in this extension because the earlier remote Claude quota is not yet restored, keeping the established local-first Git workflow.


Extension acceptance evidence: production deployment `32e34ec7-745c-4988-83e5-4f29b700715b` matches accepted source `c529cc3508c1075199c9fa89cc6d1239af9e79f9`. All 23 published pages and 12 selected assets/downloads matched the local build; five raw AI files remained canonical, unknown routes and `/api/resources` remained real 404s. The 470 site checks and three behavioral suites passed, including MDDB round-trip of every finite action, nonwriting preview, persistence replay, stale revision rejection, invalid inputs and failed storage. The actual browser-downloaded Markdown was read by MDDB and contained the edited case, gates, review and signature values. [Docs CI](https://github.com/Peiiii/mddb/actions/runs/47532907981) and [core CI](https://github.com/Peiiii/mddb/actions/runs/47532907871) passed.

Actual public-browser acceptance covered entry-link mouse navigation, owner filtering, expense filtering and totals, lab preview/save/refresh, reset confirmation and keyboard Escape with focus return. Local browser acceptance additionally exercised all four edit actions, download, cancellation, empty filters and clearing filters. A 390px public lab viewport had no document overflow and readable navigation and controls. Review findings (script bootstrap, old localhost links and split inline-link hitboxes) were corrected and the affected paths rechecked before delivery. The three demo URLs are independently usable and shareable; browser history is visitor-local and is not a public Agent API.

Retrospective decision: retain canonical fixture/template reuse and actual browser-to-engine download round-trips. Entry-link hitboxes required an actual mouse check because keyboard navigation and static link checks both passed; the fix is a continuous touch target in the existing theme owner. No global process change or additional skill is needed. Final acceptance records are committed, pushed and verified against the actual main checkout through a fresh fetch.
