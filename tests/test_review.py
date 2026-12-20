from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import bundle
import maintenance
from server import review


class ReviewTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / 'bundle'
        plan = dict(oci_login='verified', oci_cpu='1500', oci_memory='9000', oci_disk='200')
        with redirect_stdout(io.StringIO()):
            bundle.render(plan, self.path, ['hermes'], None)

    def test_local_read_only(self):
        def files():
            return {p: p.stat().st_mtime_ns for p in self.path.iterdir()}
        before = files()
        with patch('urllib.request.urlopen') as fetch, patch.object(review, 'query') as command:
            results = list(maintenance.results('security-check', self.path))
            self.assertTrue(any(s.startswith('UNKNOWN:') for s in results))
            self.assertFalse(any(s.startswith('REVIEW:') for s in results))
            command.assert_not_called()
            fetch.assert_not_called()
        self.assertEqual(before, files())

    def test_changed_files_stop_before_online_checks(self):
        (self.path / 'compose.json').write_text('private fixture')
        with patch('urllib.request.urlopen') as fetch:
            results = list(maintenance.results('maintenance', self.path, True))
            self.assertTrue(results[0].startswith('REVIEW:'))
            self.assertNotIn('private fixture', str(results))
            fetch.assert_not_called()
        with self.assertRaises(ValueError):
            review.verify(self.path)

    def test_no_false_all_clear(self):
        with redirect_stdout(io.StringIO()):
            self.assertEqual(review.display(maintenance.results('maintenance')), 2)
            self.assertEqual(review.display(['OK: test', 'UNKNOWN: pending', 'REVIEW: issue']), 1)

    def test_github_changes_and_unavailable(self):
        releases = io.StringIO(json.dumps([{'tag_name': 'v1.0.0'}]))
        with patch('urllib.request.urlopen', side_effect=[releases, io.StringIO('{"status":"ahead"}')]):
            self.assertEqual(sum(s.startswith('REVIEW:') for s in maintenance.github()), 2)
        with patch('urllib.request.urlopen', side_effect=OSError):
            self.assertTrue(next(maintenance.github()).startswith('UNKNOWN:'))

    def test_live_requires_target(self):
        with self.assertRaises(ValueError):
            list(review.review(self.path, 'maintenance', True))

    def test_readme_prompts(self):
        blocks = Path('README.md').read_text().split('```text')[1:]
        self.assertGreaterEqual(len(blocks), 2)
        setup, adoption = [block.split('```')[0] for block in blocks[:2]]
        for prompt in (setup, adoption):
            for item in ['https://github.com/Greqory/StackMate', 'AGENTS.md', 'one question at a time']:
                self.assertIn(item, prompt)
            self.assertNotRegex(prompt.lower(), r'clone|download|v\d+\.')
        self.assertIn('onboarding', setup)
        self.assertIn('## 2. I already run a server', Path('README.md').read_text())
        self.assertTrue(adoption.strip().startswith('I already run a server.'))
        self.assertNotIn('containers', adoption.lower())
        for item in ['Existing Infrastructure Adoption', 'read-only', 'approval before connecting', 'Ask before saving']:
            self.assertIn(item, adoption)
