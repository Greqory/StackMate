import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

import stackmate


class OracleTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / 'state.json'
        self.base = dict(goal='server', usage='sandbox', budget='free', host='oracle-existing',
                         access='my-devices', domain='skip', backup='later')
        stackmate.save(self.path, self.base)

    def invoke(self, action='status', value=None):
        with redirect_stdout(io.StringIO()) as output:
            stackmate.oracle(self.path, action, value)
        return output.getvalue()

    def answers(self, values):
        for value in values.split():
            result = self.invoke('answer', value)
        return result

    def test_new_signup_resume_and_login(self):
        stackmate.save(self.path, dict(self.base, host='oracle-new'))
        self.assertIn('oci_signup', self.invoke())
        self.answers('reviewed ready new confirmed 1500 9000 200')
        self.assertIn('2 OCPU, 12 GB', self.invoke())
        self.answers('eligible ready zero running match verified')
        self.assertIn('User reports SSH verified', self.invoke())
        self.assertIn('oci_login', self.invoke('back'))
        with self.assertRaises(ValueError):
            stackmate.run(self.path, 'back', None)

    def test_minimum_and_upper_boundaries(self):
        for usage, expected in [('744 4464 50', '1 OCPU'), ('1488 8928 50', '2 OCPU'),
                                ('1487 9000 200', '1 OCPU'), ('1500 8927 200', '1 OCPU'),
                                ('743 9000 200', 'PAUSED'), ('1500 4463 200', 'PAUSED'),
                                ('1500 9000 49', 'PAUSED')]:
            with self.subTest(usage=usage):
                stackmate.save(self.path, self.base)
                self.assertIn(expected, self.answers('ready new confirmed ' + usage))

    def test_blockers_prevent_followup_answers(self):
        prefix = 'ready new confirmed 1500 9000 200 eligible ready zero running match verified'.split()
        for index, bad in enumerate(['pending', 'existing', 'unsure', 'unknown', 'unknown',
                                     'unknown', 'unavailable', 'unsure', 'paid', 'pending',
                                     'mismatch', 'failed']):
            with self.subTest(step=index):
                stackmate.save(self.path, self.base)
                self.answers(' '.join(prefix[:index] + [bad]))
                self.assertIn('PAUSED', self.invoke())
                with self.assertRaises(ValueError):
                    self.invoke('answer', 'verified')
                self.invoke('back')
                self.assertNotIn('PAUSED', self.invoke())

    def test_reject_invalid_usage_and_keep_progress(self):
        self.answers('ready new confirmed')
        before = self.path.read_bytes()
        for bad in ['-1', '1501', '1.5', '12345', 'free', '1e3']:
            with self.assertRaises(ValueError):
                self.invoke('answer', bad)
            self.assertEqual(self.path.read_bytes(), before)

    def test_no_incomplete_or_other_providers(self):
        for state in ({}, dict(self.base, host='other')):
            stackmate.save(self.path, state)
            with self.assertRaises(ValueError):
                self.invoke()
