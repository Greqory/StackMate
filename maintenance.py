"""Local checks and optional public upstream metadata. Never update automatically."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import re
import urllib.request

import check_images
from server.review import display, review


API = 'https://api.github.com/repos/Greqory/StackMate'
VERSION = Path(__file__).with_name('VERSION').read_text().strip()


def github():
    if not re.fullmatch(r'\d+\.\d+\.\d+(?:-beta\.\d+)?', VERSION):
        yield 'UNKNOWN: Unrecognized local version.'
        return
    tag = 'v' + VERSION
    try:
        with urllib.request.urlopen(API + '/releases?per_page=10', timeout=10) as response:
            releases = json.load(response)
        latest = next(r['tag_name'] for r in releases if not r.get('draft'))
        if not re.fullmatch(r'v\d+\.\d+\.\d+(?:-beta\.\d+)?', latest):
            raise ValueError
        if latest == tag:
            yield 'OK: Local release matches the latest published GitHub release, including betas.'
        else:
            yield f'REVIEW: Latest listed release {latest} differs from {tag}. Read release notes before updating.'
        with urllib.request.urlopen(API + f'/compare/{tag}...main', timeout=10) as response:
            comparison = json.load(response)
        if comparison['status'] == 'identical':
            yield 'OK: GitHub main matches the published version tag.'
        elif comparison['status'] == 'ahead':
            yield 'REVIEW: GitHub main has changes since this release. Wait for a reviewed release.'
        else:
            yield 'UNKNOWN: GitHub history differs from the release line.'
    except (OSError, ValueError, KeyError, TypeError, AttributeError, StopIteration):
        yield 'UNKNOWN: GitHub release or branch information unavailable.'


def results(mode, directory=None, online=False):
    if directory:
        try:
            yield from review(Path(directory).expanduser(), mode)
        except (OSError, ValueError, TypeError, AttributeError, KeyError):
            yield 'REVIEW: Bundle changed, missing or unreadable. Stop before applying any changes.'
            return
    else:
        yield 'UNKNOWN: No target selected. Server configuration and recovery have not been checked.'
    if mode == 'maintenance':
        if not online:
            yield 'UNKNOWN: Offline. No upstream update check performed.'
            return
        yield from github()
        with ThreadPoolExecutor(4) as pool:
            for name, result in pool.map(check_images.check, check_images.IMAGES):
                level = {'current': 'OK', 'unable to verify': 'UNKNOWN'}.get(result, 'REVIEW')
                yield f'{level}: Template {name}: {result}'


def run(args):
    return display(results(args.command, args.bundle, getattr(args, 'online', False)))
