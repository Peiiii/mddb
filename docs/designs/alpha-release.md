# Public release contract

Status: stable `0.1.0` is public on npm `latest` and GitHub Latest Release. RELEASE-01 through RELEASE-09 passed; evidence and prior Alpha history are retained in `docs/release-verification.md`.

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

The supported scope is single-file local use with the documented parser and API; cross-file transactions, full Markdown editing, multiplayer hosting and native Windows support are not provided by this release. Build and test before public pushes/releases. The release is MIT licensed. Publishing and account sign-in are explicitly authorized for this release; platform-enforced human authentication remains an external dependency.

## Checkpoints

Work started 2026-12-05 19:01 Asia/Shanghai. Owner: current assistant. First checkpoint: account access, naming and packaging shape. Next: clean installation plus remote CI; then public release and registry verification. Authentication blocks only dependent publication, not local implementation, CI or downloadable artifacts. Exact evidence is maintained in `docs/release-verification.md`; do not infer completed registry publishing from GitHub success.

## No repeated publisher login (2026-12-05 user requirement)

RELEASE-07: normal future releases use GitHub Actions OIDC from `Peiiii/mddb`, `publish.yml`, environment `npm-publish`, restricted to version tags. No stored personal npm token, interactive npm login or device approval is part of an ordinary release. Configure the trust once with the current account session and verify it through a real Alpha 2 publication, public provenance, cold anonymous registry installation and automatic GitHub release assets. A configuration or whoami result alone does not satisfy this gate.

## Active stable release acceptance

Contract ID: `mddb-public-release`. Parent goal: install and use the normal public MDDB release without opting into a prerelease channel or repeating publisher login. Revision: 2, user-confirmed scope change on 2026-12-05 (“就正常的不行吗？”). Version `0.1.0` is the maintainer choice for the first normal release; it does not expand the documented local-use capabilities or claim support for unimplemented features.

The design reuses the same core and OIDC workflow. Coordinate Python/npm versions, publish to `latest`, keep GitHub Release outside prerelease status, reject channel mistakes before packing, and prove default package resolution with empty npm configuration and a fresh cache. No manual login fallback, moving old tags or republishing immutable versions.

| Required ID | Required | Status | Current evidence / completion gate |
| --- | --- | --- | --- |
| RELEASE-01 | true | passed | Candidate CI 47521394526 and Publish 47521545504 passed all four compatibility jobs, each with 39 tests and CLI/npm smoke. |
| RELEASE-02 | true | passed | Tagged stable wheel/npm artifacts built and installed outside the checkout in all CI environments. |
| RELEASE-03 | true | passed | Stable installed workspace/API, preview/save/read-back and stale-revision checks passed in CI and independent local registry replay. |
| RELEASE-04 | true | passed | Stable wheel/npm and public default installation passed Skill protection and file scenarios. |
| RELEASE-05 | true | passed | Normal installation docs, package metadata, wording and links reviewed; documented local-use scope retained. |
| RELEASE-06 | true | passed | Five public Release assets anonymously retrieved; checksums, npm integrity and provenance source verified. |
| RELEASE-07 | true | passed | Stable Publish run 47521545504 passed using existing OIDC trust with no interactive login or personal npm token. |
| RELEASE-08 | true | passed | Python/npm `0.1.0`, public npm `latest` and non-prerelease GitHub Latest Release `v0.1.0` agree. |
| RELEASE-09 | true | passed | Cold bare-package install resolved `0.1.0`; all four scenarios passed in CI and independent local replay. |

The previous core evidence remains useful baseline evidence; it does not replace the new distribution and channel checks. Review: the candidate changes packaging/release verification and documentation, not runtime storage or user files. The stable default must be proved before completion.
