import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import providers
import stackmate


ZONE = dict(name='example.org', status='active', type='full', paused=False, id='private-fixture')
REGION = {'is-home-region': True, 'status': 'READY', 'region-name': 'eu-frankfurt-1'}


@patch('providers.shutil.which', return_value='/example/cli')
class AssistedOnboarding(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / 'state.json'
        self.plan = dict(goal='server', usage='sandbox', budget='free', host='oracle-existing',
                         access='my-devices', domain='owned')
        stackmate.save(self.path, self.plan)

    def zone(self, rows, record=False):
        responses = ['1.2.0', '{"authenticated":true}', json.dumps(rows)]
        with patch('builtins.input', return_value='Example.ORG.'), \
                patch('providers.invoke', side_effect=responses) as call:
            result = stackmate.assist(self.path, 'cloudflare', record_zone=record)
            self.assertEqual(call.call_args.args[0], ['cf', 'zones', 'list', '--profile', 'stackmate',
                                                      '--name', 'example.org', '--page', '1', '--per-page', '2'])
            return result

    def test_only_explicit_record_advances(self, _):
        self.assertTrue(self.zone([ZONE])[0])
        self.assertEqual(stackmate.load(self.path), self.plan)
        ok, message = self.zone([ZONE], True)
        self.assertTrue(ok)
        self.assertEqual(stackmate.load(self.path), dict(self.plan, cloudflare='active-zone'))
        self.assertNotIn('example.org', message + self.path.read_text())
        self.assertNotIn('private-fixture', message + self.path.read_text())
        with patch('providers.check') as check, self.assertRaises(ValueError):
            stackmate.assist(self.path, 'cloudflare', record_zone=True)
        check.assert_not_called()

    def test_ambiguous_partial_paused_or_missing_stays_pending(self, _):
        for rows in [[], [ZONE, ZONE], [dict(ZONE, type='partial')], [dict(ZONE, paused=True)],
                     [dict(ZONE, name='other.example')], [dict(ZONE, status='pending')], [None], {}]:
            self.assertFalse(self.zone(rows, True)[0])
            self.assertEqual(stackmate.load(self.path), self.plan)

    def test_invalid_input_never_invokes_provider(self, _):
        with patch('providers.invoke') as call:
            for name in ('', 'https://example.org', '*.example.org', 'contains:example.org', '--all', 'x..org'):
                with self.assertRaises(ValueError):
                    providers.check('cloudflare', zone=name)
            with self.assertRaises(ValueError):
                providers.check('oracle', selected_region='Frankfurt')
            call.assert_not_called()

    def test_conflicting_pagination(self, _):
        def response(data, error=b''):
            return subprocess.CompletedProcess([], 0, data, error)
        results = [response(b'1.2.0'), response(b'{"authenticated":true}'),
                   response(json.dumps([ZONE]).encode(), b'result_info: {"total_count": 3}')]
        with patch('providers.subprocess.run', side_effect=results):
            self.assertFalse(providers.check('cloudflare', zone='example.org')[0])

    def test_login_without_zone_permission_does_not_save(self, _):
        with patch('builtins.input', return_value='example.org'), patch('providers.invoke', side_effect=[
                '1.2.0', '{"authenticated":true}', subprocess.CalledProcessError(1, 'private-fixture')]):
            ok, message = stackmate.assist(self.path, 'cloudflare', record_zone=True)
            self.assertFalse(ok)
            self.assertNotIn('private-fixture', message)
            self.assertEqual(stackmate.load(self.path), self.plan)

    def test_region_match_never_confirms_cost(self, _):
        plan = dict(self.plan, domain='skip', backup='later', oci_account='ready', oci_target='new')
        stackmate.save(self.path, plan)
        for region, expected in [('eu-frankfurt-1', True), ('eu-amsterdam-1', False)]:
            with patch('providers.invoke', side_effect=['3.99.0', 'Session is valid until tomorrow',
                                                        json.dumps({'data': [REGION]})]):
                ok, _message = stackmate.assist(self.path, 'oracle', selected_region=region)
                self.assertEqual(ok, expected)
                self.assertEqual(stackmate.load(self.path), plan)

    def test_unrelated_steps_block_all_calls(self, _):
        stackmate.save(self.path, {})
        with patch('providers.check') as check:
            for provider in ('cloudflare', 'oracle'):
                with self.assertRaises(ValueError):
                    stackmate.assist(self.path, provider)
            check.assert_not_called()
