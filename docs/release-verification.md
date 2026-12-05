# Release verification

## Stable 0.1.0 (passed)

[Release v0.1.0](https://github.com/Peiiii/mddb/releases/tag/v0.1.0) is a normal GitHub Release and the current GitHub Latest Release. npm `latest` resolves to `0.1.0`; users install it with `npm install -g @peiiii/mddb`. Python and npm versions are both `0.1.0`. Source tag: `427a72eb277c0152ba189f277fe5dea15d74f3be`.

- [Candidate CI 47521394526](https://github.com/Peiiii/mddb/actions/runs/47521394526) and the compatibility jobs in [Publish run 47521545504](https://github.com/Peiiii/mddb/actions/runs/47521545504) passed on macOS/Linux, Python 3.10/3.14 and Node 18/22/24. Each job ran 39 Python tests, the CLI specification smoke, two npm launcher tests, distribution builds and isolated wheel/npm file/Skill/workspace/API replay.
- The stable package was published through the existing GitHub Actions OIDC trust with provenance, no personal npm publishing token and no interactive login. Its attestation identifies the tagged source commit, repository and `.github/workflows/publish.yml`. The GitHub Release is neither draft nor prerelease.
- The publishing job performed a cold anonymous install using the **bare package name**, checked the installed version and replayed file read/preview/save/read-back, protected Skill installation, packaged workspace/API and preview/stale-revision rejection. The public [registry verification receipt](https://github.com/Peiiii/mddb/releases/download/v0.1.0/registry-verification.json) records `install_spec: @peiiii/mddb` and version `0.1.0`. An independent local replay with a new empty config/cache also passed all four scenarios.
- All five public Release attachments were downloaded anonymously. Their SHA-256 checksums were checked, and the npm archive SHA-512 matched the registry receipt and public provenance subject. The wheel, source/npm archives, receipt and [SHA256SUMS](https://github.com/Peiiii/mddb/releases/download/v0.1.0/SHA256SUMS) came from the automatic workflow.
- The first publishing attempt caught a stale default install returning the older Alpha even after version/alias metadata had updated; it did not run scenarios against or accept that version. Attempt 2 passed after npm propagation, without another publish or login. The verifier on main now retries stale default resolution with a fresh config/cache, handles bounded transient metadata failures and immediately rejects access-denied responses. A regression covers transient failure → stale package → correct package, proving that only the correct package is replayed. All 40 local tests and the four jobs in [CI run 47522132374](https://github.com/Peiiii/mddb/actions/runs/47522132374) passed after this automation fix.

Stable npm integrity:

```text
sha512-suoq9u9T1kr6tjBHEpwPMmQv8WHzkopHoX2Ba9THTmJv3WhOqyg7EdJ9sMFX9b91uEl3sV6jqL514oMTTgXzuQ==
```

Stable designation changes the release channel, not the documented supported scope: single-file local use, supported Markdown structures, macOS/Linux and Python 3.10+. Python wheels remain distributed on GitHub Releases; PyPI publication has not occurred.

## Alpha 2: trusted automated publication (passed)

Release: [v0.1.0-alpha.2](https://github.com/Peiiii/mddb/releases/tag/v0.1.0-alpha.2), npm `@peiiii/mddb@0.1.0-alpha.2`, Python `0.1.0a2`. Source tag: `4e077ce7f85242db7f4b47799e2c096ffbe727b5`.

- [Publish run 47519924441](https://github.com/Peiiii/mddb/actions/runs/47519924441) passed. Its four compatibility jobs ran 35 Python tests, the CLI specification smoke, npm launcher tests, builds and isolated wheel/npm installation scenarios. The publishing job used GitHub Actions OIDC with empty personal npm tokens; no login or device confirmation was required for the tagged publication.
- npm provenance identifies `Peiiii/mddb`, `.github/workflows/publish.yml`, `refs/tags/v0.1.0-alpha.2`, the source commit above and a GitHub-hosted runner. [Public attestations](https://registry.npmjs.org/-/npm/v1/attestations/@peiiii%2fmddb@0.1.0-alpha.2) match the archive SHA-512.
- The cold public-registry installation used empty npm configurations and a fresh cache. File read/preview/write/read-back, protected Skill installation, packaged workspace/API and preview/stale-revision checks all passed. The [registry receipt](https://github.com/Peiiii/mddb/releases/download/v0.1.0-alpha.2/registry-verification.json) and [SHA256SUMS](https://github.com/Peiiii/mddb/releases/download/v0.1.0-alpha.2/SHA256SUMS) are release assets, alongside the CI-built wheel, source distribution and npm archive.
- All five Release attachments were downloaded anonymously. The wheel, source distribution and npm archive matched the CI artifacts byte-for-byte; the published checksum file and installation receipt were verified independently.
- One-time trust is restricted to this package, repository, workflow and the tag-only `npm-publish` environment. The environment has no human review gate; the repository has no stored npm publishing secret. Publishing guards reject a mismatched tag, wrong artifact/repository and personal npm token fallback.
- Initial publication succeeded, but npm exposed version metadata before its CDN served the archive, so the first two installation attempts failed. Attempt 3 passed after propagation, without republishing or any account interaction, and created the Release automatically. The verifier on main now waits for the canonical archive and matching bytes within its timeout and retains npm failure diagnostics. The real registry replay passed through this readiness gate; two additional regression tests cover delayed availability, altered bytes and access denial. [CI run 47520539051](https://github.com/Peiiii/mddb/actions/runs/47520539051) passed all four jobs with 37 tests after that fix.

Published npm integrity:

```text
sha512-luNjMRV03Lbcp48/mYbBDvs+8fO8VXKxkru1sDSEcLOhqJ7fMKBJhBEKPUyq+WF1O6cJ9eoyfqqDDnH7uEGoLg==
```

Normal future releases follow [releasing.md](releasing.md); they do not repeat the account bootstrap. Python wheels are distributed through GitHub Releases; PyPI publication has not occurred.

## Alpha 1 baseline

Release: [v0.1.0-alpha.1](https://github.com/Peiiii/mddb/releases/tag/v0.1.0-alpha.1). Source tag: `1773384fa363776239733fc0c0285811f19e5649`. Python version: `0.1.0a1`; npm version: `0.1.0-alpha.1`.

Work started 2026-12-05 19:01 Asia/Shanghai. GitHub release, anonymous attachment download and downloaded-package installation were verified by 19:45. Alpha 1 npm registry publication and a cold anonymous installation are now verified; PyPI publication has not occurred.

## Remote compatibility (passed)

[CI run 47515289530](https://github.com/Peiiii/mddb/actions/runs/47515289530) passed all four jobs:

| OS | Python | Node | Result |
| --- | --- | --- | --- |
| Linux | 3.10 | 18 | Passed |
| Linux | 3.14 | 24 | Passed |
| macOS | 3.10 | 22 | Passed |
| macOS | 3.14 | 24 | Passed |

Each job ran all 32 Python tests, the specification-derived CLI smoke, both npm launcher tests, release-input checks, wheel/sdist/npm builds and installation replay outside the checkout. The replay verifies file init/query/dry-run/save/read-back, starter overwrite protection, protected Skill installation, packaged workspace assets and HTTP resource preview/save/read-back with stale-revision rejection.

## Public distribution (passed)

- The public repository contains source, MIT license, English/Chinese README, CLI/API contracts, synthetic examples and the bundled Agent Skill. Private specs, prior private Git history and runtime user documents are excluded.
- Anonymous npm installation from public Git source and the exact release tag succeeded with empty npm configuration, a fresh cache, Git credential configuration disabled and SSH identities disabled.
- The Release contains a wheel, source distribution, npm-format archive and [SHA256SUMS](https://github.com/Peiiii/mddb/releases/download/v0.1.0-alpha.1/SHA256SUMS). Attachments were built locally from the exact CI-verified tag after the CI artifact-download channel was slow; local isolated installation verification passed again before upload.
- All four attachments were downloaded without authentication and matched the originals byte-for-byte. The **downloaded** wheel and npm archive each passed the same isolated installation, file/Skill and workspace/API scenarios.
- Skill Creator validation passed. Relative Markdown links, Python/Node syntax and public-source hygiene checks passed. No credentials, private specifications, local tooling payload or user runtime data was included.

The npm-format archive is installable independently of npm registry publication. Registry status must not be inferred from archive availability. Alpha 1 is now readable at the public registry and its SHA-512 matches the attached archive; its cold installation replay passed. The current package name is `@peiiii/mddb`; Python distribution metadata uses `mddb-agent`.

## Issues found and resolved

- Initial CI found that Python 3.10 cannot clear a SQLite authorizer using `None`; write read-back now installs the existing read-only policy. Core tests passed locally on Python 3.10.18, 3.13.5 and previously 3.14.6, with the final compatibility matrix above.
- Installed macOS workspace startup timed out while the HTTP server performed an unnecessary host reverse lookup. Loopback HTTP startup now skips reverse DNS. A real HTTP test runs with reverse DNS unavailable, and both macOS distribution scenarios passed. The installation probe also has bounded output reading and failure-only stack diagnostics.
- Homebrew Python 3.14.6 on the developer machine had an unrelated venv/ensurepip libexpat mismatch. Local clean-install replay used the existing Python 3.13.5 and an isolated Python 3.10.18; healthy macOS/Linux Python 3.14 runners passed independently.

## Boundaries

The workspace interface is currently Chinese. Native Windows, full CommonMark editing, cross-file transactions and multi-user internet hosting are outside the supported release scope. The prototype browser checks exercised prompt preview and explicit-copy feedback, but did not establish cross-application clipboard read-back. Examples are synthetic; no real retrieval evaluation or financial processing is claimed.

Implementation review found no remaining release-blocking code issue. Product-specific fixes and compatibility checks are kept in the existing code and CI owners; no global agent rule was added. RELEASE-01 through RELEASE-09 are verified for stable 0.1.0, including actual OIDC publication, default anonymous installation and non-prerelease distribution. The Alpha sections above remain historical baseline evidence.
