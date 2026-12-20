# Your first Oracle server

Use this with `python3 stackmate.py oracle status`. After signup, prefer the [optional OCI session and region checks](providers.md#oracle) for those two facts. You confirm other evidence in the console. Progress records what you reported; it cannot detect later changes in your account.

## 1. Choose the home region before you sign up

If you already have an account, sign in to the [Oracle console](https://cloud.oracle.com/) and check the tenancy's home region. Do not create a second account to change regions.

For a new account, compare nearby regions for latency, where your data will reside and whether Ampere A1 is offered. The [home region cannot be changed](https://docs.oracle.com/en-us/iaas/Content/Identity/regions/managingregions.htm). Free compute is tied to it. Even a supported region can run out of A1 capacity. If unsure, stop before signup.

Start at [Oracle Free Tier](https://www.oracle.com/cloud/free/). Confirm the region on the form. Complete identity, email, payment verification and legal steps privately. Review any temporary card authorization. Do not upgrade to a paid account. Enable MFA, store recovery information independently and wait for activation.

## 2. Check for previous attempts

In the intended account and home region, inspect Compute → Instances and work requests across relevant compartments. Include stopped instances, pending launches and retained boot volumes. If the target exists or visibility is incomplete, pause. Do not replace or duplicate it. Unrelated resources count toward usage.

## 3. Estimate what fits

Compare [Always Free terms](https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm), Limits, Quotas and Usage, and actual billing usage. A service limit is not a free allowance. Trial credits can hide charges. Stop if terms differ, any relevant usage is unknown or billing evidence is delayed.

For each line below subtract other usage, then round remaining amounts down. Use the lower headroom of this month (already consumed plus projected usage) and a full future month. Include all compartments and availability domains. Do not include the proposed server yet.

| Input | Documented ceiling used by this version | Dedicated account with no other usage |
| --- | ---: | ---: |
| A1 OCPU-hours per month | 1,500 | 1,500 |
| A1 memory GB-hours per month | 9,000 | 9,000 |
| Combined boot and block volume GB | 200 | 200 |

The calculator reserves 744 hours (31 days). The larger profile needs 1,488 OCPU-hours and 8,928 GB-hours; the smaller needs 744 and 4,464. Both require a 50 GB boot volume. No fit means pause. This checks arithmetic only. Confirm instance limits, storage performance tier, network costs, image eligibility and actual capacity separately. Idle free instances may be reclaimed. Keep important data elsewhere.

## 4. Prepare the launch, then stop at review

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
