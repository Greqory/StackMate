import copy
import http.server
import json
import os
from pathlib import Path
import shutil
import socketserver
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

import adoption
from server import inventory


def sample():
    return dict(version=1, observed=int(time.time()) - 20,
                services={'portainer': dict(state='running', health='none', network='other',
                                            binding='loopback', restart='always', image='pinned')})


class AdoptionTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.state = self.home / '.stackmate'

    def cli(self, args, data=None, code=0):
        text = json.dumps(data or sample())
        p = subprocess.run([sys.executable, '-B', 'stackmate.py', *args.split()],
                           env=dict(os.environ, HOME=str(self.home), USERPROFILE=str(self.home)),
                           capture_output=True, text=True, input=text, timeout=10)
        self.assertEqual(p.returncode, code, p.stderr)
        return p.stderr + p.stdout

    def test_preview_and_consent(self):
        self.assertIn('Portainer', self.cli('adopt preview --stdin --lang de'))
        for cmd in ['adopt preview --container n8n=example', 'adopt save lab --stdin',
                    'adopt save lab --container n8n=example --approve save',
                    'adopt refresh lab --stdin --approve save']:
            self.assertIn('PAUSED', self.cli(cmd, code=2))
        self.assertFalse(self.state.exists())

    def test_independent_profile_end_to_end(self):
        self.state.mkdir()
        (self.state / 'state.json').write_text('unrelated')
        cmd = 'adopt save lab --stdin --fact provider=oracle --fact dns=cloudflare --approve save'
        self.cli(cmd)
        self.assertEqual(self.cli('adopt list').strip(), 'lab')
        self.assertIn('already used', self.cli(cmd, code=2))
        self.assertIn('no health check', self.cli('maintenance --adopted lab', code=1))
        self.assertIn('UNKNOWN', self.cli('security-check --adopted lab', code=1))
        self.assertIn('offline', self.cli('maintenance --adopted lab --online', code=2))
        text = self.cli('handover --adopted lab --lang de --mode advanced')
        self.assertIn('Bestandsaufnahme', text)
        self.assertIn('cloudflare', text)
        self.assertNotIn('localhost', text)
        self.assertEqual((self.state / 'state.json').read_text(), 'unrelated')
        self.assertEqual((self.state / 'adopted/lab.json').stat().st_mode & 0o777, 0o600)
        self.assertFalse((self.state / 'release.json').exists())

    def test_refresh_and_drift(self):
        data = sample()
        adoption.save(self.state, 'lab', data, {'restore': 'tested'})
        newer = copy.deepcopy(data)
        newer['observed'] += 10
        newer['services']['portainer']['state'] = 'exited'
        for invalid in (data, dict(newer, services={'n8n': newer['services']['portainer']})):
            with self.assertRaises(ValueError):
                adoption.save(self.state, 'lab', invalid, {}, refresh=True)
        self.assertEqual(adoption.read(self.state, 'lab')['snapshot'], data)
        adoption.save(self.state, 'lab', newer, {}, refresh=True)
        after = adoption.read(self.state, 'lab')
        self.assertEqual(after['facts'], {})
        self.assertIn('running → exited', adoption.report(after))

    def test_reject_unexpected_or_stale_inputs(self):
        raw = sample()
        raw['services']['portainer']['env'] = 'private-fixture'
        for data in [raw, {'unexpected': 'private-fixture'}, dict(sample(), observed=1),
                     dict(sample(), observed=int(time.time()) + 1000)]:
            message = self.cli('adopt save lab --stdin --approve save', data, code=2)
            self.assertNotIn('private-fixture', message)
        with self.assertRaises(ValueError):
            adoption.decode('{"state":1,"state":2}')
        self.assertFalse(self.state.exists())

    def test_no_discovery_or_partial_import(self):
        with patch('server.inventory.subprocess.run') as run:
            for choices in [[], ['n8n=*'], ['unknown=name'], ['n8n=--help'], ['n8n=one', 'n8n=two']]:
                with self.assertRaises(ValueError):
                    inventory.collect(choices)
            run.assert_not_called()
            run.return_value.stdout = 'running|none|L|other|always|pinned|different'
            with self.assertRaises(ValueError):
                inventory.collect(['n8n=example'])

    def test_no_linked_state(self):
        self.state.mkdir()
        (self.state / 'adopted').symlink_to(self.home, target_is_directory=True)
        with self.assertRaises(ValueError):
            adoption.save(self.state, 'lab', sample(), {})
        with self.assertRaises(ValueError):
            adoption.alias('../unexpected')

    @unittest.skipUnless(shutil.which('docker') and hasattr(socketserver, 'UnixStreamServer'), 'Docker CLI / Unix required')
    def test_real_docker_formatter_against_synthetic_socket(self):
        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass

            def do_HEAD(self):
                self.send_response(200)
                self.send_header('API-Version', '1.48')
                self.end_headers()

            def do_GET(self):
                name = 'first' if '/first/' in self.path else 'second'
                state = {'Status': 'running'}
                if name == 'second':
                    state['Health'] = {'Status': 'healthy'}
                record = {'Name': '/' + name, 'State': state,
                          'HostConfig': {'NetworkMode': 'bridge', 'RestartPolicy': {'Name': 'always'},
                                         'PortBindings': {'80/tcp': [{'HostIp': '127.0.0.1' if name == 'first' else ''}]}},
                          'Config': {'Image': 'fixture@sha256:' + '1' * 64, 'Env': ['private-fixture']}}
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps(record).encode())

        path = str(self.home / 'fake')
        real_run = subprocess.run

        def local_only(cmd, **kwargs):
            self.assertEqual(cmd[2], 'unix:///var/run/docker.sock')
            cmd[2] = 'unix://' + path
            result = real_run(cmd, **kwargs)
            self.assertNotIn('private-fixture', result.stdout)
            return result

        with socketserver.UnixStreamServer(path, Handler) as server:
            threading.Thread(target=server.serve_forever, daemon=True).start()
            try:
                with patch('server.inventory.subprocess.run', side_effect=local_only):
                    data = inventory.collect(['portainer=first', 'traefik=second'])
            finally:
                server.shutdown()
        self.assertEqual(data['services']['portainer'], sample()['services']['portainer'])
        self.assertEqual(data['services']['traefik']['binding'], 'other')
        self.assertEqual(data['services']['traefik']['health'], 'healthy')
        self.assertNotIn('first', json.dumps(data))
