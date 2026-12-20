"""Preview a single new VM in a fresh workspace. No apply or destroy command."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess


SOURCE = Path(__file__).resolve().parent / 'automation' / 'oracle'
TEMPLATES = ('main.tf', '.terraform.lock.hcl')


def eligible(a):
    if (a.get('oci_target') != 'new' or a.get('oci_region') != 'confirmed'
            or a.get('oci_shape') != 'eligible' or a.get('oci_access') != 'ready'
            or 'oci_launch' in a or 'oci_cpu' in a or a.get('oci_cost') not in (None, 'zero')):
        raise ValueError('Pause. Requires a new, eligible standard VM with access reviewed and no launch attempt.')


def export(a, directory):
    eligible(a)
    dst = Path(directory).expanduser().resolve()
    if dst == SOURCE.parents[1] or SOURCE.parents[1] in dst.parents:
        raise ValueError('Use a new private directory outside the repository.')
    dst.mkdir(mode=0o700, parents=True, exist_ok=False)
    for name in TEMPLATES:
        shutil.copyfile(SOURCE / name, dst / name)
    inputs = dict.fromkeys(('region', 'availability_domain', 'subnet_id', 'compartment_id', 'ssh_public_key'), '')
    (dst / 'terraform.tfvars.json').write_text(json.dumps(inputs, indent=2) + '\n')
    print('Prepared local files only. Fill in the private variables outside chat. Review docs/automation.md.')


def review(plan):
    if plan.get('errored') or plan.get('complete') is False or plan.get('applyable') is False or plan.get('deferred_changes'):
        raise ValueError('Plan incomplete. Stop.')
    changes = [r for r in plan['resource_changes'] if r['change']['actions'] != ['no-op']]
    if len(changes) != 1 or changes[0]['address'] != 'oci_core_instance.stackmate' or changes[0]['change']['actions'] != ['create']:
        raise ValueError('Expected exactly one new VM. No other changes allowed.')
    vm = changes[0]['change']['after']
    dimensions, = vm['shape_config']
    source, = vm['source_details']
    network, = vm['create_vnic_details']
    options, = vm['instance_options']
    if not (vm['shape'] == 'VM.Standard.A1.Flex' and str(dimensions['ocpus']) in ('2', '2.0')
            and str(dimensions['memory_in_gbs']) in ('12', '12.0') and str(source['boot_volume_size_in_gbs']) == '50'
            and source['source_type'] == 'image' and source['source_id'].startswith('ocid1.image.')
            and network['subnet_id'].startswith('ocid1.subnet.') and str(network['assign_public_ip']).lower() == 'true'
            and options['are_legacy_imds_endpoints_disabled'] is True):
        raise ValueError('VM properties do not match the standard. Stop.')
    return 'Preview: one new A1, 2 OCPUs, 12 GB RAM, 50 GB boot and a public IP. No apply. Verify billing, subnet rules and image privately.'


def preview(a, directory):
    eligible(a)
    dst = Path(directory).expanduser().resolve()
    if os.name != 'posix' or dst.stat().st_mode & 0o077 or dst.stat().st_uid != os.getuid():
        raise ValueError('Use a private owner-only workspace on Linux, WSL or macOS.')
    if {p.name for p in dst.iterdir()} != {*TEMPLATES, 'terraform.tfvars.json'} or any(
            p.is_symlink() or not p.is_file() for p in dst.iterdir()):
        raise ValueError('Only fresh, dedicated workspaces are supported. Do not retry a launch.')
    if any((dst / name).read_bytes() != (SOURCE / name).read_bytes() for name in TEMPLATES):
        raise ValueError('Template changed. Review before retrying.')
    inputs = json.loads((dst / 'terraform.tfvars.json').read_text())
    fields = {'region', 'availability_domain', 'subnet_id', 'compartment_id', 'ssh_public_key'}
    if not isinstance(inputs, dict) or set(inputs) != fields or not all(isinstance(v, str) and v.strip() for v in inputs.values()):
        raise ValueError('Complete all five local inputs privately.')
    if not re.fullmatch(r'ssh-ed25519 [A-Za-z0-9+/=]+( [^\r\n]*)?', inputs['ssh_public_key'].strip()):
        raise ValueError('Expected a single Ed25519 public key.')
    env = {k: v for k, v in os.environ.items() if not k.startswith(('TF_', 'TOFU_', 'OCI_'))}
    env['CHECKPOINT_DISABLE'] = '1'
    def tofu(*args):
        proc = subprocess.run(['tofu', *args], env=env, cwd=dst, capture_output=True,
                              check=True, stdin=subprocess.DEVNULL, timeout=300)
        return proc.stdout
    try:
        tofu('init', '-backend=false', '-input=false', '-lockfile=readonly')
        tofu('validate')
        tofu('plan', '-input=false', '-out=preview.tfplan')
        print(review(json.loads(tofu('show', '-json', 'preview.tfplan'))))
    except (subprocess.SubprocessError, OSError, KeyError, TypeError, ValueError, AttributeError):
        raise ValueError('Preview failed or unexpected plan. Do not apply. Review the private workspace locally.') from None
