# St. Peter the Apostle Orthodox Church: website

The website of St. Peter the Apostle Orthodox Church, Fort Myers, Florida, an Antiochian Orthodox parish:
**https://stpeterorthodoxchurch.com**. Owned by the parish; how it works is decided in
[`docs/decisions/`](docs/decisions/).

This repository is public: it holds the site's code, design and fixed words, and nothing private. The newsletters,
parish pages and announcements live in the parish's private `stpeter-content` repository. History before
2026-12-06 is in the private `website-archive`.

**Working on it with Claude?** Claude reads [`CLAUDE.md`](CLAUDE.md) first: the parish's facts, voice and look, and
how changes are made.

## Who does what
- **Fr. Hans and Paul co-own it.** Fr. Hans has the final word on what it says; Paul runs it day to day and merges
  changes.
- **Fr. Hans writes the newsletter** with Claude, in `stpeter-content`. An issue goes on the website when he says
  "publish it".
- **Helpers** propose changes here as pull requests; Paul merges them. `main` changes only through a pull request.

## How it fits together
One small Python program builds the whole site as plain files, in one design.

| Page | Comes from |
|---|---|
| `/` home; `/what-to-expect/`, `/about/`, `/give/`, `/contact/` | `content/stpeter/home.json` + the calendar (this week) |
| `/calendar/` | the parish calendar (this month and the next three, a month at a time) |
| `/podcasts/`, `/podcasts/<show>/`, `/podcasts/<show>/<episode>/` | Semantron's feeds and transcripts at podcasts.semantron.app |
| `/podcasts/live/` | Semantron's `live/status.json` + the calendar |
| `/newsletter/`, `/<issue>/`, `/<page>/` | `stpeter-content` (newsletters, pages, announcements) |

Audio, artwork and transcripts stay at `https://podcasts.semantron.app/stpeter/`. Semantron never changes this
website; it publishes the data and tells GitHub when something changed (Publisher 4.20, since 2026-12-06).

## How the live site is updated
**GitHub builds and publishes it** (decision 0051):
- when the parish calendar changes (a Cloudflare clock looks every 15 minutes) and four times a day (decision 0070),
- when `main` changes,
- when a newsletter or page is saved in `stpeter-content`,
- and right after Semantron publishes (a new homily, the live status).

A run copies only when something changed: a build identical to the live site ends after reading its sitemap, without
signing in to the web host. A build much smaller than the live site, or one made without the calendar, the live
status or a podcast feed, is refused, and nothing on the web host is ever deleted. In plain words:
[`docs/how-updates-reach-the-site.md`](docs/how-updates-reach-the-site.md). Setup, and what to do when something
goes wrong: [`docs/github-publishing.md`](docs/github-publishing.md).

**To take a page or a newsletter down**, set its `status` to `"withdrawn"` in `stpeter-content` (don't delete the
file: the page already on the web host would stay). It leaves the site and its address answers "gone" (decision
0058).

**By hand, if ever needed** (from a machine with `data/site.production.toml` and the website's own key):
```bash
docker compose run --rm -e SITE_CONFIG=/work/data/site.production.toml site publish --production
```
It asks for the domain to be typed. [`docs/go-live.md`](docs/go-live.md) is the launch runbook, with the way back.

## Work on it locally
Clone this repository and `stpeter-content` side by side:
```bash
git clone git@github.com:StPeterFortMyers/website.git
git clone git@github.com:StPeterFortMyers/stpeter-content.git
cd website
mkdir -p data out secrets/ssh
cp site.example.toml data/site.toml               # addresses only; nothing secret
echo 'PARISH_CONTENT=../stpeter-content' > .env    # where the newsletters and pages are
docker compose up -d --build site web              # builds now and every 5 minutes
open http://127.0.0.1:18790/stpeter-beta/
```
- `docker compose logs -f site` shows each build and any source that couldn't be reached (the last good copy is
  used).
- `out/site/build.json` lists what the last build found.

Without Docker:
```bash
python -m venv .venv && .venv/bin/pip install -r requirements.txt pytest    # Windows: .venv\Scripts\pip
PYTHONPATH=app .venv/bin/python -m sitebuild serve   # builds, rebuilds on changes, serves on 127.0.0.1:18790
```
`python -m sitebuild --help` lists every command.

**The beta** at https://batt.org/stpeter-beta/ is for showing a change before it goes live (`noindex` everywhere):
`docker compose run --rm site publish`. It needs the beta's login in `data/site.toml` and the site's own key in
`secrets/ssh/`.

## Editing
- **The site's words:** `content/stpeter/home.json`: the home page sections, the menu, the footer, each page's
  opening lines, Give and Contact.
  - Text may use `**bold**` and `[label](link)`.
  - A link can be `@calendar`, `@podcasts`, `@live`, `@newsletter`, `@give`, `@contact`, `@show:<slug>`,
    `@page:<slug>`, `#section`, or a full address.
  - `moved` sends a retired address to another page (301).
- **Look:** `app/sitebuild/static/site.css` (colours, fonts and sizes at the top) and `app/sitebuild/templates/`.
- **Newsletters and parish pages:** in `stpeter-content`, not here.

## What's next
Open work after the launch: [`docs/next-steps.md`](docs/next-steps.md).

## Tests
```bash
python -m pytest -q tests         # needs requirements.txt and pytest
```
They run on every pull request, and before every publish.

## Retired
The admin (decision 0046) was removed on 2026-12-12 under decision 0051: newsletters and pages are written in
`stpeter-content`. Its code is in this repository's history.
