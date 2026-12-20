import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import cloudplan
import onboarding
import policy
import stackmate


class SmartTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.path = self.home / '.stackmate/state.json'

    def cli(self, command, code=0):
        env = dict(os.environ, HOME=str(self.home), USERPROFILE=str(self.home))
        result = subprocess.run([sys.executable, '-E', '-s', '-B', 'stackmate.py', *command.split()],
                                env=env, capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, code, result.stderr)
        return result.stdout + result.stderr

    def test_smart_resume(self):
        out = self.cli('intent mode=learn goal=hermes channel=telegram budget=free domain=skip access=my-devices')
        self.assertIn('usage:', out)
        self.assertIn('host:', self.cli('answer sandbox'))
        self.assertIn('backup:', self.cli('answer oracle-new'))
        self.cli('answer later')
        self.assertIn('Telegram', self.cli('summary'))
        self.assertIn('permanent', self.cli('summary'))
        self.assertIn('VM.Standard.A1.Flex', self.cli('summary --mode advanced'))
        self.assertEqual(stackmate.load(self.path)['mode'], 'learn')
        self.assertIn('oci_signup', self.cli('oracle status'))
        self.cli('oracle answer reviewed')
        self.cli('intent mode=simple')
        self.assertIn('oci_account', self.cli('oracle status'))
        self.assertNotIn('VM.Standard', self.cli('summary'))

    def test_interest_is_not_installation(self):
        self.assertIn('advice only', self.cli('discover documents photos'))
        self.assertFalse(self.path.exists())
        self.cli('intent interest=documents')
        self.assertIn('Paperless-ngx', self.cli('summary'))
        self.assertNotIn('goal', stackmate.load(self.path))
        self.assertIn('Finish the Oracle', self.cli('bundle ignored', 2))

    def test_hermes_app_is_a_recommendation_not_an_install(self):
        self.cli('intent goal=hermes')
        self.assertIn('Hermes app suggested', self.cli('summary'))
        self.assertNotIn('channel', stackmate.load(self.path))
        self.cli('intent channel=app')
        self.assertIn('manual pairing', self.cli('summary'))
        self.cli('intent channel=terminal')
        self.assertNotIn('Hermes app', self.cli('summary'))

    def test_library_ideas_are_advice_only(self):
        out = self.cli('discover books articles media')
        for item in ('Calibre-Web', 'wallabag', 'Sonarr', 'Radarr', 'Prowlarr', 'NAS'):
            self.assertIn(item, out)
        self.assertEqual(out.count('advice only'), 3)
        self.assertFalse(self.path.exists())

    def test_conflicts_and_incompatible_preferences_are_atomic(self):
        stackmate.intent(self.path, ['budget=free'])
        before = self.path.read_bytes()
        for pairs in [['mode=learn', 'budget=discuss'], ['goal=server', 'channel=telegram'],
                      ['domain=skip', 'mail=workspace'], ['oci_login=verified'], ['unknown=field'],
                      ['access=public', 'access=my-devices'], ['mode=delete']]:
            with self.assertRaises(ValueError):
                stackmate.intent(self.path, pairs)
            self.assertEqual(before, self.path.read_bytes())

    def test_conditions_and_back(self):
        stackmate.intent(self.path, ['goal=hermes', 'channel=telegram', 'domain=owned', 'budget=free'])
        with redirect_stdout(io.StringIO()):
            stackmate.run(self.path, 'answer', 'important')
            stackmate.intent(self.path, ['mode=advanced'])
            stackmate.run(self.path, 'back', None)
        self.assertNotIn('usage', stackmate.load(self.path))
        self.assertIn('domain', stackmate.load(self.path))
        stackmate.intent(self.path, ['usage=important', 'host=oracle-existing', 'access=my-devices'])
        self.assertIn('cloudflare:', self.cli('status'))
        self.assertIn('BLOCKED', self.cli('summary'))

    def test_preflight_is_offline(self):
        with patch('subprocess.run') as run, patch('socket.create_connection') as connect, \
                patch('platform.system', return_value='Linux'), patch('platform.release', return_value='microsoft-WSL2'):
            info = onboarding.preflight(self.home)
            self.assertEqual(info['system'], 'WSL')
            self.assertNotIn(str(self.home), json.dumps(info))
            run.assert_not_called()
            connect.assert_not_called()
        self.assertFalse(self.path.parent.exists())

    def test_approvals_are_scoped(self):
        for cmd in ('provider oracle', 'assist cloudflare', 'cloud-plan ignored',
                    'bundle ignored --app portainer', 'bundle ignored --hook a.example.org/test',
                    'provider cloudflare --approve provider --temporary'):
            self.assertIn('PAUSED', self.cli(cmd, 2))
        self.assertFalse(self.path.exists())
        for action in ('payment', 'cloud-apply', 'unknown'):
            with self.assertRaises(ValueError):
                policy.require(action, [action])


class AutomationTests(unittest.TestCase):
    def setUp(self):
        self.a = dict(oci_target='new', oci_region='confirmed', oci_shape='eligible', oci_access='ready')
        self.vm = dict(shape='VM.Standard.A1.Flex', shape_config=[dict(ocpus=2, memory_in_gbs=12)],
                       source_details=[dict(boot_volume_size_in_gbs='50', source_type='image', source_id='ocid1.image.test')],
                       create_vnic_details=[dict(subnet_id='ocid1.subnet.test', assign_public_ip='true')],
                       instance_options=[dict(are_legacy_imds_endpoints_disabled=True)])
        self.change = dict(address='oci_core_instance.stackmate', change=dict(actions=['create'], after=self.vm))

    def test_plan_scope(self):
        plan = dict(resource_changes=[self.change])
        self.assertIn('No apply', cloudplan.review(plan))
        for changes in ([], [self.change, self.change], [dict(self.change, change=dict(actions=['delete']))]):
            with self.assertRaises(ValueError):
                cloudplan.review(dict(resource_changes=changes))
        self.vm['shape'] = 'VM.Standard.A2.Flex'
        with self.assertRaises(ValueError):
            cloudplan.review(plan)

    def test_no_live_apply_and_no_overwrite(self):
        for extra in [dict(oci_launch='pending'), dict(oci_target='existing'), dict(oci_cost='paid'),
                      dict(oci_access='unsure'), dict(oci_shape='unavailable')]:
            with self.assertRaises(ValueError):
                cloudplan.eligible(dict(self.a, **extra))
        with tempfile.TemporaryDirectory() as folder, redirect_stdout(io.StringIO()):
            dst = Path(folder) / 'preview'
            cloudplan.export(self.a, dst)
            with self.assertRaises(FileExistsError):
                cloudplan.export(self.a, dst)
            tfvars = dst / 'terraform.tfvars.json'
            with patch('cloudplan.subprocess.run') as run:
                with self.assertRaises(ValueError):
                    cloudplan.preview(self.a, dst)
                run.assert_not_called()
                values = {k: 'test' for k in json.loads(tfvars.read_text())}
                values['ssh_public_key'] = 'ssh-ed25519 Zml4dHVyZQ=='
                tfvars.write_text(json.dumps(values))
                run.return_value.stdout = json.dumps(dict(resource_changes=[self.change])).encode()
                cloudplan.preview(self.a, dst)
                self.assertEqual([c.args[0][1] for c in run.call_args_list], ['init', 'validate', 'plan', 'show'])
                (dst / 'main.tf').write_text('changed')
                with self.assertRaises(ValueError):
                    cloudplan.preview(self.a, dst)
