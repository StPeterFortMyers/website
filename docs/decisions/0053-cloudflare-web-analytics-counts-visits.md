# 0053. Cloudflare Web Analytics counts visits

- **Status:** Proposed (asked for by Paul/Jason, 2026-12-08; Fr. Hans to be told before the token is set)
- **Date:** 2026-12-08

## Context
The parish wants to know whether the website is read: how many visits, which pages, where readers come from
(the newsletter, search, Facebook), on phones or computers. The Church Studio already reports on the newsletter's
email (Mailchimp); the website has nothing. The site is static files on Hostinger, so there is no server log we
can read, and Hostinger pointed us to Cloudflare for this.

Decision 0049, point 7, says "no tracking, nothing downloaded from elsewhere". That was about not following
people and not leaning on other companies' scripts; counting visits in aggregate is a narrower thing, but it does
add one script from elsewhere, so it is decided here rather than slipped in.

## Decision
1. **Cloudflare Web Analytics, by its script ("beacon"), with no change to DNS or hosting.** The site stays on
   Hostinger exactly as published by GitHub (0051). Cloudflare's free Web Analytics sets **no cookie**, keeps
   nothing on the reader's device, does not fingerprint, and reports only totals (visits, page views, pages,
   referrers, countries, device and browser kinds, page speed). It is not used for advertising.
2. **One line in every page's head, only when it should count.** `home.json` → `site.analytics.cloudflare` holds
   the site token Cloudflare gives (32 hexadecimal characters; it is public by nature, as it is in every page).
   Empty, or not a well-formed token, means no script at all. The beta and previews (noindex) are never counted.
   The script loads as a module (deferred), so pages read and work without it, and readers who block it are simply not counted.
3. **This amends 0049, point 7** to: no library, no tracking of people, nothing downloaded from elsewhere *except
   Cloudflare's cookieless counting script*; the site's own script stays under 3 KB compressed.
4. **The Church Studio reads the numbers** through Cloudflare's Analytics API with a read-only token kept in the
   Studio's vault (Studio decision 0015) and shows them on a Website tab of its Analytics page. Nothing about
   the website's visitors is kept in this public repository.

## Notes
- Turning it on: create the site in Cloudflare (Web Analytics → Add a site → stpeterorthodoxchurch.com, "manual
  setup" with the JS snippet), copy the token, and set it in `home.json` by pull request. Turning it off is the same
  in reverse: empty the token.
- If the parish later moves the domain's DNS to Cloudflare (proxied), Cloudflare can add the same script by itself;
  then empty the token here so it is not counted twice.
- Cloudflare keeps the detailed data for about six months; the Studio keeps its own daily totals so the history
  lasts longer.
- Built in `app/sitebuild/pages.py` (`beacon`) and `templates/base.html`; tested in
  `tests/test_site.py::test_cloudflare_counts_only_the_live_site_and_only_with_a_token`.
