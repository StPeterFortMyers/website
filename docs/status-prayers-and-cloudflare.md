# Status: prayer requests and the church's Cloudflare account (2026-12-19, evening)

Where this work stands, so it can be picked up in a new session. Newest decisions win over this page; delete it when
the last open items below are done.

## 1. Prayer requests (website 0067; Church Studio 0021): live

**Live since 2026-12-19, about 16:15.** The Ask for Prayers page is at `/prayers/`. It's linked from a line on the home
page, the footer, and a button under Contact's band. Contact no longer offers "A prayer request". Paul sent a test
request from his phone: the page showed the thanks, the four Sundays and the name; the Studio collected it, and it
appeared on Living Orthodox and in "Requests from the website".

**How it fits together**
- The page (`app/sitebuild/templates/prayers.html`, words in `home.json` → `prayers`) posts to the Worker
  `stpeter-prayers` at `prayers.stpeterorthodoxchurch.com` (`tools/cloudflare-prayers/`). It exists only while
  `prayers.form.endpoint` and `prayers.form.turnstile` are both set.
- The Worker checks each request (0062's protections; its own Turnstile widget "St. Peter prayers form"),
  encrypts it with the Studio's public key and keeps only the ciphertext in KV `stpeter-prayers-inbox` for 14 days.
  Counters are in `stpeter-prayers-limits`. Both are in the church account.
- The Church Studio (church-studio #84, #85, #86) holds the private key, collects every five minutes with a token
  that has Workers KV Storage: Edit on the church account, and keeps the six lists in `data/prayers.enc`. Fr. Hans and
  Jason/Paul have the "Prayer lists" permission. The Sunday printout is a PDF from the Prayers page.

**Known limits**
- Cloudflare offers no single-namespace scope for API tokens, so the Studio's token reaches all of the church
  account's KV (the inbox, which holds ciphertext only, and the counters, which hold no names). 0021 point 2 says
  "limited to that namespace" and should be amended to say so.
- A laptop that looked up `prayers.` before it existed keeps a cached "no such name" for up to about 30 minutes.

**Still to do**
- [ ] Fr. Hans approves the words around his own (the list is in website PR #111). They're live, so changes are a
      wording PR.
- [ ] Studio 0021 point 5: **Export** (dated PDF and CSV of the lists).
- [ ] Studio 0021 point 4: the **Saturday email copy** of the printout, off until Fr. Hans turns it on.
- [ ] Studio 0021 point 6: the lists in the **newsletter email** ("Email only"), and the check that stops publishing
      if a name would reach the website. Names from the form never go into the newsletter.
- [ ] A line in decision 0051's table of keys for the prayers Worker (0067 point 9).

## 2. The parish's Cloudflare setup in the church's own account: done, but for cleanup

Moved on 2026-12-19 (`docs/cloudflare-church-account.md` has the steps). The nameservers at GoDaddy are
`martin`/`rachel.ns.cloudflare.com`; the old pair was `autumn`/`noel`. DNSSEC was off and is still off.

**Done in the church account**
- [x] The account, named "St. Peter Orthodox Church"; Paul (Jason's login) is a Super Administrator
- [x] The zone, Active, with the same 15 records (all "DNS only"), plus `forms` and `prayers` (Workers)
- [x] Email Routing: info@ → the parish's verified gmail inbox; tested
- [x] `stpeter-contact` Worker with its new KV (website #108) and secrets; the Contact form tested
- [x] Web Analytics site (website #109) and the Studio's read token, account ID and site tag (Settings → Website)
- [x] The prayers Worker, its KV namespaces and Turnstile widget (section 1)

**Still to do**
- [ ] **Website figures, Dec 17–19.** The Studio re-read those days from the new, empty Analytics site and wrote zeros
      over them. Church-studio #86 stops that from happening again. To get the real figures back, follow the three
      steps in #86's description: point the Studio at the old account, reload, point it back. Best done on Dec 19;
      after that, Dec 17 has to be removed from `data/analytics/website/days/` to be re-read.
- [ ] **The clock Worker** (`tools/cloudflare-rebuild/`) is still in the personal account. Make a new GitHub token,
      deploy it in the church account, then delete the old Cron Trigger.
- [ ] **The contact form's Turnstile widget** is still the old one in the personal account, on purpose. Make a new
      widget in the church account; change `contact.form.turnstile` by PR; once it has published, set the Worker's
      `TURNSTILE_SECRET` and the Studio's Turnstile key together.
- [ ] **After a few quiet days, clean up the personal account:** the zone (Cloudflare marks it "Moved" and deletes it
      after 7 days), the old `stpeter-contact` and clock Workers, the old KV, the old Turnstile widget, and the old
      Analytics site once the Studio has what it needs from it.
- [ ] DNSSEC on in the church account, with the DS record at GoDaddy (optional).
