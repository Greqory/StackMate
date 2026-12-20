"""Console-assisted Oracle checks. Record decisions, never identity or key material."""

HOURS = 31 * 24
LIMITS = {'oci_cpu': 1500, 'oci_memory': 9000, 'oci_disk': 200}


def accepts(options, value):
    if not isinstance(value, str):
        return False
    if options.startswith('0..'):
        return value == 'unknown' or (
            value.isascii() and value.isdecimal() and len(value) <= 4
            and int(value) <= int(options.split()[0][3:]))
    return value in options.split()


def capacity(a):
    """Conservative full-month fit after reserving all other usage."""
    if any(a.get(k) in (None, 'unknown') for k in LIMITS):
        return 0
    if int(a['oci_disk']) < 50:
        return 0
    return min(2, int(a['oci_cpu']) // HOURS, int(a['oci_memory']) // (6 * HOURS))


def steps(a):
    if a['host'] == 'oracle-new':
        yield 'oci_signup', ('Before signup: is the permanent home region suitable for latency, data location '
                             'and A1 availability? See docs/oracle.md before confirming.'), 'reviewed unsure'
        if a.get('oci_signup') != 'reviewed':
            return
    yield 'oci_account', 'Is the intended Oracle account active with MFA and recovery access?', 'ready pending'
    if a.get('oci_account') != 'ready':
        return
    yield 'oci_target', 'After checking all compartments, is there already a server or pending launch?', 'new existing unsure'
    if a.get('oci_target') != 'new':
        return
    yield 'oci_region', 'Are you in the home region with current Always Free terms confirmed?', 'confirmed unsure'
    if a.get('oci_region') != 'confirmed':
        return
    for key, unit in [('oci_cpu', 'A1 OCPU-hours'), ('oci_memory', 'A1 memory GB-hours'),
                      ('oci_disk', 'GB of combined boot and block storage')]:
        yield key, f'How many free {unit} remain after reserving other usage? Round down.', f'0..{LIMITS[key]} unknown'
        if a.get(key) in (None, 'unknown'):
            return
    cores = capacity(a)
    if not cores:
        return
    yield 'oci_shape', (f'Can the console offer Always Free Ubuntu 24.04 ARM64 on VM.Standard.A1.Flex '
                        f'with {cores} OCPU, {cores * 6} GB RAM and 50 GB boot?'), 'eligible unavailable unsure'
    if a.get('oci_shape') != 'eligible':
        return
    yield 'oci_access', ('Is SSH restricted to your current IP, with only your public key supplied '
                         'and a recovery route available?'), 'ready unsure'
    if a.get('oci_access') != 'ready':
        return
    yield 'oci_cost', ('Does the final review confirm zero recurring and upfront cost without trial '
                       'credits, including storage, networking and extras?'), 'zero unclear paid'
    if a.get('oci_cost') != 'zero':
        return
    yield 'oci_launch', ('Check for an existing launch first. After your own review and manual creation, '
                         'what is the instance status?'), 'running pending unavailable failed'
    if a.get('oci_launch') != 'running':
        return
    yield 'oci_identity', 'Does the SSH host fingerprint match independent console evidence?', 'match missing mismatch'
    if a.get('oci_identity') != 'match':
        return
    yield 'oci_login', 'Did a key-only login as ubuntu confirm Ubuntu 24.04 and aarch64?', 'verified failed'


def outcome(a):
    key = next(reversed(a))
    if key == 'oci_login' and a[key] == 'verified':
        return 'User reports SSH verified. Next: private access and recovery testing. No production data yet.'
    if key == 'oci_target':
        reason = 'Possible existing server. Review it separately; do not create a duplicate.'
    elif key in LIMITS:
        reason = 'Allowance unknown or insufficient for the minimum 1 OCPU / 6 GB / 50 GB profile.'
    elif a[key] == 'unavailable':
        reason = 'No A1 capacity. Check another availability domain in the same home region or try later.'
    else:
        reason = {
            'oci_signup': 'Review the permanent home region before registering.',
            'oci_account': 'Wait for activation and confirm recovery access.',
            'oci_region': 'Check home region and current Always Free terms.',
            'oci_shape': 'Confirm image and shape eligibility. Never substitute paid capacity.',
            'oci_access': 'Review inbound rules and recovery before launching.',
            'oci_cost': 'Cost is uncertain or positive. Do not launch or upgrade.',
            'oci_launch': 'Check the existing work request and instance list. Do not resubmit.',
            'oci_identity': 'Do not connect. Verify the instance and host key independently.',
            'oci_login': 'Review the instance, OS and access setup without widening SSH access.',
        }[key]
    return 'PAUSED: ' + reason + ' After resolving, use oracle back to revisit the answer.'
