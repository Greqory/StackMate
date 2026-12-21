"""Console-assisted Oracle checks. Record decisions, never identity or key material."""

HOURS = 31 * 24
LIMITS = {'oci_cpu': 1500, 'oci_memory': 9000, 'oci_disk': 200}
PROFILE = 'VM.Standard.A1.Flex, 2 OCPUs, 12 GB RAM, Ubuntu 24.04 LTS ARM64, 50 GB boot'
SMALL = 'VM.Standard.A1.Flex, 1 OCPU, 6 GB RAM, Ubuntu 24.04 LTS ARM64, 50 GB boot'


def profile(a):
    return SMALL if a.get('oci_shape') == 'small-eligible' else PROFILE


def standard_fits(cpu, memory, disk):
    """Check verified remaining headroom only. This cannot certify billing."""
    return (2 * HOURS <= cpu <= LIMITS['oci_cpu'] and
            12 * HOURS <= memory <= LIMITS['oci_memory'] and
            50 <= disk <= LIMITS['oci_disk'])


def accepts(options, value):
    if not isinstance(value, str):
        return False
    if options.startswith('0..'):
        return value == 'unknown' or (
            value.isascii() and value.isdecimal() and len(value) <= 4
            and int(value) <= int(options.split()[0][3:]))
    return value in options.split()


def capacity(a):
    """Return A1 OCPUs while preserving the original sizing of legacy plans."""
    if 'oci_cpu' not in a:
        return {'eligible': 2, 'small-eligible': 1}.get(a.get('oci_shape'), 0)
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
    if 'oci_cpu' in a:
        # Keep old state readable so back and existing deployments still work.
        for key in LIMITS:
            if key not in a:
                return
            yield key, 'Previously recorded allowance', f'0..{LIMITS[key]} unknown'
            if a[key] == 'unknown':
                return
        if not capacity(a) or (capacity(a) < 2 and 'oci_shape' not in a):
            return
    choices = 'eligible unavailable insufficient unsure'
    if 'oci_cpu' not in a:
        choices += ' small-eligible'
    yield 'oci_shape', (f'StackMate standard: {PROFILE}. Is this exact setup available and covered by '
                        'the remaining Always Free allowance, without trial credits? See docs/oracle.md for capacity errors.'), choices
    if a.get('oci_shape') not in ('eligible', 'small-eligible'):
        return
    yield 'oci_access', ('Is SSH restricted to your current IP, with only your public key supplied '
                         'and a recovery route available?'), 'ready unsure'
    if a.get('oci_access') != 'ready':
        return
    yield 'oci_cost', ('Does the final review confirm zero recurring and upfront cost without trial '
                       'credits, including storage, networking and extras?'), 'zero unclear paid'
    if a.get('oci_cost') != 'zero':
        return
    if 'oci_cpu' in a and capacity(a) < 2 and 'oci_launch' not in a:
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
        reason = 'Possible existing server. Offer read-only adoption (docs/adoption.md); do not create a duplicate.'
    elif key in LIMITS or (key == 'oci_cost' and a[key] == 'zero' and capacity(a) < 2):
        reason = 'Legacy plan. Do not launch. Revisit old quota entries with oracle back until the standard profile appears.'
    elif a[key] == 'insufficient':
        reason = 'Remaining Always Free allowance does not cover the standard server. No smaller or paid substitute.'
    elif a[key] == 'unavailable':
        return ('PAUSED: Out of capacity. Free allowance does not guarantee hardware. Progress saved. '
                'Check for pending launches first. Use automatic fault domain selection, another availability '
                'domain in the home region, or consider 1 OCPU / 6 GB after review. Wait or switch-host '
                'to paid OVHcloud or an existing VPS. No automatic retries or upgrades. See docs/oracle.md.')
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
