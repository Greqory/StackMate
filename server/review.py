"""Read-only StackMate release checks. Never display configuration values."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import time


FILES = ('compose.json', 'owners.json', 'ops.py', 'review.py', 'host.sh', 'VERSION',
         'stackmate@.service', 'stackmate@backup.timer', 'stackmate@check.timer',
         'stackmate@doctor.timer', 'AGENTS.md', 'OPERATIONS.md', 'clients.py', 'CLIENTS.md',
         'success.py', 'handover.py', 'preferences.json', 'FIRST-STEPS.md')


def fingerprint(directory):
    names = list(FILES)
    if (directory / 'route.yml').exists():
        names.append('route.yml')
    if (directory / 'monthly-budget.json').exists():
        names.append('monthly-budget.json')
    result = {}
    for name in names:
        p = directory / name
        if p.is_symlink() or not p.is_file():
            raise ValueError('Missing or linked bundle file. Stop and review the original.')
        result[name] = hashlib.sha256(p.read_bytes()).hexdigest()
    return result


def verify(directory):
    manifest = directory / 'manifest.json'
    if manifest.is_symlink() or not manifest.is_file():
        raise ValueError('No local release manifest. Do not apply changes.')
    if json.loads(manifest.read_text()) != fingerprint(directory):
        raise ValueError('Files changed since generation. Review and regenerate before applying.')
    if any((directory / name).is_symlink() for name in ('data', 'socket')) or (directory / '.env').exists():
        raise ValueError('Unexpected deployment inputs. Stop and review the directory.')


def query(*args):
    try:
        result = subprocess.run(args, text=True, capture_output=True, timeout=12, check=True)
        return result.stdout.strip()
    except (OSError, subprocess.SubprocessError, UnicodeError):
        return None


def status(ok, message):
    prefix = 'UNKNOWN' if ok is None else ('OK' if ok else 'REVIEW')
    return f'{prefix}: {message}'


def host_checks(directory, services, mode):
    config = Path('/etc/stackmate')
    if mode == 'security-check':
        settings = query('sshd', '-T')
        required = {'passwordauthentication no', 'kbdinteractiveauthentication no',
                    'permitrootlogin no', 'pubkeyauthentication yes'}
        yield status(required <= set(settings.splitlines()) if settings else None,
                     'SSH defaults: public keys enabled; password, interactive and root login disabled')
        yield status(bool(query('tailscale', 'ip', '-4')) or None, 'Private network address available')
        yield status(True if (config / 'recovery-tested').is_file() else None,
                     'Owner recorded an independent recovery test')
        if services:
            rule = query('iptables', '-w', '-C', 'DOCKER-USER', '-d', '169.254.169.254/32', '-j', 'REJECT')
            yield status(True if rule is not None else None, 'Docker metadata isolation rule confirmed')
        yield 'UNKNOWN: Confirm cloud ingress, tailnet permissions and live recovery with the owner.'
    else:
        disk = shutil.disk_usage(directory)
        yield status(disk.free >= max(disk.total * .15, 2 * 1024**3), 'Free disk reserve')
        if services:
            running = query('docker', 'ps', '--filter', 'label=com.docker.compose.project=stackmate',
                            '--format', '{{.Label "com.docker.compose.service"}}')
            yield status(set(running.splitlines()) == set(services) if running is not None else None,
                         'Expected containers running; application behavior needs separate confirmation')
        for unit in ('stackmate@doctor.timer', 'stackmate@backup.timer', 'stackmate@check.timer'):
            yield status(True if query('systemctl', 'is-active', unit) == 'active' else None, unit)
    stamp = directory / '.last-backup'
    yield status(0 <= time.time() - stamp.stat().st_mtime <= 36 * 3600 if stamp.is_file() else None,
                 'Local backup success marker within 36 hours')
    yield status(True if (config / 'backup-tested').is_file() else None,
                 'Owner recorded a restore drill; verify again before relying on the data')


def review(directory, mode, live=False):
    if live and (directory != Path('/opt/stackmate') or directory.resolve() != directory or os.geteuid() != 0):
        raise ValueError('Live checks require the authorized target at /opt/stackmate.')
    verify(directory)
    services = json.loads((directory / 'compose.json').read_text())['services']
    yield 'OK: Packaged files match their local generation record.'
    yield status(all(port.startswith('127.0.0.1:') for s in services.values() for port in s.get('ports', [])),
                 'Declared web ports restricted to this machine')
    yield status(all('@sha256:' in s['image'] and not s.get('privileged') and
                     'network_mode' not in s for s in services.values()), 'Pinned images and private network defaults')
    if 'portainer' in services:
        yield 'REVIEW: Portainer controls the host. Confirm continued need and private access.'
    if 'cloudflared' in services:
        yield 'REVIEW: Public webhook selected. Confirm the exact route and authentication.'
    if live:
        yield from host_checks(directory, services, mode)
    else:
        yield 'UNKNOWN: Bundle only. Live access, service status and recovery remain unverified.'


def display(lines):
    lines = list(lines)
    priority = ('REVIEW:', 'UNKNOWN:', 'OK:')
    label = next((p for p in priority if any(line.startswith(p) for line in lines)), 'UNKNOWN:')
    print({'REVIEW:': 'Needs attention', 'UNKNOWN:': 'Incomplete evidence',
           'OK:': 'Listed checks passed'}[label])
    print(*sorted(lines, key=lambda line: priority.index(line.split(':')[0] + ':')), sep='\n')
    return {'OK:': 0, 'REVIEW:': 1, 'UNKNOWN:': 2}[label]


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=['verify', 'maintenance', 'security-check'])
    mode = parser.parse_args().mode
    try:
        if mode == 'verify':
            verify(Path.cwd())
        else:
            raise SystemExit(display(review(Path.cwd(), mode, live=True)))
    except (ValueError, OSError, TypeError, AttributeError, KeyError):
        parser.error('Bundle missing, changed or unreadable, or wrong target. Stop and review before applying.')
