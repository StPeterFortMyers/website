# 0063. Subscribing to St. Peter News stays on the Newsletter page

- **Status:** Accepted (Jason, 2026-12-16; built in PR #81)
- **Date:** 2026-12-16

## Context
The parish sends *St. Peter News* with Mailchimp. 0049 left room for a link to the mailing service
(`newsletter.signup.url`), but nothing was set, so the website offered no way to subscribe. Mailchimp's own signup page
(`eepurl.com/hvjMLL`) works and was restyled on 2026-12-16 to the site's colours and Georgia, with double opt-in on.
Jason would like people to subscribe without leaving the website.

Three ways were weighed:
- **A link to Mailchimp's page:** nothing changes on the site, but the reader leaves it.
- **Mailchimp's embed code:** keeps the reader here, but runs Mailchimp's script and stylesheet on the page and
  brings their look, against "the same look on every page".
- **A Worker with a Mailchimp API key:** most control, but Mailchimp keys cannot be limited: one key reads every
  subscriber and can send campaigns, and new keys expire yearly. Too much to put behind a public form.

## Decision
1. **The Newsletter page has its own small subscribe form**, just under the band (the band carries no buttons, asked
   2026-12-15): an email box and the gold "Get it by email" button, and one line under it. In the site's own look; no
   Mailchimp script, stylesheet or font.
2. **It sends only the email address**, and Mailchimp's hidden trap field, to the parish audience's public signup
   address (`newsletter.signup.action`: the audience's two public ids, no key). Mailchimp's signup address answers with a
   short reply when given a callback name (`c`), which the page shows in its own words: "Almost there: please check
   your email…", "You're already on the list", or "That didn't go through". Mailchimp's own wording is never put on
   the page.
3. **Mailchimp keeps the list safe:** double opt-in (nobody is added until they click the email), its bot trap and its
   own checks. Nothing on the website stores an address.
4. **It never strands anyone:** without the script the page shows the gold button to Mailchimp's own page instead;
   with it, if Mailchimp doesn't answer in 8 seconds, refuses the reply script, or asks for its own robot check, the
   reader is taken to that page. The footer keeps its "Get it by email" link there too.
5. **Amends 0049:** point 3's link stays (the footer and the fallback); point 7 gains, on the Newsletter page only and
   only when someone presses the button, one reply script from `list-manage.com`.

## Notes
- **The trade-off we accept:** the reply is a script from Mailchimp's address that runs on our page once, when someone
  subscribes. Mailchimp's own embed code has worked this way for years, but it is not a documented API: on
  2026-12-16 the old `/subscribe/post-json` address was gone (404) and the callback answered from `/subscribe/post`
  instead. If Mailchimp changes it again, the fallback (point 4) sends readers to Mailchimp's page, and the page can
  go back to the plain button by emptying `newsletter.signup.action`.
- **Checked 2026-12-16** without adding anyone: an address with no "@" sent to the parish audience came back with
  Mailchimp's error through the callback.
- Email only: Mailchimp requires only the address; first and last names can be given on Mailchimp's page or later.
- **Live and tested 2026-12-16:** a real subscription from the Newsletter page showed "Almost there" in place and
  the confirmation email arrived. Mailchimp's restyled signup form (the fallback) is published.
- **The name is *St. Peter News*** (Jason, 2026-12-16), on the website and in Mailchimp: the form, the response
  emails' header, and the audience name, which shows in the confirmation emails' subject.
- **Wording** (the line under the box and the three answers) is for Fr. Hans to approve.
- To turn it off: empty `newsletter.signup.action` (the button to Mailchimp's page remains), or empty both
  `action` and `url` (no signup at all).
