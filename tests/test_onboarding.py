import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import stackmate


class Onboarding(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / 'profile' / 'state.json'

    def call(self, command='status', option=None):
        with redirect_stdout(io.StringIO()) as output:
            stackmate.run(self.path, command, option)
        return output.getvalue()

    def answers(self, choices):
        for value in choices.split():
            result = self.call('answer', value)
        return result

    def test_resume_and_skip(self):
        self.assertIn('goal:', self.call())
        self.assertFalse(self.path.exists())
        with patch('builtins.input', side_effect=['hermes', '']):
            self.call(None)
        self.assertIn('usage:', self.call())
        output = self.answers('sandbox free oracle-new my-devices skip later')
        self.assertNotIn('cloudflare', output)
        self.assertIn('Disposable', output)
        self.assertEqual(self.path.stat().st_mode & 0o777, 0o600)
        self.assertIn('backup:', self.call('back'))
        self.assertIn('domain:', self.call('back'))
        self.assertIn('cloudflare:', self.answers('explore'))

    def test_mail_migration_and_restore_hold(self):
        self.answers('automation important discuss oracle-existing public owned active-zone yes proton icloud')
        for phrase in ('migration on hold', 'BLOCKED', 'reauthentication', 'Proton'):
            self.assertIn(phrase, self.call())

    def test_purchase_is_not_consent(self):
        output = self.answers('server sandbox free unsure my-devices buy account forward-to-gmail drive')
        self.assertIn('defer purchases', output)
        self.assertIn('separate sender', output)
        self.assertIn('Pause before provisioning', output)

    def test_invalid_choice_does_not_persist(self):
        with self.assertRaises(ValueError):
            self.call('answer', 'arbitrary text')
        self.assertFalse(self.path.exists())

    def test_invalid_state_preserved(self):
        self.path.parent.mkdir()
        for raw in ('{', '{"version":2}', '{"version":1,"answers":{"mail":"skip"}}'):
            self.path.write_text(raw)
            with self.assertRaises(ValueError):
                self.call('back')
            self.assertEqual(self.path.read_text(), raw)
