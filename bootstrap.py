"""Prepare a pinned StackMate release. No Git, dependencies or code execution."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import re
import stat
import tempfile
import urllib.request
import zipfile


API = 'https://api.github.com/repos/Greqory/StackMate/releases/tags/'
DOWNLOAD = 'https://github.com/Greqory/StackMate/releases/download/'
LIMIT = 8 * 1024 * 1024


def fetch(url):
    with urllib.request.urlopen(url, timeout=30) as response:
        data = response.read(LIMIT + 1)
    if len(data) > LIMIT:
        raise ValueError('Release exceeds the supported size.')
    return data


def valid_tag(tag):
    if not isinstance(tag, str) or not re.fullmatch(r'v\d+\.\d+\.\d+(?:-beta\.\d+)?', tag):
        raise ValueError('Invalid release tag.')
    return tag


def digest(data):
    return 'sha256:' + hashlib.sha256(data).hexdigest()


def download(tag):
    release = json.loads(fetch(API + tag))
    if release['tag_name'] != tag or release['draft']:
        raise ValueError('Expected a published release.')
    name = f'StackMate-{tag}.zip'
    assets = {a['name']: a for a in release['assets']}
    if digest(Path(__file__).read_bytes()) != assets['bootstrap.py']['digest']:
        raise ValueError('Helper differs from the selected release.')
    url = DOWNLOAD + tag + '/' + name
    if assets[name]['browser_download_url'] != url:
        raise ValueError('Unexpected release URL.')
    return fetch(url), assets[name]['digest']


def unpack(data, tag, expected):
    if digest(data) != expected:
        raise ValueError('Release checksum mismatch.')
    files = {}
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        if sum(m.file_size for m in archive.infolist()) > LIMIT:
            raise ValueError('Unpacked release exceeds the supported size.')
        for member in archive.infolist():
            if member.is_dir():
                continue
            root, *parts = member.filename.split('/')
            if (root != 'StackMate' or not parts or stat.S_ISLNK(member.external_attr >> 16)
                    or any(not re.fullmatch(r'[A-Za-z0-9._@-]+', p) or p in ('.', '..') for p in parts)):
                raise ValueError('Unexpected archive path.')
            path = Path(*parts)
            if path in files:
                raise ValueError('Duplicate archive entry.')
            files[path] = archive.read(member)
    if files[Path('VERSION')].decode().strip() != tag[1:] or not {Path('AGENTS.md'), Path('stackmate.py')} <= files.keys():
        raise ValueError('Wrong or incomplete release.')
    return files


def prepare(home, requested=None):
    pin = home / 'release.json'
    if home.is_symlink() or pin.is_symlink():
        raise ValueError('Linked state paths are unsupported.')
    if pin.exists():
        record = json.loads(pin.read_text())
        tag = valid_tag(record['tag'])
        if requested and requested != tag:
            raise ValueError('A different release is already pinned. No upgrade performed.')
        target = home / tag
        archive = target / 'release.zip'
        folder = target / 'StackMate'
        if any(p.is_symlink() for p in (target, archive, folder)) or archive.stat().st_size > LIMIT:
            raise ValueError('Unexpected local release layout.')
        files = unpack(archive.read_bytes(), tag, record['digest'])
        for path in folder.rglob('*'):
            if path.is_symlink() or (not path.is_dir() and path.relative_to(folder) not in files):
                raise ValueError('Unexpected local files. Review before continuing.')
        for name, content in files.items():
            path = folder / name
            if not path.is_file() or path.stat().st_size != len(content) or path.read_bytes() != content:
                raise ValueError('Local release changed. No files replaced.')
        return folder
    tag = valid_tag(requested)
    target = home / tag
    if target.exists() or target.is_symlink():
        raise ValueError('Existing unpinned folder. Review it manually.')
    data, expected = download(tag)
    files = unpack(data, tag, expected)
    home.mkdir(mode=0o700, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=home) as tmp:
        staging = Path(tmp) / 'staging'
        staging.mkdir(mode=0o700)
        (staging / 'release.zip').write_bytes(data)
        for name, content in files.items():
            dest = staging / 'StackMate' / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            with dest.open('xb') as f:
                f.write(content)
        staging.rename(target)
    with pin.open('x') as f:
        json.dump({'tag': tag, 'digest': expected}, f)
    return target / 'StackMate'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--release', help='Selected public tag for first use only')
    args = parser.parse_args()
    os.umask(0o077)
    try:
        print(prepare(Path.home() / '.stackmate', args.release))
    except (ValueError, OSError, KeyError, TypeError, zipfile.BadZipFile, RuntimeError):
        parser.error('Unable to verify the release or local copy. Stop and review before proceeding.')
