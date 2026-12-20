# Optional automation for a dedicated test server

OpenTofu plans the Oracle VM. Ansible coordinates an existing server over SSH. Neither tool is required for the [guided console path](oracle.md). Prefer the console if the owner lacks a suitable subnet, a tested recovery path or a trusted controller. No account information goes in Git, the chat or the local onboarding state.

## One Oracle launch path

Use OpenTofu with a short-lived `STACKMATE` OCI security-token profile on a trusted Linux, WSL or macOS workstation. Tested with OpenTofu 1.13.12 and Oracle provider 10.0.0. Use the supplied OpenTofu lock file. Terraform is not tested; do not mix engines or state. The expected VM uses a temporary public IPv4 address. **This template does not create or secure a network.** Verify the dedicated subnet, every attached security rule, SSH source `/32`, home region, free capacity and image eligibility before continuing. Stop if anything is unclear.

1. After `oci_access=ready`, before any launch, generate a fresh workspace: `python3 -E -s -B stackmate.py plan-files ~/stackmate-oracle`. It contains the pinned template, provider lock and empty `terraform.tfvars.json`. Keep the directory private and outside the repository. Never reuse a directory containing a deployment or existing state.
2. The owner fills the five variables locally: verified region, availability domain, compartment OCID, dedicated subnet OCID and one **public** Ed25519 key. Review the tool and local provider configuration. Do not supply private keys or cloud credentials in variables. The provider uses its own named profile. The template selects the newest matching Canonical Ubuntu ARM64 image. Verify the publisher and price in Oracle before considering a launch.
3. Explain that planning downloads the pinned provider, reads image metadata and writes a sensitive local plan. With specific permission run `python3 -E -s -B stackmate.py cloud-plan ~/stackmate-oracle --approve cloud-plan`. The wrapper initializes OpenTofu, validates the configuration, prepares a plan and checks for one standard create action. It suppresses raw output. It cannot confirm billing, network safety, account identity or that a previous attempt does not exist. Do not share, upload or commit the plan or state. If validation fails, do not use any saved plan.
4. The owner privately reviews `tofu show preview.tfplan` in the workspace. Recheck actual pricing without credits, the instance list, the selected region and the temporary ingress. Record `oci_cost=zero` only on confirmed evidence. No cost evidence means no launch. The **owner alone** may choose to apply the reviewed plan with `tofu apply preview.tfplan`. Applying a saved plan acts immediately. Never also click Create in the console. On interruption inspect the actual instance and work request; never retry blindly. Preserve state privately. No automated destroy or replacement.
5. Return to `oracle status`, record the observed launch result and verify SSH as usual. An approved plan is not evidence of a running instance. Existing plans or instances follow their original process.

## Ansible after verified SSH

Use a trusted Linux, WSL or macOS controller with Ansible Core. Review and transfer the bundle first as described in [operations](operations.md). Copy [example.ini](../automation/example.ini) to a private inventory outside Git; keep exactly one host in `[stackmate]`. Replace the example address with the verified target. Keep SSH host verification enabled. Confirm sudo access privately. Never disable host checking, expose credentials or run against a broad inventory.

```sh
ansible-playbook -i ~/stackmate-private/inventory.ini automation/host.yml --check
ansible-playbook -i ~/stackmate-private/inventory.ini automation/host.yml
```

After owner consent, check mode verifies the installed bundle without applying a phase. The default play reads recorded progress. To run a change, ask for that specific target and phase. For example, after permission for installing packages on `trial`, append `-e phase=packages -e approved_phase=packages -e approved_target=trial`. Phase options: `packages`, `harden`, `docker`, `timers`. The playbook calls the existing guarded host script, without duplicating its installation logic. Never batch the phases. Recheck status before any retry.

After packages the owner authenticates Tailscale privately. Change the inventory to the verified Tailscale IPv4 before hardening. Keep the original connection open. Complete recovery, new SSH, private-only ingress, backup and timer checks in the operator guide. Hosts with missing prerequisites must stop. Review results after each action. No live apply or remote playbook run has been verified in this release.
