"""Explicit, reversible updates of managed local releases only."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import zipfile

import bootstrap


def order(tag):
    version, _, beta = bootstrap.valid_tag(tag)[1:].partition('-beta.')
    return (*map(int, version.split('.')), not beta, int(beta or 0))


def current(home):
    path = home / 'release.json'
    if home.is_symlink() or path.is_symlink() or not path.is_file():
        raise ValueError('Managed installation required. No checkout or project was changed.')
    raw = path.read_bytes()
    record = json.loads(raw)
    bootstrap.prepare(home, bootstrap.valid_tag(record['tag']))
    return raw, record


def candidate(tag, releases):
    available = []
    for release in releases:
        name = release.get('tag_name', '')
        if release.get('draft', True) or not re.fullmatch(r'v\d+\.\d+\.\d+(?:-beta\.\d+)?', name):
            continue
        if order(name) <= order(tag) or ('-beta.' not in tag and (release.get('prerelease') or '-beta.' in name)):
            continue
        assets = {a['name']: a for a in release.get('assets', [])}
        checksum = assets.get(f'StackMate-{name}.zip', {}).get('digest')
        if 'bootstrap.py' in assets and re.fullmatch('sha256:[a-f0-9]{64}', checksum or ''):
            available.append((name, checksum))
    return max(available, key=lambda item: order(item[0]), default=None)


def preview(home):
    _, record = current(home)
    tag = record['tag']
    releases = json.loads(bootstrap.fetch(bootstrap.API.removesuffix('/tags/') + '?per_page=100'))
    if not isinstance(releases, list) or not releases:
        raise ValueError('Release list unavailable.')
    latest = candidate(tag, releases)
    if not latest:
        print(f'{tag}: no newer compatible release listed for this channel.')
        return
    target, checksum = latest
    print(f'{tag} -> {target}. Local tools only; no server or app updates.')
    print(f'Review: https://github.com/Greqory/StackMate/releases/tag/{target}')
    print(f'Archive: {checksum}. State compatibility will be checked before switching.')


def snapshot(home):
    path = home / 'state.json'
    if path.is_symlink():
        raise ValueError('Linked state is not supported.')
    return path.read_bytes() if path.exists() else None


@contextmanager
def exclusive(home):
    if home.is_symlink() or not home.is_dir():
        raise ValueError('No managed home.')
    lock = home / '.updating'
    lock.mkdir(mode=0o700)
    try:
        yield
    finally:
        lock.rmdir()


def replace_pin(home, raw):
    with tempfile.NamedTemporaryFile(dir=home, delete=False) as file:
        file.write(raw)
        file.flush()
        os.fsync(file.fileno())
    os.replace(file.name, home / 'release.json')


def probe(folder, state):
    # The approved version must be able to load a private copy of this plan.
    with tempfile.TemporaryDirectory() as sandbox:
        root = Path(sandbox) / '.stackmate'
        root.mkdir(mode=0o700)
        if state is not None:
            (root / 'state.json').write_bytes(state)
        env = {k: os.environ[k] for k in ('PATH', 'SYSTEMROOT', 'WINDIR', 'TMP', 'TEMP') if k in os.environ}
        env.update(HOME=sandbox, USERPROFILE=sandbox)
        result = subprocess.run([sys.executable, '-E', '-s', '-B', 'stackmate.py', 'status'],
                                cwd=folder, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL, timeout=20)
        if result.returncode or not result.stdout.strip() or snapshot(root) != state:
            raise ValueError('The selected version cannot safely resume this plan.')


def stage(home, tag, checksum):
    target = home / tag
    if target.is_symlink():
        raise ValueError('Linked release directory.')
    if target.exists():
        # Reapplying after rollback: validate an existing cached tree through
        # the same bootstrap verifier, without replacing or copying its files.
        import shutil
        if any(p.is_symlink() for p in target.rglob('*')):
            raise ValueError('Linked cache entry.')
        with tempfile.TemporaryDirectory(dir=home) as tmp:
            tmp = Path(tmp)
            shutil.copytree(target, tmp / tag, symlinks=True)
            (tmp / 'release.json').write_text(json.dumps(dict(tag=tag, digest=checksum)))
            bootstrap.prepare(tmp, tag)
    else:
        with tempfile.TemporaryDirectory(dir=home) as tmp:
            tmp = Path(tmp)
            bootstrap.prepare(tmp, tag)
            if json.loads((tmp / 'release.json').read_bytes())['digest'] != checksum:
                raise ValueError('Published digest changed since preview.')
            bootstrap.prepare(tmp, tag)
            (tmp / tag).rename(target)
    return target / 'StackMate'


def switch(home, tag=None, checksum=None, rollback=False):
    with exclusive(home):
        original, active = current(home)
        state = snapshot(home)
        if rollback:
            previous = active.get('previous')
            if not previous:
                raise ValueError('No previous managed version recorded.')
            tag, checksum = previous['tag'], previous['digest']
            if order(tag) >= order(active['tag']) or not (home / tag).is_dir():
                raise ValueError('Previous release unavailable offline.')
        elif order(tag) <= order(active['tag']) or ('-beta.' not in active['tag'] and '-beta.' in tag):
            raise ValueError('Only forward updates within the selected channel are supported.')
        if not re.fullmatch('sha256:[a-f0-9]{64}', checksum):
            raise ValueError('Expected the exact ZIP digest from the preview.')
        if not rollback:
            release = json.loads(bootstrap.fetch(bootstrap.API + tag))
            if candidate(active['tag'], [release]) != (tag, checksum):
                raise ValueError('Release no longer matches the selected version and checksum.')
        target = stage(home, tag, checksum)
        probe(target, state)
        backup = Path(tempfile.mkdtemp(prefix='before-switch-', dir=home))
        (backup / 'release.json').write_bytes(original)
        if state is not None:
            (backup / 'state.json').write_bytes(state)
        record = dict(tag=tag, digest=checksum)
        if not rollback:
            record['previous'] = dict(tag=active['tag'], digest=active['digest'])
        if (home / 'release.json').read_bytes() != original or snapshot(home) != state:
            raise ValueError('Plan changed during update; pause other sessions and try again.')
        replace_pin(home, json.dumps(record).encode())
        try:
            folder = bootstrap.prepare(home, tag)
            probe(folder, snapshot(home))
        except BaseException:
            replace_pin(home, original)
            raise
        print(f"{active['tag']} -> {tag}. Resume verified. Previous pin and plan saved in {backup.name}.")
        print('Use the selected release folder on the next turn. No server changes.')


def parser(commands):
    sub = commands.add_parser('update', help='Manage the pinned local release').add_subparsers(dest='operation', required=True)
    sub.add_parser('preview')
    apply = sub.add_parser('apply')
    apply.add_argument('tag')
    apply.add_argument('--digest', required=True)
    apply.add_argument('--approve', choices=['update'], required=True)
    sub.add_parser('rollback').add_argument('--approve', choices=['rollback'], required=True)


def run(home, args):
    try:
        if args.operation == 'preview':
            preview(home)
        elif args.operation == 'apply' and args.approve == 'update':
            switch(home, args.tag, args.digest)
        elif args.operation == 'rollback' and args.approve == 'rollback':
            switch(home, rollback=True)
        else:
            raise ValueError('Approval required.')
    except (OSError, ValueError, TypeError, KeyError, AttributeError, RuntimeError,
            subprocess.SubprocessError, zipfile.BadZipFile) as error:
        if type(error) is ValueError:
            raise
        raise ValueError('Update unavailable. Check the managed release, network and local permissions privately.') from None
