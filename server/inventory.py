"""Standalone, opt-in Docker snapshot of explicitly named containers only."""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import time


ROLES = {
    'portainer': 'Portainer', 'traefik': 'Traefik', 'cloudflared': 'Cloudflare Tunnel',
    'n8n': 'n8n', 'hermes': 'Hermes', 'homepage': 'Homepage', 'kuma': 'Uptime Kuma',
    'beszel': 'Beszel', 'beszelagent': 'Beszel Agent', 'tailscale': 'Tailscale',
    'postgres': 'PostgreSQL', 'redis': 'Redis', 'vaultwarden': 'Vaultwarden',
    'paperless': 'Paperless-ngx', 'nextcloud': 'Nextcloud', 'immich': 'Immich',
    'caddy': 'Caddy', 'nginx': 'NGINX', 'grafana': 'Grafana', 'jellyfin': 'Jellyfin',
}
FIELDS = {
    'state': ('running', 'paused', 'restarting', 'created', 'exited', 'dead', 'removing'),
    'health': ('healthy', 'unhealthy', 'starting', 'none'),
    'binding': ('loopback', 'other', 'none'),
    'network': ('host', 'other'),
    'restart': ('always', 'unless-stopped', 'on-failure', 'no', 'none'),
    'image': ('pinned', 'mutable'),
}

# Project fields inside Docker's formatter. No environment, labels, URLs,
# mount paths, logs, addresses, IDs or image names are returned to StackMate.
FORMAT = (
    '{{.State.Status}}|{{with index .State "Health"}}{{.Status}}{{else}}none{{end}}|'
    '{{range .HostConfig.PortBindings}}{{range .}}'
    '{{if or (eq .HostIp "127.0.0.1") (eq .HostIp "::1")}}L{{else}}O{{end}}'
    '{{end}}{{end}}|{{if eq .HostConfig.NetworkMode "host"}}host{{else}}other{{end}}|'
    '{{if .HostConfig.RestartPolicy.Name}}{{.HostConfig.RestartPolicy.Name}}{{else}}none{{end}}|'
    '{{if eq (len (split .Config.Image "@sha256:")) 2}}pinned{{else}}mutable{{end}}|'
    '{{if eq .Name "/EXACT_NAME"}}match{{else}}different{{end}}'
)


def selected(values):
    targets = {}
    for text in values:
        role, _, name = text.partition('=')
        if (role not in ROLES or role in targets or name in targets.values()
                or not re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9_.-]{0,127}', name)):
            raise ValueError('Use one supported ROLE=exact-container-name per service.')
        targets[role] = name
    if not targets:
        raise ValueError('Choose at least one container.')
    return targets


def validate(data):
    if (not isinstance(data, dict) or set(data) != {'version', 'observed', 'services'}
            or type(data['version']) is not int or data['version'] != 1):
        raise ValueError('Expected a StackMate inventory snapshot only.')
    timestamp = data['observed']
    if type(timestamp) is not int or not 0 < timestamp <= time.time() + 60:
        raise ValueError('Invalid snapshot time.')
    rows = data['services']
    if not isinstance(rows, dict) or not rows or not set(rows) <= ROLES.keys():
        raise ValueError('Unsupported inventory selection.')
    for row in rows.values():
        if not isinstance(row, dict) or row.keys() != FIELDS.keys() or any(row[k] not in v for k, v in FIELDS.items()):
            raise ValueError('Unexpected inventory data. Do not supply raw Docker output.')
    return data


def collect(values):
    targets = selected(values)
    rows = {}
    with tempfile.TemporaryDirectory() as folder:
        for role, name in targets.items():
            cmd = ['docker', '--host', 'unix:///var/run/docker.sock', '--config', folder,
                   'container', 'inspect', '--format', FORMAT.replace('EXACT_NAME', name), name]
            result = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                                    cwd=folder, env={'PATH': os.environ.get('PATH', os.defpath), 'HOME': folder},
                                    check=True, timeout=15)
            state, health, ports, network, restart, image, actual = result.stdout.strip().split('|')
            if actual != 'match' or not re.fullmatch('[LO]*', ports):
                raise ValueError('Unexpected container identity or binding data.')
            rows[role] = dict(state=state, health=health, network=network, restart=restart,
                              binding='other' if 'O' in ports else ('loopback' if ports else 'none'),
                              image=image)
    return validate(dict(version=1, observed=int(time.time()), services=rows))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--container', action='append', required=True)
    parser.add_argument('--approve', choices=['inspect'], required=True)
    args = parser.parse_args()
    try:
        print(json.dumps(collect(args.container)))
    except (ValueError, OSError, subprocess.SubprocessError):
        sys.exit('Inventory incomplete. Confirm exact names and authorized Docker access. No snapshot emitted.')
