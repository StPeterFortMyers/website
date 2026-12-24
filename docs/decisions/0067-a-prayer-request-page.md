# 0067. An "Ask for Prayers" page; requests reach the Church Studio encrypted

- **Status:** Accepted (Jason and Fr. Hans, 2026-12-19)
- **Date:** 2026-12-19

## Context
Today a prayer request is one topic on the Contact form (0062): a free note emailed to info@. Fr. Hans keeps the
names by hand and, until now, the prayer list was printed in every newsletter on the website.

Jason looked at how Vatopedi, Valaam and St. Anthony's take prayer requests online and proposed a page of its own to
Fr. Hans. Fr. Hans answered on 2026-12-19:

- **Names are no longer listed on the website.** The prayer list goes out in the newsletter email only; the lists are
  removed from the issues already published (`stpeter-content` PR #5).
- **Names are read at the next four Sunday Divine Liturgies**, then drop off; to continue, send them again.
- **Orthodox and non-Orthodox are kept apart** (required by Metropolitan Saba): only the order in which we pray differs.
- **He reads the list on Sundays only**, printed that morning.
- **He keeps six lists:** Living Orthodox, Living non-Orthodox, Reposed Orthodox, Reposed non-Orthodox, Permanent
  Orthodox, Permanent non-Orthodox. The form takes the **living only**; he adds the reposed and permanent names
  himself, so the form never lists names of people the parish doesn't know.

He also gave the page's words (below). Jason decided that no email goes to the person who asks (as 0062 point 5),
and that requests are encrypted, sent to Cloudflare and picked up by the Church Studio, which manages the lists.

## Decision
1. **A page of its own, "Ask for Prayers"** (`/prayers/`), in the menu and linked from the Contact page; the Contact
   form's "A prayer request" topic points there. The page has the site's usual band and look.
2. **The form asks for:**
   - names of the **living**, one per field, each marked **Orthodox** or **non-Orthodox** (no default: the person
     must choose). "+ Add a name" adds a field; at most 10 names, each at most 60 characters, letters and common
     punctuation only. First (baptismal) names are enough, as the old newsletter said.
   - the requester's name (required), so Fr. Hans knows who asked; their email (optional), for the parish to reply
     if needed. Neither is shown anywhere.
   - nothing else: no reposed names, no notes, no choice of Liturgy, no offering. **The page says nothing about the
     reposed** (Fr. Hans, 2026-12-19): the reposed list is St. Peter's own and those who asked him personally, and
     advertising it would draw names that belong with their own parishes.
   *Amended by 0069 (2026-12-23):* each name is also marked **living or reposed**; names of the reposed sent here are
   read for four Sundays and then drop off, like the living. Points 3 and 5 change to match.
3. **Fr. Hans's words above the form:** *"Prayer for those we love is important, and prayers in the Church are
   particularly strong. The names you submit will be read at the next four Divine Liturgies on Sunday. If you would
   like them to be read longer, please send us another request after the fourth Sunday. Please indicate if the person
   for whom you are requesting prayers is Orthodox or non-Orthodox. We pray for everyone; only the order in which we
   pray differs."* (From his note; "after the fourth Sunday" in place of "after 30 days", confirmed 2026-12-19.)
4. **Which Sundays.** A request received before **Sunday 00:00, Fort Myers time** is read from that Sunday; one
   received on a Sunday starts the next Sunday (Fr. Hans prints the list Sunday morning). The Worker works out the
   four dates and sends them with the request, so the page and the Studio always agree.
5. **What the person sees after sending** (no email is sent to them): Fr. Hans's acknowledgement, *"Thank you for
   submitting the names of your loved ones who need prayer. The prayers begin this coming Sunday and will continue
   for the three weeks that follow. God bless you."* ("who need" for "who needs", confirmed 2026-12-19), followed by the four dates and the names as sent, grouped
   Orthodox / non-Orthodox, with a Print button. The names come from the page itself, not from the server.
6. **A third Cloudflare Worker, `stpeter-prayers`,** at `https://prayers.stpeterorthodoxchurch.com/send` (its own
   custom domain, since 0062's Worker holds `forms.`; no keys shared with it). It has **every protection in 0062 point 5**: one fixed
   destination, no mail to anyone, Turnstile, the hidden field, Origin and method checks, length and rate limits,
   a daily ceiling, no outside libraries, an off switch. It never sends email at all.
7. **Encrypted at the door, read only in the Studio.**
   - The Worker encrypts each checked request with the Studio's **public key** (ECDH P-256 + HKDF-SHA-256 +
     AES-256-GCM, Web Crypto)
     and stores only the ciphertext in a KV namespace (`INBOX`), each entry expiring after **14 days**.
   - The private key exists only in the Studio's vault. Cloudflare, the Worker, this repository and anyone who
     reads the KV see only ciphertext; a stolen Worker secret can't read a request.
   - The Studio collects the entries **outbound** (it stays unreachable from the internet), with a Cloudflare API
     token limited to reading and deleting that one namespace, and deletes each entry once it is stored. Studio
     decision 0021 says what happens next.
   - Worker logs record that a request came and was stored, never names.
8. **If the Studio is down,** requests wait encrypted for up to 14 days; Fr. Hans's printout says when the Studio
   last collected, so a gap is noticed. If the Worker is off, the page says to email info@ instead.
9. **Amends 0062:** the "A prayer request" topic leads to this page; 0062's Worker is otherwise unchanged. Added to
   0051's table of keys: *Prayers Worker · its secrets (Turnstile; the Studio's public key is not secret) · store
   encrypted requests, nothing else*.

## Notes
- Built in `tools/cloudflare-prayers/` (Worker, tests, setup) and the page (`prayers.html`, `site.js`, words in
  `home.json` under `prayers`). Free plan: KV writes are well within its daily allowance.
- **Not built until accepted** by Jason, with Fr. Hans's approval of the words (points 3 and 5).
- **Names from this form never go into the newsletter**, email or website (Fr. Hans, 2026-12-19); they are read at
  the Liturgy only.
- Built in the church's own Cloudflare account, once the parish's Cloudflare setup has moved there.
- Depends on 0059/0062 (Cloudflare account, forms domain) and Church Studio 0021.
