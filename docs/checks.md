# Maintenance and security check

Read-only mode. No installs, repairs, network discovery, credential access, updates, restarts or test traffic to applications. Never use `doctor` here: it can send a heartbeat. Stay within the chosen installation. Do not request logs or raw configuration. If the host is ambiguous, report the local scope and ask one question.

## Workstation

For an [adopted installation](adoption.md), use `maintenance --adopted ALIAS` or `security-check --adopted ALIAS`. These operate on dated local inventory only. Never run the server bundle, use `--online`, contact the host or refresh automatically. Show the observation time and distinguish owner facts. Ask before taking a fresh snapshot.

To compare a managed installation with its release channel, offer the [update preview](updates.md). Never apply changes during a check. The general maintenance comparison includes beta and development news, which can differ from the managed channel.

From a repository link, use only an existing reviewed local checkout or managed release. Verify the managed copy using [the offline resume step](start.md#agent-bootstrap). If neither exists, explain the missing scope; for online maintenance you can still report the newest public release. Never install a release or create a plan to run a check.

- **Wartung / Maintenance:** `python3 -B stackmate.py maintenance --online` compares the release version with public GitHub releases (including betas), the release tag with `main`, and the nine template image pins with Docker Hub. Only public project names, version and image tags are queried. Respect offline preferences: omit `--online`. This checks the templates, not running versions. A newer version is a review item, never authorization to install. Do not pull or merge.
- **Security check:** `python3 -B stackmate.py security-check` is offline. For either command, append `--bundle DIRECTORY` only for an explicitly identified generated directory. The local manifest detects changes since generation; it does not authenticate the publisher. Verify the original release separately.

## Authorized server

If the owner has explicitly authorized this specific target and read-only access, run `python3 -B review.py maintenance` or `python3 -B review.py security-check` from root-owned `/opt/stackmate` on that host. Never guess an SSH destination or escalate privileges without permission. Do not run a modified target script. If files differ from the reviewed source, stop. Otherwise report missing evidence and ask whether the owner wants to include the server.

Maintenance checks running service names, free space, timers and backup markers. Security check compares the bundle to its recorded settings and reports SSH defaults, private network address, Docker metadata rule and recovery markers. These are selected configuration checks. They cannot establish full coverage, actual external reachability, recovery success or the absence of software flaws. No active probing. Use official provider guidance for release-specific maintenance decisions.

## Report

Exit 0: listed checks passed. Exit 1: review needed. Exit 2: incomplete or invalid input. If a tool fails, say unverified. If both review and unknown exist, mention both. Translate the result into the user's language. Never present a percentage, blanket safety verdict, or a local marker as proof of a successful restore. Give the highest-impact item first. Ask separately before any remediation.

> **Needs attention.** The configured ports are private, but we couldn't confirm a recent backup. Check the last successful backup before updating.

> **Incomplete.** I checked the local package only. I can't confirm how the server is running. Would you like to include your server?
