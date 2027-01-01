# GitHub publishes the website: setup (decision 0051)

`.github/workflows/publish.yml` builds the site from this repository, `StPeterFortMyers/stpeter-content`,
podcasts.semantron.app and the parish calendar, and publishes it to Hostinger. This page sets it up once. Commands
run on the laptop in `~/dev/website`; a co-owner runs them. Never paste a private key into a chat or an issue.

## 1. Protections
```bash
R=StPeterFortMyers/website
# The key may only be used by a run from main:
gh api -X PUT repos/$R/environments/production --input - <<'EOF'
{"deployment_branch_policy": {"protected_branches": false, "custom_branch_policies": true}}
EOF
gh api -X POST repos/$R/environments/production/deployment-branch-policies -f name=main -f type=branch
# main changes only through a pull request; no force-push, no deleting it:
gh api -X POST repos/$R/rulesets --input - <<'EOF'
{"name": "main", "target": "branch", "enforcement": "active",
 "conditions": {"ref_name": {"include": ["~DEFAULT_BRANCH"], "exclude": []}},
 "rules": [{"type": "deletion"}, {"type": "non_fast_forward"},
           {"type": "pull_request", "parameters": {"required_approving_review_count": 0,
             "dismiss_stale_reviews_on_push": false, "require_code_owner_review": false,
             "require_last_push_approval": false, "required_review_thread_resolution": false}}]}
EOF
```
In the browser: the organization's **Settings → Authentication security → Require two-factor authentication**.

## 2. The Hostinger key that only GitHub uses
```bash
ssh-keygen -t ed25519 -N '' -C website-github -f ~/website-github-key
cat ~/website-github-key.pub     # add this line in the hosting panel → Advanced → Remote access → Add SSH/SFTP key,
                                 # named website-github
gh secret set HOSTING_SSH_KEY --env production -R $R < ~/website-github-key
grep 65002 secrets/ssh/known_hosts | gh secret set HOSTING_KNOWN_HOSTS --env production -R $R
gh secret set SITE_PRODUCTION_TOML --env production -R $R < data/site.production.toml
shred -u ~/website-github-key    # GitHub has it now; the laptop keeps its own key for publishing by hand
```
The settings file holds addresses and the hosting login, no passwords; it is a secret only so it stays out of the
public repository. If you change `data/site.production.toml`, set it again.

## 3. Read-only access to the newsletters and pages
```bash
ssh-keygen -t ed25519 -N '' -C website-build -f ~/content-deploy-key
gh repo deploy-key add ~/content-deploy-key.pub -R StPeterFortMyers/stpeter-content --title "website build (read-only)"
gh secret set CONTENT_DEPLOY_KEY --env production -R $R < ~/content-deploy-key
shred -u ~/content-deploy-key ~/content-deploy-key.pub
```

## 4. Try it
```bash
gh workflow run publish.yml -R $R -f dry_run=true -f reason="first test"
sleep 5; gh run watch -R $R "$(gh run list -R $R -w publish -L 1 --json databaseId -q '.[0].databaseId')"
```
A dry run signs in to Hostinger, builds and lists what it would copy; it copies nothing. Then, with Fr. Hans's
blessing (given 2026-12-06), the first real run: the same with `-f dry_run=false`. Check the site as in
`docs/go-live.md` B5.

## 5. Saving a newsletter starts a build
In `stpeter-content`, `.github/workflows/ping-website.yml` asks this workflow to run on every change to `main`. It
needs a token that can only start workflows here:
1. GitHub → your picture → **Settings → Developer settings → Fine-grained tokens → Generate new token**.
2. Resource owner **StPeterFortMyers**; **Only select repositories → website**; permission **Actions: Read and
   write** (nothing else); expiry one year. Name it `stpeter-content ping`.
3. `gh secret set WEBSITE_DISPATCH_TOKEN -R StPeterFortMyers/stpeter-content` and paste it.

Semantron's ping (a new homily, the live status) is the same kind of token, made separately and kept in the
Publisher; that comes with its own Semantron decision and release.

## 6. The clock: when the calendar changes, and four times a day
A Cloudflare Worker reads the parish calendar every 15 minutes and starts this workflow only when an event changed; at
12:01 and 6:01, am and pm, it starts it whatever happened (decision 0070). GitHub's own schedule, once a day, is a
backup. The Worker's token is the same kind as the pings' (Actions: Read and write on this repository only), named
`website clock (Cloudflare)`. Setup, checking and renewal: [`tools/cloudflare-rebuild/README.md`](../tools/cloudflare-rebuild/README.md).

## 7. Only what changed is copied
Every build writes a fingerprint of all the files it publishes at the end of `sitemap.xml`. Before copying, a run
reads the live site's sitemap over the web (as it does for the size check); when the fingerprints match, the live site
already is this build, and the run ends there, "Unchanged … Nothing was copied", without signing in to the web host.
When something did change, rsync compares the files by their contents (`--checksum`), so only the files that changed
are sent; the others on the web host are left as they are. `sitemap.xml` is copied last, by itself, once everything else
has arrived: a copy cut off midway leaves the old fingerprint in place, so the next run finishes the job.
So the clock's runs cost the host one small web request each, and the host sees an SSH sign-in only when a page,
a newsletter, the calendar, the live status or a podcast actually changed (Jason, 2026-12-15: the many sign-ins were
likely what made Hostinger turn some of GitHub's machines away). `--force` copies anyway.

## When something goes wrong
- **A run says "Four machines in a row got no answer":** Hostinger doesn't answer some of the machines GitHub hands
  out, mostly those at Amazon (AWS), which GitHub began using on 2026-10-28. Of 1,000 runs from 2026-12-24 to 27,
  147 failed, 142 of them at Amazon. So a run first checks that the live site answers, and moves to another machine
  up to three times. Four without an answer is rare: check that the website is up. Nothing was copied; the next
  clock run tries again.
- **A run says it couldn't read the live site's sitemap.xml:** the host answered at first and then stopped. Nothing
  was copied; the next run tries again. Only worth a look if it keeps happening.
- **A run says the build is much smaller than the live site:** a source (the feeds, the calendar) was down. Nothing
  was copied; the next run tries again. If the smaller site is right (pages were retired on purpose), run it by hand
  once with `--force`, from the laptop: `docker compose run --rm -e SITE_CONFIG=/work/data/site.production.toml site
  publish --production --force`.
- **A run says it couldn't read the parish calendar, the live status or a podcast feed:** that source was down (or
  answered with something else) and GitHub has no earlier copy, so publishing would have blanked the week's services,
  the Live page or a show. Nothing was copied; the next run tries again. Each address is tried twice before it counts
  as down. If it stays down for hours, check the address in `SITE_PRODUCTION_TOML`; `--force` by hand publishes
  without it.
- **A run says a file in the parish's content can't be read:** the last change in `stpeter-content` left a newsletter, a
  page, an announcement or the settings with a mistake in its JSON, often a missing comma or quotation mark. Nothing is
  published until it is corrected, calendar changes included. The message gives the folder, line and column, but not the
  file's name, because these logs are public; building on the laptop names it. Saving the corrected file starts a new run.
- **To stop automatic publishing at once:** Actions → publish → **Disable workflow**, or delete the `website-github`
  key in the hosting panel. Publishing by hand from the laptop keeps working.
- **Later, stronger:** give GitHub a Hostinger login that reaches only the website folder, so its key can never touch
  the rest of the hosting account (0051 point 4).
