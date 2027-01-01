# The Ask for Prayers page's form (Cloudflare)

A small Cloudflare Worker, `stpeter-prayers`, at `https://prayers.stpeterorthodoxchurch.com/send` (decision 0067). The
"Ask for Prayers" page posts the names to it. The Worker checks the request, works out the four Sundays the names are
read at, **encrypts** the request with the Church Studio's public key and keeps only the ciphertext in a KV namespace
for 14 days. The Studio collects the entries, decrypts them and deletes them (Studio decision 0021). The Worker sends
no email to anyone, and nothing it keeps can be read without the Studio's private key.

It is built **in the church's own Cloudflare account**. It has its own custom domain, its own Turnstile widget and its
own KV namespaces, and shares no key with the contact Worker (`tools/cloudflare-contact/`).

**Do steps 1–6 before the page is merged.** `main` publishes the site, and until the Worker is in place every request
on the live page would fall back to "email info@ instead".

## 1. Wrangler, once
From a checkout of this branch (or `main` once merged):
```bash
cd tools/cloudflare-prayers
npx wrangler login
npx wrangler whoami                            # lists the accounts and their ids
export CLOUDFLARE_ACCOUNT_ID=…                 # the St. Peter Orthodox Church account
```

## 2. Two KV namespaces
```bash
npx wrangler kv namespace create stpeter-prayers-inbox
npx wrangler kv namespace create stpeter-prayers-limits
```
Answer **n** when Wrangler offers to add them itself (it would use the wrong names). Put each `id` in
`wrangler.jsonc`, in place of `SET_ME_FROM_README_STEP_2`: the inbox under `INBOX`, the limits under `LIMITS`. Ids are
not secret. `INBOX` holds only encrypted requests; `LIMITS` only counters that expire within two days.

## 3. The Turnstile widget
Church account → **Turnstile → Add widget**: name "St. Peter prayers form", hostname `stpeterorthodoxchurch.com`, mode
**Managed**. Its **Site key** goes in `content/stpeter/home.json` (`prayers.form.turnstile`) with the page's pull
request; its **Secret key** goes into the Worker:
```bash
npx wrangler secret put TURNSTILE_SECRET
```

## 4. The Studio's public key
The Studio makes its key pair and shows the **public** half as a JWK, one line beginning `{"kty":"EC","crv":"P-256"`
(Studio decision 0021). Put that line in `wrangler.jsonc` as `STUDIO_PUBLIC_KEY`, by pull request. It is not secret.
The private half never leaves the Studio's vault; a key with a `"d"` in it is a private key, and the Worker refuses it
(and a test refuses to let one into this repository). Until this is set, the Worker refuses every request.

## 5. Deploy
```bash
npx wrangler deploy
```
Check: `https://prayers.stpeterorthodoxchurch.com/` answers **Not found**. That is right.

## 6. The Studio's token for collecting
Church account → **Manage Account → Account API tokens → Create token → Custom**: **Account → Workers KV Storage →
Edit** (reading and deleting entries both need it), for the St. Peter account only. If the token screen lets you
choose a single KV namespace, choose `stpeter-prayers-inbox`. If it offers only the whole account, the token can
also reach the other KV namespaces (the counters, which hold no names); every request in them is still unreadable
without the Studio's private key. It goes in the Studio's vault, never here.

## 7. After the merge: a real request
Open the Ask for Prayers page, enter a name, choose living or reposed and Orthodox or non-Orthodox, your own name, and send. The page shows
the acknowledgement, the four Sundays and the names. Within the Studio's next collection the request appears in its
lists, and the entry is gone from the inbox namespace (Workers KV → `stpeter-prayers-inbox`).

## The format (for the Studio)
Each entry's **key** is `r:<received, ISO 8601 UTC>:<random UUID>`; it expires 14 days after it is written. Its
**value** is JSON:

```json
{ "v": 1, "alg": "ECDH-P256+HKDF-SHA256+A256GCM",
  "epk": { "kty": "EC", "crv": "P-256", "x": "…", "y": "…" },
  "salt": "…", "iv": "…", "ct": "…" }
```

`salt` (16 bytes), `iv` (12 bytes) and `ct` are base64url without padding. To read it:
1. ECDH on P-256 between the Studio's private key and `epk`, giving 32 bytes.
2. HKDF-SHA-256 over those bytes with `salt` and info `stpeter-prayers v1`, giving a 32-byte AES key.
3. AES-256-GCM decrypt `ct` (which ends with the 16-byte tag) with `iv`, and the entry's **key** as additional data.

The plaintext is JSON:

```json
{ "v": 1, "id": "r:…", "received": "2026-12-19T20:15:00.000Z",
  "sundays": ["2026-12-20", "2026-12-27", "2027-01-03", "2027-01-10"],
  "names": [ { "name": "Maria", "orthodox": true, "living": true }, { "name": "John", "orthodox": false, "living": false } ],
  "from": "Anna", "email": "" }
```

`id` repeats the key; `sundays` are Fort Myers dates; `email` may be empty. `living` is `false` for the reposed
(decision 0069); entries sealed before 0069 have no `living`, and their names are living. The `open()` function in
`worker.test.mjs` does exactly this and is the reference.

## Watching it
The Worker's **Logs** say what happened to each post, never a name: `stored`, `refused: turnstile`,
`refused: visitor` (hourly limit), `refused: daily ceiling`, `refused: name` (and the other field checks),
`dropped: trap` (a bot filled the hidden field), `refused: timing` (sent within three seconds of opening the page; the
page asks to try again), `refused: not set up`, `refused: store failed …`.

## To change things
- **The limits:** `PER_VISITOR_HOURLY` and `DAILY_LIMIT` in `wrangler.jsonc`, then deploy.
- **The Studio's key** (a new key pair): the new public key in `wrangler.jsonc`, deploy. Entries sealed with the old key
  can only be read with the old private key, so let the Studio collect everything first.

## To stop it
Cloudflare → Workers & Pages → `stpeter-prayers` → **Domains** → turn off `prayers.stpeterorthodoxchurch.com`. The page
then can't reach the Worker and asks the reader to email info@ instead. To take the form off the page altogether, empty
`prayers.form.endpoint` in `home.json`.

## Tests
`node --test tools/cloudflare-prayers/worker.test.mjs` (also run by `python -m pytest -q tests` when Node is
installed). Each protection carried over from 0062 point 5 has one, and the encryption is tested by decrypting with a
test key.
