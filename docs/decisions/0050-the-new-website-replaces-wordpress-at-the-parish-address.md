# 0050. The new website replaces WordPress at stpeterorthodoxchurch.com

- **Status:** Accepted: Fr. Hans gave his blessing on 2026-12-05. Launched 2026-12-05 at 23:45.
- **Date:** 2026-12-05

## Context
The beta at https://batt.org/stpeter-beta is ready for Fr. Hans to review. The parish address still serves WordPress
from Hostinger (Fr. John's panel). Since 2026-12-05, the podcast's files live at
`https://podcasts.semantron.app/stpeter/` (Semantron decision 0048). A hand-made `public_html/podcasts/.htaccess`
on Hostinger redirects the old addresses there: files 301, pages 302. That only works because **.htaccess support**
was switched on in the panel.

Semantron's own decisions use 0048 too. In this repository, 0048 and 0049 are the rewrite and its new pages; this
record is 0050.

## Decision
1. **On launch day the Site publishes into Hostinger's website folder** (its `public_html`, named in `data/site.production.toml`), with
   its own SSH key and its own settings file (`data/site.production.toml`, not in git).
   - It builds into its own folder (`out/production`), so the beta is never touched.
   - Nothing on the host is deleted. WordPress's files stay, and so do the pictures in `wp-content/uploads/` that old
     newsletters link to. The new `.htaccess` puts `index.html` ahead of WordPress's `index.php`.
2. **Publishing the live site takes a person asking twice:**
   - the settings say `production = true`;
   - the command says `--production`;
   - the domain is typed to confirm.

   Without production settings, the Site refuses a website's main folder. It always refuses the podcast's folder.
3. **The Site writes `/podcasts/.htaccess` itself.** The old feed, audio, artwork, transcript and status addresses
   move for good (301) to `podcast_data`. The podcast pages are served from here.
4. **The order and the way back are in `docs/go-live.md`:**
   - before the day: blessing, keys, dry run;
   - launch: backups, then Semantron's *Podcast pages* to the parish website, then publish, flush the cache, checks;
   - rollback: rename `index.html`, put the backups back.

## Notes
- Depends on Semantron 4.19.0 (the *Podcast pages* setting) being installed.
- WordPress addresses the new site has no page for show the new site's 404. The pages the parish keeps were imported
  with their old addresses (decision 0045); since 0048 they are whatever is in `data/content/`.
- Retiring WordPress entirely, and removing the old podcast files from `public_html/podcasts/`, are later steps with
  Fr. John.
