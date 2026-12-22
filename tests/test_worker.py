import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from mddb.namespace import Namespace
from mddb.worker import respond


ROOT = Path(__file__).resolve().parents[1]


class WorkerTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.file = Path(directory.name) / 'notes space.md'
        source = (ROOT / 'mddb/assets/quickstart.md').read_bytes()
        self.original = b'\xef\xbb\xbf' + source.replace(b'\n', b'\r\n')
        self.file.write_bytes(self.original)

    def request(self, op, **params):
        return {'op': op, 'params': {'filePath': str(self.file), **params}}

    def run_worker(self, *requests):
        lines = [json.dumps(dict(request, id=i)) if isinstance(request, dict) else request
                 for i, request in enumerate(requests)]
        process = subprocess.run(
            [sys.executable, '-m', 'mddb', 'worker'], cwd=ROOT, timeout=10,
            input=''.join(line + '\n' for line in lines).encode(), capture_output=True)
        self.assertEqual(process.returncode, 0, process.stderr)
        self.assertEqual(process.stderr, b'')
        replies = [json.loads(line) for line in process.stdout.splitlines()]
        self.assertEqual(len(replies), len(lines))
        for i, reply in enumerate(replies):
            self.assertEqual(reply['id'], i if isinstance(requests[i], dict) else None)
        return replies

    def test_reads_and_eof(self):
        self.assertEqual(self.run_worker(), [])
        inspect, tables, rows, status, dump = [r['result'] for r in self.run_worker(
            self.request('inspect'), self.request('tables'),
            self.request('query', sql='SELECT id, title FROM tasks WHERE id=1'),
            self.request('get', path='meta.status'), self.request('dump'))]
        self.assertIn({'path': 'lists.signoff', 'kind': 'list', 'detail': '0/2'}, inspect)
        self.assertEqual(tables, ['tasks'])
        self.assertEqual(rows, [{'id': 1, 'title': 'Test the CLI'}])
        self.assertEqual(status, 'DRAFT')
        self.assertEqual(list(dump['tables']), tables)
        self.assertEqual(dump['lists']['signoff'][0], {'done': False, 'text': 'Tests pass'})

    def test_previews_preserve_bytes_and_commits_read_back(self):
        edits = [
            self.request('set', path='sections.summary', value='Résumé\n第二行'),
            self.request('exec', sql="UPDATE tasks SET status='DONE' WHERE id=1"),
            self.request('list', action='check', name='signoff', text='Tests pass'),
        ]
        previews = self.run_worker(*[self.request(e['op'], **e['params'], dryRun=True) for e in edits])
        for reply, change in zip(previews, ['+Résumé', 'DONE', '+- [x] Tests pass']):
            self.assertTrue(reply['ok'], reply)
            self.assertIn(change, reply['result'])
        self.assertEqual(self.file.read_bytes(), self.original)
        replies = self.run_worker(*edits, self.request('dump'))
        self.assertEqual([r['result'] for r in replies[:3]], ['', '', ''])
        data = replies[3]['result']
        self.assertEqual(data['sections']['summary'], 'Résumé\r\n第二行')
        self.assertEqual(data['tables']['tasks']['rows'][0]['status'], 'DONE')
        self.assertTrue(data['lists']['signoff'][0]['done'])
        self.assertTrue(self.file.read_bytes().startswith(self.original.split(b'<!-- mddb:section')[0]))
        self.assertTrue(self.file.read_bytes().endswith(self.original.split(b'Review complete')[1]))

    def test_errors_are_isolated_and_never_write(self):
        replies = self.run_worker(
            '{', '[]', self.request('bad'), self.request('get', path='meta.missing'),
            self.request('list', action='delete', name='signoff', text='Tests pass'),
            self.request('query', sql='DELETE FROM tasks'),
            self.request('set', path='meta.status', value='bad', dryRun='false'),
            self.request('set', path='meta.status', value='bad', json=True),
            self.request('tables'))
        for reply in replies[:-1]:
            self.assertFalse(reply['ok'])
            self.assertTrue(reply['error']['code'])
            self.assertTrue(reply['error']['message'])
        self.assertEqual(replies[-1]['result'], ['tasks'])
        self.assertEqual(self.file.read_bytes(), self.original)

    def test_stale_write_cannot_overwrite_an_external_edit(self):
        original_set = Namespace.set

        def race(ns, path, value):
            candidate = original_set(ns, path, value)
            self.file.write_bytes(self.original + b'external edit')
            return candidate

        request = self.request('set', path='meta.status', value='READY')
        with patch.object(Namespace, 'set', race):
            reply = json.loads(respond(json.dumps(dict(request, id='edit')).encode()))
        self.assertEqual(reply['id'], 'edit')
        self.assertEqual(reply['error']['code'], 'ConflictError')
        self.assertEqual(self.file.read_bytes(), self.original + b'external edit')
