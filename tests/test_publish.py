import io
import json
import os
from pathlib import Path
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from publish_release import Release


class ReleaseGuards(unittest.TestCase):
    def test_unmatched_tag_is_rejected_before_any_command(self):
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ, {'GITHUB_REF_NAME': 'main', 'NODE_AUTH_TOKEN': '', 'NPM_TOKEN': ''}):
            with patch('publish_release.subprocess.run') as run:
                with self.assertRaises(AssertionError):
                    Release(folder).check()
                run.assert_not_called()

    def test_personal_token_cannot_be_a_release_fallback(self):
        with tempfile.TemporaryDirectory() as folder:
            release = Release(folder)
            with patch.dict(os.environ, {'GITHUB_REF_NAME': release.tag, 'NODE_AUTH_TOKEN': 'not-a-real-token', 'NPM_TOKEN': ''}):
                with patch('publish_release.subprocess.run') as run:
                    with self.assertRaises(AssertionError):
                        release.check()
                    run.assert_not_called()

    def test_checked_artifact_must_match_the_package_and_repository(self):
        package = json.loads((ROOT / 'package.json').read_text())
        for wrong in (dict(package, name='unrelated-package'), dict(package, version='99.0.0'), dict(package, repository={'url': 'https://example.com/other.git'})):
            with self.subTest(wrong=wrong['name'] + wrong['version']), tempfile.TemporaryDirectory() as folder:
                release = Release(folder)
                content = json.dumps(wrong).encode()
                with tarfile.open(release.archive, 'w:gz') as archive:
                    info = tarfile.TarInfo('package/package.json')
                    info.size = len(content)
                    archive.addfile(info, io.BytesIO(content))
                with patch.dict(os.environ, {'GITHUB_REF_NAME': release.tag, 'NODE_AUTH_TOKEN': '', 'NPM_TOKEN': ''}):
                    with self.assertRaises(AssertionError):
                        release.check()
