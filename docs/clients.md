# First app tests

Use this on a fresh test deployment after the operator guide's private SSH, recovery, `prepare`, application setup and `start` steps. Run target commands only with permission from root-owned `/opt/stackmate`. The owner uses a private terminal for sign-in. Keep account data, private URLs, raw command output and screenshots out of chat. Record only outcomes. These paths still need real device testing.

## Hermes Mobile and Desktop

**Start with one device.** Use the official [iPhone/iPad](https://apps.apple.com/us/app/hermes-agent-by-nous-research/id6807440627), [Android](https://play.google.com/store/apps/details?id=ai.nousresearch.hermes.mobile) or [Desktop](https://hermesagent.com/desktop#downloads) client from Nous Research. A self-hosted connection needs no Hermes Cloud subscription. Model usage may cost money. Each person needs their own agent: signing into this gateway grants control of that owner's tools and chats.

### 1. Prepare a private endpoint

Select `intent goal=hermes channel=app` on the workstation before generating `bundle NEW_DIRECTORY --app hermes`. The app adds only `127.0.0.1:9120:9120`. No host port is added for Telegram or terminal preferences. Don't edit an existing deployment in place. After `ops.py prepare`, complete `docker compose -f compose.json run --rm --no-deps hermes setup` privately, then `python3 ops.py start`. Confirm the model choice and billing after any Nous account change.

Check that both devices have Tailscale connected. Restrict access to intended devices and users, enable MagicDNS and HTTPS certificates, and review device expiry. Certificate issuance records the machine's DNS name in public transparency logs. Choose a non-personal machine name. Keep Funnel off. Review `tailscale serve status` locally; this integration requires an unused Serve configuration and never resets existing routes. Keep the existing SSH login open.

### 2. Owner sign-in and registration

Check the machine's exact full `.ts.net` name in Tailscale. Replace `machine.tailnet.ts.net` below with this machine's name. Do not include a port or path. You are registering a callback URL with Nous. Use the same Nous account on your clients. Run these commands yourself in the private server terminal:

```sh
docker compose -f compose.json exec --user 10000:10000 hermes hermes auth add nous
docker compose -f compose.json exec --user 10000:10000 hermes hermes webapp register --public-url https://machine.tailnet.ts.net
```

Only after successful registration and confirming there are no existing Webapp settings or trusted proxies to preserve, record `touch /etc/stackmate/hermes-registration-reviewed`. This is an owner checkpoint, not an OAuth credential. Never share it as proof of live authentication.

### 3. Configure, verify, then enable HTTPS

Ask separately before each change. `python3 -B clients.py configure --approve configure` sets the dedicated Docker bridge gateway as trusted proxy, configures the tailnet URL and Webapp inside the container, and restarts **only Hermes**. This interrupts active work. The container listens on its bridge; the published host port must remain loopback-only. Do not run this on a customized or shared gateway.

When ready, `python3 -B clients.py check` verifies the port mapping and the local `/api/status` response. It requires mandatory Nous sign-in with no additional sign-in providers. If setup fails, check `hermes webapp --status` inside the container privately. A running container does not prove the gateway is ready. Stop if the version, registration, bridge or sign-in mode differs.

After owner approval for private tailnet access run `python3 -B clients.py serve --approve serve`. It rechecks the local sign-in gate, refuses conflicting routes and requests a background HTTPS route on 443 to loopback. Inspect `tailscale serve status` privately and run `python3 -B clients.py check` again. Confirm the expected URL requires sign-in from a second authorized device. Never open an OCI web port, use Funnel or disable certificate checks. If a command fails, inspect actual state before retrying; configuration may be partial. Recheck the trusted bridge IP after recreating a Docker network.

### 4. Connect and prove delivery

- **Mobile:** Tailscale connected → **Connect to a Self-Hosted Server → Direct** → enter the full HTTPS address without `:9120` → **Browser → Connect**. Complete Nous sign-in and choose your agent. Send “Reply with exactly: mobile ready” only if model costs are approved. Verify a real reply before recording `hermes-mobile-chat-tested`.
- **Desktop:** **Settings → Machines → Saved connections → Add connection → Remote machine**. Enter the same HTTPS URL, sign in, and select the remote machine, not the local runtime. Send a separate test and record `hermes-desktop-chat-tested` only after a reply. You can use either device alone.
- **Push (optional):** verify `hermes-mobile-app-connector` is installed and enabled via `docker compose -f compose.json exec --user 10000:10000 hermes hermes plugins list` privately. If missing, review the official connector and ask before installation, enabling or restart. In Mobile open **Settings → Notifications → Instances → your server → Set up notifications**. Allow system notifications, confirm **Paired on this device**, choose events and tap **Send Test**. Check actual receipt on the phone, then record `hermes-push-tested`. A paired status alone is insufficient. Don't add a Telegram bot as a workaround.

To undo sharing, confirm `tailscale serve status` still shows only this route. With explicit permission remove just this mapping with `tailscale serve --https=443 off` and verify it is gone. Keep other routes intact. If necessary stop Hermes with permission and restore the pre-change configuration privately. Review notification pairing and Nous authorization separately.

References: [Docker](https://hermesagent.com/docs/user-guide/docker#running-the-webapp), [sign-in](https://hermesagent.com/docs/user-guide/features/webapp-auth), [Mobile](https://hermesagent.com/docs/user-guide/mobile), [Desktop](https://hermesagent.com/docs/user-guide/multi-connection-desktop).

## n8n: first workflow with no external account

1. With `--app n8n`, run `python3 -B clients.py n8n` on the authorized server. This checks the loopback binding and database readiness. Open the editor through the private SSH forwarding in OPERATIONS.md on `http://localhost:5678`. Create the first owner privately.
2. In the editor create a workflow, choose **Import from File** and select `monthly-budget.json` from your local generated bundle. It contains a manual trigger and two Edit Fields nodes, with fictional subscription prices and no credentials, schedule, HTTP requests or webhooks. Keep it inactive.
3. Execute once. The final node should show `monthly: 20` and `annual: 240`. Change `storage` from 3 to 5 and run again. Expect 22 and 264. Save and reopen the workflow. Only after this test record `n8n-workflow-tested`. No public hostname or external service is needed.

For each successful owner test, the owner may create the matching empty file under `/etc/stackmate/` with `touch`. Remove stale confirmations when replacing the relevant setup. `python3 ops.py report` distinguishes owner confirmations from untested items. Never mark a test complete on the owner's behalf.
