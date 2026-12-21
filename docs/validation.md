# Release checks

Local tests use generated data. Run from the repository root. No account or Docker daemon is needed for schema validation. Install a current Compose plugin and Restic to run all tests. Inspect skips.

```sh
python3 -m unittest discover -s tests -v
shellcheck server/host.sh
systemd-analyze --recursive-errors=no verify server/stackmate@.service server/stackmate@*.timer
```

Optional network check: `python3 check_images.py` checks Docker Hub release tags against pinned indexes and requires Linux AMD64 and ARM64 manifests. Pin changes need review. A manifest is not evidence that the container starts.

Optional automation checks: use an isolated copy of `automation/oracle` including the lock file. Run `tofu init -backend=false -lockfile=readonly` (downloads the pinned provider), `tofu validate` and `tofu test` with the mock provider. No credentials required. From the repository root run `ansible-playbook -i automation/example.ini automation/host.yml --syntax-check`. Never run a real play against the example address.

## During rollout and before stable release

The public beta has not passed these live checks. Perform relevant ones during each actual setup, before relying on the service. Never require a second account or a desktop just to start planning.

Record the release commit, platform versions, observed result and unresolved issues for each run. Use disposable fixtures only. Never attach logs with account identifiers or secrets.

- [ ] Check the GitHub prompt on fresh and pinned copies. Require a compatible published release for VPS setup; verify a capacity switch preserves the old local plan.
- [ ] With owner approval only, validate the [OVHcloud walkthrough](ovh.md) against the live cart, terms, available locations, image and SSH key options. Check interrupted orders without resubmitting. Verify delivery, console fingerprint, recovery and key-only access on Ubuntu 24.04 x86_64.
- [ ] On a fresh AMD64 host verify actual RAM and disk under load, Tailscale reconnect, SSH hardening, firewall, Docker packages, selected app functionality and restore. Repeat on a fresh existing host. No provider order in CI.

- [ ] With Claude Code, OpenCode and Codex separately: start in the owner's language, verify one question per turn, pause, switch clients and resume. Test optional isolated browser guidance without entering private fields.
- [ ] On a real eligible account verify home region and quotas, no trial-credit dependence, no duplicate resources, final billing estimate and actual billing after testing. Test the no-capacity and unclear-cost stops with fixtures only.
- [ ] Use a disposable ARM64 Ubuntu host. Confirm independent recovery, key-only SSH before and after reload, restricted Tailscale policy and new login after removing the temporary OCI rule. Verify again after reboot.
- [ ] Check actual disk and memory under load on the standard 2 OCPU / 12 GB A1. Confirm private-only ports, metadata isolation, application setup and persistence. Confirm the configured backup covers all stateful paths.
- [ ] Run [client tests](clients.md): check the private sign-in prompt and real Hermes replies separately on Mobile and Desktop, receive a push test, then verify the n8n sample after editing and reopening it. Verify Serve rollback and confirm unrelated routes are unchanged.
- [ ] Exercise one authenticated webhook using a dedicated test domain, verify rejection of wrong methods, paths and absent authentication. Confirm existing mail and web services are unaffected. Disable the test route.
- [ ] Test the chosen external repository with a synthetic record. Simulate unavailable storage, verify restart behavior, integrity checks and restoration onto an isolated fresh machine. Confirm alerts for downtime, a missed backup and recovery.
- [ ] Rehearse a single-service upgrade and rollback, including a schema migration. Review privileged components, owner consent, dependencies, privacy, licensing and repository history before publication.

Treat unmet checks as open. A generated report or user selection cannot mark the release stable.
