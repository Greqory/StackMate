import io
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import bundle
from server import ops


PLAN = dict(oci_login='verified', oci_cpu='1500', oci_memory='9000', oci_disk='200',
            domain='owned', access='public', cloudflare='active-zone')


class Deployment(unittest.TestCase):
    def test_private_and_pinned(self):
        cfg, owners, route = bundle.build(PLAN, bundle.APPS)
        self.assertIsNone(route)
        self.assertNotIn('cloudflared', cfg['services'])
        for name, s in cfg['services'].items():
            self.assertRegex(s['image'], r'@sha256:[a-f0-9]{64}$')
            self.assertEqual('linux/arm64', s['platform'])
            self.assertNotIn('privileged', s)
            self.assertNotIn('network_mode', s)
            self.assertTrue(all(p.startswith('127.0.0.1:') for p in s.get('ports', [])))
            self.assertEqual('docker.sock' in str(s), name == 'portainer')
        self.assertEqual(owners['n8n'], 1000)
        self.assertEqual(cfg['services']['hermes']['volumes'], ['./data/hermes:/opt/data'])

    def test_invalid_and_unconfirmed(self):
        for change in [dict(domain='skip'), dict(access='my-devices'), dict(cloudflare='account'),
                       dict(oci_login='failed')]:
            with self.assertRaises(ValueError):
                bundle.build(dict(PLAN, **change), ['n8n'], 'hook.example.com/hello')
        for hook in ['example.com/x', 'app.example.com/../ui', 'hook.example.com/a`', 'x/y', 'a.b.co/$ENV']:
            with self.assertRaises(ValueError):
                bundle.build(PLAN, ['n8n'], hook)
        with self.assertRaises(ValueError):
            bundle.build(dict(PLAN, oci_cpu='744'), bundle.APPS)

    def test_public_route(self):
        cfg, _, route = bundle.build(PLAN, ['n8n', 'hermes'], 'work.example.org/inbox')
        self.assertEqual(route['http']['routers']['hook']['rule'],
                         'Host(`work.example.org`) && Path(`/webhook/inbox`) && Method(`POST`)')
        self.assertEqual(cfg['services']['cloudflared']['networks'], ['edge'])
        self.assertNotIn('ports', cfg['services']['traefik'])
        self.assertNotIn('ports', cfg['services']['cloudflared'])

    def test_generate_once(self):
        with tempfile.TemporaryDirectory() as folder, redirect_stdout(io.StringIO()):
            path = Path(folder) / 'output'
            bundle.render(PLAN, path, ['n8n'], 'hook.example.org/test')
            self.assertTrue((path / 'route.yml').exists())
            self.assertEqual((path / 'ops.py').read_text(), Path('server/ops.py').read_text())
            self.assertFalse((path / 'state.json').exists())
            self.assertEqual(path.stat().st_mode & 0o777, 0o700)
            with self.assertRaises(FileExistsError):
                bundle.render(PLAN, path, [], None)

    @unittest.skipUnless(shutil.which('docker'), 'Compose unavailable')
    def test_compose_schema(self):
        for apps, hook in [([], None), (['hermes', 'kuma'], None), (bundle.APPS, 'hook.example.com/test')]:
            cfg, _, _ = bundle.build(PLAN, apps, hook)
            with tempfile.TemporaryDirectory() as folder:
                # Some Compose versions check env_file paths even with --no-env-resolution.
                if 'beszelagent' in cfg['services']:
                    agent = cfg['services']['beszelagent']
                    self.assertEqual(agent['env_file'], ['/etc/stackmate/beszel.env'])
                    fixture = Path(folder) / 'beszel.env'
                    fixture.touch()
                    agent['env_file'] = [str(fixture)]
                subprocess.run(['docker', 'compose', '-f', '-', 'config', '-q'], cwd=folder,
                               input=json.dumps(cfg), text=True, check=True)

    def test_target_guard(self):
        result = subprocess.run(['bash', 'server/host.sh', 'packages', '--apply'], capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(b'Expected root-owned', result.stderr)

    def test_resume_uses_markers_without_claiming_live_health(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(ops, 'CONFIG', Path(folder)):
            self.assertIn('packages', ops.next_step({}))
            for name in ('packages-installed', 'recovery-tested', 'ssh-hardened', 'private-tested', 'docker-installed'):
                (Path(folder) / name).touch()
            self.assertIn('Infrastructure-only', ops.next_step({}))
            self.assertIn('prepare', ops.next_step({'kuma': {}}))

    def test_approval_before_pulls(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(ops, 'CONFIG', Path(folder)), \
                patch.object(ops, 'run') as run, patch.object(ops, 'require') as require:
            for name, gate in [('portainer', 'socket-approved'), ('hermes', 'isolation-reviewed'),
                               ('cloudflared', 'public-reviewed')]:
                require.side_effect = [None] * 4 + [ValueError('missing')]
                with self.assertRaises(ValueError):
                    ops.prepare({name: {}})
                require.assert_called_with(gate)
                run.assert_not_called()

    def test_unhealthy_service_suppresses_heartbeat(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(ops, 'CONFIG', Path(folder)), \
                patch.object(ops, 'active', return_value=['n8n']), \
                patch.object(ops, 'run', side_effect=[None, 'unhealthy\n']), \
                patch('urllib.request.urlopen') as send:
            (Path(folder) / 'heartbeat').touch()
            with self.assertRaisesRegex(RuntimeError, 'unhealthy'):
                ops.doctor({'n8n': {}})
            send.assert_not_called()


class Backup(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(tmp.name)
        Path('data').mkdir()
        Path('data/fixture').write_text('known record')
        Path('compose.json').write_text('{}')
        Path('owners.json').write_text('{}')

    def test_restart_after_error(self):
        with patch.object(ops, 'restic', side_effect=[None, RuntimeError('failed')]), \
             patch.object(ops, 'active', return_value=[]), patch.object(ops, 'run') as run:
            with self.assertRaises(RuntimeError):
                ops.snapshot(['n8n'])
            self.assertEqual(run.call_args_list[0].args[-2:], ('stop', 'n8n'))
            self.assertEqual(run.call_args_list[-1].args[-2:], ('start', 'n8n'))
            self.assertFalse(Path('.last-backup').exists())

    @unittest.skipUnless(shutil.which('restic'), 'Restic unavailable')
    def test_restic_roundtrip(self):
        with patch.dict(os.environ, {'PATH': os.environ['PATH'], 'HOME': str(Path.cwd()),
                                     'RESTIC_PASSWORD': os.urandom(24).hex(),
                                     'RESTIC_REPOSITORY': str(Path('repo').resolve())}, clear=True):
            ops.restic('init')
            ops.snapshot([])
            ops.restic('check')
            Path('data/fixture').write_text('new live record')
            ops.restore(Path('copy').resolve())
            self.assertEqual(Path('copy/data/fixture').read_text(), 'known record')
            self.assertEqual(Path('data/fixture').read_text(), 'new live record')
            with self.assertRaises(FileExistsError):
                ops.restore(Path('copy').resolve())
