# Start or resume

Already running a server? Say “Help me review my existing services without changing anything.” Follow [read-only adoption](adoption.md) and skip provisioning.

Copy the [README prompt](../README.md) into Claude Code, OpenCode or Codex from any folder. One assistant at a time. The optional [Playwright MCP examples](../integrations/README.md) are for public help pages only. You handle sign-in and confirmations privately.

## Agent bootstrap

Keep the user's current project untouched. Never clone into it. Use Python 3.9+ from the user's existing installation. If unavailable, explain the prerequisite and ask before installing anything.

**Provider selection, capacity recovery and VPS setup require `v0.5.0-beta.1` or later.** For these requests apply this minimum before selecting a release in steps 1–4. Compare versions numerically (stable follows betas of the same version). A specific requested tag must match exactly. For a fresh install filter out older releases before applying the stable preference. If no qualifying assets exist, pause and explain that the feature is unavailable. Never run `main` as a fallback. For an older verified pin, offer the [approved update procedure](updates.md) before resuming; if no compatible update is offered, stop. Never silently change channels. Check the selected folder's `VERSION`, `docs/ovh.md` and `stackmate.py vps --help` before continuing, including in an explicitly reviewed checkout.

1. For a managed install with `~/.stackmate/release.json`, use the pinned version. If `~/.stackmate/bootstrap.py` exists, review it before reuse. Run `python3 -I -B ~/.stackmate/bootstrap.py` to check the pinned archive and existing files offline. Stop on mismatches. No automatic upgrade. If only legacy `state.json` exists, ask whether to keep using the original folder or adopt a checked release. Never overwrite progress. If the resume check succeeds, skip directly to step 4.
2. For a fresh install or an approved legacy adoption, read `https://api.github.com/repos/Greqory/StackMate/releases` over HTTPS. Ignore drafts. Prefer the newest published stable release, falling back to the newest published beta if no stable exists. Use only a release containing **both** `bootstrap.py` and `StackMate-TAG.zip` with GitHub SHA-256 digests. If there is no suitable release or the API is unavailable, pause. Tell the user when using a beta.
3. Fetch only the selected `bootstrap.py` release asset into a new temporary file. Verify its SHA-256 against GitHub's asset `digest` and review the code before executing it. Do not pipe downloads to a shell. Save it exclusively at `~/.stackmate/bootstrap.py` (private directory, no replacement). Run `python3 -I -B ~/.stackmate/bootstrap.py --release TAG` with the selected literal version tag. The helper independently checks the release and ZIP digest, then prints the local folder. Never bypass a failed check. Digests detect transfer and local changes; they do not establish publisher trust.
4. Use that folder as the working directory for StackMate commands, without switching the user's project. Run `python3 -E -s -B stackmate.py status`. If an agent cannot access the folder, offer the online guides. Do not change file permissions to work around an agent sandbox.

## Local commands

After initial setup planning works offline. [Provider checks](providers.md) are optional and use the official Cloudflare and Oracle CLIs after consent. `python3 stackmate.py` runs the English questionnaire directly. Enter a choice or press Enter to pause. One local plan per OS user is stored at `~/.stackmate/state.json`. Switch assistants on that machine to resume.

| Command after `python3 stackmate.py` | Result |
| --- | --- |
| `status` | Next onboarding question or plan |
| `preflight` | Local capabilities without network requests |
| `intent goal=hermes mode=learn budget=free` | Save several stated choices, skipping answered questions |
| `discover documents photos food` | Browse app ideas without installing anything |
| `summary --mode advanced` | Technical summary for this turn |
| `policy public-route` | Show which approval is required |
| `answer hermes` | Example: choose the assistant as your first goal |
| `back` | Revisit the last local answer |
| `oracle status` | Begin or resume the [Oracle walkthrough](oracle.md) |
| `oracle answer VALUE` | Record a verified answer for the selected A1 |
| `switch-host ovh --approve switch` | After consent, [archive the old plan and change hosts](oracle.md#out-of-capacity) |
| `vps status` / `vps answer VALUE` / `vps back` | [Paid OVHcloud or fresh existing server](ovh.md); manual orders only |
| `oracle back` | Revisit the last Oracle answer; cloud resources are unchanged |
| `assist cloudflare --approve provider` | After consent, check one existing domain; optional `--record-zone` saves the status |
| `assist oracle --selected-region REGION --approve provider` | After consent, compare selected and home regions |
| `bundle ~/stackmate-trial --app hermes --app kuma` | Create a new local directory after confirmed SSH login |

Use a new directory outside the repository. Omit apps for a base host. Other choices: `n8n`, `homepage`, `beszel`, `portainer`. Portainer has administrator-level host access and requires `--approve admin-socket`. Only an explicitly approved public n8n plan with an active zone supports `--hook hooks.example.org/inbox --approve public-route` for a single POST route. No cloud changes happen during generation. See [decision rules](decisions.md) and [optional automation](automation.md).

Review [operations](operations.md) before transfer. On the authorized host, `python3 ops.py status` reads recorded milestones. Recheck actual state after interruptions. Stop before real data until independent recovery works.

[Domain and email](domain-mail.md) · [Backups](backups.md) · [Checks](checks.md) · [Live verification](validation.md)
