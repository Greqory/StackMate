# Do you need a domain?

For a private server, skip it. A domain is a name you renew, such as `example.com`. You can use `hello@example.com` without exposing your server. A web address like `notes.example.com` can be added later.

## Getting a name

1. Choose a short name that is easy to spell aloud. For a simple label use letters, digits and internal hyphens (up to 63 characters). Check spelling, trademark conflicts and the registry's eligibility rules for the ending. Some endings require local residency. Avoid names revealing private information.
2. Compare initial price, normal renewal price, taxes, premium fees, registration term, privacy options and transfer restrictions. A free Cloudflare account does not include a free domain. If spending is excluded, keep the private setup.
3. Already have Cloudflare? Select the right account, verify the account email and open [Register domains](https://dash.cloudflare.com/?to=/:account/registrar/register). Search for the name. Cloudflare Registrar requires Cloudflare nameservers. If the ending is unsupported or you want DNS flexibility, compare another registrar. You can often use Cloudflare DNS without moving registration.
4. Stop before checkout. The owner reviews the exact total, renewal date and automatic renewal (on by default at Cloudflare), enters accurate contact and billing details, and completes the purchase independently. Verify the registrant email promptly to prevent suspension. Use MFA and a recovery email outside this domain. Set a renewal reminder.

## Already own the domain?

The registrar manages ownership. The authoritative DNS provider publishes the records that direct web and email traffic. A Cloudflare login alone does not determine who controls DNS.

- If the zone is active in the correct Cloudflare account, leave nameservers alone. If you only need email, you can keep the current DNS provider for Proton or Workspace.
- Before any future move, export records and compare the proposed zone with the current one, including web, MX, TXT, DKIM, DMARC, CAA, delegated subdomains and provider-specific entries. Automatic imports can miss records. Check DNSSEC and the parent DS record with both providers; a stale DS can take the whole domain offline. Prepare rollback and get explicit approval before switching. Verify web and mail afterward.
- For public apps the intended path is Cloudflare Universal SSL at the edge and Tunnel to a private origin. Use verified Origin CA TLS if the local origin hop needs HTTPS. Origin CA certificates are for Cloudflare, not direct browser access. Keep admin screens private. No separate Let's Encrypt setup required for this path.

## Do you need to reply from the new address?

**Receive only:** With Cloudflare DNS, [Email Routing](https://developers.cloudflare.com/email-service/get-started/route-emails/) can forward `hello@example.com` to a verified Gmail inbox. Verify the destination, review required DNS changes, then configure one alias. Avoid catch-all by default. Routing alone gives no outbound mailbox. A reply may reveal the Gmail address.

**Send and receive:** Prefer [Proton Mail](https://proton.me/support/custom-domain) if you want a dedicated privacy-focused mailbox. Choose [Google Workspace](https://support.google.com/a/answer/174125) for a managed Gmail inbox and Google collaboration tools. Check custom-domain support, seats, alias limits, storage and renewal prices first. A personal Gmail account alone is not Workspace.

### Before switching mail providers

MX records direct incoming mail. Replacing them can interrupt delivery. If mail already works or ownership is unclear, pause. Identify all mailboxes, aliases, forwarding rules and senders first. Never mix forwarding and mailbox providers' MX records as a shortcut.

For a future migration, keep the old service active, back up mail and record rollback values. Verify ownership with the provider's TXT record, create destination addresses and plan migration of old messages. Use current provider values for MX, one combined SPF policy per hostname, DKIM signing and DMARC monitoring. Keep mail hosts DNS-only. Review changes and get explicit consent before cutover. Test from an unrelated inbox in both directions, check the visible sender and authentication results, and confirm existing websites still work. Roll back on failure and allow for DNS caching.

[Cloudflare registration rules](https://developers.cloudflare.com/registrar/get-started/register-domain/) · [Origin CA](https://developers.cloudflare.com/ssl/origin-configuration/origin-ca/)
