"""Install real wheel/npm artifacts outside the checkout and replay public flows."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import queue
import subprocess
import sys
import tarfile
import tempfile
import threading
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import Request, urlopen
import zipfile

ROOT = Path(__file__).resolve().parents[1]


class InstalledVerification:
    def __init__(self, cli, directory):
        self.cli = [str(cli)]
        self.directory = Path(directory)
        self.directory.mkdir(parents=True)
        self.env = dict(os.environ, MDDB_PYTHON=sys.executable)
        self.env.pop('PYTHONPATH', None)

    def run(self, *args, code=0):
        result = subprocess.run(self.cli + list(args), cwd=self.directory, env=self.env, capture_output=True, text=True, timeout=30)
        assert result.returncode == code, (args, result.returncode, result.stderr)
        return result.stdout

    def view_flow(self):
        skill = self.directory / 'agent-skills' / 'mddb'
        assert list(skill.parent.rglob('SKILL.md')) == [skill / 'SKILL.md']
        assert (skill / 'references/views.md').is_file()
        assert (skill / 'references/contracts.md').is_file()
        assert (skill / 'references/acceptance.md').is_file()
        self.run('views', 'init', 'views/my layout')
        found = json.loads(self.run('views', 'list', 'views'))
        assert any(Path(entry['view']).name == 'my layout' for entry in found)
        source = self.directory / 'starter.md'
        self.run('init', str(source))
        args = [str(source), '--view', 'views/my layout']
        assert json.loads(self.run('views', 'check', *args))['rows'] == {'tasks': 2}
        self.run('render', *args, '-o', 'preview.html')
        assert 'Test the CLI' in (self.directory / 'preview.html').read_text(encoding='utf-8')
        return {'view_skill_scaffold_and_render': 'passed'}

    def file_flow(self):
        self.run('--version')
        self.run('init', 'notes with spaces.md')
        file = self.directory / 'notes with spaces.md'
        original = file.read_bytes()
        assert json.loads(self.run('query', file.name, 'SELECT status FROM tasks WHERE id=1', '--format', 'json')) == [{'status': 'TODO'}]
        sql = "UPDATE tasks SET status='DONE' WHERE id=1"
        assert self.run('exec', file.name, sql, '--dry-run')
        assert file.read_bytes() == original
        self.run('exec', file.name, sql)
        assert json.loads(self.run('query', file.name, 'SELECT status FROM tasks WHERE id=1', '--format', 'json')) == [{'status': 'DONE'}]
        assert file.read_bytes().split(b'<!-- mddb:table')[0] == original.split(b'<!-- mddb:table')[0]
        assert file.read_bytes().split(b'## Sign-off')[1] == original.split(b'## Sign-off')[1]
        self.run('init', file.name, code=1)
        self.run('skill', 'install', '--target', 'agent-skills')
        self.run('skill', 'install', '--target', 'agent-skills')
        skill = self.directory / 'agent-skills/mddb/SKILL.md'
        assert (skill.parent / 'references/resources.md').is_file()
        skill.write_text('User changes must survive', encoding='utf-8')
        self.run('skill', 'install', '--target', 'agent-skills', code=1)
        assert skill.read_text() == 'User changes must survive'
        return {'file_read_preview_write_verify': 'passed', 'skill_install_protection': 'passed'}

    def startup_diagnostics(self):
        """On failure only, get a timed Python stack from the installed package."""
        cli = Path(self.cli[0]).resolve()
        bootstrap = 'import faulthandler,sys;faulthandler.dump_traceback_later(5);'
        if cli.suffix == '.js':
            python = sys.executable
            bootstrap += 'sys.path.insert(0,sys.argv.pop(1));'
            prefix = [str(cli.parents[1])]
        else:
            python = str(cli.parent / 'python')
            prefix = []
        bootstrap += 'from mddb.cli import main;sys.exit(main())'
        command = [python, '-I', '-c', bootstrap] + prefix + ['workspace', '--directory', 'workspace', '--port', '0']
        try:
            result = subprocess.run(command, cwd=self.directory, env=self.env, capture_output=True, text=True, timeout=8)
            return result.stdout + result.stderr
        except subprocess.TimeoutExpired as error:
            return ''.join(part.decode(errors='replace') if isinstance(part, bytes) else (part or '') for part in (error.stdout, error.stderr))

    def workspace_flow(self):
        process = subprocess.Popen(self.cli + ['workspace', '--directory', 'workspace', '--seed', '--port', '0'], cwd=self.directory, env=self.env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        lines = queue.Queue()
        reader = threading.Thread(target=lambda: lines.put(process.stdout.readline()), daemon=True)
        reader.start()
        try:
            try:
                origin = lines.get(timeout=30).strip()
            except queue.Empty:
                raise AssertionError('Installed workspace did not print its URL within 30 seconds')
            assert origin.startswith('http://127.0.0.1:'), origin

            def call(path, payload=None):
                req = Request(origin + path, data=json.dumps(payload).encode() if payload is not None else None, headers={'Content-Type': 'application/json'})
                try:
                    with urlopen(req, timeout=10) as response:
                        return response.status, json.load(response)
                except HTTPError as error:
                    with error:
                        return error.code, json.load(error)

            with urlopen(origin, timeout=10) as response:
                html = response.read().decode()
                assert 'aiPromptPreview' in html and 'copyPrompt' in html
            files = call('/api/files')[1]['files']
            assert len(files) >= 3
            name = files[0]
            document = call('/api/document?name=' + quote(name))[1]
            block = next(b for b in document['document']['blocks'] if b['kind'] in ('list', 'tasks'))
            status, registered = call('/api/resources', {'file': name, 'revision': document['revision'], 'block': block['id']})
            assert status == 200
            api = registered['resources'][0]['api_url']
            current = call(api)[1]
            data_file = self.directory / 'workspace' / name
            before = hashlib.sha256(data_file.read_bytes()).hexdigest()
            payload = {'action': 'item_add', 'revision': current['revision'], 'title': 'Installed API memo', 'body': 'Verified from the distributed artifact.', 'done': None}
            assert call(api + '/preview', payload)[0] == 200
            assert hashlib.sha256(data_file.read_bytes()).hexdigest() == before
            assert call(api, payload)[0] == 200
            assert call(api, payload)[0] == 409
            saved = call(api)[1]
            assert saved['document']['blocks'][0]['items'][-1]['text'] == 'Installed API memo'
            prompt = call(api + '/prompt')[1]['prompt']
            assert 'item_add' in prompt and 'row_add' not in prompt
            return {'packaged_workspace_and_api': 'passed', 'preview_and_stale_revision': 'passed'}
        except Exception:
            process.terminate()
            _, stderr = process.communicate(timeout=10)
            print(f'Workspace startup diagnostics ({self.cli[0]}): {stderr}', file=sys.stderr)
            print(self.startup_diagnostics(), file=sys.stderr)
            raise
        finally:
            if process.poll() is None:
                process.terminate()
            try:
                process.communicate(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.communicate()


def audit(names):
    for name in names:
        parts = Path(name).parts
        assert not any(p in ('.git', '.agents', '.local', '__pycache__', 'node_modules', 'specs') for p in parts), name
        assert not name.endswith(('.pyc', '.pyo')) and '/.env' not in name, name


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--dist', type=Path, default=ROOT / 'dist')
    args = parser.parse_args()
    dist = args.dist.resolve()
    wheel, = dist.glob('*.whl')
    npm, = dist.glob('peiiii-mddb-*.tgz')
    with zipfile.ZipFile(wheel) as archive:
        names = archive.namelist()
        audit(names)
        assert 'mddb/assets/workspace/index.html' in names and 'mddb/bundled_skill/SKILL.md' in names
    with tarfile.open(npm) as archive:
        names = archive.getnames()
        audit(names)
        assert 'package/skills/mddb/SKILL.md' in names and 'package/mddb/assets/workspace/index.html' in names
    with tempfile.TemporaryDirectory(prefix='mddb-installed-') as folder:
        root = Path(folder)
        venv = root / 'venv'
        subprocess.run([sys.executable, '-m', 'venv', str(venv)], check=True, capture_output=True)
        subprocess.run([str(venv / 'bin/python'), '-m', 'pip', 'install', '--no-index', '--no-deps', str(wheel)], check=True, capture_output=True)
        prefix = root / 'npm'
        subprocess.run(['npm', 'install', '--prefix', str(prefix), '--ignore-scripts', '--no-audit', '--no-fund', str(npm)], check=True, capture_output=True, timeout=60)
        report = {}
        for name, cli in [('wheel', venv / 'bin/mddb'), ('npm', prefix / 'node_modules/.bin/mddb')]:
            installed = InstalledVerification(cli, root / ('verify-' + name))
            report[name] = dict(installed.file_flow(), **installed.view_flow(), **installed.workspace_flow())
        print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
