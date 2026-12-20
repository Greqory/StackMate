"""Local planning assistant. No network access or external dependencies."""
import argparse
import json
import os
from pathlib import Path
import tempfile


def questions(a):
    yield 'goal', 'What would you like to try first?', 'hermes automation server'
    yield 'usage', 'Will you store important data?', 'sandbox important'
    yield 'budget', 'Should we exclude paid options or discuss prices first?', 'free discuss'
    yield 'host', 'Where will you run it?', 'oracle-new oracle-existing other unsure'
    yield 'access', 'Who needs access to the first service?', 'my-devices public unsure'
    yield 'domain', 'Do you want a domain for a website or email?', 'skip explore buy owned'
    if a.get('domain') != 'skip':
        yield 'cloudflare', 'Do you already use Cloudflare?', 'no account active-zone unsure'
        if a.get('domain') == 'owned':
            yield 'existing_mail', 'Does this domain already receive email?', 'yes no unsure'
        yield 'mail', 'What do you want to do with mail at your domain?', 'skip forward-to-gmail proton workspace compare'
    yield 'backup', 'Which backup option should we explore first?', 'drive onedrive icloud nas trusted-sftp object-storage advise later'


def validate(a):
    if not isinstance(a, dict):
        raise ValueError('Invalid answers')
    seen = set()
    for key, _, choices in questions(a):
        if key not in a:
            break
        if a[key] not in choices.split():
            raise ValueError('Invalid choice for ' + key)
        seen.add(key)
    if seen != set(a):
        raise ValueError('Unexpected answers or missing earlier steps')


def save(path, a):
    validate(a)
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile('w', dir=path.parent, delete=False) as f:
        json.dump({'version': 1, 'answers': a}, f, indent=2)
    os.replace(f.name, path)


def load(path):
    if not path.exists():
        return {}
    data = json.loads(path.read_text())
    if not isinstance(data, dict) or data.get('version') != 1:
        raise ValueError('Unsupported state version')
    a = data.get('answers')
    validate(a)
    return a


def plan(a):
    yield 'Planning only. Nothing provisioned, purchased or protected.'
    yield 'First goal: ' + {'hermes': 'isolated Hermes trial; check model access and cost separately.',
                            'automation': 'private n8n editor; discuss webhooks separately.',
                            'server': 'basic server without apps.'}[a['goal']]
    if a['host'].startswith('oracle'):
        yield 'Check Oracle home region, remaining Always Free quota and ARM capacity before creating anything.'
    else:
        yield 'Provider undecided or unsupported. Pause before provisioning.'
    yield 'Start with private Tailscale access. Keep management private.'
    if a['access'] == 'public':
        yield 'Discuss the exact public service and authentication before exposing it.'
        if a['domain'] in ('skip', 'explore'):
            yield 'Public hostname unresolved. Keep the service private for now.'
    if a['domain'] != 'skip':
        yield 'See docs/domain-mail.md. Domain: ' + a['domain'] + '; Cloudflare: ' + a['cloudflare']
        if a['domain'] == 'owned':
            yield 'Inventory DNS and preserve existing services. Do not change nameservers or MX.'
        if a.get('existing_mail') in ('yes', 'unsure'):
            yield 'Mail migration on hold: identify the current provider and prepare rollback first.'
        if a['mail'] != 'skip':
            yield {'forward-to-gmail': 'Forwarding receives mail in Gmail. Replies need a separate sender setup.',
                   'proton': 'Check Proton Mail custom-domain plan and address limits.',
                   'workspace': 'Check Google Workspace subscription and per-user pricing.',
                   'compare': 'Compare receive-only forwarding with a full Proton or Workspace mailbox.'}[a['mail']]
    if a['budget'] == 'free':
        yield 'Free only: defer purchases, renewals and paid plans. Check existing entitlements.'
    else:
        yield 'Show initial and recurring prices. No purchase is approved.'
    yield 'Backup candidate: ' + a['backup'] + '. See docs/backups.md.'
    if a['backup'] == 'icloud':
        yield 'Experimental: periodic reauthentication required. Discuss a second target.'
    if a['usage'] == 'important':
        yield 'BLOCKED: no important data until an external backup and restore test pass.'
    else:
        yield 'Disposable test data only until recovery is proven.'


def run(path, command, choice):
    a = load(path)
    if command == 'back':
        if a:
            a.popitem()
            save(path, a)
        command = 'status'
    while True:
        pending = next((q for q in questions(a) if q[0] not in a), None)
        if command == 'status':
            print(json.dumps(a))
        if pending is None:
            if command == 'answer':
                raise ValueError('Already complete. Use back to revise.')
            print(*plan(a), sep='\n')
            return
        key, prompt, options = pending
        if command == 'answer':
            if choice not in options.split():
                raise ValueError('Expected one of: ' + options)
            command = 'status'
        else:
            print(f'{len(a)+1}. {prompt}\n{key}: {options}')
            if command == 'status':
                return
            choice = input('Choice (Enter to pause): ').strip()
            if not choice:
                return
            if choice not in options.split():
                print('Use one of the choices above.')
                continue
        a[key] = choice
        save(path, a)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command')
    for name in ('status', 'back'):
        commands.add_parser(name)
    commands.add_parser('answer').add_argument('choice')
    args = parser.parse_args()
    try:
        run(Path.home() / '.stackmate' / 'state.json', args.command, getattr(args, 'choice', None))
    except (KeyboardInterrupt, EOFError):
        print('\nPaused.')
    except (ValueError, OSError) as error:
        parser.error(str(error))
