# Contributing

Use Python 3.10+ on macOS/Linux and Node.js 18+ for the npm launcher tests. There are no Python runtime dependencies. Fork, create a branch, make a focused change and open a pull request.

Run `python3 -m unittest discover -s tests -v`, `bash tests/spec-smoke.sh`, `node --test tests/npm.test.mjs`, and `python3 scripts/check_release.py`. Release changes should also pass `uv build`, `npm pack --pack-destination dist` and `python3 scripts/verify_install.py`.

Keep Markdown as the source of truth. A parser/edit change should include a behavior test for preserving bytes outside its target and rejecting stale writes where relevant. List entries and table rows are separate contracts. Unsupported syntax must remain readable without execution or silent deletion. Keep examples synthetic and separate from core rules.

Report bugs with the MDDB/Python/OS versions, a minimal non-sensitive Markdown file, the command or HTTP action and expected/actual results. Do not put credentials or private documents in issues. For a potential security vulnerability, use the repository's private vulnerability reporting channel when available, rather than posting an exploit against real user data.
