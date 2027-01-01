# The Contact page's form (Cloudflare)

A small Cloudflare Worker, `stpeter-contact`, at `https://forms.stpeterorthodoxchurch.com/send` (decision 0062). The
Contact page posts the "Write to Fr. Hans" note to it; it checks the note and emails it, as plain text, to the inbox
that info@stpeterorthodoxchurch.com already forwards to. It keeps no messages. Anything other than a good post from
the parish's own pages gets "Not found" or a refusal, and nothing is sent.

Already done in Cloudflare (2026-12-16): the Worker exists with its custom domain and its `workers.dev` address
off; the Turnstile widget "St. Peter contact form" (hostname `stpeterorthodoxchurch.com`, Managed) whose site key is
in `content/stpeter/home.json`; Email Routing already forwards info@ to a verified inbox.

**Do steps 1–4 before this change is merged.** `main` publishes the site, and until the Worker's code is in place
every note on the live page would fall back to "write the email yourself".

## 1. Wrangler, once
From a checkout of this branch (or `main` once merged), in this folder:
```bash
cd tools/cloudflare-contact
npx wrangler login            # opens Cloudflare in the browser; allow it
```

## 2. The counters (a KV namespace)
```bash
npx wrangler kv namespace create stpeter-contact-limits
```
It prints an `id`. Put it in `wrangler.jsonc` in place of `SET_ME_FROM_README_STEP_2` and commit that (the id is
not a secret). The namespace holds only counters that expire within two days, never a note.

## 3. The two secrets
```bash
npx wrangler secret put TURNSTILE_SECRET   # the widget's Secret key (Turnstile → St. Peter contact form → ⋯ → Settings)
npx wrangler secret put TO_ADDRESS         # the verified inbox info@ forwards to (Email Routing → Routing rules)
```
Never put either in this repository; it is public. `TO_ADDRESS` must be listed as **Verified** under Email Routing →
Destination addresses, or Cloudflare refuses to send (`E_RECIPIENT_NOT_ALLOWED` in the logs).

## 4. Deploy
```bash
npx wrangler deploy
```
This replaces the "Hello World" code, and sets the settings in `wrangler.jsonc`: the sending address
(`website-form@stpeterorthodoxchurch.com`, the only one the email binding allows), the pages allowed to post, the
topics, the limits (3 an hour per visitor, 30 a day in all), the counters and the custom domain. Secrets are kept.

Check: `https://forms.stpeterorthodoxchurch.com/` now answers **Not found**. That is right.

## 5. After the merge: a real note
Once the site has published, open the Contact page, write a short note with your own email, and send it. Within a
minute or two it should arrive in the parish inbox, from "St. Peter website", with the subject
"Website note: A question (your name)"; **Reply** goes to the address you typed. Then send three more within the
hour: the fourth should say it couldn't be sent and offer your own email (the hourly limit).

## Watching it
The Worker's **Logs** say what happened to each post, never what it said: `sent`, `refused: turnstile`,
`refused: visitor` (hourly limit), `refused: daily ceiling`, `dropped: trap` (a bot filled the hidden field),
`refused: timing` (sent within three seconds of opening the page; the page asks to try again),
`refused: send failed E_…` (Cloudflare couldn't send; the code says why).

## To change things
- **The topics:** change them in `home.json` **and** `TOPICS` in `wrangler.jsonc` (a test makes sure they match),
  then deploy again after the merge.
- **The limits:** `PER_VISITOR_HOURLY` and `DAILY_LIMIT` in `wrangler.jsonc`, then deploy.
- **The inbox:** `npx wrangler secret put TO_ADDRESS` (the new address must be verified first).

## To stop it
Cloudflare → Workers & Pages → `stpeter-contact` → **Domains** → turn off `forms.stpeterorthodoxchurch.com`. The
page then can't reach the Worker and offers the reader's own email instead. To take the form off the page altogether,
empty `contact.form.endpoint` in `home.json`: the page goes back to the form that opens the reader's own mail.

## Tests
`node --test tools/cloudflare-contact/worker.test.mjs` (also run by `python -m pytest -q tests` when Node is
installed). Each protection in 0062 point 5 has one.
