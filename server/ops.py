"""Operations for one reviewed StackMate bundle on a dedicated host."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request

if __package__:
    from . import success
else:
    import success

ROOT = Path('/opt/stackmate')
CONFIG = Path('/etc/stackmate')
COMPOSE = ['docker', 'compose', '-f', 'compose.json']


def run(*args, capture=False):
    output = subprocess.run(args, check=True, text=True, stdout=subprocess.PIPE if capture else None)
    return output.stdout


def require(marker):
    path = CONFIG / marker
    if not path.is_file() or path.is_symlink() or path.stat().st_uid != 0:
        raise ValueError('Owner checkpoint missing: ' + marker)


def next_step(services):
    for marker, step in [('packages-installed', 'Review the packages phase.'),
                         ('recovery-tested', 'Verify independent recovery and private SSH.'),
                         ('ssh-hardened', 'Review hardening from the private login.'),
                         ('private-tested', 'Verify a fresh private login and review OCI ingress.'),
                         ('docker-installed', 'Review Docker installation.')]:
        if not (CONFIG / marker).is_file():
            return step
    if not services:
        return 'Infrastructure-only bundle. Verify Docker and generate a report.'
    if not Path('.prepared').exists():
        return 'Review application permissions and prepare the bundle.'
    if not Path('.started').exists():
        return 'Check for a partial startup. Complete owner setup before starting services.'
    if not (CONFIG / 'backup-tested').exists():
        return 'Disposable data only. Verify an independent application restore before real use.'
    return 'Run doctor, check timers and alerts, then refresh the handover report.'


def active():
    return run(*COMPOSE, 'ps', '--status', 'running', '--services', capture=True).split()


def restic(*args):
    # Never put repository URLs or passwords in the process arguments or journal.
    result = subprocess.run(['restic', *args], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if result.returncode:
        raise RuntimeError(f'Restic {args[0]} failed ({result.returncode}); inspect privately.')


def snapshot(running):
    if not Path('data').is_dir():
        raise ValueError('No data directory to protect.')
    files = ['data', 'compose.json', 'owners.json']
    if Path('route.yml').exists():
        files.append('route.yml')
    restic('snapshots')
    try:
        if running:
            run(*COMPOSE, 'stop', *running)
            if active():
                raise RuntimeError('Services still running. Snapshot cancelled.')
        restic('backup', '--tag', 'stackmate', *files)
    finally:
        if running:
            run(*COMPOSE, 'start', *running)
    Path('.last-backup').touch()


def restore(target):
    # A dedicated repository per deployment is required. Never overwrite live files.
    target.mkdir(mode=0o700, exist_ok=False)
    restic('restore', 'latest', '--tag', 'stackmate', '--verify', '--target', str(target))
    matches = list(target.glob('**/owners.json'))
    if not any((p.parent / 'compose.json').is_file() and (p.parent / 'data').is_dir() for p in matches):
        raise RuntimeError('Incomplete snapshot layout.')


def backup_config():
    for key, filename in [('RESTIC_PASSWORD_FILE', 'password'), ('RESTIC_REPOSITORY_FILE', 'repository')]:
        require(filename)
        p = CONFIG / filename
        if p.stat().st_mode & 0o077:
            raise ValueError('Restic files must be private to root.')
        os.environ[key] = str(p)


def prepare(services):
    require('ssh-hardened')
    require('docker-installed')
    require('recovery-tested')
    require('private-tested')
    if 'portainer' in services:
        require('socket-approved')
    if 'cloudflared' in services:
        require('public-reviewed')
        require('tunnel-token')
    if 'beszelagent' in services:
        require('beszel.env')
    if 'hermes' in services:
        require('isolation-reviewed')
    run('iptables', '-w', '-C', 'DOCKER-USER', '-d', '169.254.169.254/32', '-j', 'REJECT')
    run(*COMPOSE, 'config', '--quiet')
    version = run('docker', 'version', '--format', '{{.Server.Version}}', capture=True)
    if int(version.split('.')[0]) < 28:
        raise ValueError('Docker 28+ required for loopback publishing.')
    owners = json.loads(Path('owners.json').read_text())
    for name, uid in owners.items():
        directory = Path('data') / name
        if name not in services or not name.isalnum() or directory.is_symlink():
            raise ValueError('Invalid data directory.')
        directory.mkdir(parents=True, exist_ok=True, mode=0o700)
        os.chown(directory, uid, uid)
    run(*COMPOSE, 'pull')


def doctor(services):
    missing = set(services) - set(active()) if services else set()
    disk = shutil.disk_usage('.')
    issues = sorted(missing)
    if services:
        run('iptables', '-w', '-C', 'DOCKER-USER', '-d', '169.254.169.254/32', '-j', 'REJECT')
        for name in sorted(services):
            health = run(*COMPOSE, 'ps', '--format', '{{.Health}}', name, capture=True).strip()
            if health in ('unhealthy', 'starting'):
                issues.append(f'{name} {health}')
    if disk.free < max(disk.total * .15, 2 * 1024**3):
        issues.append('low disk')
    if (CONFIG / 'backup-tested').exists():
        marker = Path('.last-backup')
        if not marker.exists() or time.time() - marker.stat().st_mtime > 36 * 3600:
            issues.append('backup overdue')
    if issues:
        raise RuntimeError('Check: ' + ', '.join(issues))
    if (CONFIG / 'heartbeat').exists():
        require('heartbeat')
        url = (CONFIG / 'heartbeat').read_text().strip()
        if urllib.parse.urlsplit(url).scheme != 'https':
            raise ValueError('Heartbeat requires HTTPS.')
        try:
            with urllib.request.urlopen(url, timeout=10):
                pass
        except OSError:
            raise RuntimeError('Heartbeat delivery failed.') from None
    print('Expected containers running; disk and configured backup age checks passed.')


def main(action, task=None, show_all=False):
    services = json.loads(Path('compose.json').read_text())['services']
    if action == 'success':
        success.show(services, CONFIG, task, show_all)
    elif action == 'status':
        print('Recorded progress only. ' + next_step(services))
    elif action in ('prepare', 'start'):
        if not services:
            raise ValueError('Infrastructure-only bundle; no applications selected.')
        prepare(services)
        Path('.prepared').touch()
        if action == 'start':
            run(*COMPOSE, 'up', '-d', '--pull', 'never', '--wait', '--wait-timeout', '180')
            doctor(services)
            Path('.started').touch()
    elif action == 'doctor':
        doctor(services)
    elif action == 'report':
        lines = ['# StackMate handover', '', 'Configured services (not a health check):']
        for name, spec in services.items():
            lines.append(f"- {name}: {', '.join(spec.get('ports', [])) or 'no host port'}; {spec['image']}")
        lines.append('\nOwner checkpoints on file:')
        for marker in ('recovery-tested', 'private-tested', 'backup-tested', 'public-reviewed'):
            lines.append(f"- {marker}: {'recorded' if (CONFIG / marker).is_file() else 'unconfirmed'}")
        if 'hermes' in services or 'n8n' in services:
            lines.append('\nClient tests (owner reports only; see CLIENTS.md):')
            tests = []
            if services.get('hermes', {}).get('ports'):
                tests.extend(['hermes-mobile-chat', 'hermes-desktop-chat', 'hermes-push'])
            if 'n8n' in services:
                tests.append('n8n-workflow')
            for name in tests:
                lines.append(f"- {name}: {'owner confirmed' if (CONFIG / (name + '-tested')).is_file() else 'not confirmed'}")
        lines.append('\nSee OPERATIONS.md for recovery, monitoring and updates.')
        lines.append('\nNext: ' + next_step(services))
        Path('HANDOVER.md').write_text('\n'.join(lines) + '\n')
    else:
        backup_config()
        if action == 'backup':
            snapshot(active() if services else [])
        elif action == 'check':
            restic('check')
        elif action == 'restore-test':
            with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
                restore(Path(tmp) / 'restore')
            print('Snapshot verified in temporary storage. Application test still required.')
        elif action == 'restore-copy':
            restore(ROOT / 'recovered')
            print('Review recovered/ separately. Live files unchanged.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['status', 'prepare', 'start', 'doctor', 'report', 'success', 'backup', 'check',
                                           'restore-test', 'restore-copy'])
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument('--task', choices=sorted(success.TASKS))
    selection.add_argument('--all', action='store_true')
    args = parser.parse_args()
    if (args.task or args.all) and args.action != 'success':
        parser.error('--task and --all are for success only.')
    os.umask(0o077)
    if os.geteuid() or Path.cwd() != ROOT or ROOT.stat().st_uid != 0:
        parser.error('Run from root-owned /opt/stackmate on the dedicated target.')
    def interrupted(*_):
        raise KeyboardInterrupt
    signal.signal(signal.SIGTERM, interrupted)
    try:
        if args.action in ('prepare', 'start', 'success', 'report'):
            from review import verify
            verify(ROOT)
        with open('.ops.lock', 'a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            main(args.action, args.task, args.all)
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as exc:
        sys.exit(str(exc))
