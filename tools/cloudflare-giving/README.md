# Online giving (Stripe and Cloudflare)

A small Cloudflare Worker, `stpeter-giving`, at `https://giving.stpeterorthodoxchurch.com/session` (decision 0068). The
Give page posts the fund, amount and how often; the Worker asks Stripe to open a giving form, which appears in the page.
Card and bank numbers go straight to Stripe.

**Keys.** `pk_…` is public and goes in `home.json`. `rk_…` and `sk_…` are secret: never in a file here, a pull request, an
email or a chat. If one gets out, roll it in Stripe (Developers → API keys) at once.

Do steps 1–6 in a Stripe **sandbox** first, then 7 in the live account. Nothing shows on the website until step 7.

## 1. The Stripe account (Dashboard)
- **Settings → Business:** the account is activated, with the church's legal name, EIN and bank account for payouts.
- **Settings → Payment methods:** turn on **Cards** and **ACH Direct Debit**. (The form offers only these two, and Apple
  Pay and Google Pay as cards.)
- **Settings → Branding:** the church's icon, and blue `#102a56`.
- **Settings → Customer emails:** turn on emails for successful payments (the receipts).
- **Settings → Billing → Customer portal:** let customers cancel and update their payment method, not change plans; then
  **Activate link** and keep the link for step 7.
- **Settings → Team:** two-factor sign-in for everyone; the treasurer needs their own login.
- **Nonprofit rate:** ask Stripe support, with the EIN or IRS letter (see 0068's note on candles and the bookstore).

A sandbox has its own copy of these settings.

## 2. The seven funds
Developers → API keys → **Create restricted key**, named "fund setup", with **Products: Write** and nothing else. Then:
```bash
cd tools/cloudflare-giving
read -rs STRIPE_SETUP_KEY && export STRIPE_SETUP_KEY      # paste the key; nothing shows
node setup-stripe.mjs
unset STRIPE_SETUP_KEY
```
Delete that key in Stripe afterwards. The seven appear under Product catalog.

## 3. The Worker's key
Another restricted key, named "website giving", with **Checkout Sessions: Write** and nothing else. If Stripe refuses it in
step 5, Stripe's log (Developers → Logs) names the permission it wants; add only that one.

## 4. Cloudflare (the church's account)
```bash
npx wrangler login
export CLOUDFLARE_ACCOUNT_ID=…                            # the St. Peter Orthodox Church account (npx wrangler whoami)
npx wrangler kv namespace create stpeter-giving-limits    # answer n; put the id in wrangler.jsonc
```
**Turnstile → Add widget:** "St. Peter giving form", hostnames `stpeterorthodoxchurch.com` and, while testing,
`localhost`; mode **Managed**.

## 5. Try it on your own computer, with pretend money
Make `tools/cloudflare-giving/.dev.vars` (git ignores it):
```
STRIPE_KEY=        the sandbox key from step 3
TURNSTILE_SECRET=  the widget's secret key
ALLOWED_ORIGINS=http://localhost:18790
```
Run `npx wrangler dev` (it answers at `http://localhost:8787`). In `home.json`, **without committing it**, set `give.online`:
`endpoint` to `http://localhost:8787/session`, `stripe` to the sandbox's `pk_test_…`, `turnstile` to the site key. Build and
serve the site with a preview's settings (`noindex = true`), and open its Give page at `http://localhost:18790`.

## 6. What to try
- Card `4242 4242 4242 4242`, any future date and CVC: one time, then every month. A declined card: `4000 0000 0000 9995`.
- **US bank account:** choose Stripe's test bank.
- In Stripe: each payment shows the right fund; the monthly one is under Subscriptions.
- The portal link: change the card and stop the monthly gift.

## 7. The live account
1. Steps 1–3 again in the live account, with its own two keys.
2. From this folder:
   ```bash
   npx wrangler deploy
   npx wrangler secret put STRIPE_KEY          # the live restricted key
   npx wrangler secret put TURNSTILE_SECRET
   ```
   `https://giving.stpeterorthodoxchurch.com/` answers **Not found**. That is right.
3. Remove `localhost` from the Turnstile widget.
4. A pull request with `wrangler.jsonc`'s KV id and, in `home.json` → `give.online`: `stripe` (`pk_live_…`), `turnstile` (the
   site key) and `manage.url` (the portal link). **Merging it puts online giving on the live website.**
5. Give $5 with a real card and $5 from a real bank account, check both in Stripe, and refund them there.

## Watching it
The Worker's **Logs**: `started`, `refused: turnstile`, `refused: visitor`, `refused: daily ceiling`, `refused: amount` (and the
other checks), `refused: stripe …` with Stripe's error code. Many `started` with few gifts, or a run of declined cards in
Stripe, may be someone trying stolen cards: use the off switch.

## To change things
- **A new fund:** add it to `funds.js` and `home.json` → `give.online.funds`, run step 2, deploy, then merge. Never reuse a key.
- **The limits:** `PER_VISITOR_HOURLY` and `DAILY_LIMIT` in `wrangler.jsonc`; the amounts in `worker.js` and the page's words.
- **Stripe's version:** `STRIPE_VERSION` in `worker.js` and the script's address in `give.html` change together.

## To stop it
Cloudflare → Workers & Pages → `stpeter-giving` → **Domains** → turn off `giving.stpeterorthodoxchurch.com`; the page then says to
give by mail. To take the form off the page, empty `give.online.stripe` in `home.json`. Neither stops gifts that already
repeat: those are stopped in Stripe, under Subscriptions.

## Tests
`node --test tools/cloudflare-giving/worker.test.mjs` (also run by `python -m pytest -q tests`).
