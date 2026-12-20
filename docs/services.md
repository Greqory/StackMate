# Choose the first useful service

These are planned options. Check each release for ARM64 support, cost, maintenance and recovery before installation.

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
