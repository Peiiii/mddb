from contextlib import redirect_stdout, redirect_stderr
import io
from pathlib import Path
import tempfile
import unittest

from mddb.cli import main
from mddb import workspace


class DistributionCommands(unittest.TestCase):
    def test_init_protects_existing_file(self):
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / 'notebook.md'
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                self.assertEqual(main(['init', str(file)]), 0)
                original = file.read_bytes()
                self.assertIn(b'mddb:table name=tasks', original)
                self.assertEqual(main(['init', str(file)]), 1)
                self.assertEqual(file.read_bytes(), original)

    def test_skill_install_is_idempotent_and_preserves_edits(self):
        with tempfile.TemporaryDirectory() as folder:
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                args = ['skill', 'install', '--target', folder]
                self.assertEqual(main(args), 0)
                self.assertEqual(main(args), 0)
                skill = Path(folder) / 'mddb/SKILL.md'
                self.assertTrue((skill.parent / 'references/resources.md').is_file())
                skill.write_text('User-owned customization', encoding='utf-8')
                self.assertEqual(main(args), 1)
                self.assertEqual(skill.read_text(), 'User-owned customization')
                self.assertEqual(main(['skill', 'install']), 1)

    def test_seed_does_not_replace_user_documents(self):
        with tempfile.TemporaryDirectory() as folder:
            workspace.seed(folder)
            documents = list(Path(folder).glob('*.md'))
            self.assertGreaterEqual(len(documents), 3)
            documents[0].write_text('User-owned content', encoding='utf-8')
            workspace.seed(folder)
            self.assertEqual(documents[0].read_text(), 'User-owned content')
