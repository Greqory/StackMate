# Where could your backup live?

Start with the amount of data, how much work you could lose and what storage you already have. Keep copies outside the server. A synced folder alone can replicate deletions.

- Google Drive or OneDrive: consider encrypted Restic backups through rclone. Check quota and account recovery.
- [iCloud Drive](https://rclone.org/iclouddrive/): experimental rclone support requires periodic reauthentication. Avoid as the only unattended copy.
- NAS or a trusted person's storage: request a restricted SFTP folder. Encrypt before upload. The operator can still delete files; consider independent snapshots.
- Object storage: compare capacity, request, retrieval and transfer fees. Prefer a separate account for recovery after a provider lockout.
- Unsure: postpone while trying disposable examples. No real passwords, documents or other irreplaceable data yet.

Before real use: capture application-consistent data and database dumps, keep recovery details independently available, schedule encrypted copies, alert on failure and restore to a separate location. Verify the recovered application works. Selecting storage does not establish protection.
