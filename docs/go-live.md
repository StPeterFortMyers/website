# Go-live: the new website at stpeterorthodoxchurch.com

The live site changes **only with Fr. Hans's blessing**. A person runs every step; Claude never publishes.
Allow 30 minutes, not during a service. Commands run on the laptop in `~/dev/website` unless marked **nucbox-01**.

Where things are:
- **Hosting:** Hostinger, through Fr. John's panel (mywebsitedashboard.com).
  - The login, port and website folder are in `data/site.production.toml` on the publishing machine (not in git).
    The commands below read them into `$HUSER` and `$HDIR`:
    ```bash
    HUSER=$(sed -n 's/^user *= *"\(.*\)".*/\1/p' data/site.production.toml)
    HDIR=$(sed -n 's/^dir *= *"\(.*\)".*/\1/p' data/site.production.toml)
    ```
  - **.htaccess support** must stay on.
- **Podcast files:** `https://podcasts.semantron.app/stpeter/` (Semantron decision 0048, moved 2026-12-05). Today
  `public_html/podcasts/.htaccess` on Hostinger redirects old addresses there: files 301, pages 302.

## A. Before the day (any time; nothing changes for visitors)

1. **Fr. Hans has reviewed** https://batt.org/stpeter-beta and given his blessing. His corrections are merged and
   published to the beta.
2. **Semantron 4.19.0 is installed.** In the Publisher, under Settings → Web host, a card called **Podcast pages**
   exists. Leave it on *Semantron builds them* until launch.
3. **Production settings:**
   ```bash
   cp site.production.example.toml data/site.production.toml
   grep -n -E "^(url|noindex|out|podcast_data|host|port|user|dir|production)" data/site.production.toml
   ```
   Expect `url = "https://stpeterorthodoxchurch.com"`, `noindex = false`, `out = "/work/out/production"`,
   `podcast_data = "https://podcasts.semantron.app/stpeter"`, the Hostinger host, port, user and folder, and
   `production = true`.
4. **Let the website's own key sign in to Hostinger.** It must be the website's key, never Semantron's.
   1. Show the public half:
      ```bash
      cat secrets/ssh/site_ed25519.pub
      ```
   2. In the hosting panel, go to the website → **Advanced → SSH access → SSH keys → Add**, and paste that one line.
5. **Trust Hostinger's server key once.**
   1. Add it:
      ```bash
      ssh-keyscan -p 65002 stpeterorthodoxchurch.com 2>/dev/null >> secrets/ssh/known_hosts
      ssh-keygen -lf secrets/ssh/known_hosts | grep -i 65002
      ```
   2. Compare the ED25519 fingerprint printed with the one the Publisher shows: Settings → Web host →
      st. peter (ssh) → **Server identity**. They must match. If they don't, stop.
6. **Dry run.** This copies nothing and lists what would change:
   ```bash
   docker compose run --rm -e SITE_CONFIG=/work/data/site.production.toml site publish --production --dry-run
   ```
   Expect a list of pages, `podcasts/.htaccess`, `.htaccess`, `robots.txt` and `sitemap.xml`, and no sign-in errors.

## B. Launch (one sitting)

1. **Back up what launch replaces** (both `.htaccess` files):
   ```bash
   D=$(date +%Y%m%d)
   for f in .htaccess podcasts/.htaccess; do
     docker compose run --rm -T --entrypoint ssh site -p 65002 -i /work/secrets/ssh/site_ed25519 -o IdentitiesOnly=yes \
       -o StrictHostKeyChecking=yes -o UserKnownHostsFile=/work/secrets/ssh/known_hosts \
       "$HUSER@stpeterorthodoxchurch.com" "cat $HDIR/$f" \
       > ~/stpeter-$(echo $f | tr / -)-backup-$D.txt
   done
   wc -c ~/stpeter-*-backup-$D.txt
   ```
   Both files should have a size above 0. Also take a backup in the hosting panel (**Daily backups → Back up now**,
   if offered).
2. **Semantron: the parish website shows the podcasts.**
   1. In the Publisher, go to **Settings → Web host → Podcast pages**, choose *The parish website shows them*, and
      enter `https://stpeterorthodoxchurch.com/podcasts`. Save.
   2. Wait for the `podcasts.semantron.app` sync to report "Transferred …".
3. **Publish the live site:**
   ```bash
   docker compose run --rm -e SITE_CONFIG=/work/data/site.production.toml site publish --production
   ```
   Type `stpeterorthodoxchurch.com` when asked. Nothing is deleted on the host: WordPress's files stay where they are,
   and so do its pictures in `wp-content/`, which old newsletters link to. The new `.htaccess` puts the new pages first.
4. **Flush the cache** in the hosting panel (Dashboard → **Flush cache**).
5. **Check from outside:**
   ```bash
   for u in "" podcasts/ podcasts/live/ podcasts/homilies-of-father-hans/ our-story/ newsletter/ what-to-expect/; do
     curl -s -o /dev/null -w "%{http_code}  /$u\n" "https://stpeterorthodoxchurch.com/$u"; done
   for u in podcasts/feeds/homilies-of-father-hans.xml podcasts/episodes/homilies-of-father-hans/Homilies-0086.mp3; do
     curl -sI "https://stpeterorthodoxchurch.com/$u" | grep -i -E "^HTTP|^location"; done
   curl -s https://podcasts.semantron.app/stpeter/feeds/homilies-of-father-hans.xml | grep -o -E '<link>[^<]*' | sed -n 2,3p
   ```
   Expect:
   - **Pages:** all `200`, with no redirects.
   - **The feed and the MP3:** `301` to `podcasts.semantron.app/stpeter/…`.
   - **The feed's links:** `https://stpeterorthodoxchurch.com/podcasts/homilies-of-father-hans/…`.
6. **Look at it** on a computer and on a phone:
   1. Open the home page, What to Expect, the Newsletter, and About.
   2. Play the newest homily.
   3. Open the Live page.

## C. If something is wrong: put WordPress back

1. On Hostinger, rename the new home page out of the way, then put the two backups back:
   ```bash
   S="docker compose run --rm -T --entrypoint ssh site -p 65002 -i /work/secrets/ssh/site_ed25519 -o IdentitiesOnly=yes -o StrictHostKeyChecking=yes -o UserKnownHostsFile=/work/secrets/ssh/known_hosts $HUSER@stpeterorthodoxchurch.com"
   $S "mv $HDIR/index.html $HDIR/index.html.new"
   $S "cat > $HDIR/.htaccess" < ~/stpeter-.htaccess-backup-$D.txt
   $S "cat > $HDIR/podcasts/.htaccess" < ~/stpeter-podcasts-.htaccess-backup-$D.txt
   ```
2. In the Publisher, set **Podcast pages** back to *Semantron builds them*.
3. Flush the cache, and check that the home page is WordPress again.

## D. After

- **Leave `podcasts/.htaccess` in place for years.** It carries the 301s that keep old feed and audio links working.
  The site writes it on every publish.
- **Week of launch:**
  - Confirm the feed address in Apple Podcasts Connect and Spotify for Creators.
  - Submit `https://stpeterorthodoxchurch.com/sitemap.xml` in Google Search Console, if the parish uses it.
- **Retire WordPress** once the new site has run well for a few weeks. An old WordPress on the account is the
  likeliest way into it.
  1. **Pictures:** copy the pictures the newsletters use (367 in December 2026) out of `wp-content/uploads/` into the
     site's own content, resized and without location data, and point the newsletters at them (with decision 0051's
     move of the newsletters into GitHub). Then nothing needs `wp-content/`.
  2. **Old addresses:** from Hostinger's access log, find WordPress addresses still visited (`/feed/`, `/?p=…`, old
     post links) and add redirects to the new pages or the newsletter.
  3. **With Fr. John:** take a Hostinger backup and keep it; then delete WordPress's files (`wp-admin/`,
     `wp-includes/`, `wp-content/`, `wp-*.php`, `index.php`, `xmlrpc.php`), its database and its admin accounts.
  4. **In the panel:** switch off what only WordPress used (LiteSpeed's WordPress cache, Object Cache). Keep
     **.htaccess support** on.

## Launched
- **2026-12-05, 23:45:** published from lt-paul by Paul with Fr. Hans's blessing; checks in B5 all passed (pages
  `200`, `/our-clergy/` `301` to About, feed and MP3 `301` to podcasts.semantron.app, feed links on the parish site,
  the newest homily played). B2 (Semantron's Podcast pages) was done **after** the publish, so the old page redirect
  never sent visitors in a loop; do it in that order if this is ever repeated.
- Until decision 0051 is built, publish the live site by hand after each new homily (B3), then flush the cache.
