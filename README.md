# St. Peter Orthodox Church website

The website of St. Peter the Apostle Orthodox Church, Fort Myers, Florida: built in its own container, edited by the
parish in its admin, and owned by the parish (decisions in [`docs/decisions/`](docs/decisions/)).

**Working on it with Claude?** Claude reads [`CLAUDE.md`](CLAUDE.md) first: the parish's facts, voice and look, and
how changes are made (a branch and a pull request each; Fr. Hans has the final word; people publish, not Claude).

## Who does what
- **Fr. Hans and Paul co-own it** (both are Owners of the parish's GitHub organization, with equal rights).
- **Paul runs it day to day:** sets it up, reviews and merges changes, publishes.
- **Fr. Hans has the final word on what it says,** and writes the newsletter and announcements in the admin when
  he can; he needs to do nothing on GitHub for the website to keep running.
- **Helpers** are members with write access to this repository: they propose changes as pull requests (with Claude
  or by hand), and Paul merges them.

## How it fits together
One small Python program builds the whole site as plain files, in one design: home page, calendar, podcasts, live
stream, newsletter and parish pages. **The Publisher is not touched:** the Site reads its public feeds, transcripts
and `live/status.json` the way a podcast app does, and the services from the parish calendar's public iCal feed.

| Page | Comes from |
|---|---|
| `/` home; `/what-to-expect/`, `/about/` | `content/stpeter/home.json` + the calendar (this week) |
| `/calendar/` | the parish calendar (the coming weeks) |
| `/podcasts/`, `/podcasts/<show>/`, `/podcasts/<show>/<episode>/` | the Publisher's RSS feeds and WebVTT transcripts |
| `/podcasts/live/` | the Publisher's `live/status.json` + the calendar |
| `/newsletter/`, `/<issue>/`, `/<page>/` | written in the admin, kept in `data/content/` |

Audio, artwork and transcripts stay where the Publisher keeps them, at `https://podcasts.semantron.app/stpeter/`;
the Site has no feeds of its own. Where the container runs, a new episode shows up at the next build (every 5
minutes), and a change to the words, the pictures or anything written in the admin is built within seconds; the web
host changes only when it is published. **How new homilies reach the website, today and once GitHub publishes it
(decision 0051): [`docs/how-updates-reach-the-site.md`](docs/how-updates-reach-the-site.md).**

## Run it with Docker (lt-paul)

```bash
mkdir -p data out secrets/ssh
cp site.example.toml data/site.toml                       # addresses only; check them
docker compose up -d --build                              # builds now and every 5 minutes; serves it
open http://127.0.0.1:18790/stpeter-beta/
```

`docker compose logs -f site` shows each build and any source that couldn't be reached (the last good copy is used).
`out/site/build.json` lists what the last build found.

## Run it without Docker (Windows, macOS, Linux)

```bash
python -m venv .venv && .venv/bin/pip install -r requirements.txt pytest    # Windows: .venv\Scripts\pip
mkdir data && cp site.example.toml data/site.toml         # set content = "../content/stpeter", out = "../out"
PYTHONPATH=app .venv/bin/python -m sitebuild serve        # builds, rebuilds on changes, serves on 127.0.0.1:18790
PYTHONPATH=app .venv/bin/python -m sitebuild admin        # the admin side, on 127.0.0.1:8000
```

`python -m sitebuild --help` lists every command.

## The live site
stpeterorthodoxchurch.com has been this site since 2026-12-05 (decision 0050). GitHub builds and publishes it from
`main`, the newsletters and pages in the private `stpeter-content` repository, and Semantron's data (decision 0051;
setup and what to do when something goes wrong: [`docs/github-publishing.md`](docs/github-publishing.md)). Publishing
by hand from the laptop still works: `docker compose run --rm -e SITE_CONFIG=/work/data/site.production.toml site
publish --production`.

## Publish the beta (a person runs this)

The beta goes to `https://batt.org/stpeter-beta/` with the Site's **own** SSH key (never the Publisher's):

```bash
ssh-keygen -t ed25519 -N '' -C semantron-site -f secrets/ssh/site_ed25519
# add secrets/ssh/site_ed25519.pub in cPanel → SSH Access → Manage SSH Keys (Import, then Authorize)
ssh-keyscan -p PORT BETA-HOST > secrets/ssh/known_hosts      # check the fingerprint against cPanel's
docker compose run --rm site publish --dry-run
docker compose run --rm site publish
```

Files are added and replaced in `public_html/stpeter-beta/` only; nothing is deleted. Every page says `noindex`,
and `robots.txt` keeps search engines out.

## The live site (only with Fr. Hans's blessing)

`stpeterorthodoxchurch.com` is published from its own settings (`data/site.production.toml`, copied from
`site.production.example.toml`) into Hostinger's website folder, and only with `--production` and the domain typed
(decision 0050). Follow [`docs/go-live.md`](docs/go-live.md) step by step: before the day, launch, the way back.
The admin's Publish button never publishes the live site, and no settings publish into the podcast's folder.

## The admin side (decision 0046)

Where Fr. Hans (and whoever he names) writes the newsletter and keeps the website:
**http://127.0.0.1:18791/admin/** on the machine that runs the Site.

**The first time,** the admin shows a setup page. It asks for a one-time code, which is in the admin's log
(without Docker: printed where `python -m sitebuild admin` was started, and kept in `data/admin/setup-code`):

```bash
docker compose logs admin | grep "setup code"
```

The first person becomes an **Admin**. Everyone else is added on **People**:
- **Admins** can do everything, including publishing and adding people.
- **Editors** write and edit, but can't publish or manage people.

A new person gets a temporary password, shown once, and chooses their own at first sign-in. Anyone changes their
own name and password under **Account**. Accounts from before roles existed are Admins. (`site add-user <email>`
still works from the command line, and makes an Admin.)

- **Newsletter:** *Start a new issue* fills the week's services from the parish calendar and ticks the announcements
  that are current. Write the saint or feast, check the rest, add the readings, *Preview*, *Put on the website*.
- **Announcements:** written once with the dates they run; each new issue starts with the current ones, and any can
  also show a line on the home page. A published issue keeps its announcements as they read that day.
- **Pages** (Our Story, Worship, …): add, edit, hide or delete. The **home page** basics (Sunday times, the lines
  under them, pictures).
- **Publish** sends the website to the web host (it builds first). Drafts never leave the admin.
- Only the last 12 months of newsletters are on the website (`newsletter_months` in site.toml); older issues stay in
  the admin, and their addresses send visitors to the newsletter page.

It listens on 127.0.0.1 only. To use it from another computer, put a tunnel with its own sign-in in front of it
(e.g. Cloudflare Access); set `SITE_ADMIN_SECURE=1` in `.env` when it is reached over https. Content is kept in
`data/content/` and `data/media/`: back these up with `data/`.

## Updating

`git pull` is the whole update: the container reads its code and the words from this folder, and builds again
within seconds of a change. Then `docker compose run --rm site publish` copies the result to the beta (it builds
first). `docker compose up -d --build` is only needed when `Dockerfile` or `requirements.txt` change.

## Editing

- **The site's words:** `content/stpeter/home.json` (the menu, footer and each page's opening lines too). `home.sections` lists what the home page shows, in order;
  `pages` makes other pages from the same sections (What to Expect, About). Sections: `week`, `cards`, `welcome`,
  `expect`, `questions`, `orthodoxy`, `pastor`, `links`, `listen`, `visit`, `photos`, `quote`. Text may use `**bold**` and `[label](link)`; links can be
  `@calendar`, `@podcasts`, `@live`, `@newsletter`, `@give`, `@contact`, `@show:<slug>`, `@page:<slug>`, `#section`, or a full address.
  `give` and `contact` are the Give and Contact pages (each exists only while its words do); `newsletter.signup.url`
  is where to sign up for the newsletter by email, once the parish has a mailing service.
- **Look:** `app/sitebuild/static/site.css` (colours, fonts and sizes at the top), `app/sitebuild/templates/`.

## Tests

```bash
python -m pytest -q tests         # needs requirements.txt and pytest
```
