"""Non-sensitive preferences, local capabilities and summaries for the coding assistant."""
import os
import platform
import shutil
import sys
from pathlib import Path


MODES = ('simple', 'learn', 'advanced')
IDEAS = {
    'documents': ('Paperless-ngx', 'Find a scanned invoice by searching for a word inside it.', 'OCR needs CPU time. Keep independent copies of originals.'),
    'photos': ('Immich', 'Browse phone photos on a private timeline.', 'Allow space for originals, previews and a separate backup.'),
    'files': ('Nextcloud', 'Share a folder and calendars across your devices.', 'Plan storage and upgrades before moving files.'),
    'food': ('Mealie', 'Turn saved recipes into a weekly shopping list.', 'Keep a copy of your recipes.'),
    'links': ('Karakeep', 'Save articles for later and find them by topic.', 'Archiving and AI tagging can consume storage or money.'),
    'tasks': ('Vikunja', 'Share a household task board and recurring reminders.', 'Keep the board private and test exports.'),
    'notes': ('Syncthing', 'Keep notes in sync between a laptop and phone.', 'Deletions can sync too. Keep backups.'),
    'passwords': ('Vaultwarden', 'Use Bitwarden-compatible clients with your own server.', 'Keep independent recovery access. Test a restore before migrating.'),
    'news': ('FreshRSS', 'Read your favorite sites in one chronological feed.', 'Only sites with feeds are supported.'),
    'automation': ('n8n', 'Turn an incoming event into a reminder.', 'Keep the editor private; protect external triggers.'),
    'assistant': ('Hermes', 'Get a daily briefing in the Hermes app or an optional Telegram chat.', 'Private HTTPS setup is guided. Model providers may charge separately.'),
    'books': ('Calibre / Calibre-Web', 'Browse your existing Calibre ebook library from a phone or reader.', 'Start with a small library copy and avoid concurrent database writers.'),
    'articles': ('wallabag', 'Save full articles for distraction-free reading later.', 'A small personal collection may fit the free server. Back up the database and saved assets.'),
    'media': ('Sonarr / Radarr / Prowlarr', 'Manage series, films and indexers for a media library.', 'Prefer a home server or NAS for large libraries. Storage and playback needs exceed the default trial scope.'),
    'dashboard': ('Homepage', 'Open your private services from one start page.', 'Keep service links private.'),
}
PREFERENCES = {'mode': MODES, 'channel': ('app', 'telegram', 'terminal'), 'interest': tuple(IDEAS)}


def discover(topics):
    for topic in topics or ('documents', 'photos', 'food'):
        app, example, caveat = IDEAS[topic]
        support = 'experimental bundle' if topic in ('automation', 'assistant', 'dashboard') else 'advice only'
        yield f'{app} ({support}): {example} {caveat}'


def preflight(home):
    """No subprocesses, network requests, account reads or file creation."""
    system = platform.system()
    if system == 'Linux' and ('microsoft' in platform.release().lower() or 'WSL_DISTRO_NAME' in os.environ):
        system = 'WSL'
    tools = ('ssh', 'scp', 'node', 'npx', 'uvx', 'oci', 'cf', 'tofu', 'terraform', 'ansible-playbook')
    found = {name: bool(shutil.which(name)) for name in tools}
    target = Path(home) / '.stackmate'
    parent = target if target.exists() else Path(home)
    try:
        writable = not target.is_symlink() and parent.is_dir() and os.access(parent, os.W_OK | os.X_OK)
        space = shutil.disk_usage(parent).free >= 32 * 1024**2
    except OSError:
        writable, space = False, False
    browser = any(shutil.which(k) for k in ('xdg-open', 'open')) or system == 'Windows'
    return {'system': system, 'python': platform.python_version(), 'python_supported': sys.version_info >= (3, 9),
            'state_directory_usable': writable, 'local_space_32mb': space,
            'saved_plan': (target / 'state.json').is_file() if not target.is_symlink() else False,
            'tools_on_path': found, 'browser_launcher_hint': browser, 'internet': 'not checked',
            'ansible_controller': 'use WSL or Linux' if system == 'Windows' else 'check tool availability'}


def summary(a, pending, provider_pending, detail):
    mode = detail or a.get('mode', 'simple')
    goal = {'hermes': 'Hermes', 'automation': 'n8n', 'server': 'Private server'}.get(a.get('goal'), 'Undecided')
    if a.get('goal') == 'hermes':
        goal += {'app': ' via Hermes app (manual pairing required)',
                 'telegram': ' via Telegram (owner setup required)',
                 'terminal': ' in the terminal',
                 None: ' (Hermes app suggested; manual pairing required)'}[a.get('channel')]
    yield f'Plan: {goal}. Service health unverified.'
    if a.get('host') == 'ovh':
        yield 'OVHcloud ' + a.get('ovh_plan', 'VPS').upper() + ': paid, owner orders manually. Check order history before continuing.'
    elif a.get('host') == 'existing':
        yield 'Existing server. Deploy only on a fresh dedicated host.'
    if 'interest' in a:
        yield from discover([a['interest']])
    if a.get('usage') == 'important':
        yield 'BLOCKED: no important data until an independent restore succeeds.'
    if a.get('budget') == 'free':
        yield 'No spending approved. Verify any model or domain fees.'
    if a.get('access') == 'public':
        yield 'Public access requires separate approval. Management stays private.'
    if a.get('existing_mail') in ('yes', 'unsure'):
        yield 'Preserve existing mail and DNS until a migration is approved.'
    if mode == 'learn':
        yield 'Private access uses a network between your own devices so admin pages can stay off the public internet.'
        if a.get('host', '').startswith('oracle-'):
            yield 'The home region is permanent. Trial credit can mask bills, so check the actual free allowance before launch.'
        if a.get('backup'):
            yield 'A backup is useful only if you can restore it after losing the original server.'
    if mode == 'advanced':
        yield 'Recorded choices: ' + ', '.join(f'{k}={v}' for k, v in a.items() if k not in PREFERENCES)
        if a.get('host', '').startswith('oracle-') and 'oci_cpu' not in a:
            from oracle_phase import profile
            yield 'Target subject to verification: ' + profile(a)
        yield 'Planned: Tailscale, key-only SSH, Compose on loopback. No independent runtime verification.'
    if pending:
        yield 'Next: ' + pending[1]
    elif a['host'] in ('ovh', 'existing'):
        import vps_phase
        yield 'Next: ' + provider_pending[1] if provider_pending else vps_phase.outcome(a)
    elif not a['host'].startswith('oracle-'):
        yield 'Pause: choose a supported host before deployment.'
    elif provider_pending:
        yield 'Next: ' + (provider_pending[1] if mode != 'simple' else {
            'oci_signup': 'Confirm the permanent location of your server before signup.',
            'oci_region': 'Check the home region and current free allowance.',
            'oci_shape': 'Confirm the standard server is available for free.',
            'oci_launch': 'Review the existing launch status before doing anything else.',
        }.get(provider_pending[0], provider_pending[1]))
    else:
        import oracle_phase
        yield oracle_phase.outcome(a)
