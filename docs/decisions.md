# Decisions and preflight

Run `python3 -E -s -B stackmate.py preflight` locally. It checks the OS, Python, available tool names, a browser launcher hint, local space and saved state. A found executable is not proof of version, trust, connectivity or authentication. No network probe, account inspection, installation or state write. If Python is unavailable, explain that before offering a local install. Keep planning available without SSH, a browser, Node, cloud tools or Ansible. Resolve missing prerequisites only when the corresponding phase needs them. Native Windows users need a supported Linux environment for Ansible. Do not switch operating environments silently.

`policy ACTION` returns the category defined in [policy.py](../policy.py). Unknown actions are blocked. Prefer the stricter rule if a step has several effects. Always explain consequential decisions, even in simple mode. One approval covers exactly the proposed operation on the identified target. Reconfirm after changes to the target, cost or scope.

| Category | Behavior |
| --- | --- |
| `local` | Explain, summarize, inspect available tools or generate requested local artifacts. Respect storage permissions. |
| `ask` | Request scoped permission before provider reads, downloads, provider planning, uploads, installation, starting apps or enabling monitoring. |
| `explicit` | Confirm the exact change and rollback for public access, host-admin control, downtime, SSH changes, recovery, managed updates or rollback. |
| `owner-only` | The owner handles sign-in, permission grants, spending, applying cloud changes, DNS edits and deletion privately. |
| `blocked` | Stop and clarify the missing rule or evidence. |

CLI gates: add `--approve provider` to `provider` and `assist` after consent. `--temporary` additionally needs `--approve download`. Cloud previews need `--approve cloud-plan`. For `bundle`, `--hook` needs `--approve public-route` and `--app portainer` needs `--approve admin-socket`. A flag records intent for this command only. Never supply it before permission. It is not proof of identity. The CLI checks these named operations. Other actions rely on the agent's instructions, target-side checks and the owner's oversight. Never use a raw command to bypass a pause.

`switch-host` requires `--approve switch` to archive a private copy and change the local plan. Ask separately before relaxing a free-only budget with `--discuss-costs`. Neither permits spending. For [OVHcloud](ovh.md) the owner must explicitly accept the exact summary and personally place the order. Recheck order history on resume.

[Existing infrastructure](adoption.md) has three independent approvals: `inspect` for the specified Docker reads, `save` for a new local profile and `refresh` for replacing a profile's snapshot. None grants permission to change a server. Previewing an already supplied filtered snapshot needs no additional Docker access.
