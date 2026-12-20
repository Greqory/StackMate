"""Opt-in provider checks. No authentication material or raw responses in reports."""
import json
import os
import re
import shutil
import subprocess
import tempfile


VERSIONS = {'cloudflare': '1.2.0', 'oracle': '3.99.0'}


def executable(provider, temporary):
    if temporary:
        if provider == 'cloudflare':
            return ['npx', '--yes', 'cf@' + VERSIONS[provider]]
        return ['uvx', '--from', 'oci-cli==' + VERSIONS[provider], 'oci']
    return ['cf' if provider == 'cloudflare' else 'oci']


def invoke(cmd, folder):
    # Ignore inherited cloud account selection and API tokens. Do not load a
    # project's .env or cloudflare.config.ts by running in its directory.
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(
        ('CF_', 'CLOUDFLARE_', 'WRANGLER_', 'OCI_', 'TUNNEL_'))}
    env.update(DO_NOT_TRACK='1', NO_COLOR='1')
    result = subprocess.run(cmd, cwd=folder, env=env, stdin=subprocess.DEVNULL,
                            capture_output=True, timeout=60, check=True)
    if 'zones' in cmd:
        for line in result.stderr.decode().splitlines():
            if line.strip().startswith('result_info:'):
                info = json.loads(line.split(':', 1)[1])
                if (not isinstance(info, dict) or info.get('cursor') or
                        any(info.get(key, 1) != 1 for key in ('page', 'count', 'total_count', 'total_pages'))):
                    raise ValueError('Zone page is not unique.')
    if 'validate' in cmd:
        # OCI 3.99 writes its successful validation message to stderr.
        return result.stderr.decode().strip()
    return result.stdout.decode().strip()


def zone_name(value):
    if not isinstance(value, str) or not value.isascii():
        raise ValueError('Use an ASCII zone name, or confirm international names manually.')
    name = value.strip().lower().removesuffix('.')
    label = r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?'
    if len(name) > 253 or not re.fullmatch(rf'(?:{label}\.)+[a-z]{{2,63}}', name):
        raise ValueError('Enter the exact zone name without scheme, wildcard, filter or path.')
    return name


REGION = r'[a-z]{2}-[a-z0-9]+(?:-[a-z0-9]+)*-[0-9]+'


def check_zone(cmd, folder, name):
    output = invoke(cmd + ['zones', 'list', '--profile', 'stackmate', '--name', name,
                           '--page', '1', '--per-page', '2'], folder)
    rows = json.loads(output)
    if not isinstance(rows, list) or len(rows) != 1 or rows[0].get('name') != name:
        return False, 'No unique exact match confirmed. Check the intended zone in the dashboard.'
    row = rows[0]
    if row.get('status') != 'active' or row.get('paused') is not False or row.get('type') != 'full':
        return False, 'Full, active and unpaused DNS hosting unconfirmed. Review the zone manually.'
    return True, 'One active, full Cloudflare zone confirmed. Mail, routing and write permissions remain unverified.'


def check(provider, temporary=False, region=False, *, zone=None, selected_region=None):
    if zone is not None:
        if provider != 'cloudflare':
            raise ValueError('Zone checks require Cloudflare.')
        zone = zone_name(zone)
    if selected_region is not None:
        if not re.fullmatch(REGION, selected_region):
            raise ValueError('Use the Oracle region identifier shown in the console.')
        region = True
    if region and provider != 'oracle':
        raise ValueError('The home-region check is specific to Oracle.')
    cmd = executable(provider, temporary)
    if not shutil.which(cmd[0]):
        return False, f'Unavailable: {cmd[0]}. Use the owner walkthrough or review the optional CLI setup.'
    try:
        with tempfile.TemporaryDirectory() as folder:
            version = invoke(cmd + ['--version'], folder)
            if version != VERSIONS[provider]:
                return False, 'Unverified CLI version. Check the tool and version before continuing.'
            if provider == 'cloudflare':
                output = invoke(cmd + ['auth', 'whoami', '--profile', 'stackmate', '--json'], folder)
                identity = json.loads(output)
                if identity.get('authenticated') is not True or identity.get('error'):
                    return False, 'Cloudflare login unconfirmed. Check the dedicated stackmate profile privately.'
                if zone is not None:
                    return check_zone(cmd, folder, zone)
                return True, 'Cloudflare reports an authenticated profile. Zone, DNS and tunnel permissions are unverified.'
            flags = ['--auth', 'security_token', '--profile', 'STACKMATE']
            message = invoke(cmd + ['session', 'validate', *flags], folder)
            if not any(line.startswith('Session is valid until ') for line in message.splitlines()):
                return False, 'Oracle session validation inconclusive. Confirm the session privately.'
            if not region:
                return True, 'Oracle session validated. Region, quota and costs remain unverified.'
            result = invoke(cmd + ['iam', 'region-subscription', 'list', '--all', '--output', 'json', *flags], folder)
            regions = json.loads(result)['data']
            if not isinstance(regions, list) or any(type(r.get('is-home-region')) is not bool for r in regions):
                return False, 'Unexpected region data. Confirm the home region manually.'
            home = [r for r in regions if r['is-home-region'] is True]
            if len(home) != 1 or home[0]['status'] != 'READY':
                return False, 'No single ready home region confirmed. Pause the Oracle walkthrough.'
            name = home[0]['region-name']
            if not re.fullmatch(REGION, name):
                return False, 'Unrecognized Oracle region. Pause the walkthrough.'
            if selected_region is not None:
                if name != selected_region:
                    return False, f'Region mismatch. Switch to the home region {name} and recheck before continuing.'
                return True, 'The supplied region matches the ready home region. Current Always Free terms still need confirmation.'
            return True, f'Oracle home region: {name}. Confirm the selected console region and cost separately.'
    except (OSError, subprocess.SubprocessError, ValueError, TypeError, AttributeError, KeyError):
        return False, 'Provider check unavailable. Verify the CLI, named login and connectivity privately. No setup answers changed.'
