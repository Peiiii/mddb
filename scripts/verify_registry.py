"""Verify public metadata, archive identity and a cold registry installation."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import time
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

from verify_install import InstalledVerification

ROOT = Path(__file__).resolve().parents[1]


class RegistryVerification:
    def __init__(self, dist, timeout=600, provenance=False):
        self.dist = Path(dist).resolve()
        self.package = json.loads((ROOT / 'package.json').read_text())
        self.name = self.package['name']
        self.version = self.package['version']
        self.archive = self.dist / f'peiiii-mddb-{self.version}.tgz'
        self.integrity = 'sha512-' + base64.b64encode(hashlib.sha512(self.archive.read_bytes()).digest()).decode()
        self.timeout = timeout
        self.provenance = provenance

    def metadata(self):
        url = 'https://registry.npmjs.org/' + quote(self.name, safe='@') + '/' + self.version + '?verify=' + str(time.time_ns())
        try:
            with urlopen(Request(url, headers={'Cache-Control': 'no-cache'}), timeout=20) as response:
                return json.load(response)
        except HTTPError as error:
            if error.code == 404:
                return None
            raise

    def run(self):
        deadline = time.monotonic() + self.timeout
        while True:
            metadata = self.metadata()
            if metadata:
                assert metadata['dist']['integrity'] == self.integrity, 'Published archive differs from verified artifact'
                if (not self.provenance or metadata['dist'].get('attestations', {}).get('provenance')) and self.tarball_ready(metadata):
                    break
            assert time.monotonic() < deadline, 'Registry processing did not finish within the verification window'
            print(f'Waiting for public registry metadata/provenance/archive: {self.name}@{self.version}', flush=True)
            time.sleep(10)
        with tempfile.TemporaryDirectory(prefix='mddb-registry-') as folder:
            root = Path(folder)
            config = root / 'empty.npmrc'
            config.write_text('registry=https://registry.npmjs.org/\n')
            subprocess.run(['npm', '--userconfig', str(config), '--globalconfig', str(root / 'empty-global.npmrc'), '--cache', str(root / 'cache'), 'install', '--prefix', str(root / 'install'), '--no-audit', '--no-fund', self.name + '@' + self.version], check=True, timeout=120)
            app = InstalledVerification(root / 'install/node_modules/.bin/mddb', root / 'scenario')
            report = dict(app.file_flow(), **app.workspace_flow())
        receipt = {'package': self.name, 'version': self.version, 'integrity': self.integrity,
                   'registry': 'https://registry.npmjs.org/', 'anonymous_install': True,
                   'attestations': metadata['dist'].get('attestations'), 'checks': report}
        (self.dist / 'registry-verification.json').write_text(json.dumps(receipt, indent=2))
        print(json.dumps(receipt, indent=2))
        return receipt

    def tarball_ready(self, metadata):
        # npm may expose version metadata before its CDN serves the archive.
        try:
            with urlopen(Request(metadata['dist']['tarball'], headers={'Cache-Control': 'no-cache'}), timeout=20) as response:
                integrity = 'sha512-' + base64.b64encode(hashlib.sha512(response.read()).digest()).decode()
        except HTTPError as error:
            if error.code in (404, 408, 429, 500, 502, 503, 504):
                return False
            raise
        except (URLError, TimeoutError):
            return False
        assert integrity == self.integrity, 'Downloaded registry archive differs from verified artifact'
        return True


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--dist', type=Path, default=ROOT / 'dist')
    parser.add_argument('--timeout', type=int, default=600)
    parser.add_argument('--provenance', action='store_true')
    args = parser.parse_args()
    RegistryVerification(args.dist, args.timeout, args.provenance).run()
