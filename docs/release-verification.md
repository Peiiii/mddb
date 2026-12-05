# Alpha verification

Release candidate: Python `0.1.0a1`, npm `0.1.0-alpha.1`. Work started 2026-12-05 19:01 Asia/Shanghai.

The core was promoted from a working local prototype. This release moves the workspace/API and static assets into the installable package, adds a dependency-free npm launcher, starter creation and explicit Skill installation, and replays the behavior outside the source checkout.

## Local evidence (passed)

- Python 3.14.6: all 31 core/parser/storage/HTTP/distribution command tests passed; specification-derived CLI smoke passed.
- Starter overwrite protection, Skill idempotence/customization protection and seed preservation passed.
- Node 25.6.1: both npm launcher tests passed (cwd/literal arguments/exit codes and missing-Python diagnostics).
- Python 3.13.5: wheel and npm archive inspection plus both isolated installs passed. Each replayed init/query/dry-run/save/read-back, protected Skill installation, packaged workspace/assets, resource API preview/save and stale-revision rejection.
- Skill Creator validation passed. Node syntax, Python compileall and release-input checks passed.

## Remote/public evidence (pending)

- Initial CI found a Python 3.10 incompatibility in `set_authorizer(None)`. Replacing it with the existing read-only policy preserves the guard and works on Python 3.10; all31 tests now also pass locally on Python 3.10.18 and 3.13.5. The installed-service probe was changed from OS-specific pipe selectors to a bounded reader thread with startup diagnostics; the remote installation replay is being rerun.
- Public-source npm installation succeeded with an empty npm config, fresh cache, Git credential configuration disabled and SSH identities disabled. The installed CLI then passed the file and local API scenarios.
- The HTTP server now skips unnecessary reverse-DNS lookup on bind. A real loopback HTTP test passes with reverse DNS disabled; all32 tests and both installed artifact scenarios pass locally on Python 3.10.18. macOS runner startup is still being verified, with timed installed-package stack diagnostics available if it fails.
- Remote macOS/Linux and Python/Node compatibility matrix.
- Public GitHub source, release assets, anonymous install, and registry status recorded separately.

The interface remains Chinese. Native Windows is outside the Alpha contract. Cross-application clipboard read-back was not established in the prototype browser tool; the UI preview and explicit-copy interaction was exercised locally. No source checkout test is substituted for distribution installation evidence.

Local environment note: Homebrew Python 3.14.6 could run MDDB tests, but its venv/ensurepip failed due to a system libexpat symbol mismatch. The local clean-install replay used the existing Python 3.13.5 instead. This is recorded separately from package behavior; healthy Python 3.14 environments remain part of remote CI.
