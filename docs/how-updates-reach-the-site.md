# How new homilies reach the website

Plain words, for the parish and anyone helping. The details are in decision 0051 and Semantron's decision 0048.

## podcasts.semantron.app is a storeroom, not a website

Semantron records and prepares Fr. Hans's homilies and the classes. It keeps everything for St. Peter's podcasts in
one place, `https://podcasts.semantron.app/stpeter/`:

- **the podcast feed**: every homily and class, with titles, dates and descriptions. Apple Podcasts, Spotify and the
  other apps read it (`feeds/<show>.xml`);
- **a copy of the feed made for websites** (`feeds/<show>.json`);
- **the recordings**: audio, artwork and transcripts;
- **the live status**: whether a service is streaming now, or which one is next (`live/status.json`).

It holds no pages and no design. Nobody visits it: a browser that opens it is sent to St. Peter's website. How the
homilies look is up to this website alone.

**Semantron never changes this website** and has no password to it. It fills the storeroom, and (once built) sends a
short "something's new" message. That's all.

## What happens when a new homily is posted

### Since 2026-12-06 (decision 0051)

1. Semantron puts the new homily in the storeroom: the audio and an updated feed. Podcast apps pick it up there.
2. **Semantron sends GitHub a short "something's new" message** (Semantron decision 0049, Publisher 4.20, working
   since 2026-12-06). It carries no content; it only asks GitHub to rebuild.
3. **GitHub rebuilds the website** from this repository: it reads the storeroom (homilies, live status), the parish
   calendar (services) and the newsletters and pages (the private `stpeter-content`), and makes every page in
   St. Peter's design.
4. GitHub sends the changed pages to the church's web host (Hostinger). Usually within a minute or two of the homily
   being published, it is on stpeterorthodoxchurch.com with its own page and player. The same for the next live
   stream.

GitHub also rebuilds whenever the site's code or a newsletter or page changes. A small Cloudflare clock (decision 0070)
looks at the parish calendar every 15 minutes and asks for a rebuild only when an event has changed. It also asks for
one four times a day (just after midnight, 6 am, noon and 6 pm), so that "Today" turns over and a message that went
astray is caught up within six hours. A rebuild that finds nothing new copies nothing.

Publishing by hand from the laptop still works (`docs/go-live.md`), and nobody needs to. Setup and what to do when
something goes wrong: `docs/github-publishing.md`.

## Why it is built this way

- **Nobody's computer has to be on** (once 0051 is built): GitHub does the work, under the parish's own account.
- **The website stays St. Peter's.** Semantron fills the storeroom and nothing more.
- **Safe:**
  - The web host's key is kept in GitHub's secret storage and used only to publish, only from `main`.
  - A broken or much smaller build is refused, not published; so is one made while the calendar, the live status or
    a feed couldn't be read.
  - Every change is recorded and can be undone.
  - Two-factor sign-in for everyone in the parish's GitHub organization.
- **The words stay Fr. Hans's.** Homilies, the live stream and the calendar flow in by themselves; what the site
  *says* changes only by a pull request, with his blessing.

## The old podcast addresses

Before 2026-12-05 the podcast lived at `stpeterorthodoxchurch.com/podcasts/`. Those file addresses (feeds, audio,
artwork, transcripts) now move for good (301) to the same paths on podcasts.semantron.app, so old links and podcast
apps keep working. The site writes that rule into `/podcasts/.htaccess` on every publish.
