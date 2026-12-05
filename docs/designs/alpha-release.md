# Alpha release contract

Status: RELEASE-01 through RELEASE-07 passed. Alpha 2 is public on npm and GitHub, published through GitHub Actions OIDC with verified provenance, cold anonymous installation and automatic release assets. Current release: Python `0.1.0a2`, npm/Git tag `0.1.0-alpha.2` / `v0.1.0-alpha.2`.

Result: a public, installable CLI, local workspace and Agent Skill with reproducible examples. The public repository is the product source owner. Private exploration specifications, browser records, credentials and user runtime documents are not release inputs.

## Acceptance

- RELEASE-01: core regressions and the CLI scenario pass on macOS and Linux, including supported Python versions.
- RELEASE-02: build wheel/sdist and npm archive; inspect the contents; install wheel and npm archive outside the checkout; execute init → query → dry-run → save → read-back.
- RELEASE-03: the installed workspace serves its packaged assets and revision-bound API; preview does not write, save persists, stale revision fails.
- RELEASE-04: the bundled Skill installs into an explicit target, references remain available, identical reinstall is harmless and modified content is protected. Execute its documented file/resource scenarios on synthetic data.
- RELEASE-05: public README, license, command/API docs, synthetic examples, contribution instructions and CI are usable without private context.
- RELEASE-06: publish source and versioned GitHub release assets, verify public retrieval/install. Publish npm to the available account scope when registry authentication is available; report the exact registry state separately from downloadable npm-format artifacts. Do not describe an archive as a registry publication.

## Approach and boundaries

Reuse the standard-library Python engine. npm is a dependency-free Node launcher which starts this same bundled core and clearly requires Python. Move the local workspace/assets into the Python package; keep domain examples outside the engine. The Skill is authored once under `skills/mddb` and included in both distributions. Keep loopback-only service defaults, list/table type separation, source-byte protection and revision conflicts.

Target is Alpha, not cross-file transactions, full Markdown editing, multiplayer hosting or native Windows support. Build and test before public pushes/releases. The release is MIT licensed. Publishing and account sign-in are explicitly authorized for this release; platform-enforced human authentication remains an external dependency.

## Checkpoints

Work started 2026-12-05 19:01 Asia/Shanghai. Owner: current assistant. First checkpoint: account access, naming and packaging shape. Next: clean installation plus remote CI; then public release and registry verification. Authentication blocks only dependent publication, not local implementation, CI or downloadable artifacts. Exact evidence is maintained in `docs/release-verification.md`; do not infer completed registry publishing from GitHub success.

## No repeated publisher login (2026-12-05 user requirement)

RELEASE-07: normal future releases use GitHub Actions OIDC from `Peiiii/mddb`, `publish.yml`, environment `npm-publish`, restricted to version tags. No stored personal npm token, interactive npm login or device approval is part of an ordinary release. Configure the trust once with the current account session and verify it through a real Alpha 2 publication, public provenance, cold anonymous registry installation and automatic GitHub release assets. A configuration or whoami result alone does not satisfy this gate.
