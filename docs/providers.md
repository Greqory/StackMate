# Optional provider checks

The offline questionnaire needs no account. When an account is relevant, offer one choice: “I can check the connection using the provider's official tool, or you can confirm it in your dashboard. Which do you prefer?” Skip Cloudflare for private-only setups without a Cloudflare requirement.

Use a trusted personal workstation. The owner confirms which account is intended and handles the provider's browser prompt privately. Never send login URLs, codes, terminal output, account details or keys to the agent. Never replace an existing named profile. If a profile is missing, ambiguous or unrelated, pause. The dashboard path remains available. No provider check records answers or authorizes a purchase, DNS change or deployment.

## Cloudflare

Use [Cloudflare CLI `cf`](https://developers.cloudflare.com/cf/get-started/) for platform operations. Wrangler has a separate login and remains useful for Workers. `cloudflared` runs a tunnel on a server; it does not replace the account CLI.

1. Confirm the official `cf` npm package, version 1.2.0, Node.js 22.19+ and the intended account. If needed, with permission use `npx --yes cf@1.2.0` instead of `cf` and add `--temporary` to the StackMate check. This can download and cache software. It does not make an OAuth profile temporary.
2. If the owner wants a dedicated profile, they run `cf auth create stackmate --no-device --scopes account:read user:read` in a private terminal outside other projects, without account environment overrides. This uses a localhost callback. Do not grant write permissions. Check local credential storage and prefer the OS keychain. If the tab closes, cancel the pending CLI process and wait for it to exit before retrying; a second listener can conflict. Never force login or remove another profile.
3. Run `python3 -E -s -B stackmate.py provider cloudflare` from StackMate. Only `authenticated: true` from `cf auth whoami --profile stackmate --json` counts. Exit 0 alone also occurs after logout. A positive result confirms profile status only. Have the owner confirm the intended zone in the dashboard. Do not assume DNS, mail or tunnel access, or request wider permissions automatically. Use `cf auth delete --help` privately if the owner wants to remove the dedicated profile; review revocation in Cloudflare separately. Never log out an unrelated default profile.

Evaluation: the standard `cf auth login --no-device` flow with those two read scopes, JSON status and logout were exercised in an isolated temporary profile. Named profile creation was argument-checked only. Zone selection, MX listing and tunnel listing produced GET request descriptions in `--dry-run` using synthetic inputs. These dry runs do not verify account permissions. No live resource edits were tested.

### What about the Cloudflare agent setup prompt?

The [official prompt](https://developers.cloudflare.com/agent-setup/prompt.md) targets ongoing Cloudflare development. Claude Code installs a plugin; Codex and OpenCode instructions include global skills and an authenticated remote API MCP server. The optional CLI step also changes user-wide agent instructions. These affect other projects. Never execute a fetched setup prompt as part of onboarding.

If the owner already uses the [Cloudflare API MCP](https://github.com/cloudflare/mcp), it can help explain available API operations when developing integrations. Its OAuth consent is separate from `cf`. Ask before contacting it, use only public schema guidance for this workflow, and never treat MCP availability as evidence of an authenticated CLI profile. Do not add it to the default setup, request broader scopes, or substitute MCP writes for owner actions. Playwright remains optional for public pages.

## Oracle

Use [OCI CLI session authentication](https://docs.oracle.com/en-us/iaas/Content/API/SDKDocs/clitoken.htm). Tested CLI version: 3.99.0. With permission, `uvx --from oci-cli==3.99.0 oci` can replace `oci`; use `--temporary` for the corresponding check. Only the CLI package is temporary. The provider manages session files separately from StackMate.

1. After signup, the owner chooses their subscribed region and runs `oci session authenticate --region REGION --profile-name STACKMATE --session-expiration-in-minutes 15` privately. Use a dedicated profile. Never overwrite another profile. The session inherits the owner's Oracle permissions; StackMate uses only the checks below. Keep it short-lived.
2. Run `python3 -E -s -B stackmate.py provider oracle` for remote session validation. If the owner agrees to a region lookup, add `--home-region`. This also calls `oci iam region-subscription list` and returns only a single ready home-region name. The region lookup has fixture coverage only. Verify the selected console region matches, then continue with [Oracle setup](oracle.md).
3. Stop on expiry, inconsistent results or missing evidence. Authentication never confirms MFA recovery, available capacity, existing instances, free quotas or actual costs. The owner reviews these in the dashboard and performs the final launch.

## Scope and failure handling

Checks require a trusted executable on PATH or an explicitly approved pinned package runner. StackMate runs from a temporary working directory without inherited provider environment overrides. It discards raw output and returns a short result (exit 0 confirmed, 2 unverified). It never runs login, logout, refresh, or cloud mutations itself. Provider tools may maintain their own local caches. For different CLI versions or unsupported environments, use the owner walkthrough. Public-page browser guidance is optional and never needs an authenticated tab.
