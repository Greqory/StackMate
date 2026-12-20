"""Keep explicitly selected, existing infrastructure separate from deployment state."""
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import time

from server import inventory, review
from server.handover import timestamp


FACTS = {
    'provider': ('oracle', 'other', 'home'),
    'access': ('tailscale', 'other-private', 'public'),
    'dns': ('cloudflare', 'other'),
    'backup': ('external', 'local', 'none'),
    'restore': ('tested', 'untested'),
}
MAX_AGE = 24 * 3600


def alias(value):
    if not isinstance(value, str) or not re.fullmatch(r'[a-z][a-z0-9-]{0,31}', value):
        raise ValueError('Choose a short non-identifying alias, e.g. lab-1.')
    return value


def owner_facts(entries):
    result = {}
    for item in entries:
        key, _, value = item.partition('=')
        if key in result or value not in FACTS.get(key, ()):
            raise ValueError('Only supported owner facts are accepted, once each.')
        result[key] = value
    return result


def unique(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError('Duplicate inventory field.')
        result[key] = value
    return result


def decode(raw):
    if len(raw) > 32768:
        raise ValueError('Unexpected inventory size.')
    try:
        return json.loads(raw, object_pairs_hook=unique)
    except (UnicodeError, json.JSONDecodeError, RecursionError):
        raise ValueError('Invalid inventory. Supply only the reduced StackMate snapshot.') from None


def directory(home):
    root = home / 'adopted'
    if home.is_symlink() or root.is_symlink():
        raise ValueError('Linked profile paths are not supported.')
    return root


def read(home, name):
    path = directory(home) / (alias(name) + '.json')
    if path.is_symlink() or not path.is_file():
        raise ValueError('No regular local inventory for this alias.')
    with path.open('rb') as f:
        data = decode(f.read(32769))
    if not isinstance(data, dict) or set(data) != {'snapshot', 'facts', 'previous'}:
        raise ValueError('Invalid saved inventory.')
    inventory.validate(data['snapshot'])
    if data['previous'] is not None:
        inventory.validate(data['previous'])
    facts = data['facts']
    if not isinstance(facts, dict) or any(v not in FACTS.get(k, ()) for k, v in facts.items()):
        raise ValueError('Unknown owner facts.')
    return data


def save(home, name, snap, facts, refresh=False):
    inventory.validate(snap)
    if time.time() - snap['observed'] > MAX_AGE:
        raise ValueError('Snapshot older than 24 hours. Refresh before saving.')
    root = directory(home)
    name = alias(name)
    path = root / (name + '.json')
    previous = None
    if refresh:
        previous = read(home, name)['snapshot']
        if snap['observed'] <= previous['observed'] or snap['services'].keys() != previous['services'].keys():
            raise ValueError('Refresh needs a newer snapshot of the same roles. Use a new alias for another selection.')
    if any(v not in FACTS.get(k, ()) for k, v in facts.items()):
        raise ValueError('Invalid owner fact.')
    # Never carry forward owner claims that were not reconfirmed.
    record = dict(snapshot=snap, facts=facts, previous=previous)
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=root, delete=False, mode='w') as stream:
        json.dump(record, stream, indent=2)
    temp = Path(stream.name)
    try:
        if refresh:
            if read(home, name)['snapshot'] != previous:
                raise ValueError('Inventory changed. Review the latest version first.')
            os.replace(temp, path)
        else:
            os.link(temp, path)  # exclusive creation, even with concurrent saves
    finally:
        temp.unlink(missing_ok=True)
    return record


def changes(data):
    old = data['previous']
    if old:
        for role, row in data['snapshot']['services'].items():
            before = old['services'].get(role, {})
            for key in inventory.FIELDS:
                if before.get(key) != row[key]:
                    yield f"{inventory.ROLES[role]} · {key}: {before.get(key, '?')} → {row[key]}"


def findings(data, mode, lang='en'):
    de = lang == 'de'
    def tr(en, german):
        return german if de else en
    snap, facts = data['snapshot'], data['facts']
    age = time.time() - snap['observed']
    yield 'UNKNOWN: ' + tr('Snapshot only, no live connection. ', 'Momentaufnahme ohne Live-Verbindung. ') + timestamp(snap['observed'])
    if age > MAX_AGE:
        yield 'REVIEW: ' + tr('Older than 24 hours. Request a fresh capture.', 'Älter als 24 Stunden. Erneut erfassen.')
    for role, row in snap['services'].items():
        name = inventory.ROLES[role] + ': '
        if mode == 'maintenance':
            healthy = row['health'] == 'healthy' if row['health'] != 'none' else None
            yield review.status(healthy if row['state'] == 'running' else False,
                                name + row['state'] + ' / ' + (row['health'] if healthy is not None else
                                tr('no health check', 'kein Healthcheck')))
            if row['restart'] not in ('always', 'unless-stopped'):
                yield 'REVIEW: ' + name + tr('Confirm restart policy.', 'Neustartregel prüfen.')
            if row['image'] != 'pinned':
                yield 'REVIEW: ' + name + tr('Image digest not fixed in the reference.', 'Image-Referenz ohne festgelegten Digest.')
        else:
            if row['network'] == 'host' or row['binding'] == 'other':
                yield 'REVIEW: ' + name + tr('Confirm intended access; public reachability unknown.',
                                              'Zugriff prüfen. Öffentliche Erreichbarkeit ungeklärt.')
            else:
                yield 'OK: ' + name + tr('No non-loopback Docker port declared.', 'Keine externe Docker-Portbindung angegeben.')
            if role in ('traefik', 'cloudflared', 'portainer'):
                yield 'UNKNOWN: ' + name + tr('Confirm routes or management rights separately.',
                                               'Routen oder Verwaltungsrechte separat prüfen.')
    if facts.get('backup') != 'external' or facts.get('restore') != 'tested':
        yield 'REVIEW: ' + tr('Confirm external backup and tested recovery before changes.',
                              'Vor Änderungen externe Sicherung und Wiederherstellung bestätigen.')
    else:
        yield 'UNKNOWN: ' + tr('Recovery reported by owner; freshness unverified.', 'Wiederherstellung laut Nutzer getestet. Aktualität ungeprüft.')
    if mode == 'maintenance':
        for line in changes(data):
            yield 'REVIEW: ' + line


def report(data, lang='en', mode='simple'):
    de = lang == 'de'
    snap = data['snapshot']
    lines = ['# ' + ('Bestehender Server' if de else 'Existing server'), '', timestamp(snap['observed']),
             'Nur Bestandsaufnahme. Keine Live-Prüfung oder Übernahme der Verwaltung.' if de else
             'Inventory only. No live verification or change of management.', '',
             '## Angaben des Nutzers' if de else '## Owner statements']
    labels = {'provider': 'Plattform', 'access': 'Zugang', 'dns': 'DNS', 'backup': 'Sicherung',
              'restore': 'Wiederherstellung', 'external': 'extern', 'local': 'lokal', 'none': 'keine',
              'tested': 'getestet', 'untested': 'nicht getestet', 'running': 'läuft', 'exited': 'beendet',
              'public': 'öffentlich', 'other-private': 'anderer privater Zugang', 'home': 'Homeserver',
              'paused': 'pausiert', 'restarting': 'startet neu', 'created': 'angelegt', 'dead': 'ausgefallen',
              'other': 'andere', 'removing': 'wird entfernt'}
    def label(value):
        return labels.get(value, value) if de else value
    lines.extend(f'- {label(key)}: {label(value)}' for key, value in sorted(data['facts'].items()))
    if not data['facts']:
        lines.append('Keine Angaben.' if de else 'None recorded.')
    lines += ['', '## Docker']
    for role, row in snap['services'].items():
        details = ', '.join(f'{k}={row[k]}' for k in inventory.FIELDS) if mode == 'advanced' else label(row['state'])
        lines.append(f'- **{inventory.ROLES[role]}** · {details}')
    if mode == 'learn':
        lines.append('Ein laufender Container bestätigt noch keinen erfolgreichen Funktionstest.' if de else
                     'A running container is not evidence of a working application.')
    lines.extend(['', '## Nächste Prüfungen' if de else '## Next checks'])
    notes = [s for check in ('maintenance', 'security-check') for s in findings(data, check, lang) if not s.startswith('OK:')]
    notes = list(dict.fromkeys(notes))
    notes.sort(key=lambda s: not s.startswith('REVIEW:'))
    for note in notes[:3] if mode == 'simple' else notes:
        if de:
            note = note.replace('REVIEW:', 'Prüfen:').replace('UNKNOWN:', 'Ungeklärt:')
        lines.append('- ' + note)
    if mode == 'simple' and len(notes) > 3:
        lines.append('Weitere Hinweise mit `--mode advanced`.' if de else 'More details with `--mode advanced`.')
    return '\n'.join(lines)


def parser(commands):
    sub = commands.add_parser('adopt', help='Read-only adoption of an existing Docker deployment').add_subparsers(dest='operation', required=True)
    sub.add_parser('list')
    for op in ('preview', 'save', 'refresh'):
        command = sub.add_parser(op)
        if op != 'preview':
            command.add_argument('name', type=alias)
        source = command.add_mutually_exclusive_group(required=True)
        source.add_argument('--stdin', action='store_true', help='Import only the filtered inventory JSON')
        source.add_argument('--container', action='append', metavar='ROLE=NAME')
        command.add_argument('--fact', action='append', default=[], metavar='KEY=VALUE')
        command.add_argument('--approve', action='append', choices=['inspect', 'save', 'refresh'], default=[])
        command.add_argument('--lang', choices=['de', 'en'], default='en')


def run(home, args):
    if args.operation == 'list':
        root = directory(home)
        names = sorted(p.stem for p in root.glob('*.json') if not p.is_symlink() and re.fullmatch('[a-z][a-z0-9-]{0,31}', p.stem))
        print('\n'.join(names) or 'No local inventories.')
        return
    facts = owner_facts(args.fact)
    if args.operation != 'preview':
        target = directory(home) / (args.name + '.json')
        if args.operation == 'save' and (target.exists() or target.is_symlink()):
            raise ValueError('Alias already used. Review it before a separately approved refresh.')
        if args.operation == 'refresh':
            read(home, args.name)
    if args.stdin:
        snap = inventory.validate(decode(sys.stdin.buffer.read(32769)))
    else:
        import subprocess
        try:
            snap = inventory.collect(args.container)
        except (subprocess.SubprocessError, OSError, ValueError):
            raise ValueError('Incomplete selection. Check the exact container names and existing local Docker access.') from None
    data = dict(snapshot=snap, facts=facts, previous=None)
    if args.operation != 'preview':
        data = save(home, args.name, snap, facts, args.operation == 'refresh')
    print(report(data, args.lang, 'advanced'))
