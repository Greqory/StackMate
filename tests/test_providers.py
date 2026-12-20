import json
import os
import subprocess
import unittest
from unittest.mock import patch

import providers


@patch('providers.shutil.which', return_value='/example/tool')
class ProviderTests(unittest.TestCase):
    def test_false_success_and_ambiguous_results(self, _):
        for output in ['{"authenticated":false}', '{"authenticated":"true"}',
                       '{"authenticated":true,"error":"private"}', 'unexpected', 'null']:
            with patch('providers.invoke', side_effect=['1.2.0', output]):
                ok, text = providers.check('cloudflare')
                self.assertFalse(ok)
                self.assertNotIn('"private"', text)

    def test_named_cloudflare_profile_and_no_identifiers(self, _):
        response = json.dumps(dict(authenticated=True, email='example@example.org'))
        with patch('providers.invoke', side_effect=['1.2.0', response]) as call:
            ok, text = providers.check('cloudflare', temporary=True)
            self.assertTrue(ok)
            self.assertNotIn('example.org', text)
            self.assertEqual(call.call_args.args[0], ['npx', '--yes', 'cf@1.2.0', 'auth', 'whoami',
                                                       '--profile', 'stackmate', '--json'])

    def test_wrong_version_does_not_contact_account(self, _):
        with patch('providers.invoke', return_value='different') as call:
            self.assertFalse(providers.check('cloudflare')[0])
            self.assertEqual(call.call_count, 1)

    def test_oracle_session_uses_stderr_and_named_profile(self, _):
        version = subprocess.CompletedProcess([], 0, b'3.99.0\n', b'')
        valid = subprocess.CompletedProcess([], 0, b'', b'Session is valid until tomorrow\n')
        with patch.dict(os.environ, {'OCI_CLI_PROFILE': 'unrelated', 'CLOUDFLARE_API_TOKEN': 'fixture'}), \
                patch('providers.subprocess.run', side_effect=[version, valid]) as run:
            self.assertTrue(providers.check('oracle')[0])
            self.assertEqual(run.call_count, 2)
            self.assertEqual(run.call_args.args[0], ['oci', 'session', 'validate', '--auth',
                                                      'security_token', '--profile', 'STACKMATE'])
            self.assertNotIn('OCI_CLI_PROFILE', run.call_args.kwargs['env'])
            self.assertNotIn('CLOUDFLARE_API_TOKEN', run.call_args.kwargs['env'])

    def test_region_needs_a_unique_ready_result(self, _):
        home = {'is-home-region': True, 'status': 'READY', 'region-name': 'eu-frankfurt-1'}
        for regions in [[home], [], [home, home], [dict(home, status='IN_PROGRESS')]]:
            with patch('providers.invoke', side_effect=['3.99.0', 'Session is valid until tomorrow',
                                                        json.dumps({'data': regions})]):
                ok, message = providers.check('oracle', region=True)
                self.assertEqual(ok, regions == [home])
                self.assertEqual('eu-frankfurt-1' in message, ok)

    def test_no_raw_error_or_fallback(self, _):
        with patch('providers.invoke', side_effect=subprocess.TimeoutExpired('fixture', 60)) as call:
            ok, message = providers.check('oracle', region=True)
            self.assertFalse(ok)
            self.assertNotIn('fixture', message)
            self.assertEqual(call.call_count, 1)
