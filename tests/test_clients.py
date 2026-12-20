import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

import bundle
from server import clients, ops, review


PLAN = dict(goal='hermes', channel='app', oci_login='verified', oci_shape='eligible')
HOST = 'trial.example.ts.net'
ROUTE = {'TCP': {'443': {'HTTPS': True}}, 'Web': {HOST + ':443': {'Handlers': {'/': {'Proxy': clients.LOCAL}}}}}


class ClientTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        self.path = Path(tmp.name) / 'trial'
        with redirect_stdout(io.StringIO()):
            bundle.render(PLAN, self.path, ['hermes', 'n8n'], None)
        os.chdir(self.path)

    def test_opt_in_mapping_and_manifest(self):
        for channel in (None, 'telegram', 'terminal', 'app'):
            service = bundle.build(dict(PLAN, channel=channel), ['hermes'])[0]['services']['hermes']
            self.assertEqual(service.get('ports'), ['127.0.0.1:9120:9120'] if channel == 'app' else None)
        review.verify(self.path)
        Path('monthly-budget.json').write_text('{}')
        with self.assertRaises(ValueError):
            review.verify(self.path)

    @unittest.skipUnless(shutil.which('docker'), 'Compose unavailable')
    def test_compose(self):
        subprocess.run(['docker', 'compose', '-f', 'compose.json', 'config', '-q'], check=True)

    def test_no_silent_change(self):
        with patch.object(clients, 'command') as command:
            for action in ('configure', 'serve'):
                with self.assertRaises(ValueError):
                    clients.run(action, None)
            command.assert_not_called()

    def test_serve_conflicts(self):
        for conflict in (None, {'Foreground': {'1': {}}}, {'TCP': {'443': {'HTTPS': True}}},
                         dict(ROUTE, AllowFunnel={HOST + ':443': True}), {'Web': {'other:443': {}}}):
            with patch.object(clients, 'command', return_value=json.dumps(conflict)), self.assertRaises(ValueError):
                clients.route_state(HOST)

    def test_empty_serve_needs_confirmation_when_null(self):
        with patch.object(clients, 'command', side_effect=['null', 'No serve config']):
            self.assertEqual(clients.route_state(HOST), 'free')

    def test_sign_in_gate(self):
        for required, providers in [(False, ['nous']), (True, []), (True, ['basic']), (True, ['nous', 'basic'])]:
            with patch.object(clients, 'local_status', return_value=dict(auth_required=required, auth_providers=providers)), \
                    self.assertRaises(ValueError):
                clients.gate()

    def test_serve_after_gate_only_and_resume(self):
        ts = json.dumps({'BackendState': 'Running', 'Self': {'Online': True, 'DNSName': HOST + '.'}})
        for current in (False, True):
            responses = ['127.0.0.1:9120', ts] + ([json.dumps(ROUTE)] if current else ['{}', '{}', '', json.dumps(ROUTE)])
            with patch.object(ops, 'require'), patch.object(clients, 'command', side_effect=responses) as cmd, \
                    patch.object(clients, 'local_status', return_value=dict(auth_required=True, auth_providers=['nous'])), \
                    redirect_stdout(io.StringIO()) as result:
                clients.run('serve', 'serve')
                self.assertEqual(sum('--bg' in c.args for c in cmd.call_args_list), int(not current))
                self.assertNotIn(HOST, result.getvalue())
                self.assertIn('Test from your device', result.getvalue())

    def test_configure_trusts_only_docker_gateway(self):
        with patch.object(clients, 'command', side_effect=['a' * 64, '172.20.0.1'] + [''] * 6) as cmd, \
                redirect_stdout(io.StringIO()):
            clients.configure(HOST)
            self.assertEqual(cmd.call_args_list[2].args[-1], '["172.20.0.1"]')
            self.assertEqual(cmd.call_args_list[3].args[-1], 'https://' + HOST)
            self.assertEqual(cmd.call_args_list[-1].args[-2:], ('restart', 'hermes'))

    def test_n8n_sample_and_readiness(self):
        workflow = json.loads(Path('monthly-budget.json').read_text())
        self.assertFalse(workflow['active'])
        self.assertEqual([n['type'] for n in workflow['nodes']], ['n8n-nodes-base.manualTrigger',
                         'n8n-nodes-base.set', 'n8n-nodes-base.set'])
        self.assertNotIn('credentials', str(workflow))
        values = workflow['nodes'][1]['parameters']['assignments']['assignments']
        self.assertEqual(sum(v['value'] for v in values), 20)
        with patch.object(clients, 'command', return_value='127.0.0.1:5678'), \
                patch.object(clients, 'local_status', return_value={'status': 'ok'}) as status, \
                redirect_stdout(io.StringIO()):
            clients.run('n8n', None)
            status.assert_called_once_with(5678, '/healthz/readiness')

    def test_report_separates_device_confirmations(self):
        with patch.object(ops, 'CONFIG', self.path):
            Path('hermes-mobile-chat-tested').touch()
            ops.main('report')
            report = Path('HANDOVER.md').read_text()
            self.assertIn('hermes-mobile-chat: owner confirmed', report)
            self.assertIn('hermes-push: not confirmed', report)
            self.assertIn('hermes-desktop-chat: not confirmed', report)
            self.assertIn('n8n-workflow: not confirmed', report)
