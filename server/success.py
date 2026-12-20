"""One practical first result per selected service. No external calls or app mutations."""
import json
from pathlib import Path


TASKS = {
    'private': ('Private access', 'Open a second key-only SSH session over Tailscale. Keep the first open.',
                'You can reconnect after removing temporary public SSH access.'),
    'hermes-briefing': ('Hermes', 'In your chosen client, send the fictional briefing prompt from FIRST-STEPS.md after checking model fees.',
                        'The reply has the right appointment, top priority and packing reminder. No recurring job was created.'),
    'hermes-mobile-chat': ('Hermes Mobile', 'Connect the phone via Tailscale and send the mobile test from CLIENTS.md.',
                           'A real reply arrived on the phone.'),
    'hermes-desktop-chat': ('Hermes Desktop', 'Select the remote machine and send the desktop test from CLIENTS.md.',
                            'A real reply arrived from the remote agent.'),
    'hermes-push': ('Hermes push', 'After mobile pairing, use Send Test in Notifications.',
                    'The phone actually received the notification.'),
    'n8n-workflow': ('n8n', 'Import monthly-budget.json, run it, then change storage from 3 to 5 and rerun.',
                     'Monthly and annual totals change from 20/240 to 22/264. Save and reopen the workflow.'),
    'homepage': ('Homepage', 'Open your private start page and follow a personal bookmark. See FIRST-STEPS.md.',
                 'The bookmark opens the intended page and survives a refresh.'),
    'kuma': ('Uptime Kuma', 'Add a monitor for an approved URL you own and test your chosen notification channel.',
             'The monitor shows a successful check and you received the test alert.'),
    'beszel': ('Beszel', 'Open your connected server and compare two successive CPU and memory samples.',
               'Both samples show fresh timestamps for the intended server.'),
    'portainer': ('Portainer', 'Open the Containers view, select an expected running service and view its logs privately.',
                  'You can identify the service and open its log view without changing it.'),
    'webhook': ('n8n webhook', 'Use the authenticated synthetic POST test from OPERATIONS.md.',
                'The approved workflow received the example and unrelated paths do not reach the editor.'),
    'restore-file': ('Backup exercise', 'Recover a fictional file into a separate directory as described in FIRST-STEPS.md.',
                     'The recovered copy matches the original. Full application recovery is still a separate check.'),
}


def selected(services, preferences):
    if not services:
        return ['private']
    tasks = []
    if 'hermes' in services:
        tasks.append('hermes-briefing')
    if 'n8n' in services:
        tasks.insert(0 if preferences.get('goal') == 'automation' else len(tasks), 'n8n-workflow')
    tasks.extend(name for name in ('homepage', 'kuma', 'beszel', 'portainer') if name in services)
    if services.get('hermes', {}).get('ports'):
        tasks.extend(['hermes-mobile-chat', 'hermes-desktop-chat', 'hermes-push'])
    if 'cloudflared' in services:
        tasks.append('webhook')
    tasks.append('restore-file')
    return tasks


def marker(config, name):
    path = config / (name + '-tested')
    if path.is_file() and not path.is_symlink():
        return path.stat().st_mtime
    return None


def show(services, config, task=None, show_all=False):
    prefs = json.loads(Path('preferences.json').read_text())
    tasks = selected(services, prefs)
    if task and task not in tasks:
        raise ValueError('That test is not in this bundle.')
    pending = [name for name in tasks if marker(config, name) is None]
    print(f'{len(tasks)-len(pending)}/{len(tasks)} owner confirmations, including optional exercises.')
    if show_all:
        for name in tasks:
            print(f"{name}: {'open' if name in pending else 'owner confirmed'} — {TASKS[name][0]}")
        return
    if not task and not pending:
        print('All selected exercises have owner confirmations. Refresh the handover report.')
        return
    name = task or pending[0]
    title, action, expected = TASKS[name]
    print(f'{title}: {action}\nExpected: {expected}')
    if name in pending:
        print(f'After success only, the owner can record: touch /etc/stackmate/{name}-tested')
    else:
        print('Previously confirmed by owner. This is not a live check.')
