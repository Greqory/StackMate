import io
import json
from pathlib import Path
import tempfile
import unittest
import zipfile
from contextlib import redirect_stdout
from unittest.mock import patch

import bootstrap
import updates


OLD, NEW = 'v0.2.0-beta.3', 'v0.3.0-beta.1'


def fixture(tag, code="print('usable')"):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, 'w') as z:
        z.writestr('StackMate/VERSION', tag[1:])
        z.writestr('StackMate/AGENTS.md', 'fixture')
        z.writestr('StackMate/stackmate.py', code)
    data = stream.getvalue()
    checksum = bootstrap.digest(data)
    name = f'StackMate-{tag}.zip'
    metadata = dict(tag_name=tag, draft=False, prerelease='beta' in tag, assets=[
        dict(name='bootstrap.py', digest=bootstrap.digest(Path(bootstrap.__file__).read_bytes())),
        dict(name=name, browser_download_url=bootstrap.DOWNLOAD + tag + '/' + name, digest=checksum)])
    return metadata, checksum, data


class UpdateTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name) / '.stackmate'
        metadata, _, data = fixture(OLD)
        with patch('bootstrap.fetch', side_effect=[json.dumps(metadata), data]):
            self.old = bootstrap.prepare(self.home, OLD)
        self.state = self.home / 'state.json'
        self.state.write_text('{"version":1,"answers":{"goal":"server"}}')
        self.original = self.state.read_bytes()
        self.metadata, self.digest, self.data = fixture(NEW)

    def apply(self):
        metadata = json.dumps(self.metadata)
        with patch('bootstrap.fetch', side_effect=[metadata, metadata, self.data]), redirect_stdout(io.StringIO()):
            updates.switch(self.home, NEW, self.digest)

    def test_numeric_order_and_stable_channel(self):
        releases = [fixture('v0.3.0-beta.9')[0], fixture('v0.3.0-beta.10')[0],
                    dict(fixture('v0.4.0')[0], draft=True)]
        self.assertEqual(updates.candidate(OLD, releases)[0], 'v0.3.0-beta.10')
        self.assertIsNone(updates.candidate('v0.2.0', releases))
        self.assertGreater(updates.order('v0.3.0'), updates.order('v0.3.0-beta.10'))

    def test_preview_is_read_only(self):
        before = list(self.home.iterdir())
        with patch('bootstrap.fetch', return_value=json.dumps([self.metadata])), redirect_stdout(io.StringIO()) as out:
            updates.preview(self.home)
        self.assertIn(self.digest, out.getvalue())
        self.assertEqual(before, list(self.home.iterdir()))
        self.assertEqual(self.old, bootstrap.prepare(self.home))

    def test_save_and_rollback_without_network_or_state_loss(self):
        self.apply()
        self.assertEqual(bootstrap.prepare(self.home).parent.name, NEW)
        saved = next(self.home.glob('before-switch-*'))
        self.assertEqual((saved / 'state.json').read_bytes(), self.original)
        self.assertEqual(json.loads((saved / 'release.json').read_text())['tag'], OLD)
        self.state.write_text('{"version":1,"answers":{}}')
        with patch('bootstrap.fetch') as fetch, redirect_stdout(io.StringIO()):
            updates.switch(self.home, rollback=True)
            fetch.assert_not_called()
        self.assertEqual(bootstrap.prepare(self.home), self.old)
        self.assertEqual(json.loads(self.state.read_text())['answers'], {})
        self.apply()
        self.assertEqual(bootstrap.prepare(self.home).parent.name, NEW)

    def test_digest_and_compatibility_failures_preserve_old_pin(self):
        self.data += b'unexpected'
        with self.assertRaises(ValueError):
            self.apply()
        self.assertEqual(bootstrap.prepare(self.home), self.old)
        self.metadata, self.digest, self.data = fixture(NEW, 'raise SystemExit(2)')
        with self.assertRaises(ValueError):
            self.apply()
        self.assertEqual(bootstrap.prepare(self.home), self.old)
        self.assertEqual(self.state.read_bytes(), self.original)

    def test_failed_post_check_restores_pin(self):
        with patch('updates.probe', side_effect=[None, ValueError('failed')]), self.assertRaises(ValueError):
            self.apply()
        self.assertEqual(bootstrap.prepare(self.home), self.old)
        self.assertFalse((self.home / '.updating').exists())

    def test_interrupted_or_modified_install_stops(self):
        with updates.exclusive(self.home), self.assertRaises(FileExistsError):
            self.apply()
        (self.old / 'stackmate.py').write_text('local change')
        with self.assertRaises(ValueError):
            self.apply()
        self.assertFalse((self.home / NEW).exists())
