# StackMate

Set up your first private server or review the services you already run.

**Pick the prompt that fits and paste it into Claude Code, OpenCode or Codex.** Start from any folder, in your own language. No Git required.

## 1. I want to set up my first server

Want a morning briefing from Hermes or a first automation in n8n? Choose where to run it:

- [Oracle Cloud Always Free](docs/oracle.md): free within verified limits. Hardware may be unavailable.
- [OVHcloud VPS-1 or VPS-2](docs/ovh.md): a paid budget VPS. Review the full cost before you place the order yourself.
- [Your own VPS or server](docs/ovh.md#verify-access): use a fresh, dedicated Ubuntu 24.04 host. For a server already running services, use section 2.

```text
I'd like to set up a private server. Please read AGENTS.md at
https://github.com/Greqory/StackMate and start or resume onboarding.

Check that the selected release supports my provider before we continue.
Ask what I'd like to do first. If I'm unsure, show me two useful examples.
Use my language, keep it brief and ask one question at a time.
Recommend sensible defaults and explain any costs or risks before I decide.
Ask before installing software, accessing accounts or changing anything on a server.
```

No domain needed. Say **“Continue”** to pick up where you left off. [How onboarding works](docs/onboarding.md) · [Try your first app](docs/clients.md)

**Oracle says “Out of capacity”?** Say “Keep my plan and walk me through OVHcloud VPS-1.” This needs `v0.5.0-beta.1` or a newer compatible release. If unavailable, pause. [Check an older installation](docs/updates.md) before switching. Your Oracle resources stay untouched.

<a id="2-i-already-run-a-docker-server"></a>

## 2. I already run a server

Keep your setup as it is. Pick a service you care about, like a web server or a Cloudflare Tunnel. Your assistant will help you check whether it’s running and explain what still needs attention.

```text
I already run a server. Please read AGENTS.md at
https://github.com/Greqory/StackMate and follow Existing Infrastructure Adoption.

Use my language and ask one question at a time. Let me choose the server
and services to review. Get my approval before connecting.
Keep it read-only. Don't install, restart or reconfigure anything on the server.

Tell me what you verified, what's still unknown and what I should check first.
Ask before saving a private inventory on my computer.
```

**Linux services:** Check a named systemd service with your assistant. **Docker:** You can also save a private inventory and compare snapshots offline. [How the review works](docs/adoption.md)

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

> **Beta:** Local tools use Python 3.9+ and store progress under `~/.stackmate/`. Live Oracle and OVHcloud setup and remote Docker adoption still need field testing. Start with test data or a read-only preview. Never paste secrets into chat.

[Onboarding](docs/onboarding.md) · [Setup](docs/start.md) · [Automation](docs/automation.md) · [Apps](docs/services.md) · [Checks](docs/checks.md) · [Backlog](BACKLOG.md) · [MIT](LICENSE)
