// The "Ask for Prayers" page's form (decision 0067): a Cloudflare Worker at prayers.stpeterorthodoxchurch.com that
// takes one request at a time from the parish's own page, encrypts it for the Church Studio and keeps only the
// ciphertext in KV for 14 days. It sends no email to anyone. The Studio collects the entries (Studio decision 0021).
// Setup: tools/cloudflare-prayers/README.md.
//
// What makes it hard to misuse (0062, point 5, carried over by 0067 point 6), in the order a post meets it:
//   - only POST /send, only from the parish's own pages (Origin), only a small form body; anything else is "Not found"
//   - a hidden field people never fill in: dropped; a post faster than a person could type: asked to try again
//   - every field is checked: 1-10 names, each marked living or reposed and Orthodox or non-Orthodox (0069), letters
//     and common punctuation only; the requester's name; an optional plain reply address
//   - at most PER_VISITOR_HOURLY requests an hour from one visitor and DAILY_LIMIT a day in all (counted in LIMITS)
//   - Cloudflare Turnstile, checked here on the server: fresh, used once, for this site and this form
//   - the request is encrypted with the Studio's public key before it is stored; this Worker can't read it back
// Logs say what happened to a post ("stored", "refused: busy"), never a name.

const MAX_BODY = 8 * 1024;
const MAX_NAMES = 10;
const LIMITS = { name: 60, from: 100, email: 254 };
const MIN_MS = 3000;                                      // no one fills the form in under three seconds
const MAX_MS = 24 * 3600 * 1000;                          // only for a page that sends `t` (unhurried, below)
const KEEP_SECONDS = 14 * 86400;                          // 0067 point 7: entries wait at most 14 days
const SUNDAYS = 4;                                        // 0067 point 4: read at the next four Sunday Liturgies
const ZONE = "America/New_York";                          // Fort Myers time
const VERIFY = "https://challenges.cloudflare.com/turnstile/v0/siteverify";
const INFO = new TextEncoder().encode("stpeter-prayers v1");

const EMAIL = /^[^\s@<>(),;:"\\[\]]{1,64}@[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?)*\.[A-Za-z]{2,}$/;
// a name: letters (any alphabet, with accents), spaces and common punctuation; it starts with a letter
const NAME = /^\p{L}[\p{L}\p{M} .,'’()\-]*$/u;
const FAITHS = { orthodox: true, "non-orthodox": false };
const STATES = { living: true, reposed: false };          // 0069: living or reposed, no default

// one line: no line breaks or control characters, spaces collapsed
export const oneLine = s => String(s ?? "").replace(/[\u0000-\u001f\u007f-\u009f\u2028\u2029]+/g, " ").replace(/\s+/g, " ").trim();

const list = s => String(s ?? "").split(",").map(x => x.trim()).filter(Boolean);

// The four Sunday dates (YYYY-MM-DD) for a request received at `now`. Before Sunday 00:00 Fort Myers time it starts
// that Sunday; a request sent on a Sunday starts the next one (Fr. Hans prints the list Sunday morning).
export function sundays(now = Date.now()) {
  const parts = Object.fromEntries(new Intl.DateTimeFormat("en-US", {
    timeZone: ZONE, year: "numeric", month: "2-digit", day: "2-digit", weekday: "short",
  }).formatToParts(new Date(now)).map(p => [p.type, p.value]));
  const weekday = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"].indexOf(parts.weekday);
  const local = Date.UTC(Number(parts.year), Number(parts.month) - 1, Number(parts.day));
  const ahead = weekday === 0 ? 7 : 7 - weekday;
  return Array.from({ length: SUNDAYS }, (_, i) => new Date(local + (ahead + 7 * i) * 86400000).toISOString().slice(0, 10));
}

// Was the page open long enough for a person to have filled the form in? The page says how long it was open (`ms`), by
// the browser's own stopwatch: a clock set wrong, or a page left open for days, never counts against anyone. A page
// from before 2027-01-01 sends only when it was opened (`t`), by the visitor's clock.
function unhurried(form, now) {
  if (form.has("ms")) {
    const ms = Number(form.get("ms"));
    return Number.isFinite(ms) && ms >= MIN_MS;
  }
  const started = Number(form.get("t"));
  return Number.isFinite(started) && now - started >= MIN_MS && now - started <= MAX_MS;
}

// Checks a parsed post. Returns { request } with the cleaned fields, or { error } with the reason (for the log only).
// Names arrive as repeated `name` fields, each with a `faith` field ("orthodox" / "non-orthodox") and a `state` field
// ("living" / "reposed") in the same order. A post with no `state` fields at all comes from the page as it was before
// 0069, which asked for the living only: its names are living.
export function check(form, now = Date.now()) {
  if (form.get("website")) return { error: "trap" };                        // the hidden field
  if (!unhurried(form, now)) return { error: "timing" };

  const raw = form.getAll("name"), faiths = form.getAll("faith"), given = form.getAll("state");
  if (raw.length !== faiths.length) return { error: "faith" };
  if (given.length && given.length !== raw.length) return { error: "state" };
  const states = given.length ? given : raw.map(() => "living");
  const names = [];
  for (let i = 0; i < raw.length; i++) {
    const name = oneLine(raw[i]);
    if (!name && !faiths[i] && (!given.length || !states[i])) continue;    // an empty, untouched row
    if (!name || name.length > LIMITS.name || !NAME.test(name)) return { error: "name" };
    if (!Object.hasOwn(FAITHS, faiths[i])) return { error: "faith" };       // no default: the person must choose
    if (!Object.hasOwn(STATES, states[i])) return { error: "state" };
    names.push({ name, orthodox: FAITHS[faiths[i]], living: STATES[states[i]] });
  }
  if (names.length === 0) return { error: "no names" };
  if (names.length > MAX_NAMES) return { error: "too many names" };

  const from = oneLine(form.get("from")), email = String(form.get("email") ?? "").trim();
  if (!from || from.length > LIMITS.from) return { error: "from" };
  if (email && (email.length > LIMITS.email || !EMAIL.test(email))) return { error: "email" };
  return { request: { names, from, email } };
}

const b64 = bytes => btoa(String.fromCharCode(...new Uint8Array(bytes))).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");

// Encrypts `data` (an object) for the holder of the private half of `publicJwk` (a P-256 public key, as JWK):
// an ephemeral ECDH P-256 key, HKDF-SHA-256 (random salt, info "stpeter-prayers v1") to an AES-256-GCM key, and the
// entry's id as additional data, so an entry can't be passed off under another id. README.md, "The format".
export async function seal(data, publicJwk, id) {
  const studio = await crypto.subtle.importKey("jwk", publicJwk, { name: "ECDH", namedCurve: "P-256" }, false, []);
  const mine = await crypto.subtle.generateKey({ name: "ECDH", namedCurve: "P-256" }, true, ["deriveBits"]);
  const shared = await crypto.subtle.deriveBits({ name: "ECDH", public: studio }, mine.privateKey, 256);
  const salt = crypto.getRandomValues(new Uint8Array(16)), iv = crypto.getRandomValues(new Uint8Array(12));
  const hkdf = await crypto.subtle.importKey("raw", shared, "HKDF", false, ["deriveKey"]);
  const key = await crypto.subtle.deriveKey({ name: "HKDF", hash: "SHA-256", salt, info: INFO }, hkdf,
    { name: "AES-GCM", length: 256 }, false, ["encrypt"]);
  const text = new TextEncoder().encode(JSON.stringify(data));
  const ct = await crypto.subtle.encrypt({ name: "AES-GCM", iv, additionalData: new TextEncoder().encode(id) }, key, text);
  const { kty, crv, x, y } = await crypto.subtle.exportKey("jwk", mine.publicKey);
  return { v: 1, alg: "ECDH-P256+HKDF-SHA256+A256GCM", epk: { kty, crv, x, y }, salt: b64(salt), iv: b64(iv), ct: b64(ct) };
}

function studioKey(env) {
  try {
    const jwk = JSON.parse(env.STUDIO_PUBLIC_KEY || "");
    if (jwk.kty !== "EC" || jwk.crv !== "P-256" || !jwk.x || !jwk.y || jwk.d) return null;   // never a private key
    return { kty: "EC", crv: "P-256", x: jwk.x, y: jwk.y };
  } catch {
    return null;
  }
}

async function hash(text) {
  const digest = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text));
  return [...new Uint8Array(digest)].slice(0, 12).map(b => b.toString(16).padStart(2, "0")).join("");
}

async function count(kv, key) { return Number(await kv.get(key)) || 0; }

async function turnstile(env, token, ip, hosts) {
  if (!token || token.length > 2048) return false;
  const body = new URLSearchParams({ secret: env.TURNSTILE_SECRET, response: token, idempotency_key: crypto.randomUUID() });
  if (ip) body.set("remoteip", ip);
  try {
    const reply = await fetch(VERIFY, { method: "POST", body });
    const result = await reply.json();
    return result.success === true && result.action === "prayers" && hosts.includes(result.hostname);
  } catch {
    return false;
  }
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (request.method !== "POST" || url.pathname !== "/send") return new Response("Not found", { status: 404 });

    const origins = list(env.ALLOWED_ORIGINS), origin = request.headers.get("Origin") || "";
    if (!origins.includes(origin)) return new Response("Not found", { status: 404 });
    const answer = (status, result, why, extra = {}) => {
      console.log(status === 200 ? (why ? `dropped: ${why}` : "stored") : `refused: ${why}`);
      return new Response(JSON.stringify({ ok: status === 200, result, ...extra }), {
        status,
        headers: { "Content-Type": "application/json", "Access-Control-Allow-Origin": origin, Vary: "Origin", "Cache-Control": "no-store" },
      });
    };

    const publicJwk = studioKey(env);
    if (!env.TURNSTILE_SECRET || !publicJwk || !env.INBOX || !env.LIMITS) {
      return answer(503, "unavailable", "not set up");                  // fail closed until every piece is in place
    }
    if (!(request.headers.get("Content-Type") || "").startsWith("application/x-www-form-urlencoded")) {
      return answer(400, "invalid", "content type");
    }
    if (Number(request.headers.get("Content-Length") || 0) > MAX_BODY) return answer(413, "invalid", "too large");
    const raw = await request.text();
    if (raw.length > MAX_BODY) return answer(413, "invalid", "too large");
    const form = new URLSearchParams(raw);

    const now = Date.now();
    const { request: asked, error } = check(form, now);
    if (error === "trap") return answer(200, "stored", error, { sundays: sundays(now) });   // a bot
    if (error === "timing") return answer(403, "check", error);   // perhaps a person: never thank them for names that weren't kept
    if (error) return answer(400, "invalid", error);

    const ip = request.headers.get("CF-Connecting-IP") || "";
    const hour = new Date(now).toISOString().slice(0, 13), day = hour.slice(0, 10);
    const visitor = `v:${await hash(`${ip}|${hour}`)}`, today = `d:${day}`;  // no address is stored, only a hash for the hour
    if (await count(env.LIMITS, visitor) >= Number(env.PER_VISITOR_HOURLY || 3)) return answer(429, "busy", "visitor");
    if (await count(env.LIMITS, today) >= Number(env.DAILY_LIMIT || 30)) return answer(429, "busy", "daily ceiling");

    const hosts = origins.map(o => new URL(o).hostname);
    if (!await turnstile(env, form.get("cf-turnstile-response"), ip, hosts)) return answer(403, "check", "turnstile");

    // counted once the check has passed, so bots without a token can't spend the counters
    await env.LIMITS.put(visitor, String(await count(env.LIMITS, visitor) + 1), { expirationTtl: 3600 });
    await env.LIMITS.put(today, String(await count(env.LIMITS, today) + 1), { expirationTtl: 2 * 86400 });

    const received = new Date(now).toISOString(), dates = sundays(now);
    const id = `r:${received}:${crypto.randomUUID()}`;
    try {
      const sealed = await seal({ v: 1, id, received, sundays: dates, ...asked }, publicJwk, id);
      await env.INBOX.put(id, JSON.stringify(sealed), { expirationTtl: KEEP_SECONDS });
    } catch (err) {
      return answer(503, "unavailable", `store failed ${err?.name || "error"}`);
    }
    return answer(200, "stored", undefined, { sundays: dates });
  },
};
