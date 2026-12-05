# Releasing

## Normal releases: no interactive npm login

1. Update the Python/npm versions together and choose `alpha` or `latest` in `publishConfig.tag`. Stable Python/npm `0.1.0` corresponds to tag `v0.1.0` and channel `latest`; no prerelease suffix is needed. Prerelease Python `0.1.0a2` corresponds to npm `0.1.0-alpha.2` and channel `alpha`. Version/channel mismatches are rejected before packing.
2. Run the checks from CONTRIBUTING.md, commit locally and push main normally. Require the compatibility checks to pass before tagging.
3. Push the matching `v<package-version>` tag. `.github/workflows/publish.yml` runs the reusable compatibility/build/install matrix, downloads that run's artifacts, and publishes the exact npm archive with GitHub Actions OIDC and provenance.
4. The workflow waits for public registry metadata, provenance and a downloadable archive with matching integrity, performs a cold anonymous registry install (using the bare package name for stable releases, with the resolved version checked) and replays the file/Skill/workspace/API scenarios. It then creates a GitHub Release containing the wheel, source/npm archives, checksums and verification receipt. Metadata may appear before the archive is available on npm's CDN. Default installations may also temporarily resolve an older cached version after the latest alias changes. The verifier retries with a new empty configuration/cache directory within its bounded window and runs scenarios only after the installed package version matches the release.
5. Review the successful Publish run and record the release outcome. A successful upload alone is not the public-installation gate. If a run is interrupted, rerun it on the same tag: an already-published version must match the verified integrity; existing GitHub assets are checked rather than overwritten.

Normal publication uses no personal npm token or interactive npm login. The publishing job rejects `NODE_AUTH_TOKEN`/`NPM_TOKEN`, requires a matching version tag and GitHub OIDC, and has no interactive-auth fallback. Source/repository identity is restricted to `Peiiii/mddb`, `publish.yml`, environment `npm-publish`; the GitHub environment only accepts `v*` tags and has no human approval gate. Forks and ordinary branches cannot publish.

## One-time publisher bootstrap

The package owner configures the relationship once:

```sh
npm trust github @peiiii/mddb --file publish.yml --repo Peiiii/mddb \
  --env npm-publish --allow-publish --yes
```

This account-administration step may require npm's 2FA verification. It is not part of ordinary releases. Keep it outside CI, retain MFA protection, and do not introduce a long-lived publishing token to avoid the setup. Configure only this package/repository/workflow/environment and validate the relationship by actually publishing through that workflow; `npm whoami` is not an OIDC permission check.

The release contract is [designs/alpha-release.md](designs/alpha-release.md). Evidence belongs in [release-verification.md](release-verification.md). Private specs, prior private Git history, credentials and user workspace documents are excluded from public inputs.

## Interactive npm authentication

CLI login and publish authorizations use short-lived, single-use sessions. Open the URL returned by the **current** CLI process immediately. Before handing a page to a person, confirm that the CLI is still in its web-auth flow and that the page shows the matching current session. A live process alone is insufficient: a `Username:` prompt means the client fell back to legacy login, and its earlier web link must not be reused. An “Invalid or Expired Token” page invalidates that link; create a fresh session when ready to use it.

When a browser shows no change after “Use security key”, inspect the native Chrome/password-manager dialog before concluding that authentication is blocked. Use the existing saved credential under the account owner's authorization; request the owner's involvement only for an actual device-presence or biometric confirmation. Keep the active login/publish process paired with that page until the CLI confirms success. Login success and publish authorization are separate checks.

`npm publish` can report that a new package is being processed. Wait for the public version metadata to appear, compare its integrity with the verified archive, and install from the registry with a clean cache before claiming the package is available. Do not turn a processing delay into another version or another publication attempt.
