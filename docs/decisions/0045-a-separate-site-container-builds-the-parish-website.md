# 0045. A separate Site container builds the parish website; the Publisher doesn't change

- **Status:** Accepted
- **Date:** 2026-12-04

## Context
0044 has the Publisher build the whole parish website. Paul (2026-12-04) asked instead for a new container that takes
what the Publisher already publishes and builds the new website around it, so that the running Publisher (semantron.app,
the podcast pages, the feeds, the Live page) is not affected while the website is designed, reviewed and blessed.

Everything the website needs from the suite is already public, at stable addresses the Publisher keeps for podcast
apps: each show's RSS feed (episodes, audio, artwork, transcripts), the transcripts themselves, and the Live page's
`status.json`. The coming services are in the parish's Google Calendar (0001), which is public.

## Decision
1. A new component, **Site** (`site/`), builds the parish website as static files in its own container: a home page
   for the first-time visitor, the podcasts and episodes, the live stream, the newsletter and the parish pages, in the
   design of 0044.
2. **It only reads the Publisher's public output**, over HTTPS, like any podcast app: the feeds, transcripts and
   `live/status.json`. It never calls the Publisher's API, never holds a Publisher token, never writes to `public/`
   or to the Publisher's database. The Publisher's code, image and configuration don't change.
3. Audio, artwork and transcripts are **linked from the live site**, not copied. The website has no podcast feeds of
   its own: subscribers stay with the Publisher's feeds, whose addresses never change.
4. The week's services come from the **parish calendar's public iCal feed** (0001: the calendar is the source of truth).
5. Newsletters and parish pages are copied once from WordPress's REST API into `site/` content files (HTML, cleaned).
   How new newsletters are written is decided later (0044 open item).
6. The beta rules of 0044 stand: built first for `https://batt.org/stpeter-beta/`, `noindex`, copied with the Site's
   **own** SSH key into its own folder (never the Publisher's key or destination), nothing deleted elsewhere. The live
   site changes only with Fr. Hans's blessing, and a person runs every publish (charter 3).
7. Locally (lt-paul) the container serves the built site on `127.0.0.1:18790` for review.

## Notes
- **Replaces** 0044 points 1–3 (the Publisher builds, the portal edits, the import is done by the Publisher). 0044's
  beta and cut-over rules (4, 5) and its open items stay.
- **Contracts:** none. The Site depends only on public formats: RSS 2.0 with the iTunes and Podcasting 2.0
  namespaces, WebVTT, `live-status/1` (the Publisher's own `status.json`) and iCalendar.
- **The Publisher keeps feeding the site.** The Site rebuilds on a timer (every few minutes) from the feeds,
  `status.json` and the calendar, so an episode approved and published in the Publisher appears on the website at
  the next build with no one touching the Site. The Live page also reads `status.json` in the visitor's browser
  every minute once both are on the same address.
- **At the cut-over (its own decision, with Fr. Hans's blessing):** the Site publishes automatically after each
  build, and the Publisher stops uploading its own HTML pages under `/podcasts/` while it keeps publishing the feeds,
  audio, transcripts, artwork and `live/status.json` at the addresses it uses now. That needs a small Publisher
  setting; until then the Publisher is unchanged.
- **Later:** whether the Site moves into the Publisher after the cut-over, or stays its own container.

Accepted by Paul, 2026-12-04.
