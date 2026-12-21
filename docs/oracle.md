# Your first Oracle server

Use this with `python3 stackmate.py oracle status`. After signup, prefer the [optional OCI session and region checks](providers.md#oracle) for those two facts. You confirm other evidence in the console. Progress records what you reported; it cannot detect later changes in your account.

## 1. Choose the home region before you sign up

If you already have an account, sign in to the [Oracle console](https://cloud.oracle.com/) and check the tenancy's home region. Do not create a second account to change regions.

For a new account, compare nearby regions for latency, where your data will reside and whether Ampere A1 is offered. The [home region cannot be changed](https://docs.oracle.com/en-us/iaas/Content/Identity/regions/managingregions.htm). Free compute is tied to it. Even a supported region can run out of A1 capacity. If unsure, stop before signup.

Start at [Oracle Free Tier](https://www.oracle.com/cloud/free/). Confirm the region on the form. Complete identity, email, payment verification and legal steps privately. Review any temporary card authorization. Do not upgrade to a paid account. Enable MFA, store recovery information independently and wait for activation.

## 2. Check for previous attempts

In the intended account and home region, inspect Compute → Instances and work requests across relevant compartments. Include stopped instances, pending launches and retained boot volumes. If the target exists or visibility is incomplete, pause. Do not replace or duplicate it. Unrelated resources count toward usage.

## 3. Use the StackMate standard

One Ampere **VM.Standard.A1.Flex with 2 OCPUs, 12 GB RAM, Ubuntu 24.04 LTS ARM64 and a 50 GB boot volume**. StackMate chooses this configuration for you. You do not need to select hardware or enter quota numbers.

Oracle also lists AMD E2.1.Micro instances. Their memory cannot be pooled and is below this setup's requirements. Never switch automatically or create extra machines.

## Out of capacity

Record `unavailable` at `oci_shape` or `oci_launch` for an explicit capacity error. A timeout or unclear launch is `pending`: inspect the work request first. Free quota determines what can be free; it does not reserve hardware. The paused plan is saved. Check all relevant compartments for running or pending work before any retry or switch.

Offer one useful next step. Skip options already tried. Leave the fault domain automatic, then consider another availability domain **in the same home region**. After owner approval, a smaller console-only A1 with 1 OCPU, 6 GB RAM and the same 50 GB boot volume is possible. Verify at least 744 OCPU-hours, 4,464 GB-hours and 50 GB remaining for 31 days under the same eligibility rules. `oracle fit` and OpenTofu are standard-only. Never resize an existing server.

To try later, stop and resume with `oracle status`. After confirming no pending launch and getting permission, use `oracle back` one step at a time to revisit `oci_shape`. Recheck terms, usage and availability. Record `small-eligible` only for that explicitly selected, verified smaller profile. Repeat access, cost and manual launch review. Never automate retries, generate artificial load or upgrade to Pay As You Go.

If capacity is exhausted, offer waiting, [paid OVHcloud](ovh.md) or an existing VPS. After explicit approval to change the **local** plan use `python3 -E -s -B stackmate.py switch-host ovh --approve switch`. If the plan was free-only, separately obtain permission to discuss costs and append `--discuss-costs`. For a fresh server use `switch-host existing --approve switch`. The command retains a private `before-provider-*` copy beside the state, keeps shared choices, and removes Oracle checkpoints only from the active plan. No cloud changes, cleanup or billing cancellation. Continue with `status`, then `vps status`.

### Eligibility check for the assistant

Compare [Always Free terms](https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm), Limits, Quotas and Usage, and actual billing usage. A service limit is not a free allowance. Trial credits can hide charges. Stop if terms differ, any relevant usage is unknown or billing evidence is delayed.

For an account verified to have no other usage this month and no retained storage, the following calculation is already complete. Otherwise subtract existing and projected usage across all compartments and availability domains. Use the lower remaining allowance of this month and a full future month. Do not ask users to calculate these figures. If the remaining amount cannot be established, pause.

| Allowance | Documented account total | Required for 31 days |
| --- | ---: | ---: |
| A1 OCPU-hours per month | 1,500 | 1,488 |
| A1 memory GB-hours per month | 9,000 | 8,928 |
| Combined boot and block volume GB | 200 | 50 |

Assistant only: when verified remaining amounts are available, round down and run `python3 -E -s -B stackmate.py oracle fit OCPU_HOURS MEMORY_GB_HOURS STORAGE_GB`. For a verified unused account the inputs are `1500 9000 200`. Never assume these values from signup alone. The command only checks arithmetic and never advances onboarding. Stop on insufficient or inconsistent inputs.

The CLI records an eligibility decision, not a live billing check. Confirm instance limits, storage performance tier, network costs, image eligibility and actual capacity separately. Idle free instances may be reclaimed. Keep important data elsewhere. If resuming an unfinished older plan with numeric quota entries, verify that no launch is pending and use `oracle back` with permission to revisit the standard choice. Existing deployments retain their original sizing.

## 4. Prepare the launch, then stop at review

Choose one launch path. The default is the console below. If an approved subnet and trusted tools already exist, the [OpenTofu preview](automation.md) can prepare the same VM after the access check. Never launch through both paths. The cost, ownership, access and duplicate checks apply to both.

Open [Create instance](https://docs.oracle.com/en-us/iaas/Content/Compute/Tasks/launchinginstance.htm) in the correct compartment. Choose the proposed VM.Standard.A1.Flex profile, an eligible Canonical Ubuntu 24.04 LTS ARM64 platform image, and a 50 GB eligible boot volume. Avoid paid images, extra storage, higher performance and paid networking. If A1 is unavailable, try another availability domain in this home region or wait. Do not substitute A2 or upgrade.

For this temporary access path use a dedicated public subnet with an internet gateway, a route to it and one eligible public IPv4 address. Check **all** attached security lists and network security groups: allow inbound TCP 22 only from your current public IPv4 `/32`. Remove broad default SSH grants on dedicated resources before launch. Another restrictive rule does not override them. Do not alter shared networks. Keep web ports closed and check IPv6 separately. If the wizard cannot restrict access in advance, pause and prepare a dedicated network first.

Use a dedicated passphrase-protected SSH key pair on your own computer. With OpenSSH, if the destination is unused, run `ssh-keygen -t ed25519 -f ~/.ssh/stackmate_oci` locally. Never overwrite an existing key. Upload only `stackmate_oci.pub`. Keep the private file and passphrase off the server and out of chat. Confirm a recovery path through OCI console access before relying on SSH.

At final review compare eligibility, recurring and upfront estimates, including the boot volume and IP. If charges appear, estimates are missing or credits are needed, pause. Recheck for a pending launch. Only the account owner clicks **Create**, once. Record `running` only after the intended instance reaches RUNNING. A timeout is not evidence of failure. Check the work request before doing anything else.

## 5. Verify the first connection

Obtain the server's SSH host fingerprint independently from trusted [instance console history](https://docs.oracle.com/en-us/iaas/Content/Compute/Tasks/displayingconsole.htm) if printed during boot, or through an authenticated serial console. Compare the same algorithm and SHA256 fingerprint with the first SSH prompt. This is the server's identity, distinct from your uploaded user key. Never share full console logs. If evidence is absent or mismatched, cancel before accepting. Never disable host checking.

From your computer, replace `PUBLIC_IP` with the instance address:

```sh
ssh -o IdentitiesOnly=yes -o PasswordAuthentication=no -o KbdInteractiveAuthentication=no -i ~/.ssh/stackmate_oci ubuntu@PUBLIC_IP 'whoami; uname -m; cat /etc/os-release'
```

Expect `ubuntu`, `aarch64` and Ubuntu 24.04. On failure check boot progress, source IP, network rules and key selection. Do not open SSH to everyone. [Oracle Linux instance connection guide](https://docs.oracle.com/en-us/iaas/Content/Compute/Tasks/connect-to-linux-instance.htm).

**Handoff:** SSH is still reachable from the allowed IP. Keep that rule narrow until private access and independent recovery have both been tested. If abandoning the trial, review the exact resources with the owner. Stopping an instance can leave storage allocated. Termination and deleting retained volumes may permanently destroy data; obtain explicit consent and verify backups first. Review remaining resources and billing afterward.
