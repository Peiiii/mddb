import io
import json
import os
from pathlib import Path
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from publish_release import Release
from verify_registry import RegistryVerification
from check_release import check_versions


class ReleaseChannels(unittest.TestCase):
    def test_stable_versions_require_the_default_channel(self):
        check_versions('0.1.0', {'version': '0.1.0', 'publishConfig': {'tag': 'latest'}})
        with self.assertRaisesRegex(AssertionError, 'latest'):
            check_versions('0.1.0', {'version': '0.1.0', 'publishConfig': {'tag': 'alpha'}})

    def test_prereleases_cannot_replace_the_default_channel(self):
        check_versions('0.1.0a2', {'version': '0.1.0-alpha.2', 'publishConfig': {'tag': 'alpha'}})
        with self.assertRaisesRegex(AssertionError, 'alpha'):
            check_versions('0.1.0a2', {'version': '0.1.0-alpha.2', 'publishConfig': {'tag': 'latest'}})


class RegistryPropagation(unittest.TestCase):
    def test_stale_default_install_is_retried_without_running_the_wrong_package(self):
        with tempfile.TemporaryDirectory() as folder:
            release = Release(folder)
            release.archive.write_bytes(b'verified package bytes')
            registry = RegistryVerification(folder)
            registry.package['publishConfig']['tag'] = 'latest'
            versions = iter(['0.0.0', registry.version])
            attempts = []

            def install(command, **kwargs):
                self.assertEqual(command[-1], registry.name)
                prefix = Path(command[command.index('--prefix') + 1])
                attempts.append(prefix)
                package = prefix / 'node_modules' / registry.name / 'package.json'
                package.parent.mkdir(parents=True)
                package.write_text(json.dumps({'version': next(versions)}))

            metadata = {'dist': {'integrity': registry.integrity}}
            with patch.object(registry, 'metadata', side_effect=[URLError('temporary connection EOF'), metadata, metadata]), patch.object(registry, 'tarball_ready', return_value=True), patch('verify_registry.time.sleep'), patch('verify_registry.subprocess.run', side_effect=install), patch('verify_registry.InstalledVerification') as replay:
                replay.return_value.file_flow.return_value = {'file': 'passed'}
                replay.return_value.workspace_flow.return_value = {'api': 'passed'}
                receipt = registry.run()
            self.assertEqual(len(attempts), 2)
            self.assertNotEqual(attempts[0], attempts[1])
            replay.assert_called_once_with(attempts[1] / 'node_modules/.bin/mddb', attempts[1].parent / 'scenario')
            self.assertEqual(receipt['install_spec'], registry.name)
            self.assertEqual(receipt['checks'], {'file': 'passed', 'api': 'passed'})

    def test_metadata_does_not_imply_archive_availability(self):
        with tempfile.TemporaryDirectory() as folder:
            release = Release(folder)
            release.archive.write_bytes(b'verified package bytes')
            registry = RegistryVerification(folder)
            metadata = {'dist': {'tarball': 'https://registry.npmjs.org/example.tgz'}}
            with patch('verify_registry.urlopen', side_effect=HTTPError(metadata['dist']['tarball'], 404, 'Not propagated', {}, None)):
                self.assertFalse(registry.tarball_ready(metadata))
            with patch('verify_registry.urlopen', return_value=io.BytesIO(release.archive.read_bytes())):
                self.assertTrue(registry.tarball_ready(metadata))
            with patch('verify_registry.urlopen', return_value=io.BytesIO(b'different bytes')):
                with self.assertRaisesRegex(AssertionError, 'archive differs'):
                    registry.tarball_ready(metadata)

    def test_access_denial_is_not_hidden_as_propagation(self):
        with tempfile.TemporaryDirectory() as folder:
            release = Release(folder)
            release.archive.write_bytes(b'verified package bytes')
            registry = RegistryVerification(folder)
            with patch('verify_registry.urlopen', side_effect=HTTPError('https://registry.npmjs.org/example.tgz', 403, 'Forbidden', {}, None)):
                with self.assertRaises(HTTPError):
                    registry.tarball_ready({'dist': {'tarball': 'https://registry.npmjs.org/example.tgz'}})
                with self.assertRaises(HTTPError):
                    registry.run()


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
