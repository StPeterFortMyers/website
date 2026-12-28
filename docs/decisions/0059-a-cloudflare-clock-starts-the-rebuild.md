# 0059. A Cloudflare Worker is the website's clock

- **Status:** Proposed (code review of 2026-12-12, item 8; Paul chose Cloudflare)
- **Date:** 2026-12-12

## Context
Decision 0051 has GitHub build and publish the website: when `main` changes, when `stpeter-content` or Semantron
pings it, and on GitHub's own schedule, every 15 minutes, to catch what nothing pings about: changes to the parish
calendar, and the day turning over (the home page's "Today" and "Coming up" are set when the site is built).

GitHub runs schedules on a best-effort basis and drops runs when it is busy. From 2026-12-06 to 2026-12-12 it
started 12 scheduled runs, about two a day, not 96. On the morning of 2026-12-12 the live home page still said
"Today: Dec 11".

The Publisher could ping on a timer too, but it has nothing to do with the calendar, and it depends on one
computer being on.

## Decision
1. **A Cloudflare Worker with a Cron Trigger starts the `publish` workflow every 15 minutes** (minutes 1, 16, 31
   and 46, so a run follows local midnight within a minute), through GitHub's "run workflow" API, like the pings.
2. **Its only key is a fine-grained GitHub token that can only start workflows in this repository** (Actions: Read
   and write), kept as a Worker secret and renewed yearly. The Worker has no public address and answers any web
   request with 404. Added to 0051's table of keys: *Cloudflare clock · the Worker's secrets · start the website
   build, nothing else; expires yearly*.
3. **GitHub's own schedule stays in `publish.yml` as a backup**; the pings are unchanged.
4. It runs on Cloudflare's free Workers plan (96 requests a day of 100,000), in the account that has the Web
   Analytics (0053). The code and setup are in `tools/cloudflare-rebuild/`.

## Notes
- **Changed by 2026-12-16:** the Worker's Cron Trigger runs every 5 minutes (`1-56/5 * * * *`, 288 requests a day),
  not 15. `tools/cloudflare-rebuild/` and the docs now say so; the decision above is otherwise unchanged.
- Replaces 0051's "every few hours as a catch-up" and next-steps' "slow the schedule": the clock is the regular
  rhythm.
- Publishing rules are unchanged: nothing is deleted, and a much smaller build is refused.
- 2026-12-15: a run copies only when the build differs from the live site (its fingerprint, in `sitemap.xml`), so
  the clock's runs cost the web host one web request each and an SSH sign-in only when something changed
  (`docs/github-publishing.md` §7).
- **2026-12-27:** 0070 changes point 1 (when the clock starts a run) and point 3 (GitHub's own schedule: once a day).
