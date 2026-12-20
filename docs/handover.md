# Your personal server overview

For an [existing Docker inventory](adoption.md), use `python3 -E -s -B stackmate.py handover --adopted ALIAS --lang de --mode advanced` on the workstation. It prints a dated local summary. It does not assume StackMate's service URLs, Tailscale, test markers or scheduled backups are present.

Ask for **“My server”**, **“Übergabe”** or **“Give me the technical handover”**. The assistant should lead with the most important next action in your language. A handover is useful even when a second device or an optional exercise is still open.

- **Before deployment:** `python3 -E -s -B stackmate.py handover BUNDLE_DIRECTORY --lang de` verifies the generated files and prints a local preview. It does not connect to a server or write a report. Use the StackMate version that generated the bundle.
- **On the selected server:** after permission, from `/opt/stackmate` run `python3 -B ops.py report --lang de`. It refreshes the generated `HANDOVER.md` with private permissions. Save personal notes separately. Copy the report to the owner's computer only with permission.
- **With runtime information:** add `--live` after approval. This queries only Docker's local list of running StackMate services and three systemd timers. Unavailable data stays unverified. It does not send heartbeat traffic or contact any cloud account. An active timer is not proof of backup success. A running process is not proof of a delivered message.

The report uses the preferences saved at bundle generation. Use `--mode simple`, `--mode learn` or `--mode advanced` for a different depth. `--lang en` and `--lang de` are supported; for other languages the assistant translates the summary. The advanced view includes pinned image digests, memory limits and maintenance commands. For private addresses, use the approved device connection or SSH forwarding described in OPERATIONS.md. Never publish the report or credentials.

The most recent backup marker shows local evidence only. A full recovery confirmation comes from the owner. Verify retention, data accessibility, recovery access and actual provider bills separately. A free-only preference is a budget decision, never a billing statement. Recreate the report after updates, recovery or configuration changes. [StackMate updates](updates.md) affect the workstation alone; existing server bundles remain unchanged.
