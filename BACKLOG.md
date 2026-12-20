# StackMate backlog

These are future projects, not supported installers. Ship only after a documented restore test and owner-visible cost review.

## Moving away from hosted cloud services

- **Google Photos → Immich:** explain mobile uploads, albums and sharing. Pilot a small Google Takeout export, preserve originals and sidecar metadata, compare counts, dates and checksums, identify duplicates, and test phone access and rollback. Never remove the source automatically.
- **Google Drive, OneDrive or iCloud Drive → Nextcloud:** inventory ownership, shared files, permissions, versions and provider-native documents. Export to portable formats, copy a sample, reconcile data and permissions, then plan an incremental cutover. Handle contacts and calendars separately.
- **Storage expansion:** compare OCI block storage, Hetzner Storage Box, NAS and object storage by capacity, latency, traffic charges, recovery time and cost. Separate primary app storage from backups. Check application-specific requirements for remote filesystems; keep databases on supported reliable storage. Include offline and quota-exhaustion behavior.
- **Migration assistant:** estimate space for originals, previews, indexes, working copies and independent backups. Provide dry-run reports, resumable copies, conflict handling, validation and a rollback window. Retain the original data until the owner confirms success.

## Product work

- App catalog with versioned manifests, ARM validation, dependency handling, installation and removal. Start with Paperless-ngx, Mealie, Syncthing and Vaultwarden after recovery testing.
- Doctor: explain service failures and drift, separate diagnosis from approved repairs.
- Inventory: distinguish desired, observed and unverified state with timestamps.
- Updates: separate StackMate, OS and app migrations. Stage, back up, verify and roll back.
- Provider coverage: tested network provisioning, quota evidence, scoped Cloudflare changes and migration between hosts.
- Expanded end-to-end simulations, three-client trials and native Windows/macOS compatibility testing.
