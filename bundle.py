"""Render a private, reviewable deployment directory. Never contact a server."""
import json
import re
import shutil
from pathlib import Path
from oracle_phase import capacity
import vps_phase
from server.review import fingerprint


# Multi-platform indexes checked for linux/arm64 and linux/amd64 on 2026-12-21.
IMAGES = {
    'portainer': ('portainer/portainer-ce', 'lts', '5f54937b7cd8db38d917f529153ad77bdd79752fc6beef9b34b45c6ef305ab9f'),
    'kuma': ('louislam/uptime-kuma', '2', 'd4cc60d8f4f2b103425ae4206ddbb2f2cc8f01b3280c7b9f9b4f1a5dc9eb279e'),
    'hermes': ('nousresearch/hermes-agent', 'latest', '9e2becbb852d515be0261ae813bffbfc5bd0389446e90e7518f93b4d58be90a0'),
    'n8n': ('n8nio/n8n', 'stable', 'e58f2e66fe8f22ddc13445a3eb7bdbb9417e68fb24565fd680b1db87767ede04'),
    'homepage': ('gethomepage/homepage', 'latest', '4bc3722255a9265326a963ec0897fd4281a3431f7506e0b4f72dd51187f2242f'),
    'traefik': ('library/traefik', 'v3', '1b619d8d1a5b81c0669c88bb131d09e8fbf578f5105e6d4bc516121ef7db0a09'),
    'cloudflared': ('cloudflare/cloudflared', 'latest', '1984c699f48667554b8249e4f4953bf3d217ec20a9f6974a3770fb79712087e4'),
    'beszel': ('henrygd/beszel', 'latest', 'b0be90bd4aee2993fde763032a5098ce4386fba43cfe5031ec017b8d9e8c97a2'),
    'beszelagent': ('henrygd/beszel-agent', 'latest', '343254226ae57a5cc6f8c23c755b1464730aba2abc7043116a2e222711ec6e1a'),
}
# host port, internal port, persistent mount, memory MiB, owner
APPS = {
    'portainer': (9443, 9443, '/data', 384, 0),
    'kuma': (3001, 3001, '/app/data', 512, 0),
    'n8n': (5678, 5678, '/home/node/.n8n', 1536, 1000),
    'hermes': (None, None, '/opt/data', 2048, 10000),
    'homepage': (3000, 3000, '/app/config', 384, 0),
    'beszel': (8090, 8090, '/beszel_data', 256, 0),
}


def service(name, memory):
    image, _, digest = IMAGES[name]
    return {'image': f'{image}@sha256:{digest}',
            'restart': 'unless-stopped', 'mem_limit': f'{memory}m', 'pids_limit': 384,
            'security_opt': ['no-new-privileges:true'], 'stop_grace_period': '60s',
            'networks': [name], 'logging': {'driver': 'local', 'options': {
                'max-size': '10m', 'max-file': '3'}}}


def target(a):
    if a.get('host') in vps_phase.HOSTS:
        return vps_phase.target(a)
    if a.get('oci_login') != 'verified':
        raise ValueError('Finish the Oracle SSH check before preparing a deployment.')
    return 'arm64', capacity(a) * 6144


def build(a, apps, hook=None):
    arch, ram = target(a)
    if not set(apps) <= APPS.keys():
        raise ValueError('Unknown application')
    services, owners = {}, {}
    for name in sorted(set(apps)):
        port, internal, mount, memory, owner = APPS[name]
        owners[name] = owner
        s = services[name] = service(name, memory)
        s['volumes'] = [f'./data/{name}:{mount}']
        if port:
            s['ports'] = [f'127.0.0.1:{port}:{internal}']
        if name == 'portainer':
            s['volumes'].append('/var/run/docker.sock:/var/run/docker.sock')
        if name == 'homepage':
            s['environment'] = {'HOMEPAGE_ALLOWED_HOSTS': 'localhost:3000,127.0.0.1:3000'}
        if name == 'beszel':
            s['environment'] = {'APP_URL': 'http://localhost:8090'}
            s['volumes'].append('./socket:/beszel_socket')
            agent = services['beszelagent'] = service('beszelagent', 128)
            owners['beszelagent'] = 0
            agent.update(networks=['beszel'], volumes=['./socket:/beszel_socket',
                         './data/beszelagent:/var/lib/beszel-agent'],
                         env_file=['/etc/stackmate/beszel.env'],
                         environment={'LISTEN': '/beszel_socket/beszel.sock', 'HUB_URL': 'http://beszel:8090'})
        if name == 'hermes':
            s['command'] = ['gateway', 'run']
            s['environment'] = {'HERMES_UID': '10000', 'HERMES_GID': '10000'}
            if a.get('channel') == 'app':
                s['ports'] = ['127.0.0.1:9120:9120']
        if name == 'n8n':
            s['environment'] = {'N8N_DIAGNOSTICS_ENABLED': 'false',
                                'N8N_ENFORCE_SETTINGS_FILE_PERMISSIONS': 'true',
                                'N8N_BLOCK_ENV_ACCESS_IN_NODE': 'true'}
    route = None
    if hook:
        if (a.get('domain') != 'owned' or a.get('cloudflare') != 'active-zone'
                or a.get('access') != 'public' or 'n8n' not in services):
            raise ValueError('Requires n8n, public intent, an owned domain and an active Cloudflare zone.')
        host, sep, slug = hook.partition('/')
        label = r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?'
        if (not sep or len(host) > 253 or not re.fullmatch(rf'(?:{label}\.){{2,}}[a-z]{{2,63}}', host)
                or not re.fullmatch('[a-z0-9-]{1,64}', slug)):
            raise ValueError('Use a lowercase public subdomain and a single webhook slug.')
        services['n8n']['environment'].update(WEBHOOK_URL=f'https://{host}/', N8N_PROXY_HOPS='2')
        proxy = services['traefik'] = service('traefik', 256)
        proxy.update(networks=['edge', 'n8n'], command=['--entrypoints.hooks.address=:8080',
                     '--providers.file.filename=/etc/route.yml'], volumes=['./route.yml:/etc/route.yml:ro'])
        tunnel = services['cloudflared'] = service('cloudflared', 256)
        tunnel.update(networks=['edge'], user='65532:65532', command=['tunnel', '--no-autoupdate', 'run',
                      '--token-file', '/run/tunnel-token'], volumes=['/etc/stackmate/tunnel-token:/run/tunnel-token:ro'])
        route = {'http': {'routers': {'hook': {'entryPoints': ['hooks'], 'service': 'n8n',
                 'rule': f'Host(`{host}`) && Path(`/webhook/{slug}`) && Method(`POST`)'}},
                 'services': {'n8n': {'loadBalancer': {'servers': [{'url': 'http://n8n:5678'}]}}}}}
    for spec in services.values():
        spec['platform'] = 'linux/' + arch
    memory = sum(int(s['mem_limit'][:-1]) for s in services.values())
    if memory > ram - 2048:
        raise ValueError('Insufficient memory reserve. Select fewer applications.')
    networks = sorted({net for s in services.values() for net in s['networks']})
    return {'name': 'stackmate', 'services': services, 'networks': {n: {} for n in networks}}, owners, route


def render(a, directory, apps, hook):
    compose, owners, route = build(a, apps, hook)
    dst = Path(directory).expanduser().resolve()
    source = Path(__file__).resolve().parent
    if source == dst or source in dst.parents:
        raise ValueError('Choose a new directory outside the repository.')
    dst.mkdir(mode=0o700, parents=True, exist_ok=False)
    preferences = {k: a[k] for k in ('mode', 'goal', 'usage', 'budget', 'channel', 'backup') if k in a}
    preferences['architecture'] = target(a)[0]
    files = {'owners.json': owners, 'compose.json': compose, 'preferences.json': preferences}
    if route:
        files['route.yml'] = route  # JSON is valid YAML; Traefik selects its parser by suffix.
    for name, data in files.items():
        (dst / name).write_text(json.dumps(data, indent=2) + '\n')
    for name in ('host.sh', 'ops.py', 'review.py', 'clients.py', 'success.py', 'handover.py', 'stackmate@.service', 'stackmate@backup.timer',
                 'stackmate@doctor.timer', 'stackmate@check.timer', 'AGENTS.md'):
        shutil.copyfile(source / 'server' / name, dst / name)
    shutil.copyfile(source / 'docs' / 'operations.md', dst / 'OPERATIONS.md')
    shutil.copyfile(source / 'docs' / 'clients.md', dst / 'CLIENTS.md')
    shutil.copyfile(source / 'docs' / 'first-steps.md', dst / 'FIRST-STEPS.md')
    if 'n8n' in compose['services']:
        shutil.copyfile(source / 'examples' / 'monthly-budget.json', dst / 'monthly-budget.json')
    shutil.copyfile(source / 'VERSION', dst / 'VERSION')
    (dst / 'manifest.json').write_text(json.dumps(fingerprint(dst), indent=2) + '\n')
    print(f'Local bundle: {dst}. Review OPERATIONS.md before any transfer. No server changed.')
