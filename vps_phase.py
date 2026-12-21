"""Owner-reported milestones only. No account access or remote commands."""

HOSTS = ('ovh', 'existing')


def steps(a):
    if a['host'] == 'ovh':
        yield 'ovh_account', 'Sign in privately. Is the account ready with MFA and recovery?', 'ready later'
        if a.get('ovh_account') != 'ready':
            return
        yield 'ovh_plan', 'Which paid plan fits the workload? See docs/ovh.md.', 'vps-1 vps-2'
        yield 'ovh_location', 'Is the chosen European location available for this plan?', 'available unavailable'
        if a.get('ovh_location') != 'available':
            return
        yield 'ovh_image', 'Is plain Ubuntu 24.04 LTS for x86_64 available?', 'yes no'
        if a.get('ovh_image') != 'yes':
            return
        yield 'ovh_key', 'Have you prepared a dedicated SSH public key?', 'ready later'
        if a.get('ovh_key') != 'ready':
            return
        yield 'ovh_extras', 'Have you reviewed all optional products and removed unwanted extras?', 'reviewed unclear'
        if a.get('ovh_extras') != 'reviewed':
            return
        yield 'ovh_cost', 'Have you checked the term, total including tax, renewal and cancellation?', 'reviewed unclear'
        if a.get('ovh_cost') != 'reviewed':
            return
        yield 'ovh_confirm', (f"{a['ovh_plan'].upper()}, Europe, Ubuntu 24.04 x86_64. "
                              'After the full checkout summary, do you explicitly accept this exact paid offer?'), 'yes no'
        if a.get('ovh_confirm') != 'yes':
            return
        yield 'ovh_order', 'Check order history first. Has the owner personally submitted this order?', 'submitted unsure'
        if a.get('ovh_order') != 'submitted':
            return
        yield 'ovh_delivery', 'Wait for this order only. Is the intended VPS ready?', 'ready pending'
        if a.get('ovh_delivery') != 'ready':
            return
    else:
        yield 'ssh_target', 'Is this a fresh dedicated server or an existing deployment?', 'fresh in-use unsure'
        if a.get('ssh_target') != 'fresh':
            return
    yield 'ssh_access', 'Have you confirmed the address, non-root user and independent recovery privately?', 'ready unsure'
    if a.get('ssh_access') != 'ready':
        return
    yield 'ssh_identity', 'Does the SSH fingerprint match independent console evidence?', 'match missing mismatch'
    if a.get('ssh_identity') != 'match':
        return
    choices = 'amd64 failed' if a['host'] == 'ovh' else 'amd64 arm64 failed'
    yield 'ssh_login', 'Which architecture did a key-only login on fresh Ubuntu 24.04 with sudo confirm?', choices
    if a.get('ssh_login') not in ('amd64', 'arm64'):
        return
    tiers = '4 insufficient' if a.get('ovh_plan') == 'vps-1' else '4 8 insufficient'
    yield 'ssh_memory', 'Which conservative RAM tier fits the verified allocation and available disk?', tiers


def outcome(a):
    if a.get('ssh_memory') in ('4', '8'):
        return 'User reports SSH verified. Review the shared bundle and docs/operations.md before any transfer.'
    if a.get('ssh_target') == 'in-use':
        return 'PAUSED: use read-only adoption (docs/adoption.md). Do not deploy.'
    if a.get('ovh_order') == 'unsure' or a.get('ovh_delivery') == 'pending':
        return 'PAUSED: check the existing order privately. Never order again. Use vps back only to update status.'
    return 'PAUSED: stop at ' + next(reversed(a)) + '. Resolve privately before using vps back. No purchase or deployment.'


def target(a):
    if a.get('ssh_login') not in ('amd64', 'arm64') or a.get('ssh_memory') not in ('4', '8'):
        raise ValueError('Finish the VPS SSH and resource checks first.')
    checks = list(steps(a))
    if any(a.get(key) not in choices.split() for key, _, choices in checks):
        raise ValueError('Incomplete VPS checks.')
    if checks[-1][0] != 'ssh_memory':
        raise ValueError('Blocked VPS checks.')
    return a['ssh_login'], int(a['ssh_memory']) * 1024
