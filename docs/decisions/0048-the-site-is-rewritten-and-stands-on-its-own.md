# 0048. The Site is rewritten, redesigned, and stands on its own

- **Status:** Proposed
- **Date:** 2026-12-05

## Context
The first version proved the idea (0044–0047) but was written quickly: it built only on Linux, carried its own HTML
cleaner, and still leaned on the previous website for content and links. The parish is leaving that website, and a
second person is now working on this one, on Windows.

## Decision
1. **Same shape, cleaner code.** Still one program that builds plain files from the Publisher's public output, the
   parish calendar and what the parish writes in the admin. Rewritten as small modules, one per job; every public
   address, `home.json`, `site.toml`, `data/content/` and the Docker set-up stay as they were, so an existing install
   keeps working after `git pull` and `docker compose up -d --build`.
2. **Nothing of the previous website remains.** The importer, its settings and the build-time rewriting of old links
   are removed. Newsletters and pages are whatever is in `data/content/`; pages can now be added and deleted in the
   admin. A link in stored text that starts with `/` is a page of this site. Episode and show pages name themselves
   as the canonical address.
3. **Safer by construction.** HTML is cleaned by `nh3` (the ammonia sanitizer) instead of our own code. The admin
   refuses everything without a sign-in unless a page is explicitly open, checks a token on every form, locks an
   account (not an address a visitor can fake) after five wrong passwords, sends a Content-Security-Policy, and
   listens on 127.0.0.1 unless told otherwise. Only web addresses are taken from feeds; YouTube addresses are built
   from a checked video id.
4. **Runs anywhere.** No Linux-only date formats or paths; `waitress` serves the admin in place of gunicorn;
   `site serve` builds and serves the site without Docker or nginx.
5. **New for visitors.** A Calendar page (the coming five weeks, with "add to your calendar"), the latest homily
   and a "live now" line on the home page, a phone bar for times, directions and texting Fr. Hans, print styles, a
   sitemap once the site is opened to search engines.
6. **The look is redrawn within Fr. Hans's rules** (blue and gold on ivory, gradients, the same band opening every
   page), with one change that needs his word: headings and reading text in a book serif (Palatino and its kin) and
   the rest in the reader's system font, where everything was Georgia. No font is downloaded.

## Notes
- Replaces the importing parts of 0044–0046. Dependencies: `beautifulsoup4` and `gunicorn` out; `nh3` and `waitress`
  in (`docker compose up -d --build` once).
- Before the previous website is switched off: stored newsletters and pages still show pictures served from its
  uploads folder. Those files must be copied into `data/media/` and the stored text pointed at them; this is a job
  on the machine that holds the parish's data, not part of this repository.
- The wording for the new Calendar page (`heads.calendar` in `home.json`) is new and needs Fr. Hans's eye.
