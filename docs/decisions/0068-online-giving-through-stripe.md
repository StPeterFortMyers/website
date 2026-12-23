# 0068. Online giving on the Give page, through Stripe

- **Status:** Proposed
- **Date:** 2026-12-22

## Context
The Give page says how to give by mail only. The parish now has a Stripe account and wants gifts online, by card or
from a bank account (ACH), one time or repeating, each marked with what it is for.

Punch list I1 left the choice of giving service with Ron, who had identified "Ziffy" (spelling to confirm; perhaps
Zeffy) as having no fees. Stripe charges a fee on each gift. Ron, the
parish's treasurer, said on 2026-12-22 to go live with this form.

## Decision
1. **A form on the Give page** asks for the fund, the amount ($5 to $2,500), how often (one time, every week, every
   month or every quarter), and card or US bank account. Stripe's own form then opens in the page. By mail stays below it.
   - A box, never ticked beforehand, offers to add Stripe's fee, so the whole gift reaches the parish. The extra goes to
     the same fund, repeats with a repeating gift, and is noted on the payment (`fee_covered`).
2. **Seven funds:** Stewardship, General Fund, Candles, Bookstore, Mortgage Payoff, Building Fund, Good Samaritan Mercy
   Fund. Each is a Product in the church's Stripe account, so Stripe's reports add up by fund, and the fund is also
   written on the payment or subscription.
3. **A fourth Cloudflare Worker, `stpeter-giving`,** at `https://giving.stpeterorthodoxchurch.com/session`, asks Stripe
   to open each form, because that takes a secret key a static page can't hold. It has 0062 point 5's protections that
   apply (Origin and method checks, the hidden field, Turnstile, hourly and daily limits, no outside libraries, an off
   switch). They matter more here: thieves use donation forms to try out stolen cards.
4. **Card and bank numbers go from the giver's browser to Stripe.** The website and the Worker never see them. The Worker
   stores nothing about givers or gifts, and logs only that a form was started or refused. Names, emails and gifts are in
   Stripe, seen by whoever the parish gives access.
5. **Receipts, failed payments and changes to a repeating gift are Stripe's:** its receipt emails, its notices, and its
   customer portal, linked from the Give page once it is switched on.
6. **Nothing shows until it is ready.** The form appears only when Stripe's publishable key and the Turnstile key are in
   `home.json`; the live site refuses a test key.
7. **Amends 0049:** point 2 (giving by a link to PayPal), and point 7 (Stripe's and Turnstile's scripts load on the Give
   page). Added to 0051's table of keys: *Giving Worker · its secrets (a restricted Stripe key, Turnstile) · open a giving
   form, nothing else*.

## Notes
- **Paused on 2026-12-22,** the evening it went live, as a precaution (`give.online.paused`); back on 2026-12-23, once the
  treasurer had gone through the Stripe settings. The most for one gift online came down from $10,000 to $2,500, as a guard against
  chargebacks.
- The account already had payment links, in fixed $25 amounts, for Stewardship and Offering, and one for Other; three have
  received money. They stay until it is known whether anyone gives through them. The form's amount is the giver's own.
- **To settle before accepting:** the wording on the page, the funds and their order, the limits and the fee box (Fr. Hans).
- **For the treasurer:** gifts for candles and the bookstore may be payment for goods rather than donations, which can matter
  for receipts, sales tax and Stripe's nonprofit rate. What the parish's yearly giving statements need is also theirs to say;
  Stripe's receipts are payment receipts.
- A gift from a bank account takes several business days to clear and can still fail after the page says thank you.
- Someone who sets up two repeating gifts becomes two customers in Stripe; the portal's sign-in opens the most recent one.
  The office can change the other in Stripe.
- Built in `tools/cloudflare-giving/` (Worker, tests, setup steps), `give.html`, `site.js`, and `home.json` under
  `give.online`. Depends on 0062 (its protections) and the church's Cloudflare account.
