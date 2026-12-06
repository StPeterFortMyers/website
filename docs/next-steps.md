# Next steps

What is still open after the launch (2026-12-05) and the move to GitHub publishing (2026-12-06). Tick an item off
in the pull request that finishes it, with the date. Newest decisions win over this list.

## Soon
- [x] **Two-factor sign-in for the organization** (required since 2026-12-06). Anyone added later must turn it on
      for their own account first.
- [ ] **Remove the Publisher's old destinations** (Semantron → Settings → Web host): the one that published into
      Hostinger's `podcasts/` folder, and the old beta podcast folder. Uploading to the first would overwrite the live
      site's `/podcasts/` folder and its redirects. Deleting a destination removes no files.
- [ ] **Downloads** (Semantron):
  - [x] Hostinger's export from 2026-12-05 07:51 onward converted and imported (2,107 lines, 31 audio requests).
  - [ ] Hostinger's export for 2026-12-03 to 2026-12-05 morning (the export stops at 10,000 lines; filter to
        `/podcasts/`), converted to `/stpeter/` addresses and imported with `import-log`.
  - [ ] The podcast host writes no access log for podcasts.semantron.app: support case opened 2026-12-06. When it
        does, set that path in the Publisher (Web host → podcasts.semantron.app → Access logs), and import any older
        log they send. Until then "Read 0 log lines" in Activity and no new downloads counted.
- [ ] **Watch the first automatic updates.** After the next homily: the Publisher's Activity shows "Told the parish
      website to rebuild", a publish run with reason "Semantron: …" appears in Actions, and the homily is on the
      site a minute or two later. Same when a live stream ends and the next is scheduled.
- [ ] **Scheduled runs.** GitHub can take a while to start a new repository's scheduled runs: check that runs with
      event `schedule` appear every 15 minutes.

## This month
- [ ] **Slow the schedule** in `.github/workflows/publish.yml` from every 15 minutes to every few hours, once the
      Semantron and `stpeter-content` pings have worked for a week.
- [ ] **Fr. Hans's first newsletter with Claude**, in `stpeter-content` (its `CLAUDE.md`), on the beta first. Then
      the weekly routine: a draft, his corrections, "publish it".
- [ ] **Remove the old admin** (decision 0051): its code (`app/sitebuild/admin/`, `uploads.py`, its tests), the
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
