# Use StackMate with an existing server

Tell your assistant:

```text
I already have a server. Help me document it in StackMate.
Ask which services to include. Show me a read-only preview first.
Do not install, restart, expose or reconfigure anything.
```

Start with the service you want to understand. Confirm the intended server and how that service runs. A single server can use both systemd and Docker. Review each service through its own manager. If the manager or name is unknown, ask the owner and pause. Do not search the host or install anything.

## Linux services managed by systemd

This is a guided check. It needs no Docker, Python or StackMate installation on the server. Ask for approval before connecting to the owner-selected host and reading the status of the exact named service. Use an existing trusted connection without elevation, or let the owner run the commands privately. For example, if the owner explicitly selects `nginx.service`:

```sh
systemctl is-active nginx.service
systemctl is-enabled nginx.service
```

Only use a confirmed literal `.service` name. No patterns, listing, logs or configuration dumps. Explain the current state and startup setting separately. A running service can be disabled at boot; a static unit may start through another unit. Neither result proves the application works. Report missing access or ambiguous results as unknown. Never start, restart or enable anything. Summarize in chat; these results are not stored in the Docker inventory.

## Docker inventory

The optional collector requires the standard Linux Docker socket and Python 3.9+. It leaves existing onboarding answers and cloud settings untouched. Rootless sockets, Podman, Kubernetes and live provider configuration are outside this version.

## What the assistant asks

1. Which single existing Docker host should we use? Use an owner-identified, already trusted connection. If the target is ambiguous, stop. No automatic discovery or new access grants.
2. Which exact containers are in scope? Ask the owner to select the entries in their own Portainer or Docker UI. A role such as `traefik` is the owner's label, not proof of the image or its publisher. Only one container per role in each profile. Skip unknown names. Never request a full configuration, environment, access token, private key, logs or raw Docker output.
3. Explain the limited Docker read and ask for permission for that host and those names. The collector uses the local Docker socket, which is a privileged interface even for read commands. Use an existing authorized account only. Never add someone to the Docker group, elevate privileges or expose the socket. If unavailable, stop or ask the owner to run the reviewed collector privately.
4. Present the preview in the owner's language. State the most important open question. Ask separately before saving the reduced inventory under a neutral alias. No real account, host, domain or container name should be used as an alias. Reuse an explicit profile name for later requests; never choose between multiple installations silently.

## Preview and save

Run from a reviewed workstation release, using `python3 -E -s -B stackmate.py` before each subcommand. Example container names below are fictional. When the workstation itself is the approved Docker host:

```sh
python3 -E -s -B stackmate.py adopt preview --lang de --approve inspect \
  --container portainer=example-admin --container traefik=example-router \
  --container cloudflared=example-tunnel --fact provider=oracle --fact dns=cloudflare
```

For a **remote server**, use the standalone [collector](../server/inventory.py) from your trusted release. Review it first. From a private terminal, use an existing SSH alias with a previously verified host key and replace the example names yourself. The script runs via stdin; it creates no permanent remote files. Normal operating system and SSH audit records may still exist. Container names can be visible in process arguments. Use only literal names matching letters, digits, dots, hyphens or underscores, beginning with a letter or digit. Never build a remote shell command from unvalidated free text.

```sh
ssh -T -o StrictHostKeyChecking=yes -o BatchMode=yes my-approved-host \
  'python3 -I -B - --approve inspect --container portainer=example-admin --container traefik=example-router --container cloudflared=example-tunnel' \
  < server/inventory.py | python3 -E -s -B stackmate.py adopt preview --stdin --lang de
```

Alternatively the owner may supply just the collector's filtered JSON on stdin. It contains a capture timestamp and service roles with state, health status, port binding category, host network flag, restart policy and image reference pinning. StackMate does not retain real names, IPs, exact ports, image names, environment variables, credentials, volume paths or logs. Imported JSON is an owner-supplied snapshot, not authenticated evidence of the source machine. No reading arbitrary files or searching for installations.

After approval, replace `adopt preview` with `adopt save lab --approve save`. A new Docker read requires fresh consent; an owner-provided filtered snapshot can be reused with `--stdin`. Optional owner statements: `--fact provider=oracle|home|other`, `--fact access=tailscale|other-private|public`, `--fact dns=cloudflare|other`, `--fact backup=external|local|none`, `--fact restore=tested|untested`. Pick one literal value per supplied field. Omit unknowns. These claims remain separate from Docker evidence. Never assume a Cloudflare Tunnel container proves DNS or access policies are correct.

Supported roles: `portainer`, `traefik`, `cloudflared`, `n8n`, `hermes`, `homepage`, `kuma`, `beszel`, `beszelagent`, `tailscale`, `postgres`, `redis`, `vaultwarden`, `paperless`, `nextcloud`, `immich`, `caddy`, `nginx`, `grafana`, `jellyfin`.

## Use the saved profile

```sh
python3 -E -s -B stackmate.py adopt list
python3 -E -s -B stackmate.py maintenance --adopted lab
python3 -E -s -B stackmate.py security-check --adopted lab
python3 -E -s -B stackmate.py handover --adopted lab --lang de --mode advanced
```

The profile is saved privately at `~/.stackmate/adopted/lab.json`. These checks work offline. Maintenance flags stopped services, unhealthy or missing health checks, restart policies and unpinned references. Configuration review reports declared Docker binding categories, not public reachability. No published Docker ports does not rule out exposure through a reverse proxy or tunnel. A running container is not proof of correct operation. A review item can reflect a deliberate architectural choice. Exit codes follow the [check guide](checks.md).

For a fresh observation use the same approved host and roles with `adopt refresh lab --approve refresh` in place of `adopt preview`. Reconfirm any owner statements; omitted facts expire. The previous snapshot is retained for comparison. A failed, stale, incomplete or differently scoped refresh cannot replace it. Keep only one session active. After 24 hours observations are marked stale. Use a new alias if the selection changes. StackMate never transfers this inventory to GitHub or uses it to authorize deployment, repair, migration or app updates. Keep local reports private.
