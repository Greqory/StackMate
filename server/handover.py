"""Generate an owner-facing Markdown snapshot from allowlisted deployment facts."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import tempfile
import time

if __package__:
    from . import review, success
else:
    import review
    import success


MODES = ('simple', 'learn', 'advanced')
APPS = {'hermes': ('Hermes', None), 'n8n': ('n8n', 5678), 'homepage': ('Homepage', 3000),
        'kuma': ('Uptime Kuma', 3001), 'beszel': ('Beszel', 8090), 'portainer': ('Portainer', 9443),
        'beszelagent': ('Beszel Agent', None), 'cloudflared': ('Cloudflare Tunnel', None), 'traefik': ('Traefik', None)}
GERMAN = {
    'private': 'Privater SSH-Zugang', 'hermes-briefing': 'Hermes-Briefing',
    'hermes-mobile-chat': 'Hermes auf dem Handy', 'hermes-desktop-chat': 'Hermes am Rechner',
    'hermes-push': 'Push-Mitteilung', 'n8n-workflow': 'n8n-Beispiel', 'homepage': 'Startseite',
    'kuma': 'Testalarm', 'beszel': 'Messwerte', 'portainer': 'Containeransicht',
    'webhook': 'Öffentlicher Webhook', 'restore-file': 'Testdatei wiederhergestellt',
}


def timestamp(t):
    return datetime.fromtimestamp(t, timezone.utc).strftime('%Y-%m-%d %H:%M UTC')


def observe(services):
    """No access to container logs, identifiers, application content or heartbeat."""
    fields = '{{.Label "com.docker.compose.service"}}'
    output = review.query('docker', 'ps', '--filter', 'label=com.docker.compose.project=stackmate',
                          '--format', fields) if services else None
    running = set(output.splitlines()) if output is not None else None
    timers = {name: review.query('systemctl', 'is-active', f'stackmate@{name}.timer') == 'active'
              for name in ('doctor', 'check', 'backup')}
    return running, timers


def render(root, config=None, mode=None, lang='en', live=False):
    services = json.loads((root / 'compose.json').read_text())['services']
    prefs = json.loads((root / 'preferences.json').read_text())
    mode = mode or prefs.get('mode', 'simple')
    version = (root / 'VERSION').read_text().strip()
    if (mode not in MODES or not isinstance(services, dict) or not set(services) <= APPS.keys()
            or not re.fullmatch(r'\d+\.\d+\.\d+(?:-beta\.\d+)?', version)):
        raise ValueError('Unexpected handover inputs.')
    if live and config is None:
        raise ValueError('Live status requires the authorized target.')
    de = lang == 'de'
    def tr(en, german):
        return german if de else en
    def recorded(key):
        return success.marker(config, key) if config else None
    running, timers = observe(services) if live else (None, {})
    tasks = success.selected(services, prefs)
    pending = [name for name in tasks if recorded(name) is None]
    stamp = root / '.last-backup'
    last = stamp.stat().st_mtime if config and stamp.is_file() and not stamp.is_symlink() else None
    recent = last is not None and 0 <= time.time() - last <= 36 * 3600
    restored = recorded('backup')
    unknown = tr('unverified', 'ungeprüft')
    lines = ['# ' + tr('Your StackMate server', 'Dein StackMate-Server'), '',
             f'Bundle v{version} · {timestamp(time.time())}', '']
    if config is None:
        lines.append(tr('**Preview only.** No server contacted.', '**Nur Vorschau.** Kein Server wurde kontaktiert.'))
    elif not live:
        lines.append(tr('Recorded evidence only. Runtime not checked.', 'Gespeicherter Stand. Laufzeit nicht geprüft.'))
    elif services:
        lines.append(tr('Container state is a snapshot, not a functional test.',
                        'Der Containerstatus ist eine Momentaufnahme. Funktionstests stehen separat.'))
    if services and (not restored or not recent):
        lines.append(tr('**Use test data only:** recent backup or full recovery unconfirmed.',
                        '**Nur Testdaten verwenden:** Aktuelle Sicherung oder vollständige Wiederherstellung unbestätigt.'))
    if 'cloudflared' in services:
        lines.append(tr('Public webhook configured. Keep the editor private and verify authentication.',
                        'Öffentlicher Webhook vorgesehen. Editor privat halten und Anmeldung prüfen.'))
    if 'portainer' in services:
        lines.append(tr('Portainer has host administrator access.', 'Portainer hat Administratorrechte auf dem Server.'))
    lines += ['', '## ' + tr('Your next step', 'Dein nächster Schritt'), '']
    missing = sorted(set(services) - running) if running is not None else []
    if config is None:
        step = tr('Review the bundle before transfer.', 'Prüfe das Paket vor der Übertragung.')
    elif not recorded('private') or not recorded('recovery'):
        step = tr('Confirm private login and independent recovery first.', 'Prüfe zuerst privaten Zugang und Rettungsweg.')
    elif missing:
        step = tr('Check the missing container: ', 'Prüfe den fehlenden Container: ') + APPS[missing[0]][0]
    elif live and services and running is None:
        step = tr('Check Docker availability before relying on this snapshot.', 'Kläre zuerst, ob Docker erreichbar ist.')
    elif services and (not restored or not recent) and prefs.get('usage') == 'important':
        step = tr('Verify a current external backup and restore an isolated application copy.',
                  'Prüfe eine aktuelle externe Sicherung und stelle eine Anwendung isoliert wieder her.')
    elif pending:
        name = pending[0]
        step = tr('Try ', 'Teste ') + (GERMAN[name] if de else success.TASKS[name][0]) + f': `python3 -B ops.py success --task {name}`'
    elif services and (not restored or not recent):
        step = tr('Verify external backup and recovery.', 'Prüfe externe Sicherung und Wiederherstellung.')
    else:
        step = tr('Review maintenance monthly and after changes.', 'Prüfe die Wartung monatlich und nach Änderungen.')
    lines += [step, '', '## ' + tr('Access', 'Zugriff'), '',
              tr('Use private SSH over Tailscale. Local links require the matching SSH forwarding from OPERATIONS.md.',
                 'Nutze SSH über Tailscale. Lokale Links brauchen die passende SSH-Weiterleitung aus OPERATIONS.md.'), '']
    for key, spec in services.items():
        title, port = APPS[key]
        link = tr('internal', 'intern')
        if key == 'hermes':
            if spec.get('ports'):
                link = tr('Hermes app via private HTTPS · CLIENTS.md', 'Hermes-App über privates HTTPS · CLIENTS.md')
            else:
                link = 'Telegram' if prefs.get('channel') == 'telegram' else tr('private terminal or configured client', 'privates Terminal oder gewählter Client')
        elif port:
            scheme = 'https' if key == 'portainer' else 'http'
            link = f'[{title}]({scheme}://localhost:{port})'
        state = unknown if running is None else (tr('running', 'läuft') if key in running else tr('not running', 'läuft nicht'))
        lines.append(f'- **{title}** · {link} · {state}')
        if mode == 'advanced':
            digest = spec['image'].partition('@sha256:')[2]
            if re.fullmatch('[0-9a-f]{64}', digest) and re.fullmatch(r'\d+m', spec['mem_limit']):
                lines.append(f"  - {spec['platform'].split('/')[-1].upper()} · {spec['mem_limit']} · `sha256:{digest}`")
    if not services:
        lines.append(tr('Base server only. No apps selected.', 'Basisserver ohne ausgewählte Apps.'))
    lines += ['', '## ' + tr('First results', 'Erste Ergebnisse'), '']
    if mode == 'simple' and len(tasks) > 3:
        lines.append(tr('Optional results are included. Details: `python3 -B ops.py success --all`.',
                        'Optionale Tests sind enthalten. Details: `python3 -B ops.py success --all`.'))
    for name in tasks:
        when = recorded(name)
        title = GERMAN[name] if de else name
        evidence = tr('owner confirmed', 'vom Nutzer bestätigt') + ' · ' + timestamp(when) if when else tr('not confirmed', 'nicht bestätigt')
        lines.append(f'- {title}: {evidence}')
    lines += ['', '## ' + tr('Backup and costs', 'Sicherung und Kosten'), '']
    lines.append(tr('Last local backup marker: ', 'Letzter lokaler Sicherungsvermerk: ') + (timestamp(last) if last else unknown))
    lines.append(tr('Full restore reported: ', 'Vollständige Wiederherstellung laut Nutzer: ') + (timestamp(restored) if restored else unknown))
    destinations = {'drive': 'Google Drive', 'onedrive': 'OneDrive', 'icloud': 'iCloud', 'nas': 'NAS',
                    'trusted-sftp': 'SFTP', 'object-storage': 'Object Storage'}
    if prefs.get('backup') in destinations:
        lines.append(tr('Planned destination (not verified): ', 'Geplantes Ziel (ungeprüft): ') + destinations[prefs['backup']])
    lines.append(tr('Actual bills unverified. Check hosting, AI usage, domain renewals and storage separately.',
                    'Rechnungen ungeprüft. Hosting, KI-Nutzung, Domainverlängerung und Speicher getrennt prüfen.'))
    if prefs.get('budget') == 'free':
        lines.append(tr('Plan: no paid services approved.', 'Plan: keine kostenpflichtigen Dienste freigegeben.'))
    lines += ['', '## ' + tr('Routine', 'Routine'), '']
    if live:
        lines.append(' · '.join(f"{key}: {tr('active', 'aktiv') if active else unknown}" for key, active in timers.items()))
    lines.append(tr('Ask for “Maintenance” monthly and “Security check” after changes. Rehearse recovery quarterly. See OPERATIONS.md.',
                    'Monatlich „Wartung“, nach Änderungen „Security Check“. Übe die Wiederherstellung vierteljährlich. Anleitung: OPERATIONS.md.'))
    if mode == 'learn':
        lines += ['', tr('Private forwarding brings a service to your laptop without opening a public web port. A running process can still fail to deliver a message. Test the result you care about.',
                         'Eine private Weiterleitung bringt den Dienst auf deinen Laptop, ohne einen öffentlichen Webport zu öffnen. Ein laufender Prozess garantiert noch keine Nachricht. Teste deshalb das Ergebnis selbst.')]
    elif mode == 'advanced':
        lines += ['', '## ' + tr('Operator commands', 'Betriebsbefehle'), '',
                  '`python3 -B review.py maintenance` · `python3 -B review.py security-check` · `python3 -B ops.py success --all`',
                  tr('Local CLI rollback never rolls back containers or databases. Retain the matching bundle and external snapshot.',
                     'Ein lokaler CLI-Rollback setzt keine Container oder Datenbanken zurück. Passendes Paket und externe Sicherung aufbewahren.')]
    return '\n'.join(lines) + '\n'


def write(root, text):
    with tempfile.NamedTemporaryFile('w', dir=root, encoding='utf-8', delete=False) as f:
        f.write(text)
    os.replace(f.name, root / 'HANDOVER.md')
