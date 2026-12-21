import io
import json
import os
from contextlib import redirect_stdout
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import bundle
import check_images
import cloudplan
import stackmate
import updates
from server import review


PLAN = dict(goal='hermes', usage='sandbox', budget='discuss', host='ovh',
            access='my-devices', domain='skip', backup='later')
CART = 'ready vps-1 available yes ready reviewed reviewed'
ORDER = CART + ' yes submitted'


class VpsTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.path = self.home / '.stackmate/state.json'

    def cli(self, command, code=0):
        env = dict(HOME=str(self.home), USERPROFILE=str(self.home), PATH='')
        result = subprocess.run([sys.executable, '-E', '-s', '-B', 'stackmate.py', *command.split()],
                                env=env, capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, code, result.stderr)
        return result.stdout + result.stderr

    def answer(self, values, provider='vps'):
        with redirect_stdout(io.StringIO()) as output:
            for value in values.split():
                stackmate.walkthrough(self.path, provider, 'answer', value)
        return output.getvalue()

    def test_vps1_without_provider_tools_and_resume(self):
        self.assertIn('vps status', self.cli('intent ' + ' '.join(f'{k}={v}' for k, v in PLAN.items())))
        self.assertIn('ovh_account', self.cli('vps status'))
        self.answer(CART)
        self.assertIn('VPS-1', self.cli('summary'))
        self.cli('intent mode=learn')
        self.assertIn('ovh_confirm', self.cli('vps status'))
        self.cli('vps answer submitted', 2)
        self.answer('yes submitted pending')
        self.assertIn('Never order again', self.cli('vps status'))
        self.assertIn('ovh_delivery', self.cli('vps back'))
        self.cli('vps back', 2)
        self.answer('ready ready match amd64')
        self.cli('vps answer 8', 2)
        self.assertIn('SSH verified', self.cli('vps answer 4'))
        self.assertNotIn('oci_', self.path.read_text())
        self.cli('oracle status', 2)
        self.cli('plan-files ignored', 2)
        self.cli('bundle ' + str(self.home / 'trial') + ' --app hermes')
        folder = self.home / 'trial'
        review.verify(folder)
        self.assertEqual('amd64', json.loads((folder / 'preferences.json').read_text())['architecture'])
        self.assertIn('AMD64', self.cli(f'handover {folder} --mode advanced'))
        self.assertIn('memory reserve', self.cli(f'bundle {folder}2 --app hermes --app kuma', 2))
        if os.name == 'posix':
            self.assertEqual(0o600, self.path.stat().st_mode & 0o777)

    def test_vps2_shared_stack(self):
        stackmate.save(self.path, dict(PLAN, domain='owned', cloudflare='active-zone',
                                       existing_mail='no', mail='skip', access='public'))
        self.answer(ORDER.replace('vps-1', 'vps-2') + ' ready ready match amd64 8')
        cfg, _, _ = bundle.build(stackmate.load(self.path), ['hermes', 'n8n', 'beszel'], 'hooks.example.org/app')
        self.assertEqual(6, len(cfg['services']))
        for service in cfg['services'].values():
            self.assertEqual('linux/amd64', service['platform'])
            self.assertTrue(all(p.startswith('127.0.0.1:') for p in service.get('ports', [])))

    def test_stops_and_protected_answers(self):
        for text in ['later', 'ready vps-1 unavailable', 'ready vps-1 available no',
                     CART.rsplit(' ', 1)[0] + ' unclear', CART + ' no', CART + ' yes unsure',
                     ORDER + ' ready ready mismatch', ORDER + ' ready ready match failed',
                     ORDER + ' ready ready match amd64 insufficient']:
            with self.subTest(text=text):
                stackmate.save(self.path, PLAN)
                self.assertIn('PAUSED', self.answer(text))
                before = self.path.read_bytes()
                with self.assertRaises(ValueError):
                    self.answer('ready')
                with self.assertRaises(ValueError):
                    bundle.build(stackmate.load(self.path), [])
                self.assertEqual(before, self.path.read_bytes())
        for pair in ('ssh_login=amd64', 'ovh_confirm=yes', 'ovh_order=submitted', 'ssh_key=fake'):
            with self.assertRaises(ValueError):
                stackmate.intent(self.path, [pair])
        for invalid in [dict(PLAN, budget='free'), dict(PLAN, ssh_login='amd64'),
                        dict(PLAN, oci_login='verified'), dict(PLAN, ovh_account='fake@example.org')]:
            with self.assertRaises(ValueError):
                stackmate.save(self.path, invalid)

    def test_existing_fresh_or_read_only(self):
        for arch in ('amd64', 'arm64'):
            stackmate.save(self.path, dict(PLAN, host='existing', budget='free'))
            self.answer('fresh ready match ' + arch + ' 4')
            cfg, _, _ = bundle.build(stackmate.load(self.path), ['n8n'])
            self.assertEqual('linux/' + arch, cfg['services']['n8n']['platform'])
        stackmate.save(self.path, dict(PLAN, host='existing'))
        self.assertIn('adoption', self.answer('in-use'))
        with self.assertRaises(ValueError):
            bundle.build(stackmate.load(self.path), [])

    def test_vps_without_oracle_checks(self):
        with patch('oracle_phase.steps', side_effect=AssertionError), \
                patch('oracle_phase.accepts', side_effect=AssertionError), \
                patch('bundle.capacity', side_effect=AssertionError):
            stackmate.save(self.path, PLAN)
            self.answer(ORDER + ' ready ready match amd64 4')
            self.assertEqual(('amd64', 4096), bundle.target(stackmate.load(self.path)))

    def test_legacy_oracle_capacity_switch(self):
        old = dict(PLAN, host='oracle-existing', budget='free', oci_account='ready', oci_target='new',
                   oci_region='confirmed', oci_shape='eligible', oci_access='ready', oci_cost='zero',
                   oci_launch='unavailable')
        self.path.parent.mkdir()
        self.path.write_text(json.dumps(dict(version=1, answers=old)))
        self.assertIn('Out of capacity', self.cli('oracle status'))
        self.cli('switch-host ovh', 2)
        self.cli('switch-host ovh --approve switch', 2)
        self.assertEqual(old, stackmate.load(self.path))
        self.cli('switch-host ovh --approve switch --discuss-costs')
        self.assertEqual(old, stackmate.load(next(self.path.parent.glob('before-provider-*'))))
        self.assertEqual(PLAN, stackmate.load(self.path))
        self.assertIn('ovh_account', self.cli('vps status'))
        stackmate.save(self.path, dict(old, oci_launch='pending'))
        self.cli('switch-host existing --approve switch', 2)
        stackmate.save(self.path, old)
        self.cli('switch-host existing --approve switch')
        self.assertIn('ssh_target', self.cli('vps status'))

    def test_smaller_manual_a1_requires_fresh_checks(self):
        stackmate.save(self.path, dict(PLAN, host='oracle-existing'))
        self.answer('ready new confirmed unavailable', 'oracle')
        self.assertIn('oci_shape', self.cli('oracle back'))
        self.answer('small-eligible ready', 'oracle')
        with self.assertRaises(ValueError):
            cloudplan.eligible(stackmate.load(self.path))
        self.assertIn('1 OCPU, 6 GB', self.cli('summary --mode advanced'))
        self.answer('zero running match verified', 'oracle')
        self.assertEqual(('arm64', 6144), bundle.target(stackmate.load(self.path)))

    def test_manifest_missing_amd64(self):
        record = dict(images=[dict(os='linux', architecture='arm64')])
        with patch('urllib.request.urlopen', return_value=io.BytesIO(json.dumps(record).encode())):
            self.assertIn('amd64', check_images.check('hermes')[1])

    def test_beta_update_from_previous_pin(self):
        tag = 'v' + Path('VERSION').read_text().strip()
        release = dict(tag_name=tag, draft=False, prerelease=True, assets=[
            dict(name='bootstrap.py'), dict(name=f'StackMate-{tag}.zip', digest='sha256:' + 'a' * 64)])
        self.assertEqual(tag, updates.candidate('v0.4.0-beta.1', [release])[0])
