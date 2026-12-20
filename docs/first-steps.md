# Try one useful thing

After the relevant service is ready, say “Show me my first task”. With permission, the assistant runs `python3 -B ops.py success` on the selected server and translates just one exercise. `success --all` shows the list. `success --task NAME` selects another, including a previous test. Optional exercises can stay open. You decide when an outcome really happened. No command here schedules a task automatically.

## Start with your goal

**Hermes:** after sign-in and checking model costs, try this fictional briefing in the client you prefer. No calendar permissions or subscription to a news feed are needed.

> Using only these fictional notes, write my morning briefing in three short lines. Dentist at 10:30. Highest priority: submit my application. Pack an umbrella. Do not use tools or schedule anything.

Check the time, priority and reminder. If it helps, ask which one thing you would add tomorrow. Only discuss scheduling after confirming delivery, time zone, privacy and recurring cost. For official apps, complete the connection in CLIENTS.md first. A reply on one device does not prove push delivery on another.

**n8n:** open the private editor and use the included manual budget exercise in CLIENTS.md. No webhooks or external accounts. A run with changed inputs proves more than just opening the editor.

**Base server only:** confirm fresh SSH access over Tailscale while keeping a working session and independent recovery. Never close your only access route as a test.

## Optional tools

Use the private forwarding instructions in OPERATIONS.md. Choose only installed tools.

- **Homepage:** in a fresh setup, add a link to a site you use, such as the StackMate guide. Back up `data/homepage/bookmarks.yaml` first. Merge the example under the existing top-level list without replacing personal entries. After refreshing, open the link. Restore the previous file if parsing fails.

  ```yaml
  - My guides:
      - StackMate:
          - abbr: SM
            href: https://github.com/Greqory/StackMate
  ```

- **Uptime Kuma:** choose an owner-approved reachable URL you control. A container's `localhost` refers to itself. Never publish an admin port for monitoring. Use a test notification and check the receiving device. A separate external heartbeat is still needed to detect loss of the server.
- **Beszel:** look for two fresh samples on the intended system. A saved dashboard alone does not show that the agent is connected.
- **Portainer:** identify one running container and open its log view privately. Do not paste logs, edit the container or grant new access.
- **Public webhook:** only if already approved and configured, follow the scoped test in OPERATIONS.md. Keep the editor private.

## Restore a harmless file

Only after configuring dedicated external storage and approving downtime, create `data/stackmate-example.txt` with a fictional line if the path is unused. Run `python3 -B ops.py backup` and then `python3 -B ops.py restore-copy` with sufficient free space. This recovers into a new `recovered/` folder. If it exists, stop and preserve it. Compare the two copies with `cmp data/stackmate-example.txt recovered/data/stackmate-example.txt`. Exit 0 means the bytes match. Preserve the private recovery copy until the owner decides how to handle it. This exercise never qualifies as the separate full application recovery drill.

The owner can record successful results with the specific `touch` command shown by `success`. Retire obsolete confirmations after changing a service. An unconfirmed result means unknown, not failure. Nothing here is a reason to send private data to the assistant.
