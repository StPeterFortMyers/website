# 0070. The website is published when something changed, not every 5 minutes

- **Status:** Proposed
- **Date:** 2026-12-27

## Context
The clock (0059) started the publish workflow every 5 minutes, 288 times a day. Of 1,000 runs from 2026-12-24 to 27,
147 failed, nearly all because Hostinger didn't answer GitHub's machine, and each failure sends an email. Of 250
successful runs looked at, 5 changed more than the calendar, home and live pages, and Semantron's message had started 4
of those 5. Homilies, live streams, newsletters, pages and changes to the site already start their own runs. Only the
calendar and the day turning over have nothing to announce them.

## Decision
1. **The clock looks at the parish calendar itself, every 15 minutes,** and starts a run only when something the website
   shows of an event has changed. It asks Google, never the web host.
2. **Four runs a day happen whatever changed:** 12:01 am, 6:01 am, 12:01 pm and 6:01 pm in Fort Myers. The first turns "Today" over;
   all four catch a message that went astray.
3. **GitHub's own schedule stays as a backup, once a day.**
4. The messages from Semantron and `stpeter-content`, and runs when `main` changes, stay as they are.
5. The clock keeps one thing: a code (a hash) of the calendar last published, in Cloudflare KV. It holds no names or
   events.

## Notes
- **What is given up:** if a message from Semantron is lost, the site catches up within six hours instead of 5
  minutes. The clock went to 5 minutes so the site would follow soon after a live stream ends; Semantron's message is
  now relied on for that. Check it after a service.
- Expected: roughly 5 to 15 runs a day.
- Changes points 1 and 3 of 0059. Built in `tools/cloudflare-rebuild/`. It takes effect when the Worker is updated in
  Cloudflare, not when this is merged.
