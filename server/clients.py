"""Private Hermes setup and local application readiness checks on a dedicated target."""
import argparse
import fcntl
import http.client
import ipaddress
import json
import os
from pathlib import Path
import re
import subprocess

if __package__:
    from . import ops, review
else:
    import ops
    import review

LOCAL = 'http://127.0.0.1:9120'


def command(*args):
    return subprocess.run(args, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                          check=True, timeout=60).stdout.strip()


def address():
    state = json.loads(command('tailscale', 'status', '--json', '--peers=false'))
    host = state['Self']['DNSName'].rstrip('.').lower()
    if (state['BackendState'] != 'Running' or state['Self']['Online'] is not True
            or not re.fullmatch(r'[a-z0-9-]+\.[a-z0-9-]+\.ts\.net', host)):
        raise ValueError('No active private Tailscale hostname. Check the device and MagicDNS.')
    return host


def route_state(host):
    config = json.loads(command('tailscale', 'serve', 'status', '--json'))
    # Tailscale may serialize a missing ServeConfig as null. Confirm that
    # interpretation with the CLI's human-readable empty-state response.
    if config == {} or (config is None and command('tailscale', 'serve', 'status') == 'No serve config'):
        return 'free'
    # Refuse to edit any unknown, shared, foreground or public configuration.
    if (isinstance(config, dict) and set(config) <= {'TCP', 'Web', 'AllowFunnel'}
            and not config.get('AllowFunnel') and config.get('TCP') == {'443': {'HTTPS': True}}
            and config.get('Web') == {host + ':443': {'Handlers': {'/': {'Proxy': LOCAL}}}}):
        return 'ours'
    raise ValueError('Unexpected Serve or Funnel settings. Leave them intact and review privately.')


def local_status(port, path):
    conn = http.client.HTTPConnection('127.0.0.1', port, timeout=5)
    try:
        conn.request('GET', path)
        response = conn.getresponse()
        if response.status != 200:
            raise ValueError('Application is not ready. No route changed.')
        return json.loads(response.read(65536))
    finally:
        conn.close()


def gate():
    status = local_status(9120, '/api/status')
    if status.get('auth_required') is not True or status.get('auth_providers') != ['nous']:
        raise ValueError('Expected mandatory Nous sign-in alone. Stop before enabling Serve.')


def configure(host):
    # The Docker bridge is the peer for the host-side Tailscale reverse proxy.
    container = command(*ops.COMPOSE, 'ps', '-q', 'hermes')
    if not re.fullmatch('[0-9a-f]{12,64}', container):
        raise ValueError('Expected one running Hermes container.')
    ip = ipaddress.IPv4Address(command('docker', 'inspect', '--format',
        '{{range .NetworkSettings.Networks}}{{.Gateway}}{{end}}', container))
    if not ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_unspecified:
        raise ValueError('Unexpected Docker bridge address.')
    cli = [*ops.COMPOSE, 'exec', '-T', '--user', '10000:10000', 'hermes', 'hermes']
    for key, value in [('dashboard.trusted_proxies', json.dumps([str(ip)])),
                       ('webapp.public_url', 'https://' + host), ('webapp.port', '9120'),
                       ('webapp.host', '0.0.0.0'), ('webapp.enabled', 'true')]:
        command(*cli, 'config', 'set', key, value)
    command(*ops.COMPOSE, 'restart', 'hermes')
    print('Hermes restarted. Once ready, check sign-in with clients.py check. No route added.')


def run(action, approved):
    if action in ('configure', 'serve') and approved != action:
        raise ValueError('Explicit approval required for this phase.')
    services = json.loads(Path('compose.json').read_text())['services']
    if action == 'n8n':
        if 'n8n' not in services or command(*ops.COMPOSE, 'port', 'n8n', '5678') != '127.0.0.1:5678':
            raise ValueError('Expected private n8n on loopback.')
        if local_status(5678, '/healthz/readiness').get('status') != 'ok':
            raise ValueError('n8n readiness not confirmed.')
        print('n8n reports ready. Run the sample workflow to test execution.')
        return
    if services.get('hermes', {}).get('ports') != ['127.0.0.1:9120:9120']:
        raise ValueError('Use a reviewed Hermes app bundle. Do not open public ports.')
    for marker in ('private-tested', 'isolation-reviewed'):
        ops.require(marker)
    if command(*ops.COMPOSE, 'port', 'hermes', '9120') != '127.0.0.1:9120':
        raise ValueError('Unexpected Hermes port mapping.')
    host = address()
    route = route_state(host)
    if action == 'configure':
        if route != 'free':
            raise ValueError('An existing route is in use. Do not change its backend.')
        ops.require('hermes-registration-reviewed')
        configure(host)
        return
    gate()
    if action == 'serve' and route == 'free':
        ops.require('hermes-registration-reviewed')
        if route_state(host) != 'free':
            raise ValueError('Serve changed. Stop and review.')
        command('tailscale', 'serve', '--bg', '--https=443', LOCAL)
        route = route_state(host)
        if route != 'ours':
            raise ValueError('Check Serve privately before continuing.')
    print('Local Nous gate confirmed. ' + ('Private route present. Test from your device.' if route == 'ours'
                                           else 'No Serve route configured.'))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['configure', 'check', 'serve', 'n8n'])
    parser.add_argument('--approve', choices=['configure', 'serve'])
    args = parser.parse_args()
    if os.geteuid() or Path.cwd() != ops.ROOT or ops.ROOT.stat().st_uid != 0:
        parser.error('Run on the approved host from root-owned /opt/stackmate.')
    os.umask(0o077)
    try:
        review.verify(ops.ROOT)
        with open('.ops.lock', 'a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            run(args.action, args.approve)
    except (ValueError, RuntimeError) as error:
        # Show only known local messages. Upstream text can contain identifiers.
        if type(error) is ValueError and str(error).startswith(('Expected ', 'An existing route', 'Unexpected Serve',
                'Use a reviewed', 'Explicit approval', 'No active private', 'Application is not ready')):
            parser.error(str(error))
        parser.error('Check the reviewed bundle and owner checkpoints in CLIENTS.md. No automatic retry.')
    except (OSError, subprocess.SubprocessError, http.client.HTTPException, AttributeError, TypeError, KeyError):
        parser.error('Client setup incomplete. Check the current phase privately in CLIENTS.md before retrying. Do not widen access.')
