# 0051. GitHub builds and publishes the website; Father writes the newsletter with Claude; the admin retires

- **Status:** Accepted: Paul and David agreed, and Fr. Hans gave his go-ahead on 2026-12-06 (reported by Paul)
- **Date:** 2026-12-05

## Context
Since Semantron decision 0048, the Publisher only publishes St. Peter's data at
`https://podcasts.semantron.app/stpeter/` (feeds, audio, `live/status.json`). It no longer writes into the parish
website. The website reads that data and the parish calendar when it **builds**, then **publishes** to Hostinger.

Today both happen on one laptop in Docker (0045): a person publishes, and the admin (0046), where newsletters and
pages are written, runs there too. If the laptop is off, the site stops changing; on 2026-12-05 the beta showed a
finished stream until someone published by hand. The pages and newsletters exist only in that laptop's `data/`.

The parish must manage its own website without depending on one person's machine, and Semantron must never manage
parish websites. Putting the admin on the web was considered (a server, or a hidden `/admin/` page that saves to
GitHub) and set aside: each needs a sign-in that leads to write access, which is too much to secure for a parish
(Paul, 2026-12-05). Fr. Hans will have Claude installed in the week of 2026-12-07.

## Decision
1. **Two repositories in the parish's GitHub organization:**
   - **`website`** holds the code and design and is **public**: nothing in it is private, a public repository gets
     GitHub's protections free (point 4) and unlimited build minutes, and other parishes can start from it.
     **It starts with a clean history:** a new public repository made from `main` as one first commit. This
     repository is **not** made public: its history holds Fr. Hans's former cell number and old settings examples. It
     stays private, renamed `website-archive`, for the record.
   - **`stpeter-content`** (new, **private**) holds the newsletters, parish pages, announcements and their pictures,
     moved from the laptop's `data/content/` and `data/media/`. It is their backup and their history.
2. **GitHub builds and publishes the site.** A workflow in `website` builds from `stpeter-content`,
   podcasts.semantron.app and the calendar, and publishes to Hostinger over SSH (`publish.py` rules unchanged: add
   and replace, never delete, never the `podcasts/` folder). It runs:
   - when `stpeter-content` changes (a newsletter or page is saved),
   - when Semantron pings it (point 3),
   - when a change is merged into `main`,
   - every few hours as a catch-up (calendar changes), and from a **Run now** button.

   Runs close together become one. It publishes only when the pages changed.
3. **Semantron pings the website after it publishes** (a new episode, a new live status). This needs a Semantron
   decision and release first: a per-parish setting, "after publishing, notify this address", that sends a ping and
   nothing else. Until then the catch-up runs cover it, and the Live page reads `live/status.json` in the visitor's
   browser, so "Live now" and "Next" are right to the minute.
4. **Publishing guards itself:**
   - `main` changes only through a pull request (a branch ruleset); changes to `.github/` and `publish.py` need a
     co-owner's review (code owners).
   - The Hostinger key is a new key used only by GitHub, kept in a protected environment that only `main` can use.
   - Better still, the key belongs to a Hostinger login that reaches **only the website folder** (an FTP/SFTP
     account limited to `public_html`), so a leaked key could never touch the rest of the hosting account.
   - The build keeps the last good data between runs and **refuses to publish** a site noticeably smaller than the
     last one (fewer episodes, missing pages, no calendar).
5. **Every key or token does one thing:**

   | Key or token | Kept in | Can do |
   |---|---|---|
   | Hostinger SSH key | `website`, protected environment, `main` only | publish to Hostinger |
   | Content read access | `website` secrets | read `stpeter-content`, never write |
   | Content's ping | `stpeter-content` secrets | start the website build, nothing else |
   | Semantron's ping | the Publisher's secrets, per parish | start the website build, nothing else; expires yearly |
   | Contact Worker (0062) | the `stpeter-contact` Worker's secrets | verify Turnstile and send a note to the parish inbox, nothing else |
6. **Fr. Hans writes the newsletter with Claude.** He asks Claude for the week's issue; Claude drafts the four parts
   (the saint or feast, the week's services from the parish calendar, the current announcements, the readings),
   shows it, and saves it to `stpeter-content`. Pages and announcements are changed the same way.
   - **A newsletter goes public only when Fr. Hans says so.** Until then it is saved as a draft. Claude carries out
     his decision; it never decides to publish.
   - His GitHub access is to `stpeter-content` only. Others who help get the same, and their issues wait for his
     approval if he wishes.
   - `stpeter-content` has its own `CLAUDE.md`: the newsletter's format, the parish voice, the facts never to guess,
     and never his cell number.
   - Pictures are resized and stripped of location data when saved; the parish's photo consent practice applies.
   - He can see a draft on the beta before he says publish.
7. **Words and design** still change only by a pull request to `website`'s `main`, with Fr. Hans's blessing.
8. **The admin retires** once the move is done: its code leaves the repository, and nothing about the website takes
   a sign-in on the web. **Two-factor sign-in** is required for every member of the organization.

## Notes
- **Replaces:** 0046 (the admin) entirely; 0045's container that builds every 5 minutes, for the live site (the
  container stays for working on the site locally); the `CLAUDE.md` rules that admin content lives in `data/content/`
  and admin pictures in `data/media/`.
- **Why two repositories (2026-12-06):** on GitHub's free plan only a public repository gets branch rules and
  protected environments; anyone who can write to a repository can change its workflows and so use its keys. Keeping
  the words (Fr. Hans, through Claude) in their own private repository means his access, and his Claude's token, can
  never reach the code or the Hostinger key. One private repository would leave Fr. Hans's blessing unenforced. Paul
  and David agree.
- **Order:** (1) the new public `website` made with a clean history, rulesets, environment and code owners set,
  two-factor required, this repository archived; (2) `stpeter-content` created and filled from
  the laptop; (3) the workflow, publishing to the beta first; (4) the Semantron decision and release for the ping;
  (5) Fr. Hans's first newsletter with Claude, on the beta; (6) the live site switched to GitHub, the admin removed.
- **Until then** the live site is published from the laptop by a person (0050, `docs/go-live.md`), and newsletters
  are written in the admin there.
- **To check first:** Hostinger accepts SSH from GitHub's servers (with the beta).
- **After launch:** retire WordPress with Fr. John; keep `wp-content/uploads/`, which old newsletters link to.
- **Semantron is unchanged** by this record; its ping is its own decision.
