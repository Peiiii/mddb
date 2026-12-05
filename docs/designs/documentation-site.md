# MDDB documentation site

Status: in progress. Contract ID: `mddb-documentation-site`, revision 1. Source: the owner's 2026-12-05 request for a documentation site on the existing Cloudflare subdomain, implemented by remote Claude Code using the remote machine's existing GitHub login. The owner confirmed Git repository collaboration is allowed; manual source-file transfer is not the collaboration mechanism.

Result: a publicly usable documentation site for the normal MDDB release, with accurate installation and human/agent workflows. The remote Claude Code session implements and pushes a dedicated `codex/mddb-docs-site` branch. The local coordinator independently reviews, builds, integrates and deploys it. Use Git for source movement; keep credentials and machine/session details out of the public repository.

## Design and boundaries

- Keep the site in an isolated subdirectory with its own dependencies and build output. The root npm launcher remains dependency-free and Python remains standard-library-only. Do not change engine behavior for this task.
- Chinese is the primary reading path. Provide a clear introduction, quickstart, local workspace, structured lists/tasks versus tables, CLI/Markdown reference, resource API, Agent Skill and the three synthetic example applications. Use the existing README, `docs/cli.md`, `docs/resource-api.md`, `skills/mddb` and actual source as authorities. Avoid an independently drifting copy of the API/CLI contract.
- Choose a maintainable static documentation framework and usable visual design. Provide navigation, local search, readable code blocks, mobile navigation, external repository/npm links and honest error pages. The implementer owns framework and visual choices within these outcomes.
- Explain Python 3.10+, Node 18+ for the npm launcher, macOS/Linux, the normal `npm install -g @peiiii/mddb` command and the existing GitHub Python distribution. Do not claim PyPI publication or native Windows engine support.
- The public site serves documentation only. The workspace/resource API remains local to the reader's machine. Stable resource IDs, list entry versus table record actions, explicit preview/save/read-back and revision conflicts must be described correctly. Do not publish private exploration specs, user documents or real workspace data.
- Deployment target: `mddb-docs.15353764479037.workers.dev`, new Worker `mddb-docs`, using the coordinator's existing Cloudflare login. No new login, domain purchase or replacement of other Workers is planned. Keep deployment reproducible with a checked-in static-assets configuration and documented commands.

## Active acceptance

| ID | Required | Status | Observable gate |
| --- | --- | --- | --- |
| DOCS-01 | true | not-run | Introduction and quickstart let a new reader install stable MDDB, initialize/query/preview/save/read-back, and start the local workspace. |
| DOCS-02 | true | not-run | Human workspace and Agent/Skill guides accurately separate lists/tasks from tables and explain local resource URLs, preview and revision conflicts. |
| DOCS-03 | true | not-run | CLI/API reference and three synthetic examples agree with canonical repository content; internal navigation and cross-links resolve. |
| DOCS-04 | true | not-run | Search finds real documentation, code copying works, and desktop/mobile navigation and reading are usable. |
| DOCS-05 | true | not-run | Clean dependency install, production build and appropriate site checks pass without changing engine/package dependency contracts. |
| DOCS-06 | true | not-run | Public HTTPS serves the expected site, assets and deep links on the target Worker; unknown paths return a real 404. |
| DOCS-07 | true | not-run | Implementation arrives through the remote author's Git branch, independent review has no blocking finding, and the local main checkout is synchronized with origin/main. |

Remote completion is a handoff for independent acceptance, not the final completion gate. Findings go back to the same remote session. Record final evidence and deployment outcomes here; retain private session/log/host checkpoints only under ignored `.local/`.
