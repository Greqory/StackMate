# Choose the first useful service

These are experimental options. Check each release for ARM64 support, cost, maintenance and recovery before installation. See the [operator guide](operations.md) for privileges and manual setup.

| Role | What it gives you |
| --- | --- |
| Required for the first deployment | Oracle ARM with Ubuntu LTS, SSH keys, firewall, security updates, Docker Compose and Tailscale for private access. Keep a tested recovery route. |
| Recommended | Portainer for visual management, Beszel for resource use, an external heartbeat for outages. Compose remains the source of truth. |
| Required for important data | External encrypted backups and a proven restore. |
| Optional: Hermes | A personal AI assistant. Check model billing first. Keep it isolated from administrator access, host keys, backup storage and the Docker socket. |
| Optional: n8n | Connect apps and automate repetitive tasks. Keep the editor private; publish only individually approved authenticated webhooks. |
| Optional: Homepage | One private page linking your services. Useful once you have several. |
| Optional: public access | Cloudflare Tunnel and Traefik for specific endpoints. Domain email alone requires no public server. |

Check [Oracle's current limits](https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm) against actual account usage. Trial credits expire, free capacity may be unavailable and idle instances can be reclaimed. Pause if costs are unclear.

## Ideas for later (advice only, no installer yet)

Ask what the owner actually wants to do. Offer one relevant option at a time. Check the current ARM64 build, licensing, memory, persistent storage and restore procedure before adding anything to a deployment.

| Need | Candidate | Decision to explain |
| --- | --- | --- |
| Sync notes across devices | Syncthing | Changes and deletions can propagate. Keep separate backups. |
| Save links for later | Linkding or Karakeep | Basic bookmarks are lighter than archiving pages and AI tagging. |
| Plan meals or tasks | Mealie or Vikunja | Start with a private account and export a test record. |
| Search scanned documents | Paperless-ngx | OCR consumes CPU. Protect originals and sensitive documents. |
| Manage passwords | Vaultwarden | Unofficial Bitwarden-compatible server. Keep recovery independent and rehearse restoration before migration. |
| Organize photos | Immich | Budget for originals, thumbnails and an independent copy. Small free volumes fill quickly. |
| Share calendars and files | Nextcloud | Check recurring maintenance, storage and upgrades before adopting it. |
| Track spending | Actual Budget | Treat financial data as sensitive. Review any bank integration separately. |
| Read news | FreshRSS | A private feed reader works without a public site. |
| Try multiple chat models | Open WebUI | Budget for providers separately; local models may exceed the available memory. |
