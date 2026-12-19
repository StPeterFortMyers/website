# Status: prayer requests and the church's Cloudflare account (2026-12-19)

Where this work stands, so it can be picked up in a new session. Newest decisions win over this page; delete it when
both pieces of work are done.

## 1. Prayer requests (decision 0067; Church Studio 0021)

**Decided (Fr. Hans and Jason, 2026-12-19).** Both records are Accepted and waiting to be merged:
website PR #105 (0067) and church-studio PR #83 (0021). In short:

- An "Ask for Prayers" page (`/prayers/`) for the **living only**: names one per field, each marked Orthodox or
  non-Orthodox (no default); the requester's name, optional email. No reposed names, notes, Liturgy choice or
  offering. **The page says nothing about the reposed.**
- Names are read at the **next four Sunday Divine Liturgies**. Cutoff: before Sunday 00:00 Fort Myers time starts that
  Sunday; a request sent on a Sunday starts the next. Fr. Hans prints the list Sunday morning.
- **No email to the person who asks.** After sending, the page shows Fr. Hans's acknowledgement, the four dates and
  the names, with a Print button. His wording for the page and the acknowledgement is settled (in 0067 points 3 and 5).
- **Names are no longer on the website**, and names from the form **never go in the newsletter** (email or website).
  Only the lists Fr. Hans keeps himself may go in the email edition.
- A new Worker `stpeter-prayers` at `prayers.stpeterorthodoxchurch.com` checks each request (all of 0062's
  protections), **encrypts it with the Studio's public key** (ECDH P-256 + HKDF-SHA-256 + AES-256-GCM) and keeps only
  the ciphertext in KV for 14 days. The Studio collects it outbound, decrypts, stores, and deletes it from KV.
- In the Studio: six lists in Fr. Hans's order (Living Orthodox, Living non-Orthodox, Reposed Orthodox, Reposed
  non-Orthodox, Permanent Orthodox, Permanent non-Orthodox); website names expire after their fourth Sunday; a Sunday
  printout; an Export (PDF + CSV) to hand the lists on to later priests; the "Prayer lists" permission (at first
  Fr. Hans and Jason); a Saturday email copy, off until Fr. Hans turns it on.

**Done.** The prayer lists were removed from the 33 published newsletters that carried them: `stpeter-content`
PR #5, waiting to be merged (merging updates the live site).

**Not started.**
- [ ] Merge website #105, church-studio #83 and stpeter-content #5.
- [ ] The Worker, in `tools/cloudflare-prayers/` (code, tests, README), **built in the church's Cloudflare account**
      (section 2). Reuse `tools/cloudflare-contact/` for the checks; the payload carries the four Sunday dates.
- [ ] The page: `prayers.html`, `site.js`, words in `home.json` under `prayers`; the Contact form's "A prayer
      request" topic points to it; menu link.
- [ ] The Studio side (church-studio 0021): key pair, collector, lists, expiry, printout, export, permission, names
      encrypted at rest. It doesn't depend on the Cloudflare move and can be built first.

## 2. Moving the parish's Cloudflare setup to the church's own account

Until now the `stpeterorthodoxchurch.com` zone and everything below lived in Jason's personal Cloudflare account. The
church now has its own account (owned by a parish Gmail address; Jason is a member). Settings can't be moved between
accounts: the domain is added to the new account and the nameservers changed; everything else is rebuilt.

**To rebuild in the church account:**

| Today, in the personal account | In the church account |
|---|---|
| DNS records for the zone | Re-created; compare with an export from the old account. Website records stay DNS only. |
| Email Routing (info@ to a verified inbox) | Set up again and the inbox verified again, **right after the zone goes Active**, then a test to info@. |
| `stpeter-contact` Worker, its `LIMITS` KV, secrets | Deployed again; the new KV id in `tools/cloudflare-contact/wrangler.jsonc`; `TURNSTILE_SECRET` and `TO_ADDRESS` set again. |
| Clock Worker (`tools/cloudflare-rebuild/`) | Deployed again; `GITHUB_TOKEN` set again. |
| Turnstile widget for the contact form | A new widget; its site key in `home.json` (`contact.form.turnstile`). |
| Web Analytics | A new site token in `home.json`; a new read-only token for the Studio's Analytics tab (Studio 0015). |
| The Studio's tunnel and Access (on Jason's own domain) | Stay where they are. |

**Order:**
- [x] Create the church account (2026-12-19).
- [ ] Rename it "St. Peter Orthodox Church"; Jason as Super Administrator (Paul if wanted); two-factor sign-in on the
      Gmail and Cloudflare logins; backup codes kept where the parish can find them.
- [ ] Find where the domain is **registered** (registrar shown on the zone's Overview page). This decides the switch:
      at another registrar, change the nameservers there; at Cloudflare Registrar, an account-to-account move that
      both accounts confirm.
- [ ] Add the domain to the church account (Free plan); check the imported DNS records against the export.
- [ ] Rebuild the Workers, Turnstile and Analytics there; one PR with the new key and ids (not merged yet).
- [ ] Turn off DNSSEC if it is on, then switch the nameservers at a quiet time (not Saturday night or Sunday).
- [ ] When Active: Email Routing at once and a test to info@; attach the Workers' custom domains; merge the PR;
      test the contact form.
- [ ] After a few quiet days: remove the zone and the old Workers from the personal account.
- [ ] Then build the prayers Worker there (section 1).

A step-by-step guide with the exact `wrangler` commands (`docs/cloudflare-church-account.md`) was offered and not
yet written.
