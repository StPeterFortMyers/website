# Moving the parish's Cloudflare setup to the church's own account

A step-by-step guide for Jason (or Paul) to move `stpeterorthodoxchurch.com` and everything the website uses in
Cloudflare out of Jason's personal account and into the church's own account. It follows the order in
`docs/status-prayers-and-cloudflare.md`, section 2. Delete this page, or keep it as a record, once the move is done.

Nothing about the move goes into this repository except the three public values in step 7 (a KV id, a Turnstile site
key, an Analytics token). **No account ids, emails, secrets or tokens in files, commits or pull requests:** the
repository is public.

**What doesn't change:** the website stays on Hostinger, published by GitHub, its DNS records "DNS only" (grey cloud).
The Church Studio's tunnel and Access stay on Jason's own domain. If the DNS records are copied correctly, readers
notice nothing.

**What can briefly falter:** mail to info@ (between the switch and step 9) and the Contact form (between the switch and
step 10; until then the page offers the reader's own email, as it was built to). Both take minutes if the steps are
done in order.

## Overview

| When | Steps |
|---|---|
| Any day, ahead of time | 1 account, 2 write down what's there, 3 registrar, 4 add the domain, 5 the clock, 6 new KV, Turnstile, Analytics, 7 the pull request (open, not merged) |
| The switch, at a quiet time | 8 DNSSEC off (a day or two earlier, if on), then the nameservers |
| As soon as the zone is Active | 9 Email Routing, 10 the contact Worker, 11 merge, 12 tests |
| A few quiet days later | 13 clean up the personal account; then the prayers Worker |

"Quiet time" means not Saturday evening or Sunday, and not just before the newsletter goes out.

## 1. The church account

In the church account (signed in with the parish Gmail):
- **Manage Account → Configurations:** rename the account "St. Peter Orthodox Church".
- **Manage Account → Members:** Jason as Super Administrator; Paul too if wanted.
- Two-factor sign-in on the parish Gmail and on each Cloudflare login. Keep the backup codes where the parish can
  find them (not in this repository, not in the newsletter repository).

## 2. Write down what's there now (personal account)

Before changing anything, so the new account can be checked against it. Keep these notes privately.
- **DNS → Records → Import and Export → Export.** Save the file. This is the list every record is checked against.
- **DNSSEC** (DNS → Settings): on or off?
- **Email Routing:** the routing rules (info@ → which inbox) and the destination addresses marked Verified.
- **Workers & Pages:** `stpeter-contact` (custom domain `forms.stpeterorthodoxchurch.com`, KV `LIMITS`, secrets
  `TURNSTILE_SECRET` and `TO_ADDRESS`) and `stpeter-website-clock` (Cron Trigger, secret `GITHUB_TOKEN`). Anything
  else there that belongs to the parish goes on the list too.
- **Turnstile:** the widget "St. Peter contact form". Open it and copy its **Secret key** somewhere private; step 10
  needs it for a few minutes.
- **Web Analytics:** the site for `stpeterorthodoxchurch.com`.

Secrets already in a Worker can't be read back out of Cloudflare: `TO_ADDRESS` is the verified inbox from Email
Routing; `GITHUB_TOKEN` is made fresh in step 5.

## 3. Where the domain is registered

On the zone's **Overview** page in the personal account, look for the registrar. This decides how the switch is done
in step 8:
- **Another registrar** (most likely): the nameservers are changed there, by whoever holds that login.
- **Cloudflare Registrar:** Cloudflare moves registrations between accounts when both accounts confirm. Its
  requirements: DNSSEC off, the registrant email verified, the domain added to the new account first. The move
  starts in the old account (Manage Domain → Configuration → Start); the new account then has five days to accept
  under Manage Domains → View Actions. Afterwards the registration can't be transferred anywhere for 30 days, and
  the church account pays the renewals.

## 4. Add the domain to the church account

1. Church account → **Add a domain** → `stpeterorthodoxchurch.com` → **Free** plan.
2. Cloudflare scans for records. Compare them with the export from step 2, one by one. If many are missing, delete
   what it found and use **DNS → Records → Import and Export → Import** with the exported file instead; leave
   proxying **off**.
3. Every record for the website stays **DNS only**. Leave out any record of type "Worker" (the custom domain is
   attached again in step 10) and don't worry about the Email Routing MX and TXT records: step 9 puts them right.
4. Note the two nameservers Cloudflare gives. They will differ from the ones in use now; that is expected.

The zone sits at **Pending** until step 8. A Pending zone does nothing to the live site.

**Wrangler with two accounts.** Jason's login reaches both accounts, so tell Wrangler which one to use. In each
terminal, before any `wrangler` command in this guide:
```bash
npx wrangler login              # once, if not already signed in
npx wrangler whoami             # lists the accounts and their ids
export CLOUDFLARE_ACCOUNT_ID=…  # the church account's id from that list (not written in any file here)
```

## 5. The clock (can be done any day)

The clock doesn't need the domain, so it moves on its own.
1. A fresh GitHub token, exactly as in `tools/cloudflare-rebuild/README.md`, step 1, named
   `website clock (Cloudflare, church account)`.
2. From a checkout of `main`:
   ```bash
   cd tools/cloudflare-rebuild
   npx wrangler deploy                     # the name, the schedule, no public address
   npx wrangler secret put GITHUB_TOKEN    # paste the new token
   ```
3. Within 15 minutes, GitHub → website → Actions → publish shows a run with `reason Cloudflare clock …`. Then, in the
   **personal** account, delete the old clock's Cron Trigger (Workers & Pages → `stpeter-website-clock` → Settings →
   Trigger Events) so only one clock runs. Revoke the old token on GitHub.

## 6. New KV, Turnstile widget and Analytics site (any day)

In the church account:
1. **The counters for the contact form:**
   ```bash
   cd tools/cloudflare-contact
   npx wrangler kv namespace create stpeter-contact-limits
   ```
   Note the `id` it prints. The counters start empty; that is fine.
2. **Turnstile → Add widget:** name "St. Peter contact form", hostname `stpeterorthodoxchurch.com`, mode
   **Managed**. Note the **Site key** (public) and keep the **Secret key** private.
3. **Web Analytics → Add a site:** `stpeterorthodoxchurch.com`, the manual setup with the JS snippet (decision
   0053; the site isn't proxied). Note the token in the snippet (32 hexadecimal characters).
4. **For the Studio's Analytics tab (Studio decision 0015):** Manage Account → API Tokens → Create token → custom,
   permission **Account → Account Analytics → Read**, this account only. It goes into the Studio's vault, not here.

## 7. One pull request with the new values (open, don't merge)

On a branch from `main`:
- `tools/cloudflare-contact/wrangler.jsonc`: the new KV id under `kv_namespaces` (and the comment's date).
- `content/stpeter/home.json`: `contact.form.turnstile` → the new site key; `site.analytics.cloudflare` → the new
  token.

Run `python -m pytest -q tests`. Title it "Cloudflare: the church account's KV, Turnstile key and Analytics token"
and say in it: **don't merge until step 11**. Merging early breaks the Contact form (its key would no longer match the
Worker).

## 8. The switch

**DNSSEC first, if step 2 found it on.** Turn it off in the personal account (DNS → Settings → Disable DNSSEC) and,
at another registrar, remove the DS record there. Then wait a day or two before changing the nameservers: resolvers
remember the old DS record, and changing the nameservers too soon makes the whole domain fail to resolve for some
readers.

**Then, at a quiet time:**
- **Another registrar:** replace the two nameservers with the pair from step 4. Then, in the church account, the
  zone's Overview → **Re-check now**.
- **Cloudflare Registrar:** start the move as in step 3 and accept it in the church account. Cloudflare's guide
  doesn't say whether the zone then activates by itself: check the zone's Overview, use **Re-check now**, and if it
  stays Pending, look at the nameservers shown under the registration's settings in the church account.

The zone usually turns **Active** within an hour or two (sometimes longer). Cloudflare emails the church account when
it does. Go on with step 9 straight away.

**If something goes badly wrong** (the site or mail stops and can't be put right quickly): put the old nameservers
back at the registrar. This works only while the personal account still has the zone; after the switch it shows as
"Moved" there and Cloudflare deletes it after 7 days. Don't delete it yourself before step 13.

## 9. Email Routing, at once

Church account → the zone → **Email → Email Routing**:
1. **Enable.** Let it add (or replace) its MX and TXT records.
2. **Destination addresses:** add the inbox info@ forwards to. Cloudflare emails it a link; click it, and wait until
   the address shows **Verified**.
3. **Routing rules:** info@ → that inbox, as in the personal account (step 2). Add any other rule that was there.
4. Send a test email to info@ from an outside address (a phone's mail will do) and check it arrives.

Until this step is done, mail to info@ may bounce. The Contact Worker also needs Email Routing on, and the inbox
verified, before it can send.

## 10. The contact Worker

From the branch of step 7 (it has the new KV id):
```bash
cd tools/cloudflare-contact
npx wrangler deploy                        # code, settings, KV, and the custom domain forms.stpeterorthodoxchurch.com
npx wrangler secret put TO_ADDRESS         # the verified inbox from step 9
npx wrangler secret put TURNSTILE_SECRET   # for now: the OLD widget's secret key, copied in step 2
```
The old widget's secret goes in first because the live Contact page still carries the old site key until step 11.
Check: `https://forms.stpeterorthodoxchurch.com/` answers **Not found**. That is right. Send a short note from the
Contact page; it should arrive.

## 11. Merge the pull request, then the new secret

1. Merge the pull request from step 7 (Paul merges). Wait for it to publish (GitHub → Actions → publish).
2. At once:
   ```bash
   npx wrangler secret put TURNSTILE_SECRET   # now the NEW widget's secret key
   ```
   For the few minutes between the publish and this, a note may be refused and the page offers the reader's own
   email. Nothing is lost.
3. Throw away the copy of the old widget's secret.

## 12. Check everything

- The home page, a newsletter and the Calendar open, on a phone and a computer.
- A test email to info@ arrives (step 9).
- A note from the Contact page arrives, as in `tools/cloudflare-contact/README.md`, step 5.
- The clock: publish runs every 15 minutes with `reason Cloudflare clock` (step 5).
- Web Analytics in the church account starts counting within a day. The old account keeps the history it already
  has; the Studio keeps its own daily totals.
- The Studio's Analytics tab works with its new token.

## 13. A few quiet days later

In the personal account:
- Remove the zone (if Cloudflare hasn't already), the old `stpeter-contact` and `stpeter-website-clock` Workers,
  the old KV namespace, the old Turnstile widget and the old Web Analytics site.
- Revoke the Studio's old Analytics token.
- **DNSSEC:** turn it on in the church account and, at another registrar, add the new DS record there.

Then the prayers Worker (decision 0067) is built in the church account: `docs/status-prayers-and-cloudflare.md`,
section 1.

## Sources

- Cloudflare: [Move a domain between Cloudflare accounts](https://developers.cloudflare.com/fundamentals/manage-domains/move-domain/)
- Cloudflare: [Move a Cloudflare Registrar domain registration between accounts](https://developers.cloudflare.com/registrar/account-options/inter-account-transfer/)
- Cloudflare: [Zone status](https://developers.cloudflare.com/dns/zone-setups/reference/domain-status/) (Pending, Active, Moved)
- This repository: `tools/cloudflare-contact/README.md`, `tools/cloudflare-rebuild/README.md`, decisions 0053,
  0059 and 0062.
