# Set up an OVHcloud VPS or bring a fresh server

The owner uses the provider site privately. StackMate records only short choices on the workstation. No API, cloud login, automatic order or Oracle tooling is needed. Ask **one question or action per message** in the owner's language. Wait for the result. Skip known preferences, never infer approval.

Use the [checked release](start.md#agent-bootstrap). Run `python3 -E -s -B stackmate.py status`. For an Oracle plan use [switch instructions](oracle.md#out-of-capacity). For a new plan record `intent host=ovh budget=discuss` only if the owner agrees to discuss a paid option. For a fresh server already available, use `host=existing` and go to [Verify access](#verify-access). Finish the remaining planning questions first.

Run `python3 -E -s -B stackmate.py vps status`, then `python3 -E -s -B stackmate.py vps answer VALUE` with the listed result for the current question. Each answer saves locally. To pause, stop. To resume, check `status` and `vps status`. At PAUSED resolve the blocker first; with permission use `vps back` to revisit one local answer. This never cancels an order. Do not copy delivery mail, addresses, keys, passwords, payment information, links containing tokens or account identifiers into chat or state.

## Choose a plan

[German VPS offers](https://www.ovhcloud.com/de/vps/) checked 2026-12-21. These are advertised starting prices including German VAT. Local taxes, the selected term, options and actual stock can change. Refresh the applicable storefront and cart for this order.

| Offer | Advertised resources | From per month | Suggested starting point |
| --- | --- | ---: | --- |
| VPS-1 | 2 vCores, 4 GB RAM | €4.53 | One small trial, e.g. Hermes using a hosted model or a light n8n workflow |
| VPS-2 | 4 vCores, 8 GB RAM, 75 GB NVMe | €8.58 | Multiple services or more concurrent workflows |

Check disk size for the selected offer, especially VPS-1. Confirm room for the OS, expanded images, updates, logs and application data. No performance guarantee. A local language model is outside this trial. Model usage can cost extra.

1. **Account.** Open the official storefront for the billing country. Sign in or create an account privately. Complete verification, enable MFA and keep recovery information separately. Check orders and existing services before beginning. If an order already exists, track it; do not create a replacement. For an already delivered fresh server use the existing-server path.
2. **Plan.** Recommend one plan based on the goal. Reuse an explicit VPS-1 preference if it fits. Check the actual resources before recording `vps-1` or `vps-2`.
3. **Location.** Pick an available European data centre close to the owner that meets their data location needs. Verify the selected plan, backup options and price there. Pause on conflicting information.
4. **Image.** Choose plain Ubuntu 24.04 LTS x86_64 without a management panel. If the combination is missing or uncertain, stop before ordering. Other versions need separate validation.
5. **Key.** Select an existing dedicated public key or ask before creating one locally. In a private OpenSSH terminal, with an unused path, run `ssh-keygen -t ed25519 -f ~/.ssh/stackmate_vps`. Set a passphrase privately. Never overwrite either file. If offered, supply only `stackmate_vps.pub`. Otherwise keep it for the first login below.
6. **Extras.** Review each selected option. Remove unwanted paid panels, disks, snapshots and premium backups. Check included backup frequency, exclusions and retention. A provider copy cannot replace a tested independent restore.
7. **Cost.** Check the exact minimum term, payment schedule, one-time fees, tax, discounts, renewal amount and date, automatic renewal and cancellation deadline. Prefer a short commitment for a trial if available. Add all gross payments due over the minimum term, including extras and post-discount periods. Compare the total with checkout and distinguish the amount due today. Stop if anything is unclear. Shutting down the VM may leave billing active.
8. **Confirm.** Summarize the actual cart in one short message: plan and resources, location, OS, key method, extras, term, due today, minimum total, renewal and cancellation. Ask “Do you approve this exact paid configuration for you to order yourself?” Only an explicit yes permits `ovh_confirm=yes`. Any change or interruption before purchase requires fresh review and confirmation.
9. **Order.** Check for an existing submission first. Only the owner accepts terms and submits payment manually, once. Record `submitted` only after their report. A timeout means `unsure`: check order history or ask support. Never retry based on a missing message.
10. **Delivery.** Wait for the same order. If `pending`, leave it paused. When delivery is confirmed, revisit only delivery with `vps back` and record `ready`.

## Verify access

Use this section for both paths. For `existing`, first confirm a **fresh dedicated** server. If services or data are present, stop and offer [read-only adoption](adoption.md). Never reinstall or replace anything.

1. Open the authenticated provider console. Match the exact VPS with the delivery notice. Find its IP and intended non-root user privately (`ubuntu` is typical; verify it). Test independent access via [OVHcloud KVM](https://docs.ovhcloud.com/en/guides/bare-metal-cloud/virtual-private-servers/using-kvm-for-vps) or an equivalent trusted console. If a temporary password is issued, the owner handles the required change privately, preferably in that console. Reconnect after the forced logout. Keep recovery available.
2. In that independent console run `ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub -E sha256`. This identifies the server. With permission, compare the same algorithm and SHA256 value at the first SSH prompt from the workstation. Substitute the actual values for `USER` and `IP` privately. Cancel on missing evidence, mismatch or a changed key. Never bypass host verification.

   ```sh
   ssh -o HostKeyAlgorithms=ssh-ed25519 -o IdentitiesOnly=yes -i ~/.ssh/stackmate_vps USER@IP
   ```

3. If the key was not installed at checkout, after identity verification and separate permission the owner can append the public key using `ssh-copy-id -i ~/.ssh/stackmate_vps.pub USER@IP` from a private terminal with password access. If unavailable, pause for assisted key installation through the verified console. Never enable public password access. Keep the original working session open.
4. Test a **new** connection with the matching private key locally. Replace the filename for a previously selected key. Require the verified host key:

   ```sh
   ssh -o StrictHostKeyChecking=yes -o IdentitiesOnly=yes -o PreferredAuthentications=publickey -i ~/.ssh/stackmate_vps USER@IP
   ```

   In that session check `whoami`, `uname -m`, `cat /etc/os-release` and `sudo -v` privately, one step at a time. Require the expected user, Ubuntu 24.04 and sudo. Map `x86_64` to `amd64`; `aarch64` to `arm64` only for an existing host. Stop on any discrepancy.
5. Check `free -h` and `df -h /` against the plan. Use the lower suitable nominal 4 or 8 GB tier, capped at 4 for VPS-1. The bundle reserves 2 GiB of nominal capacity outside app limits. Check actual free headroom separately; reduce apps or stop on pressure, uncertain sizing or insufficient storage.
6. Only after these checks follow [shared operations](operations.md). Review a local `bundle` first, then obtain separate approvals for transfer, packages, Tailscale, hardening, Docker and apps. Keep public management closed. Preserve the working session until another private login and recovery work. Test [backups](backups.md) before important data.

Official references: [initial connection and delivery](https://docs.ovhcloud.com/en/guides/bare-metal-cloud/virtual-private-servers/starting-with-a-vps) · [SSH keys](https://docs.ovhcloud.com/en/guides/bare-metal-cloud/dedicated-servers/creating-ssh-keys) · [commitments](https://docs.ovhcloud.com/en/guides/account-and-service-management/managing-billing-payments-and-services/manage-commitments). Checkout, stock and live SSH remain unverified.
