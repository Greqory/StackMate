# StackMate

Plan your first private server with a coding assistant. Start with a personal AI assistant, a workflow automation tool, or just the server. You can skip domains and email entirely.

**Experimental · local onboarding and guided Oracle setup.** Planning requires no account or payment. For setup, you operate the Oracle console. StackMate records your answers locally. It does not query Oracle, create servers, change DNS, install applications or run backups.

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

## Guides

- [What services do I need?](docs/services.md)
- [Domain, Cloudflare and custom email](docs/domain-mail.md)
- [Choosing backup storage](docs/backups.md)

## Roadmap

Next: private access, Docker Compose, monitoring, tested recovery and isolated app deployments. Public endpoints are optional. No provider integration is stable yet. Release requires security review and end-to-end tests with all three assistants.

Run local tests with `python3 -m unittest discover -s tests`. Use synthetic examples only. [MIT license](LICENSE).
