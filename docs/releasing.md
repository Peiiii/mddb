# Releasing

1. Update the Python and npm versions together. Python `0.1.0a1` corresponds to npm `0.1.0-alpha.1` and Git tag `v0.1.0-alpha.1`.
2. Run the checks from CONTRIBUTING.md, build wheel/sdist and npm archive, and run `python3 scripts/verify_install.py` outside-checkout installation verification.
3. Review archive contents and the public diff. Commit locally, push main normally and require the remote CI matrix to pass. Use its `release-distributions` artifact, or build locally from the exact CI-verified tag and rerun isolated installation verification, when producing a GitHub Release.
4. Tag the verified main commit, publish a prerelease on GitHub with the wheel, sdist, npm archive and SHA-256 checksums, then verify anonymous download and installation.
5. When authenticated to the corresponding registry account, publish the same verified npm archive with `npm publish ARCHIVE --access public --tag alpha`. Python registry publishing uses the `mddb-agent` distribution name. Keep tokens out of Git; prefer registry-supported trusted publishing for future automation after the publisher has been configured.
6. Verify registry metadata and install the published version in a clean directory. Release notes must distinguish public GitHub source/assets from actual npm/PyPI publication.

The release contract is [designs/alpha-release.md](designs/alpha-release.md). Record concrete evidence in [release-verification.md](release-verification.md). No user workspace data, private specs, authentication files, local AI-tool payloads or previous private Git history are part of the public release.
