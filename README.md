# StackMate

Plan your first private server with a coding assistant. Start with a personal AI assistant, a workflow automation tool, or just the server. You can skip domains and email entirely.

**Experimental · dedicated test servers only.** Planning and generating files are local. You operate the Oracle console. Separate scripts in the generated bundle can change a real server, run containers and stop them temporarily for backups. Read the operator guide before using them. No live deployment is certified yet.

## Start or resume

Open this folder in Claude Code, OpenCode or Codex with Python 3.9+ available. Send this prompt in your language:

> Read AGENTS.md and start or resume StackMate onboarding. Ask one question at a time. Explain decisions in my language and keep progress updates short.

All three use [the same instructions](AGENTS.md); Claude Code imports them via CLAUDE.md. If project instructions are disabled, explicitly ask the assistant to read the file. No MCP configuration is needed for planning.

For an English terminal session, run `python3 stackmate.py`. Enter one of the displayed words. Press Enter to pause. Run again to continue.

| Command | Action |
| --- | --- |
| `python3 stackmate.py status` | Show choices and next question, or the final plan |
| `python3 stackmate.py answer hermes` | Select Hermes when asked for the initial goal |
| `python3 stackmate.py back` | Undo one answer |

One plan per local user in `~/.stackmate/state.json`. Only predefined choices and numeric allowances are saved. Use one session at a time. Switching assistants works on the same machine under the same user.

## Ready for Oracle?

After selecting Oracle and finishing onboarding, open the [walkthrough](docs/oracle.md). Run `python3 stackmate.py oracle status` to start or resume. Record one answer with `python3 stackmate.py oracle answer VALUE`. For example, `reviewed` confirms the region decision before new signup. `python3 stackmate.py oracle back` removes the last Oracle answer locally. It cannot reverse a registration or remove a server.

The calculator proposes a conservative A1 profile from remaining allowances. A paused check needs review. Existing servers are left untouched. Setup ends at owner-confirmed SSH login.

## Prepare a private deployment

After owner-confirmed SSH verification, choose an unused local output directory. Example:

```sh
python3 stackmate.py bundle ~/stackmate-trial --app hermes --app kuma
```

Omit apps for a base host. Add `--app` for each selected service: `hermes`, `n8n`, `homepage`, `kuma`, `beszel` or `portainer`. Portainer can administer the entire host. The default exposes no public web service. The optional `--hook hooks.example.org/inbox` requires n8n and an existing active Cloudflare zone selected for public use. It prepares a route for one POST endpoint. It never creates DNS records.

Review the [operator guide](docs/operations.md) before transfer. A local preview with a recent Docker Compose plugin is `docker compose -f ~/stackmate-trial/compose.json config --no-env-resolution --quiet`. On the dedicated target use `python3 ops.py status` to resume. Do not run target scripts on your workstation.

## Guides

- [What services do I need?](docs/services.md)
- [Domain, Cloudflare and custom email](docs/domain-mail.md)
- [Choosing backup storage](docs/backups.md)
- [Optional Playwright MCP examples](integrations/README.md)
- [Test and release checklist](docs/validation.md)

## Roadmap

The target bundle covers SSH hardening, Tailscale, Docker, optional services, a scoped webhook, monitoring, recovery drills and handover. No provider integration is stable yet. Release requires security review and end-to-end tests with all three assistants.

Run local tests with `python3 -m unittest discover -s tests`. Use synthetic examples only. [MIT license](LICENSE).
