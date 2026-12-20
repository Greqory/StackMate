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
    if 'validate' in cmd:
        # OCI 3.99 writes its successful validation message to stderr.
        return result.stderr.decode().strip()
    return result.stdout.decode().strip()


def check(provider, temporary=False, region=False):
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
                return True, 'Cloudflare reports an authenticated profile. Zone, DNS and tunnel permissions are unverified.'
            flags = ['--auth', 'security_token', '--profile', 'STACKMATE']
            message = invoke(cmd + ['session', 'validate', *flags], folder)
            if not any(line.startswith('Session is valid until ') for line in message.splitlines()):
                return False, 'Oracle session validation inconclusive. Confirm the session privately.'
            if not region:
                return True, 'Oracle session validated. Region, quota and costs remain unverified.'
            result = invoke(cmd + ['iam', 'region-subscription', 'list', '--all', '--output', 'json', *flags], folder)
            regions = json.loads(result)['data']
            home = [r for r in regions if r['is-home-region'] is True]
            if len(home) != 1 or home[0]['status'] != 'READY':
                return False, 'No single ready home region confirmed. Pause the Oracle walkthrough.'
            name = home[0]['region-name']
            if not re.fullmatch('[a-z]{2}-[a-z0-9-]+-[0-9]+', name):
                return False, 'Unrecognized Oracle region. Pause the walkthrough.'
            return True, f'Oracle home region: {name}. Confirm the selected console region and cost separately.'
    except (OSError, subprocess.SubprocessError, ValueError, TypeError, AttributeError, KeyError):
        return False, 'Provider check unavailable. Verify the CLI, named login and connectivity privately. No setup answers changed.'
