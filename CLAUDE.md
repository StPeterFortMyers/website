# St. Peter website: instructions for Claude

This repository is the website of **St. Peter the Apostle Orthodox Church**, Fort Myers, Florida, an Antiochian
Orthodox parish. It is co-owned by **Fr. Hans Jacobse** (pastor) and **Paul Batt**. Paul runs it day to day and
merges changes; Fr. Hans has the final word on what it says. Others in the parish help through pull requests. Read `README.md` and `docs/decisions/` before changing how it works.

## Who reads it
Write first for someone who has read about Orthodoxy and is coming to St. Peter for the first time, then for the
parish. The voice is the parish's own: warm, plain, unhurried, never salesy, never talking *at* "visitors like you".

## Getting the facts right
- **Never state a parish practice, time, name or number you haven't been given.** Ask. Pages written from outside a
  parish get small things wrong (e.g. Fr. Hans asks first-time visitors to stand, and always adds that if you don't
  want to be introduced, you don't have to).
- Sunday: **Orthros 8:15 am, Divine Liturgy 9:30 am**, then fellowship hour. Saturday Great Vespers 5:30 pm.
  Everything else comes from the parish Google Calendar: it is the source of truth (decision 0001 in Semantron).
- The Divine Liturgy is usually that of St. John Chrysostom (c. 400); St. Basil's on ten days a year.
- Address: 7470 Hickory Drive, Fort Myers, FL 33967. Office: (239) 221-7537. People reach Fr. Hans by email at info@stpeterorthodoxchurch.com
  (and the Contact page's note). **Never publish his cell number or invite texting him** (asked 2026-12-05).
- When drawing the Orthodox cross, the lower bar rises to the viewer's left.

## Look (Fr. Hans)
- **Consistency across every page:** the same blue gradient band, gold label and ivory title open each page;
  the same buttons, rules and spacing everywhere. Don't give one page its own style.
- **Rich blue and gold on ivory**, with **gradients**. Headings and reading text in a book serif (Palatino and its
  kin), everything else in the reader's system font; no font is downloaded. Colours, fonts and sizes live at the
  top of `app/sitebuild/static/site.css` (decision 0048; Georgia throughout before that).
- Short pages: say less, link to depth.

## Working here
- **One branch and pull request per change.** Never push to `main`. The PR says what changed, why, how it was
  tested and what wasn't. Wording changes in `content/stpeter/home.json` are changes too.
- **A change to how the website works** (where content comes from, who can edit, hosting) starts as a record in
  `docs/decisions/` (copy `TEMPLATE.md`).
- **Run the tests** before every PR: `python -m pytest -q tests`. Look at the pages you changed (desktop and phone).
- **Never publish.** GitHub publishes the live site from `main` (decision 0051, blessed by Fr. Hans); `site publish`
  by hand is for people. Never run the publish workflow, change its secrets or the `production` environment.
- **No secrets** in git: SSH keys, passwords, `data/`, `secrets/`, `.env`. Run `tools/check-secrets.sh` before
  committing. **This repository is public**: no logins, hostnames of private machines, private contact details or
  drafts, in files or in workflow output. **Pictures:** the site's own design pictures (hero, Fr. Hans, the mark)
  are in `content/stpeter/assets/`; keep each under 1 MiB. No audio, video or other large files.
- **Newsletters, parish pages and announcements** live in the private `stpeter-content` repository (its own
  `CLAUDE.md`), not here.

## Where things are
- `content/stpeter/home.json`: the home, What to Expect, About, Give and Contact pages' words; the menu, footer, podcast links
  and the lines that open the Calendar, Listen, Live and Newsletter pages (`heads`).
- `app/sitebuild/`: the builder (`build.py` gathers, `pages.py` renders), one small module per source
  (`podcasts.py`, `schedule.py`, `live.py`), `publish.py`, `templates/` and `static/`. The old admin was
  removed (0051): newsletters and pages are edited in `stpeter-content`.
- `.github/workflows/publish.yml` builds and publishes the live site; `docs/github-publishing.md` explains it.
- The podcasts, live stream and services come from **Semantron's public output** (feeds, `status.json`) and the
  calendar; this repository never changes Semantron.
  `docs/how-updates-reach-the-site.md` explains, in plain words, what podcasts.semantron.app gives this website and
  how updates reach it.
