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
        self.answers('reviewed ready new confirmed')
        self.assertIn('2 OCPUs, 12 GB', self.invoke())
        self.assertIn('oci_shape:', self.invoke())
        self.answers('eligible ready zero running match verified')
        self.assertIn('User reports SSH verified', self.invoke())
        self.assertIn('oci_login', self.invoke('back'))
        with self.assertRaises(ValueError):
            stackmate.run(self.path, 'back', None)

    def test_fixed_profile_and_bundle(self):
        self.answers('ready new confirmed eligible ready zero running match verified')
        plan = stackmate.load(self.path)
        self.assertNotIn('oci_cpu', plan)
        self.assertEqual(stackmate.oracle_phase.capacity(plan), 2)
        cfg, _, _ = stackmate.bundle.build(plan, ['hermes', 'n8n'])
        self.assertEqual(cfg['services']['hermes']['platform'], 'linux/arm64')

    def test_legacy_plans_do_not_silently_resize(self):
        self.answers('ready new confirmed')
        base = stackmate.load(self.path)
        old = dict(base, oci_cpu='744', oci_memory='4464', oci_disk='50')
        stackmate.save(self.path, old)
        self.assertIn('PAUSED', self.invoke())
        self.invoke('back')
        self.invoke('back')
        self.assertIn('2 OCPUs', self.invoke('back'))
        stackmate.save(self.path, dict(old, oci_shape='eligible', oci_access='ready', oci_cost='zero'))
        self.assertIn('PAUSED', self.invoke())
        stackmate.save(self.path, dict(stackmate.load(self.path), oci_launch='running',
                                       oci_identity='match', oci_login='verified'))
        self.assertEqual(stackmate.oracle_phase.capacity(stackmate.load(self.path)), 1)
        self.assertIn('SSH verified', self.invoke())

    def test_no_substitutes(self):
        for reason in ('insufficient', 'unavailable', 'unsure'):
            stackmate.save(self.path, self.base)
            self.assertIn('PAUSED', self.answers('ready new confirmed ' + reason))
            with self.assertRaises(ValueError):
                self.invoke('answer', 'eligible')

    def test_standard_headroom(self):
        fits = stackmate.oracle_phase.standard_fits
        self.assertTrue(fits(1500, 9000, 200))
        self.assertTrue(fits(1488, 8928, 50))
        for remaining in [(1487, 9000, 200), (1500, 8927, 200), (1500, 9000, 49),
                          (744, 4464, 50), (1501, 9000, 200), (1500, 9001, 200)]:
            self.assertFalse(fits(*remaining))

    def test_blockers_prevent_followup_answers(self):
        prefix = 'ready new confirmed eligible ready zero running match verified'.split()
        for index, bad in enumerate(['pending', 'existing', 'unsure', 'unavailable', 'unsure', 'paid', 'pending',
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
