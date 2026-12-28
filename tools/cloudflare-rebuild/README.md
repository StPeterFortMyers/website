# The website's clock (Cloudflare)

A small Cloudflare Worker that starts the website's `publish` workflow when it is needed (decisions 0059 and 0070).
Every 15 minutes it reads the parish calendar from Google, and starts a run only if an event changed. At 12:01 am,
6:01 am, 12:01 pm and 6:01 pm in Fort Myers it starts one whatever happened: "Today" turns over, and a message that went
astray is caught up. Its checks never touch the web host. Cloudflare's free Workers plan covers this.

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
Already running the older clock? Its token stays as it is: do steps 2 to 6 on the Worker you have.
1. Sign in to Cloudflare. **Compute (Workers) → Workers & Pages → Create → Start with Hello World**. Name it
   `stpeter-website-clock`, then **Deploy**.
2. **Storage & Databases → KV → Create**: a namespace named `stpeter-website-clock`.
3. The Worker → **Settings → Bindings → Add → KV namespace**: variable name `CLOCK`, the namespace from step 2.
4. **Settings → Variables and Secrets → Add**:
   - type **Text**, name `CALENDAR_ICS`, value the calendar's address (on the website's Calendar page, **Copy the
     calendar address**; it starts with `https://` and ends in `.ics`);
   - type **Secret**, name `GITHUB_TOKEN`, value the token from step 1 of this page (unless it is there already).
5. **Edit code**: replace everything with the contents of [`worker.js`](worker.js), then **Deploy**.
6. **Settings → Trigger Events → Cron Triggers**: one only, **Cron expression** `1-46/15 * * * *`. Save.
7. **Settings → Domains & Routes**: turn the `workers.dev` address **off**; the clock needs no address.

### Or with Wrangler, from this folder
```bash
npx wrangler login
npx wrangler kv namespace create stpeter-website-clock   # put the id it prints into wrangler.jsonc
npx wrangler deploy                      # uses wrangler.jsonc: the name, the schedule, no public address
npx wrangler secret put GITHUB_TOKEN     # paste the token
```
Then add `CALENDAR_ICS` in the dashboard (step 4 above).

## 3. Check it
- Within 15 minutes of the setup, GitHub → **website → Actions → publish** shows a run whose "Say why" step reads
  `reason Cloudflare clock (the calendar changed)`: the first check has nothing to compare with. After that there is
  none until an event changes or one of the four times comes (`reason Cloudflare clock (four times a day)`).
- Change an event in the parish calendar: a run starts within about 15 minutes of Google's public copy showing it.
- In Cloudflare, the Worker's **Logs** (or **Metrics → Cron events**) list each firing. A failed one says why:
  `GitHub answered 401` (the token is wrong or expired) or `404` (the token can't see the repository); `The calendar
  check isn't set up` (step 3 or 4 is missing); `Google answered …` (the next check tries again). `Exceeded CPU` means
  the calendar has outgrown the free plan's limit.

## When the token expires
GitHub emails a week before. Make a new token as in step 1, then replace the `GITHUB_TOKEN` secret (step 2.3, or
`npx wrangler secret put GITHUB_TOKEN`). Until then, the website still updates from the pings and once a day from GitHub's
own schedule, but calendar changes wait for one of those.

## To stop it
Cloudflare → the Worker → **Settings → Trigger Events**: delete the Cron Trigger (or delete the Worker). Or revoke the
token on GitHub.
