# Online giving (Stripe and Cloudflare)

A small Cloudflare Worker, `stpeter-giving`, at `https://giving.stpeterorthodoxchurch.com/session` (decision 0068). The
Give page posts the fund, amount and how often; the Worker asks Stripe to open a giving form, which appears in the page.
Card and bank numbers go straight to Stripe.

**Keys.** `pk_…` is public and goes in `home.json`. `rk_…` and `sk_…` are secret: never in a file here, a pull request, an
email or a chat. If one gets out, roll it in Stripe (Developers → API keys) at once.

The parish chose to set this up once, in the **live** Stripe account, without a sandbox (2026-12-22). So step 5's gifts are
real money, and they come before anyone is told about the form. Nothing shows on the website until step 6.

## 1. The Stripe account (Dashboard)
- **Settings → Business:** the account is activated, with the church's legal name, EIN and bank account for payouts.
- **Settings → Payment methods:** turn on **Cards** and **ACH Direct Debit**. (The form offers only these two, and Apple
  Pay and Google Pay as cards.)
- **Settings → Branding:** the church's icon, and blue `#102a56`.
- **Settings → Customer emails:** turn on emails for successful payments (the receipts).
- **Settings → Billing → Customer portal:** let customers cancel and update their payment method, not change plans; then
  **Activate link** and keep the link for step 6.
- **Settings → Team:** two-factor sign-in for everyone; the treasurer needs their own login.
- **Nonprofit rate:** ask Stripe support, with the EIN or IRS letter (see 0068's note on candles and the bookstore).

## 2. The seven funds
Made by hand on 2026-12-22 under **Product catalog**; their Product IDs are in `funds.js`. Stewardship was there already, with
$25 prices used by older payment links. The form doesn't use a Product's prices. Leave the older links, and the "Offering" and
"Other" Products, until it is known who gives through them.

## 3. The Worker's key
Developers → API keys → **Create restricted key**, named "website giving", with **Checkout Sessions: Write** and nothing else.
If Stripe refuses it in step 5, Stripe's log (Developers → Logs) names the permission it wants; add only that one.

## 4. Cloudflare (the church's account)
```bash
npx wrangler login
export CLOUDFLARE_ACCOUNT_ID=…                            # the St. Peter Orthodox Church account (npx wrangler whoami)
npx wrangler kv namespace create stpeter-giving-limits    # answer n; put the id in wrangler.jsonc
```
**Turnstile → Add widget:** "St. Peter giving form", hostnames `stpeterorthodoxchurch.com` and, for step 5,
`localhost`; mode **Managed**.

Then, from this folder:
```bash
npx wrangler deploy
npx wrangler secret put STRIPE_KEY          # the key from step 3
npx wrangler secret put TURNSTILE_SECRET    # the widget's secret key
```
`https://giving.stpeterorthodoxchurch.com/` answers **Not found**. That is right.

## 5. Try it on your own computer, with small real gifts
Let the Worker answer a page on this computer for a while, then start a private preview with the form showing:
```bash
npx wrangler deploy --var "ALLOWED_ORIGINS:https://stpeterorthodoxchurch.com,https://www.stpeterorthodoxchurch.com,http://localhost:18790"
bash try-it.sh 0x4…                         # the widget's site key (public)
```
Open `http://localhost:18790/give/` (`localhost`, not `127.0.0.1`). No key is needed on the computer: the Worker has them.

- $5 by card, one time; $5 by card, every month; $5 from a US bank account.
- In Stripe: each payment shows the right fund; the monthly one is under Subscriptions.
- The portal link: change the card and stop the monthly gift. Check in Stripe that it is canceled.
- Refund all three (Stripe may keep its fees).
- Then stop the preview (Ctrl+C) and run plain `npx wrangler deploy`: the Worker answers only the parish's own pages again.

## 6. Turn it on
1. Remove `localhost` from the Turnstile widget.
2. A pull request with `wrangler.jsonc`'s KV id and, in `home.json` → `give.online`: `stripe` (`pk_live_…`), `turnstile` (the
   site key) and `manage.url` (the portal link). **Merging it puts online giving on the live website.**
3. Give $5 there, check it in Stripe, and refund it.

## Watching it
The Worker's **Logs**: `started`, `refused: turnstile`, `refused: visitor`, `refused: daily ceiling`, `refused: amount` (and the
other checks), `refused: stripe …` with Stripe's error code. Many `started` with few gifts, or a run of declined cards in
Stripe, may be someone trying stolen cards: use the off switch.

## To change things
- **A new fund:** make its Product in Stripe, add its name and Product ID to `funds.js` and its name to `home.json` →
  `give.online.funds`, deploy, then merge. Never reuse a key.
- **The order:** the same order in both files. The first is the one already chosen when the page opens.
- **To retire a fund:** take it out of both files, merge, then deploy; archive its Product in Stripe, never delete it. Gifts that
  already repeat go on until they are stopped in Stripe.
- **Stripe's fees** (if the parish gets the nonprofit rate): `FEES` in `funds.js` and `give.online.fees` in `home.json`, together;
  deploy, then merge.
- **The limits:** `PER_VISITOR_HOURLY` and `DAILY_LIMIT` in `wrangler.jsonc`; the amounts in `worker.js`, `site.js` and the page's
  words, together (a test checks they agree).
- **Stripe's version:** `STRIPE_VERSION` in `worker.js` and the script's address in `give.html` change together.

## To pause it
Put a line in `give.online.paused` in `home.json`, such as "Online giving is coming soon.", and merge: the page shows that line
instead of the form. Empty it (`""`) to bring the form back.

## To stop it
Cloudflare → Workers & Pages → `stpeter-giving` → **Domains** → turn off `giving.stpeterorthodoxchurch.com`; the page then says to
give by mail. To take the form off the page, empty `give.online.stripe` in `home.json`. Neither stops gifts that already
repeat: those are stopped in Stripe, under Subscriptions.

## Tests
`node --test tools/cloudflare-giving/worker.test.mjs` (also run by `python -m pytest -q tests`).
