# StackMate

Set up your first private server or get a clearer picture of the Docker services you already run.

**Pick the prompt that fits and paste it into Claude Code, OpenCode or Codex.** Start from any folder, in your own language. No Git required.

## 1. I want to set up my first server

Want a morning briefing from Hermes or a first automation in n8n? StackMate helps you check whether Oracle Cloud's Always Free option fits and guides you through a private setup.

```text
I'd like to set up a private server. Please read AGENTS.md at
https://github.com/Greqory/StackMate and start or resume onboarding.

Ask what I'd like to do first. If I'm unsure, show me two useful examples.
Use my language, keep it brief and ask one question at a time.
Recommend sensible defaults and explain any costs or risks before I decide.
Ask before installing software, accessing accounts or changing anything on a server.
```

No domain needed. Say **“Continue”** to pick up where you left off. [How onboarding works](docs/onboarding.md) · [Try your first app](docs/clients.md)

## 2. I already run a Docker server

Keep your existing setup. Choose a few containers, such as Portainer, Traefik or Cloudflare Tunnel. StackMate summarizes their status and restart settings, flags open questions and can compare two snapshots later.

```text
I already run a Docker server. Please read AGENTS.md at
https://github.com/Greqory/StackMate and follow Existing Infrastructure Adoption.

Use my language and ask one question at a time. Let me choose the server
and the exact containers to review. Get my approval before connecting.
Keep it read-only. Don't install, restart or reconfigure anything on the server.

Tell me what you verified, what's still unknown and what I should check first.
Ask before saving a private inventory on my computer.
```

The first review needs Python 3.9+ and authorized access to the server's standard Linux Docker socket. Later checks use the saved snapshot offline. [What gets recorded](docs/adoption.md) · [Review a snapshot](docs/checks.md)

## What to ask next

| Say | Get |
| --- | --- |
| **Show me ideas** | Two or three examples for everyday life, from searchable receipts to a photo library |
| **Keep it simple** / **Teach me** / **Advanced** | Choose how much explanation and technical detail you want |
| **Show me my first task** | [Try one practical exercise](docs/first-steps.md) with the apps you selected |
| **Update StackMate** | [Preview a local update](docs/updates.md) before deciding; keep an offline way back |
| **My server** / **Übergabe** | [Personal overview](docs/handover.md) with access, results, backup evidence and next steps |
| **Maintenance** / **Wartung** | Review your selected setup and see what needs attention first |
| **Security check** | A read-only summary of confirmed settings and open checks |

> **Beta:** Local tools use Python 3.9+ and store progress under `~/.stackmate/`. Live Oracle deployment and remote Docker adoption still need field testing. Start with test data or a read-only preview. Never paste secrets into chat.

[Onboarding](docs/onboarding.md) · [Setup](docs/start.md) · [Automation](docs/automation.md) · [Apps](docs/services.md) · [Checks](docs/checks.md) · [Backlog](BACKLOG.md) · [MIT](LICENSE)
