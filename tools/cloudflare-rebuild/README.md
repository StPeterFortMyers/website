# The website's clock (Cloudflare)

A small Cloudflare Worker that starts the website's `publish` workflow every 5 minutes (minutes 1, 6, 11 … 56;
decision 0059), so the site follows within minutes when a live stream ends or the calendar changes. GitHub's own schedule stays in `publish.yml` as a backup, but GitHub skips most of its
runs. Cloudflare's free Workers plan covers this: the clock makes 288 requests a day, against a free allowance of
100,000.

The Worker can do one thing: ask GitHub to run `publish` on `main`, as the newsletter and Semantron pings already do.
It answers any web request with "Not found".

## 1. A token that can only start the website's workflows
1. GitHub → your picture → **Settings → Developer settings → Personal access tokens → Fine-grained tokens →
   Generate new token**.
2. Name `website clock (Cloudflare)`; **Resource owner: StPeterFortMyers**; expiry **one year** (put the renewal
   date in the calendar).
3. **Repository access → Only select repositories → website**.
4. **Permissions → Repository permissions → Actions: Read and write.** Nothing else.
5. Generate, and copy the token (it is shown once). If the organization asks for approval of the token, approve it
   under StPeterFortMyers → Settings → Personal access tokens → Pending requests.

## 2. The Worker, in the Cloudflare dashboard
1. Sign in to Cloudflare (the account that has the Web Analytics). **Compute (Workers) → Workers & Pages → Create →
   Start with Hello World**. Name it `stpeter-website-clock`, then **Deploy**.
2. **Edit code**: replace everything with the contents of [`worker.js`](worker.js), then **Deploy**.
3. **Settings → Variables and Secrets → Add**: type **Secret**, name `GITHUB_TOKEN`, value the token from step 1.
   Save and deploy.
4. **Settings → Trigger Events → Add → Cron Triggers**: **Cron expression** `1-56/5 * * * *`. Save. (To change an existing
   trigger: the Worker → **Settings → Trigger Events**, edit the Cron Trigger's expression.)
5. **Settings → Domains & Routes**: turn the `workers.dev` address **off**; the clock needs no address.

### Or with Wrangler, from this folder
```bash
npx wrangler login
npx wrangler deploy                      # uses wrangler.jsonc: the name, the schedule, no public address
npx wrangler secret put GITHUB_TOKEN     # paste the token
```

## 3. Check it
- Within 5 minutes, GitHub → **website → Actions → publish** shows a run whose "Say why" step reads
  `reason Cloudflare clock (1-56/5 * * * *)`.
- In Cloudflare, the Worker's **Logs** (or **Metrics → Cron events**) list each trigger. A failed one shows
  `GitHub answered 401` (the token is wrong or expired) or `404` (the token can't see the repository).

## When the token expires
GitHub emails a week before. Make a new token as in step 1, then replace the `GITHUB_TOKEN` secret (step 2.3, or
`npx wrangler secret put GITHUB_TOKEN`). Until then, the website still updates from the pings and GitHub's own
schedule, only less often.

## To stop it
Cloudflare → the Worker → **Settings → Trigger Events**: delete the Cron Trigger (or delete the Worker). Or revoke the
token on GitHub.
