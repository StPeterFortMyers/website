# 0062. The "Write to Fr. Hans" form sends through a Cloudflare Worker

- **Status:** Proposed (punch list H1; Jason chose the Worker, 2026-12-15)
- **Date:** 2026-12-15

## Context
The Contact page's form (0049) writes nothing anywhere: its button opens the reader's own email app with the note
filled in. Fr. Hans asked for "a mail form instead of it opening up the user's client" (punch list H1). On a phone
without a mail app set up, or a computer using webmail, the button does nothing useful, and the reader has to copy
the address by hand.

The website is static files, so a form needs something to receive it. H1 weighed three ways: the Church Studio, a
PHP script on the web host, and a form service. The Studio would have to be reachable from the internet, which it
is not today. PHP on the host puts code and a mail login next to the site. A form service hands the parish's
messages to another company, which 0049 avoids.

The parish already has a Cloudflare account (Web Analytics, 0053; the clock Worker, 0059). A Worker there can
receive the form without opening any of the parish's own machines to the internet.

## Decision
1. **A second Cloudflare Worker receives the form** at one address (e.g. `/contact` on a `workers.dev` or
   parish subdomain) and does one thing: checks the message and emails it to info@stpeterorthodoxchurch.com.
   It is separate from the clock Worker (0059) and shares no keys with it.
2. **It keeps nothing.** No database, no log of messages, no copy. The message exists only in the parish inbox,
   as before. The Worker's own logs record that a request came and whether it was sent, never what it said.
3. **The form asks for:** name (required), email for the reply (required), phone (optional), what it is about (the
   present topic menu), the note (required), and a box **"For Fr. Hans only"**. A ticked box puts
   "For Fr. Hans only" at the start of the email's subject, so whoever opens info@ knows to leave it for him. It is a
   label on the email, not a lock: the page says so plainly (wording for Fr. Hans to approve).
4. **The reply goes to the writer.** The email comes from the Worker's sending address, with the writer's address
   as Reply-To, so Fr. Hans answers with one click.
5. **It cannot be turned against anyone** (asked by Jason, 2026-12-15). These are requirements, not options; the
   Worker is not built or switched on without every one, and each has a test:
   - **One fixed recipient.** The "to" address is set in the Worker's settings, never read from the form. Nothing
     a visitor sends can change who receives mail, so the form cannot be used to send mail to anyone else.
   - **No mail to the writer.** No confirmation or auto-reply goes to the address typed in, so the form cannot be
     used to flood a stranger's inbox by typing their address. The thank-you is shown on the page only.
   - **No header injection.** The reply address must be one plain email address (checked, no line breaks, no
     commas, under 254 characters); name and topic are stripped of line breaks and control characters before they
     touch the subject. The topic must be one of the menu's own choices. Nothing else from the form goes into a
     header.
   - **Plain text only.** The email is sent as plain text, never HTML, so a note cannot carry hidden links, images,
     tracking pixels or scripts into the parish inbox. Notes with more than a few links are refused.
   - **Bots are stopped before anything is sent:** Cloudflare Turnstile (free, no puzzles for most readers, no
     tracking cookies) checked on the server for every post, including that its token is fresh, used once, and was
     issued for this site and this form; a hidden field people never fill in; and a post that comes faster than a
     person could type is refused.
   - **Limits:** each field has a length limit (the note at most a few thousand characters, the whole post a few
     KB); a rate limit per visitor (a few a hour) and an overall ceiling per day, above which the Worker stops
     sending and answers "please email us directly" until the next day. A flood costs the parish at most one day's
     ceiling of emails, and nothing else.
   - **Narrow doors:** only `POST` to the one address; only form or JSON bodies; only from the parish's own pages
     (Origin checked, CORS limited to the site); every other request gets 404, like the clock Worker.
   - **Nothing to steal.** The Worker stores no messages (point 2) and holds two secrets that can only verify
     Turnstile and send to info@. Its Cloudflare API token, if any, is limited to this Worker. It uses no outside
     code libraries, so there is no package to be poisoned.
   - **An off switch.** Paul, Jason or Fr. Hans's helper can disable the Worker in Cloudflare in one click; the page
     then falls back to showing the address (point 6). Cloudflare's daily email to the account shows if the
     ceiling was hit.
   - **Honest limit:** a person typing by hand can still send one unpleasant note, as they can by email today.
     These measures stop the form from being automated or used against third parties; they don't vet what people
     write.
6. **The page still works without it.** The email address and phone stay on the Contact page. If the script is off,
   the Worker can't be reached or sending fails, the reader sees the message they wrote, kept on the page, with the
   address to send it to themselves. Nothing typed is lost.
7. **Amends 0049:** point 2 ("the site sends and keeps nothing") becomes "the site sends one thing, a note to the
   parish, and keeps nothing"; point 7 gains Turnstile's script, loaded on the Contact page only.
8. **Keys:** the Turnstile secret and the sending setup are Worker secrets, never in this repository. Added to
   0051's table of keys: *Contact Worker · the Worker's secrets · send a note to info@, nothing else*.
9. The code and setup go in `tools/cloudflare-contact/`, beside `tools/cloudflare-rebuild/`. Free plan.

## Notes
- **To confirm before building:**
  - **How the Worker sends mail.** Cloudflare's own sending (the `send_email` binding, to an address verified in
    Email Routing) needs the domain's DNS on Cloudflare; the web host (Hostinger) may hold it today. If moving DNS is
    not wanted, the alternative is a transactional mail service used only for sending (the message passes through it
    but is not stored as a form service would). Jason or Paul to say which.
  - **Who reads info@.** If anyone besides Fr. Hans reads that inbox, "For Fr. Hans only" needs Fr. Hans's say on
    whether a label is enough or those notes should go to an address only he reads.
  - **Wording** of the form, the "For Fr. Hans only" line and the thank-you: Fr. Hans to approve.
- Replaces H1's choice of the Church Studio: the Studio stays private, and needs no decision of its own for this.
- The form still never invites texting Fr. Hans (`contact.sms` stays empty); the phone field is for the parish to
  call back if the writer prefers.
- Depends on 0053 and 0059 (the Cloudflare account). Built only after this record is accepted.
