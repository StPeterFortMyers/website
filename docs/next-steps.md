# Next steps

What is still open after the launch (2026-12-05) and the move to GitHub publishing (2026-12-06). Tick an item off
in the pull request that finishes it, with the date. Newest decisions win over this list.

- **Fr. Hans's punch list v.1 (2026-12-08):** [punch-list-v1.md](punch-list-v1.md), every item with its plan and status.
- **Prayer requests and the church's Cloudflare account (2026-12-19):** [status-prayers-and-cloudflare.md](status-prayers-and-cloudflare.md).

## Soon
- [ ] **Class notes and class videos (decision 0054).** The site shows them as soon as Semantron's JSON feeds carry
      them: install **Publisher 4.21.0** (Semantron decision 0051), let it write the feeds once, then open a past
      catechumen class on the website: under the description, **Watch on YouTube** (this class, all classes) and
      **Downloads** (the class notes). A class without them: check its files and video address in the Publisher (Files and Watch on
      switched on for the show).
- [x] **Two-factor sign-in for the organization** (required since 2026-12-06). Anyone added later must turn it on
      for their own account first.
- [ ] **Remove the Publisher's old destinations** (Semantron → Settings → Web host): the one that published into
      Hostinger's `podcasts/` folder, and the old beta podcast folder. Uploading to the first would overwrite the live
      site's `/podcasts/` folder and its redirects. Deleting a destination removes no files.
- [ ] **Downloads** (Semantron), all but one part done:
  - [x] Hostinger's export from 2026-12-05 07:51 onward converted and imported (2,107 lines, 31 audio requests).
  - [ ] Hostinger's export for 2026-12-03 to 2026-12-05 morning (the export stops at 10,000 lines; filter to
        `/podcasts/`), converted to `/stpeter/` addresses and imported with `import-log`.
  - [x] The podcast host logs podcasts.semantron.app since 2026-12-06 (support case): the Publisher reads
        `~/access-logs/podcasts.semantron.app-ssl_log` (and the http log) on every sync. The host's copy of the
        earlier log (2026-12-04 to 06 03:44) imported: 4,667 lines, 100 audio requests.
- [x] **The first automatic updates** (2026-12-06): Semantron's pings started four publish runs that day (the live
      status around Orthros, the stream ending and the next one set up, the homily), each on the site within minutes.
- [x] **Scheduled runs** (2026-12-12): GitHub skips most of its own scheduled runs; the Cloudflare clock (decision
      0059) replaced them as the regular rebuild, and GitHub's schedule stays only as a backup.

## This month
- [x] **Set up the Cloudflare clock** (decision 0059; checked 2026-12-16): runs with reason "Cloudflare clock
      (1-56/5 * * * *)" appear every 5 minutes. About 3 in 10 stop because Hostinger is slow to answer the first check
      (`docs/github-publishing.md`, "When something goes wrong"); watch whether that grows.
- [ ] **Fr. Hans's first newsletter with Claude**, in `stpeter-content` (its `CLAUDE.md`), on the beta first. Then
      the weekly routine: a draft, his corrections, "publish it".
- [x] **Remove the old admin** (decision 0051; done 2026-12-12): its code (`app/sitebuild/admin/`, `uploads.py`, its tests), the
      `admin` service in `docker-compose.yml`, `ADMIN_*` settings. The laptop's `data/content/` stays as a backup
      until then; `stpeter-content` is the record.
- [ ] **The Live page checks for itself:** read `live/status.json` in the visitor's browser, so "Live now" and
      "Next" are right to the minute between builds.
- [ ] **Official portraits** of Metropolitan SABA and Bishop NICHOLAS for About (ask the Archdiocese and the
      Diocese; don't copy photos from other websites), and whether any of Fr. Hans's longer biography from the old
      Our Clergy page belongs on About.
- [ ] **Confirm the podcast's new feed address** in Apple Podcasts Connect, Spotify for Creators and Amazon Music.
- [ ] **Google Search Console** (if the parish uses it): submit `https://stpeterorthodoxchurch.com/sitemap.xml`.
- [ ] **A Hostinger login for GitHub that reaches only the website folder** (decision 0051 point 4), so the
      publishing key can never touch the rest of the hosting account.

## In a few weeks
- [ ] **Retire WordPress** (`docs/go-live.md`, "Retire WordPress"): move the newsletter pictures out of
      `wp-content/uploads/` into `stpeter-content`, redirect old WordPress addresses still visited, remove WordPress
      with Fr. John (backup first), and switch off the panel's WordPress-only settings.
- [ ] **Old podcast files on Hostinger:** the copies Semantron put in `public_html/podcasts/` before 2026-12-05 are no
      longer served (the redirect sends feeds and audio to podcasts.semantron.app). Remove them, keeping the website's
      own podcast pages and `podcasts/.htaccess`.
- [ ] **The beta** (batt.org/stpeter-beta): keep it for previews, or take it down.

## Later
- [ ] **St. Paul's web company:** a one-page guide to showing St. Paul's podcasts and live stream from
      podcasts.semantron.app (on hold while St. Paul uses Libsyn).
- [ ] **Renew the tokens** before 2027-12-06: `stpeter-content ping` (in `stpeter-content`) and `semantron ping` (in
      the Publisher). GitHub emails before they expire.
