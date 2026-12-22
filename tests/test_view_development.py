import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path

from mddb.cli import main
from mddb.skill import install

SOURCE = Path(__file__).resolve().parents[1] / 'tests/fixtures/studio/studio.md'


class Authoring(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def cli(self, *args, code=0):
        with redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()) as err:
            self.assertEqual(main(list(map(str, args))), code, err.getvalue())
        return out.getvalue()

    def test_add_switch_and_protect(self):
        first, second = self.root/'a', self.root/'b'
        original = SOURCE.read_bytes()
        for folder in [first, second]:
            self.cli('views', 'init', folder, '--from', SOURCE.parent)
            path = folder/'index.html'
            path.write_text(path.read_text().replace('MDDB View', 'design-' + folder.name))
            self.cli('views', 'init', folder, code=1)
            result = json.loads(self.cli('views', 'check', SOURCE, '--view', folder))
            self.assertEqual(result['rows'], {'items': 4, 'venues': 2})
            out = self.root/(folder.name + '.html')
            self.cli('render', SOURCE, '--view', folder, '-o', out)
            self.assertIn('design-' + folder.name, out.read_text())
            self.assertIn('林间小路', out.read_text())
            self.assertNotIn('林间小路', path.read_text())
        listing = json.loads(self.cli('views', 'list', self.root))
        self.assertEqual([Path(item['view']).name for item in listing], ['a', 'b'])
        self.assertEqual(SOURCE.read_bytes(), original)

    def test_default_is_quickstart_and_names_are_local(self):
        self.assertEqual(json.loads(self.cli('views', 'list', self.root)), [])
        source = self.root/'notebook.md'
        self.cli('init', source)
        folder = self.root/'custom'
        self.cli('views', 'init', folder)
        self.assertEqual(json.loads(self.cli('views', 'check', source, '--view', folder))['rows'], {'tasks': 2})
        self.assertFalse((folder/'zh.json').exists())

    def test_custom_contract_and_binding(self):
        config = self.root/'books.json'
        config.write_text('{"version":1,"tables":{"books":{"title":"text"}}}')
        folder = self.root/'library'
        self.cli('views', 'init', folder, '--from', config)
        (folder/'zh.json').write_text('{"books":{"table":"书单","fields":{"title":"书名"}}}')
        src = self.root/'books.md'
        src.write_text('## 书单\n\n| 书名 |\n| --- |\n| 诗经 |\n')
        args = ['views', 'check', src, '--view', folder]
        self.cli(*args, code=1)
        self.assertEqual(json.loads(self.cli(*args,'--bind','zh'))['rows'], {'books': 1})
        (folder/'index.html').write_text('No slot')
        self.cli(*args, '--bind', 'zh', code=1)
        self.assertFalse((folder/'output.html').exists())

    def test_one_skill_includes_view_guides(self):
        skill = install(self.root)
        self.assertEqual(list(self.root.resolve().rglob('SKILL.md')), [skill/'SKILL.md'])
        self.assertEqual(install(self.root), skill)
        for guide in ('resources', 'views', 'contracts', 'acceptance'):
            self.assertTrue((skill/'references'/f'{guide}.md').is_file())
        ref = skill/'references/contracts.md'
        ref.write_text('personal')
        with self.assertRaises(FileExistsError):
            install(self.root)
        self.assertEqual(ref.read_text(), 'personal')

    def test_reference_warnings(self):
        src = self.root/'missing.md'
        src.write_text(SOURCE.read_text().replace('| B | 西厅', '| A | 西厅'))
        args = ['views', 'check', src, '--view', SOURCE.parent]
        report = json.loads(self.cli(*args))
        self.assertEqual(len(report['warnings']), 2)
        self.assertIn('duplicate key', report['warnings'][0])
        self.assertIn('missing target', report['warnings'][1])
        self.cli(*args, '--strict', code=1)
        self.cli('views', 'check', SOURCE, '--view', SOURCE.parent, '--strict')
        config = self.root/'bad.json'
        config.write_text('{"version":1,"tables":{"a":{"b":"text"}},"references":[{"from":["a","x"]}]}')
        self.cli('views', 'init', self.root/'bad', '--from', config, code=1)
        self.assertFalse((self.root/'bad').exists())
