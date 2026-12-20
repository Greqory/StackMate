from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import bundle
from server import ops, review, success


class SuccessTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        self.config = Path(tmp.name) / 'config'
        self.config.mkdir()
        target = self.config.parent / 'server'
        plan = dict(goal='automation', mode='learn', oci_login='verified', oci_shape='eligible',
                    budget='free', usage='important', backup='drive', unrelated='private-fixture')
        with redirect_stdout(io.StringIO()):
            bundle.render(plan, target, ['n8n', 'homepage', 'beszel', 'portainer', 'kuma'], None)
        os.chdir(target)
        self.services = json.loads(Path('compose.json').read_text())['services']
        self.prefs = json.loads(Path('preferences.json').read_text())

    def show(self, task=None, all_tasks=False):
        with patch.object(ops, 'CONFIG', self.config), redirect_stdout(io.StringIO()) as output:
            ops.main('success', task, all_tasks)
        return output.getvalue()

    def test_only_relevant_tasks_and_resume(self):
        self.assertNotIn('unrelated', self.prefs)
        self.assertIn('monthly-budget', self.show())
        self.assertNotIn('Homepage', self.show())
        self.assertEqual(list(self.config.iterdir()), [])
        (self.config / 'n8n-workflow-tested').touch()
        self.assertIn('Homepage', self.show())
        self.assertIn('n8n-workflow: owner confirmed', self.show(all_tasks=True))
        self.assertIn('file', self.show('restore-file'))
        self.assertFalse((self.config / 'backup-tested').exists())
        with self.assertRaises(ValueError):
            self.show('hermes-push')

    def test_supported_combinations(self):
        self.assertEqual(success.selected({}, {}), ['private'])
        tasks = success.selected({'hermes': {}, 'kuma': {}}, {})
        self.assertIn('hermes-briefing', tasks)
        self.assertNotIn('hermes-mobile-chat', tasks)
        self.assertIn('webhook', success.selected({'n8n': {}, 'cloudflared': {}, 'traefik': {}}, {}))

    def test_linked_confirmation_ignored_and_manifest_covers_guide(self):
        (self.config / 'n8n-workflow-tested').symlink_to(Path.cwd() / 'VERSION')
        self.assertIn('monthly-budget', self.show())
        review.verify(Path.cwd())
        Path('FIRST-STEPS.md').write_text('changed')
        with self.assertRaises(ValueError):
            review.verify(Path.cwd())
