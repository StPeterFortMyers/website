# 0044. The Publisher builds the whole parish website, shown first as a beta

- **Status:** Accepted; points 1–3 replaced by [0045](0045-a-separate-site-container-builds-the-parish-website.md)
- **Date:** 2026-12-04

## Context
stpeterorthodoxchurch.com is two sites in one. WordPress (an old Genesis theme, recently reset, with leftover demo
pages) serves the parish pages, the calendar and Fr. Hans's weekly newsletter. The Publisher serves `/podcasts/` and
the Live page, and dresses them in the WordPress banner, menu and footer (parish branding) so they look like part of
it. The result looks dated, is hard to navigate, and lets a WordPress reset break the parish's front door.

The person the site most needs to serve is someone who has read about Orthodoxy and is about to visit for the first
time. They need the service times, the address, what will happen, and to know they are welcome. A one-page design for
that visitor exists (Paul, 2026-12-04; in the style of smoekc.org, firstthings.com and americansupra.com).

The Publisher already builds static pages, keeps them current, and copies them to the web host safely
(destinations, Publisher 3.x). The Recorder already reports the coming week's services from the parish calendar
(0001, 0021). WordPress's REST API is open, so its content can be copied out cleanly: 53 newsletters (2009-03-28 to
2026-11-23) and about 20 real pages among 69 (the rest are theme demos and the retired Charitable pages).

Replacing the parish's website needs Fr. Hans's blessing.

## Decision
1. **The Publisher builds the whole parish website** as static pages, in one design, with no WordPress:
   - **Home**, written for the first-time visitor: welcome, this week's services, what to expect, common questions,
     what Orthodoxy is about, Fr. Hans, the address and map.
   - **Newsletter:** each weekly issue as a page, newest first, with an archive. Written in the portal.
   - **Parish pages** (Our Story, Clergy, Worship, Sacraments, the Creed and prayers, Glossary, and others the
     parish keeps), edited in the portal.
   - **Calendar:** the coming services from the Recorder's schedule (0021), plus a link to the full parish calendar.
   - **Podcasts and Live** move into the same design: the same header, menu, footer and type. Feed addresses,
     GUIDs, episode and audio addresses don't change.
2. **Who edits.** Newsletters and pages are written in the portal by people with the Editor role (Fr. Hans or whoever
   he names). Nothing is posted without a person pressing Publish (charter 3).
3. **One import from WordPress.** Newsletters and the chosen pages are copied once through the REST API, with their
   pictures, keeping their slugs so old links can be redirected. WordPress itself is not changed by the import.
4. **Beta first.** The new site is built to a **beta address on the batt.org host at JaguarPC**, for Paul to polish
   and then show Fr. Hans and the parish council. It uses St. Peter's saved `batt.org (ssh)` destination (its key
   and approved server identity, as in 0043) with its own folder, `public_html/stpeter-beta/`, served at
   `https://batt.org/stpeter-beta/`. That destination is never made active for the beta, so the parish's active
   destination, its folder and its podcast pages don't change:
   - Every page and link uses the beta address. Search engines are told not to index it (`noindex`, `robots.txt`).
   - **No podcast feeds are published on the beta.** Audio and artwork are linked from the live site, not copied.
     (batt.org already served a test feed once, `batt.org/homilies`; the beta doesn't touch that folder.)
   - Files are added and replaced in the beta folder only; nothing is deleted elsewhere on the host.
   - The live site (WordPress and `/podcasts/`) is untouched while the beta is up.
5. **Cut-over only with Fr. Hans's blessing.** Then the new site is made active at stpeterorthodoxchurch.com,
   WordPress's old addresses are redirected to their new pages (`/category/news/`, each newsletter, each kept page),
   and WordPress's files and database are kept, backed up and verified, until the parish agrees they can go
   (charter 8).

## Notes
- **Builds on:** 0001 (calendar), 0021 (Live page, schedule report), the Publisher's destinations and parish
  branding (branding becomes the new design rather than WordPress pictures around the podcast pages).
- **Contracts:** none change. The Recorder's schedule report is already in `contracts/`.
- **Order of work:** (a) the new design for Podcasts and Live, (b) Newsletter with the import, (c) parish pages and
  the home page, (d) beta destination and review, (e) cut-over and redirects. Each is its own pull request and
  Publisher release.
- **Open:**
  - Whether the beta later gets its own name (e.g. a `stpeter.batt.org` subdomain in cPanel) instead of the folder.
    The folder needs no DNS change, so it comes first.
  - ~~Sunday Orthros: 08:15 or 08:30?~~ Settled 2026-12-04 (Paul): Orthros is at 08:15, as the calendar says.
  - Which WordPress pages carry over (Paul and Fr. Hans to choose from the list of 69).
  - St. Paul (Naples): the same pages could serve any parish later; out of scope here.

Accepted by Paul, 2026-12-04.
