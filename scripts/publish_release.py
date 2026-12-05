"""Publish a verified tag with GitHub OIDC, then publish its release receipts."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile

from verify_registry import RegistryVerification

ROOT = Path(__file__).resolve().parents[1]


class Release:
    def __init__(self, dist):
        self.dist = Path(dist).resolve()
        self.package = json.loads((ROOT / 'package.json').read_text())
        self.version = self.package['version']
        self.tag = 'v' + self.version
        self.archive = self.dist / f'peiiii-mddb-{self.version}.tgz'

    def check(self):
        assert os.environ.get('GITHUB_REF_NAME') == self.tag, 'Only a matching version tag may publish'
        assert not os.environ.get('NODE_AUTH_TOKEN') and not os.environ.get('NPM_TOKEN'), 'Personal npm tokens are not allowed in this workflow'
        subprocess.run([sys.executable, 'scripts/check_release.py'], cwd=ROOT, check=True)
        with tarfile.open(self.archive) as archive:
            package = json.load(archive.extractfile('package/package.json'))
        assert package['name'] == self.package['name'] and package['version'] == self.version, 'Wrong package artifact'
        assert package['repository']['url'] == 'git+https://github.com/Peiiii/mddb.git', 'Wrong source repository'
        print(f'Preflight passed for {self.tag}', flush=True)

    def run(self):
        self.check()
        assert os.environ.get('ACTIONS_ID_TOKEN_REQUEST_URL') and os.environ.get('ACTIONS_ID_TOKEN_REQUEST_TOKEN'), 'GitHub OIDC is required; interactive login is not a fallback'
        registry = RegistryVerification(self.dist, provenance=True)
        existing = registry.metadata()
        if existing:
            assert existing['dist']['integrity'] == registry.integrity, 'This version already exists with different bytes'
        else:
            subprocess.run(['npm', 'publish', str(self.archive), '--access', 'public', '--tag', self.package['publishConfig']['tag'], '--provenance', '--registry=https://registry.npmjs.org/'], cwd=ROOT, check=True)
        registry.run()
        assets = sorted(list(self.dist.glob('*.whl')) + list(self.dist.glob('*.tar.gz')) + [self.archive, self.dist / 'registry-verification.json'])
        assert len(list(self.dist.glob('*.whl'))) == 1
        sums = self.dist / 'SHA256SUMS'
        sums.write_text(''.join(hashlib.sha256(p.read_bytes()).hexdigest() + '  ' + p.name + '\n' for p in assets))
        assets.append(sums)
        run_url = f'https://github.com/Peiiii/mddb/actions/runs/{os.environ["GITHUB_RUN_ID"]}'
        notes = self.dist / 'release-notes.md'
        notes.write_text(f'''MDDB {self.version}: Markdown database CLI, local workspace and Agent Skill.

```sh
npm install -g @peiiii/mddb@{self.version}
mddb init notebook.md
mddb skill install --target .agents/skills
```

Published to npm with GitHub Actions OIDC, without a stored personal npm token or interactive npm login. Source: `Peiiii/mddb`, workflow: `publish.yml`, environment: `npm-publish`.

[Verified workflow]({run_url}) ran the compatibility matrix, built and installed both distributions, published with provenance, and verified a cold anonymous registry installation including file/Skill and local API read/write checks. The release includes wheel, source/npm archives, SHA-256 checksums and the registry verification receipt. Python wheels are distributed here; PyPI publication has not occurred.

Requires Python 3.10+ on macOS/Linux; the npm launcher also requires Node.js 18+. This release supports single-file, small-data local use with a loopback-only workspace.

Prepared by an AI coding assistant and published automatically by GitHub Actions on the repository owner's authorization.
''')
        present = subprocess.run(['gh', 'release', 'view', self.tag, '--repo', 'Peiiii/mddb'], capture_output=True).returncode == 0
        if present:
            remote = json.loads(subprocess.check_output(['gh', 'api', f'repos/Peiiii/mddb/releases/tags/{self.tag}']))
            existing = {asset['name']: asset for asset in remote['assets']}
            for asset in assets:
                if asset.name in existing:
                    assert existing[asset.name].get('digest') == 'sha256:' + hashlib.sha256(asset.read_bytes()).hexdigest(), 'Existing release asset differs; no overwrite performed'
                else:
                    subprocess.run(['gh', 'release', 'upload', self.tag, str(asset), '--repo', 'Peiiii/mddb'], check=True)
            subprocess.run(['gh', 'release', 'edit', self.tag, '--repo', 'Peiiii/mddb', '--notes-file', str(notes)], check=True)
        else:
            command = ['gh', 'release', 'create', self.tag, *map(str, assets), '--repo', 'Peiiii/mddb', '--verify-tag', '--title', 'MDDB ' + self.version, '--notes-file', str(notes)]
            if '-' in self.version:
                command.append('--prerelease')
            subprocess.run(command, check=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--dist', type=Path, default=ROOT / 'dist')
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    release = Release(args.dist)
    release.check() if args.check else release.run()
