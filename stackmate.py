"""Local planning and bundle generation, with optional online checks."""
import argparse
import json
import os
from pathlib import Path
import tempfile
import sys

if __name__ == '__main__':
    sys.dont_write_bytecode = True  # Managed release directories must stay unchanged.

import oracle_phase
import vps_phase
import bundle
import onboarding
import policy

CHECKPOINTS = ('oci_', 'ovh_', 'ssh_')


def questions(a):
    yield 'goal', 'What would you like to try first?', 'hermes automation server'
    yield 'usage', 'Will you store important data?', 'sandbox important'
    if a.get('host') == 'ovh':
        yield 'budget', 'OVHcloud is paid. May we discuss costs? Pause or revisit the host if unsure.', 'discuss'
    else:
        yield 'budget', 'Should we exclude paid options or discuss prices first?', 'free discuss'
    hosts = 'oracle-new oracle-existing existing other unsure'
    if a.get('budget') != 'free':
        hosts += ' ovh'
    yield 'host', ('Where will you run it? Oracle Always Free (capacity uncertain), '
                   'OVHcloud (paid, requires cost discussion) or your own server?'), hosts
    yield 'access', 'Who needs access to the first service?', 'my-devices public unsure'
    yield 'domain', 'Do you want a domain for a website or email?', 'skip explore buy owned'
    if a.get('domain') != 'skip':
        yield 'cloudflare', 'Do you already use Cloudflare?', 'no account active-zone unsure'
        if a.get('domain') == 'owned':
            yield 'existing_mail', 'Does this domain already receive email?', 'yes no unsure'
        yield 'mail', 'What do you want to do with mail at your domain?', 'skip forward-to-gmail proton workspace compare'
    yield 'backup', 'Which backup option should we explore first?', 'drive onedrive icloud nas trusted-sftp object-storage advise later'


def steps(a):
    yield from questions(a)
    if a.get('host', '').startswith('oracle-'):
        yield from oracle_phase.steps(a)
    elif a.get('host') in vps_phase.HOSTS:
        yield from vps_phase.steps(a)


def assist(path, provider, temporary=False, record_zone=False, selected_region=None):
    """Check only the current decision, never infer cost or ownership from login."""
    import providers
    answers = load(path)
    pending = next((key for key, _, _ in steps(answers) if key not in answers), None)
    if provider == 'cloudflare':
        if pending != 'cloudflare' or answers.get('domain') != 'owned' or selected_region is not None:
            raise ValueError('Only available at the Cloudflare question for an existing domain.')
        name = input('Exact Cloudflare zone to check (not saved): ')
        ok, message = providers.check(provider, temporary, zone=name)
        if ok and record_zone:
            if load(path) != answers:
                raise ValueError('Plan changed during lookup. Review status before continuing.')
            save(path, {**answers, 'cloudflare': 'active-zone'})
            message += ' Saved active-zone only. Next: does this domain already receive email?'
        return ok, message
    if provider != 'oracle' or pending != 'oci_region' or record_zone or selected_region is None:
        raise ValueError('At the Oracle region question, supply --selected-region REGION from the console.')
    return providers.check(provider, temporary, selected_region=selected_region)


def validate(a):
    if not isinstance(a, dict):
        raise ValueError('Invalid answers')
    for key, options in onboarding.PREFERENCES.items():
        if key in a and a[key] not in options:
            raise ValueError('Unknown onboarding preference.')
    if 'channel' in a and a.get('goal') != 'hermes':
        raise ValueError('Select Hermes before choosing a channel.')
    options = {key: choices.split() for key, _, choices in questions(a)}
    if a.get('domain') in (None, 'skip'):
        for key in ('mail', 'cloudflare', 'existing_mail'):
            options.pop(key, None)
    for key, value in a.items():
        if key in onboarding.PREFERENCES or key.startswith(CHECKPOINTS):
            continue
        if key not in options or value not in options[key]:
            raise ValueError('Unexpected or incompatible planning answer.')
    saved = [k for k in a if k.startswith(CHECKPOINTS)]
    if not saved:
        return
    if not options.keys() <= a.keys():
        raise ValueError('Finish onboarding first.')
    seen = []
    for key, _, choices in steps(a):
        if not key.startswith(CHECKPOINTS):
            continue
        if key not in a:
            break
        if not accepts(key, choices, a[key]):
            raise ValueError('Invalid choice for ' + key)
        seen.append(key)
    if seen != saved or list(a)[-len(saved):] != saved:
        raise ValueError('Unexpected answers or missing earlier steps')


def accepts(key, choices, value):
    if key.startswith('oci_'):
        return oracle_phase.accepts(choices, value)
    return isinstance(value, str) and value in choices.split()


def intent(path, pairs):
    """Save validated, possibly non-contiguous choices from the conversation atomically."""
    a = load(path)
    updates = {}
    for pair in pairs:
        key, sep, value = pair.partition('=')
        if not sep or key in updates or key.startswith(CHECKPOINTS):
            raise ValueError('Use one value per preference or planning field. No provider confirmations.')
        if key not in onboarding.PREFERENCES and key in a and a[key] != value:
            raise ValueError('Conflicting choice. Confirm the change and revisit the previous answer first.')
        updates[key] = value
    combined = {**a, **updates}
    order = [k for k in onboarding.PREFERENCES if k in combined]
    # Retain the order in which choices were recorded so changing a display
    # preference cannot change the answer that `back` will undo.
    order += [k for k in a if k not in onboarding.PREFERENCES and not k.startswith(CHECKPOINTS)]
    order += [k for k, _, _ in questions(combined) if k in updates and k not in a]
    order += [k for k in a if k.startswith(CHECKPOINTS)]
    if set(order) != set(combined):
        raise ValueError('Unknown or irrelevant option. No changes saved.')
    save(path, {key: combined[key] for key in order})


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
    yield 'Plan only. StackMate does not provision resources or verify backups.'
    yield 'First goal: ' + {'hermes': 'isolated Hermes trial; check model access and cost separately.',
                            'automation': 'private n8n editor; discuss webhooks separately.',
                            'server': 'basic server without apps.'}[a['goal']]
    if a['host'].startswith('oracle'):
        if 'oci_cpu' not in a:
            yield 'Oracle target (subject to eligibility): ' + oracle_phase.profile(a)
        yield 'Continue or review Oracle setup: python3 stackmate.py oracle status'
    elif a['host'] in vps_phase.HOSTS:
        yield 'Continue with python3 stackmate.py vps status (docs/ovh.md).'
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
        if any(k.startswith(CHECKPOINTS) for k in a):
            raise ValueError('Use oracle back or vps back first. This never undoes cloud changes.')
        if a:
            keys = [k for k in a if k not in onboarding.PREFERENCES]
            if not keys:
                raise ValueError('No planning answer to undo. Preferences can be changed with intent.')
            if keys[-1] == 'goal':
                a.pop('channel', None)
            del a[keys[-1]]
            save(path, a)
        command = 'status'
    while True:
        pending = next((q for q in questions(a) if q[0] not in a), None)
        if command == 'status':
            print(json.dumps({k: v for k, v in a.items() if not k.startswith(CHECKPOINTS)}))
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
            print(f'{prompt}\n{key}: {options}')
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


def switch(path, host, discuss=False):
    a = load(path)
    if host == 'ovh' and a.get('budget') == 'free' and not discuss:
        raise ValueError('Free-only budget. Ask before changing it with --discuss-costs.')
    if (a.get('host') not in ('oracle-new', 'oracle-existing', 'other', 'unsure')
            or a.get('oci_launch') not in (None, 'unavailable') or a.get('oci_target') in ('existing', 'unsure')):
        raise ValueError('Review existing resources first. Do not duplicate or replace a launch.')
    updated = {k: v for k, v in a.items() if not k.startswith(CHECKPOINTS)}
    updated['host'] = host
    if discuss and host == 'ovh':
        updated['budget'] = 'discuss'
    validate(updated)
    with tempfile.NamedTemporaryFile('w', prefix='before-provider-', dir=path.parent, delete=False) as f:
        json.dump({'version': 1, 'answers': a}, f, indent=2)
    save(path, updated)
    print('Previous plan retained privately. Only local planning changed.')
    run(path, 'status', None)


def oracle(path, action, choice=None):
    walkthrough(path, 'oracle', action, choice)


def walkthrough(path, name, action, choice=None):
    a = load(path)
    if any(key not in a for key, _, _ in questions(a)):
        raise ValueError('Finish onboarding first.')
    phase = oracle_phase if name == 'oracle' else vps_phase
    if a['host'] not in (('oracle-new', 'oracle-existing') if name == 'oracle' else vps_phase.HOSTS):
        raise ValueError('Wrong walkthrough for the selected provider.')
    if action == 'back':
        if next(reversed(a)) == 'ovh_order' and a['ovh_order'] == 'submitted':
            raise ValueError('Order already submitted. Check delivery; do not order again.')
        if next(reversed(a)).startswith(CHECKPOINTS):
            a.popitem()
            save(path, a)
        print('Local history only. Check real resources before repeating any step.')
    pending = next((q for q in phase.steps(a) if q[0] not in a), None)
    if action == 'answer':
        if not pending or not accepts(pending[0], pending[2], choice):
            raise ValueError(f'Use {name} status to see the current question and valid answers.')
        a[pending[0]] = choice
        save(path, a)
        return walkthrough(path, name, 'status')
    if pending:
        key, prompt, options = pending
        print(prompt, f'{key}: {options}', sep='\n')
    else:
        print(phase.outcome(a))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command')
    import updates
    updates.parser(commands)
    import adoption
    adoption.parser(commands)
    commands.add_parser('policy').add_argument('action')
    commands.add_parser('plan-files', help='Write a fresh Oracle OpenTofu workspace').add_argument('directory')
    preview = commands.add_parser('cloud-plan', help='Preview a new Oracle VM; no apply')
    preview.add_argument('directory')
    preview.add_argument('--approve', action='append', choices=['cloud-plan'], default=[])
    commands.add_parser('preflight', help='Local tool availability; no installation or network')
    commands.add_parser('intent', help='Save known planning choices together').add_argument('pairs', nargs='+', metavar='KEY=VALUE')
    commands.add_parser('summary').add_argument('--mode', choices=onboarding.MODES)
    handoff = commands.add_parser('handover', help='Preview a bundle handover offline')
    handoff.add_argument('directory', nargs='?')
    handoff.add_argument('--adopted', type=adoption.alias, metavar='ALIAS')
    handoff.add_argument('--lang', choices=['de', 'en'], default='en')
    handoff.add_argument('--mode', choices=onboarding.MODES)
    commands.add_parser('discover').add_argument('topics', nargs='*', metavar='TOPIC')
    provider = commands.add_parser('provider', help='Check an existing dedicated login online')
    provider.add_argument('name', choices=['cloudflare', 'oracle'])
    provider.add_argument('--temporary', action='store_true', help='Allow npx or uvx to run a pinned CLI')
    provider.add_argument('--home-region', action='store_true', help='Also request the Oracle home region')
    assisted = commands.add_parser('assist', help='Opt-in check for the pending onboarding question')
    assisted.add_argument('name', choices=['cloudflare', 'oracle'])
    assisted.add_argument('--temporary', action='store_true', help='Allow npx or uvx to run a pinned CLI')
    assisted.add_argument('--record-zone', action='store_true', help='Save active-zone only after an exact match')
    assisted.add_argument('--selected-region', metavar='REGION', help='Compare the supplied console region with Oracle')
    for command in (provider, assisted):
        command.add_argument('--approve', action='append', choices=['provider', 'download'], default=[])
    for action in ('maintenance', 'security-check'):
        check = commands.add_parser(action, help='Read-only assessment; no automatic changes')
        scope = check.add_mutually_exclusive_group()
        scope.add_argument('--bundle', metavar='DIRECTORY')
        scope.add_argument('--adopted', type=adoption.alias, metavar='ALIAS')
        if action == 'maintenance':
            check.add_argument('--online', action='store_true', help='Query public GitHub and Docker Hub metadata')
    for name in ('status', 'back'):
        commands.add_parser(name)
    commands.add_parser('answer').add_argument('choice')
    change = commands.add_parser('switch-host', help='Archive a local plan and change its host only')
    change.add_argument('host', choices=vps_phase.HOSTS)
    change.add_argument('--approve', action='append', choices=['switch'], required=True)
    change.add_argument('--discuss-costs', action='store_true')
    for name in ('oracle', 'vps'):
        actions = commands.add_parser(name).add_subparsers(dest='action', required=True)
        actions.add_parser('status')
        actions.add_parser('back')
        actions.add_parser('answer').add_argument('choice')
        if name == 'oracle':
            fit = actions.add_parser('fit', help='Optional offline check of verified remaining allowances')
            fit.add_argument('cpu_hours', type=int)
            fit.add_argument('memory_hours', type=int)
            fit.add_argument('storage_gb', type=int)
    export = commands.add_parser('bundle', help='Prepare files locally, without deploying')
    export.add_argument('directory')
    export.add_argument('--app', action='append', default=[], choices=sorted(bundle.APPS))
    export.add_argument('--hook', metavar='SUBDOMAIN/SLUG')
    export.add_argument('--approve', action='append', choices=['admin-socket', 'public-route'], default=[])
    args = parser.parse_args()
    try:
        path = Path.home() / '.stackmate' / 'state.json'
        policy.authorize(args)
        if args.command == 'adopt':
            adoption.run(path.parent, args)
        elif args.command == 'update':
            updates.run(path.parent, args)
        elif args.command == 'policy':
            print(policy.decision(args.action))
        elif args.command in ('plan-files', 'cloud-plan'):
            import cloudplan
            action = cloudplan.export if args.command == 'plan-files' else cloudplan.preview
            action(load(path), args.directory)
        elif args.command == 'preflight':
            print(json.dumps(onboarding.preflight(Path.home()), indent=2))
        elif args.command == 'discover':
            if not set(args.topics) <= onboarding.IDEAS.keys():
                parser.error('Choose from: ' + ', '.join(onboarding.IDEAS))
            print(*onboarding.discover(args.topics), sep='\n')
        elif args.command == 'intent':
            intent(path, args.pairs)
            run(path, 'status', None)
        elif args.command == 'handover' and bool(args.directory) == bool(args.adopted):
            parser.error('Choose exactly one bundle directory or --adopted ALIAS.')
        elif args.command == 'handover' and args.adopted:
            print(adoption.report(adoption.read(path.parent, args.adopted), args.lang, args.mode or 'simple'))
        elif args.command == 'handover':
            from server import handover, review
            folder = Path(args.directory).expanduser()
            review.verify(folder)
            print(handover.render(folder, mode=args.mode, lang=args.lang), end='')
        elif args.command == 'summary':
            answers = load(path)
            pending = next((q for q in questions(answers) if q[0] not in answers), None)
            cloud = next((q for q in steps(answers) if q[0] not in answers), None)
            print(*onboarding.summary(answers, pending, cloud, args.mode), sep='\n')
        elif args.command == 'assist':
            ok, message = assist(path, args.name, args.temporary, args.record_zone, args.selected_region)
            print(message)
            raise SystemExit(0 if ok else 2)
        elif args.command == 'provider':
            import providers
            ok, message = providers.check(args.name, args.temporary, args.home_region)
            print(message)
            raise SystemExit(0 if ok else 2)
        elif args.command in ('maintenance', 'security-check') and args.adopted:
            if getattr(args, 'online', False):
                parser.error('Adopted inventory checks are offline. Check StackMate releases separately.')
            from server import review
            raise SystemExit(review.display(adoption.findings(adoption.read(path.parent, args.adopted), args.command)))
        elif args.command in ('maintenance', 'security-check'):
            import maintenance
            raise SystemExit(maintenance.run(args))
        elif args.command == 'bundle':
            bundle.render(load(path), args.directory, args.app, args.hook)
        elif args.command == 'oracle' and args.action == 'fit':
            if not oracle_phase.standard_fits(args.cpu_hours, args.memory_hours, args.storage_gb):
                parser.error('PAUSED: insufficient or inconsistent remaining allowance. No substitute.')
            print('Standard profile fits supplied figures. Verify eligibility, availability and cost separately.')
        elif args.command == 'switch-host':
            switch(path, args.host, args.discuss_costs)
        elif args.command in ('oracle', 'vps'):
            walkthrough(path, args.command, args.action, getattr(args, 'choice', None))
        else:
            run(path, args.command, getattr(args, 'choice', None))
    except (KeyboardInterrupt, EOFError):
        print('\nPaused.')
    except (ValueError, OSError) as error:
        parser.error(str(error))
