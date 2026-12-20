# Start or resume

Open this folder with Claude Code, OpenCode or Codex. Say “Start StackMate”. The assistants share [AGENTS.md](../AGENTS.md); Claude Code imports it. Use one assistant at a time. The optional [Playwright MCP examples](../integrations/README.md) are for public help pages only. You handle sign-in and confirmations privately.

Planning is offline. `python3 stackmate.py` runs the English questionnaire directly. Enter a choice or press Enter to pause. One local plan per OS user is stored at `~/.stackmate/state.json`. Switch assistants on that machine to resume.

| Command after `python3 stackmate.py` | Result |
| --- | --- |
| `status` | Next onboarding question or plan |
| `answer hermes` | Example: choose the assistant as your first goal |
| `back` | Revisit the last local answer |
| `oracle status` | Begin or resume the [Oracle walkthrough](oracle.md) |
| `oracle answer VALUE` | Record an owner-confirmed choice or allowance |
| `oracle back` | Revisit the last Oracle answer; cloud resources are unchanged |
| `bundle ~/stackmate-trial --app hermes --app kuma` | Create a new local directory after confirmed SSH login |

Use a new directory outside the repository. Omit apps for a base host. Other choices: `n8n`, `homepage`, `beszel`, `portainer`. Portainer has administrator-level host access. Only an explicitly approved public n8n plan with an active zone supports `--hook hooks.example.org/inbox` for a single POST route. No cloud changes happen during generation.

Review [operations](operations.md) before transfer. On the authorized host, `python3 ops.py status` reads recorded milestones. Recheck actual state after interruptions. Stop before real data until independent recovery works.

[Domain and email](domain-mail.md) · [Backups](backups.md) · [Checks](checks.md) · [Live verification](validation.md)
