import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import bootstrap


TAG = 'v1.2.3-beta.1'


def archive(extra=None):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w') as z:
        z.writestr('StackMate/VERSION', TAG[1:])
        z.writestr('StackMate/stackmate.py', 'sample')
        z.writestr('StackMate/AGENTS.md', 'sample')
        if extra:
            z.writestr(extra, 'unexpected')
    return buf.getvalue()


class BootstrapTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name) / '.stackmate'
        self.data = archive()

    def install(self):
        name = f'StackMate-{TAG}.zip'
        release = dict(tag_name=TAG, draft=False, assets=[
            dict(name='bootstrap.py', digest=bootstrap.digest(Path(bootstrap.__file__).read_bytes())),
            dict(name=name, browser_download_url=bootstrap.DOWNLOAD + TAG + '/' + name,
                 digest=bootstrap.digest(self.data))])
        with patch.object(bootstrap, 'fetch', side_effect=[json.dumps(release), self.data]):
            return bootstrap.prepare(self.home, TAG)

    def test_offline_resume_and_state_preserved(self):
        self.home.mkdir()
        state = self.home / 'state.json'
        state.write_text('unchanged')
        folder = self.install()
        with patch.object(bootstrap, 'fetch') as fetch:
            self.assertEqual(bootstrap.prepare(self.home), folder)
            with self.assertRaises(ValueError):
                bootstrap.prepare(self.home, 'v2.0.0')
            fetch.assert_not_called()
        self.assertEqual(state.read_text(), 'unchanged')

    def test_changed_copy_stops(self):
        folder = self.install()
        (folder / 'stackmate.py').write_text('local edit')
        with self.assertRaises(ValueError):
            bootstrap.prepare(self.home)
        self.assertEqual((folder / 'stackmate.py').read_text(), 'local edit')

    def test_wrong_digest_leaves_no_install(self):
        with patch.object(bootstrap, 'download', return_value=(self.data, 'wrong')):
            with self.assertRaises(ValueError):
                bootstrap.prepare(self.home, TAG)
        self.assertFalse(self.home.exists())

    def test_unsupported_archive_layout(self):
        data = archive('Other/file')
        with self.assertRaises(ValueError):
            bootstrap.unpack(data, TAG, bootstrap.digest(data))
