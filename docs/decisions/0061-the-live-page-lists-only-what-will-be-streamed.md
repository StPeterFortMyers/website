# 0061. The Live page lists only what will be streamed, and more past services

- **Status:** Accepted (Jason for Fr. Hans, 2026-12-15)
- **Date:** 2026-12-15

## Context
"Coming up" on the Live page is the week from the parish calendar: every service and event, also those that won't
be streamed (a Parish Council meeting, a brotherhood, "No Weddings Allowed"). Fr. Hans, through Jason: list only what
will be live streamed, under "Upcoming live streams", and show more past services, more pleasingly than a list of
titles.

Semantron knows what will be streamed: the Recorder's schedule. Since Semantron decision 0058 (Publisher 4.25.0)
`live/status.json` carries `streams` (what is live or will be streamed in the next 7 days) and `recent` (the last
24 past services, with Semantron's own copy of each thumbnail).

## Decision
1. **Upcoming live streams.** When `status.json` has `streams`, the Live page lists only the calendar's services that
   start within 15 minutes of a stream, under "Upcoming live streams". A stream the calendar doesn't have is listed
   with Semantron's name for it. Commemorations stay on the days listed; events over several days are left out.
   An empty `streams` says "No live streams are planned this week."
2. **Fallback.** Without `streams` (an older Publisher, or the Recorder's schedule hasn't reached it in a day, or
   `status.json` couldn't be read), the page shows the calendar's week under "Coming up", as before. It never goes
   blank because Semantron is behind.
3. **Recent services** are cards with Semantron's thumbnail, the service's name and date: eight at first, "Show more"
   for the rest (up to 24). Pressing one plays it in the player at the top, as before. No image comes from YouTube
   until a visitor presses play. Without `recent`, the three of `past` are shown as before.
4. The Calendar page and the home page's week are unchanged.

## Notes
- Built in `app/sitebuild/live.py` (`read`, `streamed`), `pages.py`, `templates/live.html`, `static/site.css` and
  `site.js`.
- Matching is by start time, not title: the calendar's and the Recorder's titles differ. One exception (2026-12-15,
  seen in the first real `status.json`): a stream may carry the next service too, e.g. "Orthros and Divine Liturgy"
  from 8:15 covers the 9:30 Liturgy. A later service that day, within 3 hours of the stream's start, is kept when
  its title is in the stream's name.
- 2026-12-18 (Semantron decision 0060, Recorder 3.25.0, Publisher 4.27.0): each stream may name its calendar `parts`
  (their starts). When it does, the services whose start is a part's start are the ones streamed, whatever their
  names (Nativity Orthros 8:00 and the Nativity Divine Liturgy 9:00 on December 25, which the name rule missed); the
  rules above stay for a stream without parts. `streams` now reaches a month ahead, and the Calendar also marks what
  was streamed (from `recent`). The mark is the lamp alone, "Live stream" for screen readers (Jason).
