// The Contact page's "Write to Fr. Hans" form (decision 0062): a Cloudflare Worker at forms.stpeterorthodoxchurch.com
// that takes one note at a time from the parish's own Contact page and emails it to the parish inbox, and does
// nothing else. It keeps no messages. Setup: tools/cloudflare-contact/README.md.
//
// What makes it hard to misuse (0062, point 5), in the order a post meets it:
//   - only POST /send, only from the parish's own pages (Origin), only a small form body; anything else is "Not found"
//   - a hidden field people never fill in: dropped; a post faster than a person could type: asked to try again
//   - every field is checked: one plain reply address, the topic one of the menu's own, lengths, few links
//   - at most PER_VISITOR_HOURLY notes an hour from one visitor and DAILY_LIMIT a day in all (counted in KV)
//   - Cloudflare Turnstile, checked here on the server: fresh, used once, for this site and this form
//   - the recipient is TO_ADDRESS, a Worker secret, never anything in the post; nothing is ever sent to the writer
//   - the email is plain text; the writer's address is only the Reply-To
// Logs say what happened to a post ("sent", "refused: busy"), never what it said or who sent it.

const MAX_BODY = 16 * 1024;
const LIMITS = { name: 100, email: 254, phone: 30, note: 5000 };
const MAX_LINKS = 3;
const MIN_MS = 3000;                                      // no one writes a note in under three seconds
const MAX_MS = 24 * 3600 * 1000;                          // only for a page that sends `t` (unhurried, below)
const VERIFY = "https://challenges.cloudflare.com/turnstile/v0/siteverify";

const EMAIL = /^[^\s@<>(),;:"\\[\]]{1,64}@[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?)*\.[A-Za-z]{2,}$/;
const PHONE = /^[\p{L}\p{N}+().#/ -]*$/u;              // digits, "ext", spaces and the usual marks; no line breaks
const LINK = /https?:\/\/|www\./gi;

// one line for a subject or header: no line breaks or control characters, spaces collapsed
export const oneLine = s => String(s ?? "").replace(/[\u0000-\u001f\u007f-\u009f\u2028\u2029]+/g, " ").replace(/\s+/g, " ").trim();
// a note: line breaks kept (as \n), other control characters dropped
export const plain = s => String(s ?? "").replace(/\r\n?/g, "\n").replace(/[\u0000-\u0008\u000b-\u001f\u007f-\u009f\u2028\u2029]/g, "").trim();

const list = s => String(s ?? "").split(",").map(x => x.trim()).filter(Boolean);
const topics = env => { try { return JSON.parse(env.TOPICS || "[]"); } catch { return []; } };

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

// Checks a parsed post. Returns { note } with the cleaned fields, or { error } with the reason (for the log only).
export function check(form, env, now = Date.now()) {
  if (form.get("website")) return { error: "trap" };                        // the hidden field
  if (!unhurried(form, now)) return { error: "timing" };

  const name = oneLine(form.get("name")), email = String(form.get("email") ?? "").trim();
  const phone = oneLine(form.get("phone")), topic = String(form.get("topic") ?? "");
  const note = plain(form.get("note"));
  if (!name || name.length > LIMITS.name) return { error: "name" };
  if (email.length > LIMITS.email || !EMAIL.test(email)) return { error: "email" };
  if (phone.length > LIMITS.phone || !PHONE.test(phone)) return { error: "phone" };
  if (!topics(env).includes(topic)) return { error: "topic" };
  if (!note || note.length > LIMITS.note) return { error: "note" };
  if ((note.match(LINK) || []).length > MAX_LINKS) return { error: "links" };
  return { note: { name, email, phone, topic, text: note } };
}

// The email, as plain text. Only `subject` and `replyTo` come from the writer, both already one clean line.
export function letter(n, env) {
  return {
    to: env.TO_ADDRESS,
    from: { email: env.FROM_ADDRESS, name: "St. Peter website" },
    replyTo: n.email,
    subject: oneLine(`Website note: ${n.topic} (${n.name})`).slice(0, 200),
    text: [
      `From:  ${n.name}`,
      `Email: ${n.email}`,
      ...(n.phone ? [`Phone: ${n.phone}`] : []),
      `About: ${n.topic}`,
      "",
      n.text,
      "",
      "--",
      "Sent from the Contact page of stpeterorthodoxchurch.com. Reply to this email to answer.",
    ].join("\n"),
  };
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
    return result.success === true && result.action === "contact" && hosts.includes(result.hostname);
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
    const answer = (status, result, why) => {
      console.log(status === 200 ? (why ? `dropped: ${why}` : "sent") : `refused: ${why}`);
      return new Response(JSON.stringify({ ok: status === 200, result }), {
        status,
        headers: { "Content-Type": "application/json", "Access-Control-Allow-Origin": origin, Vary: "Origin", "Cache-Control": "no-store" },
      });
    };

    if (!env.TURNSTILE_SECRET || !env.TO_ADDRESS || !env.FROM_ADDRESS || !env.EMAIL || !env.LIMITS) {
      return answer(503, "unavailable", "not set up");                  // fail closed until every piece is in place
    }
    if (!(request.headers.get("Content-Type") || "").startsWith("application/x-www-form-urlencoded")) {
      return answer(400, "invalid", "content type");
    }
    if (Number(request.headers.get("Content-Length") || 0) > MAX_BODY) return answer(413, "invalid", "too large");
    const raw = await request.text();
    if (raw.length > MAX_BODY) return answer(413, "invalid", "too large");
    const form = new URLSearchParams(raw);

    const { note, error } = check(form, env);
    if (error === "trap") return answer(200, "sent", error);              // a bot: say thanks, send nothing
    if (error === "timing") return answer(403, "check", error);           // perhaps a person: never thank them for a note that wasn't sent
    if (error) return answer(400, "invalid", error);

    const ip = request.headers.get("CF-Connecting-IP") || "";
    const hour = new Date().toISOString().slice(0, 13), day = hour.slice(0, 10);
    const visitor = `v:${await hash(`${ip}|${hour}`)}`, today = `d:${day}`;  // no address is stored, only a hash for the hour
    if (await count(env.LIMITS, visitor) >= Number(env.PER_VISITOR_HOURLY || 3)) return answer(429, "busy", "visitor");
    if (await count(env.LIMITS, today) >= Number(env.DAILY_LIMIT || 30)) return answer(429, "busy", "daily ceiling");

    const hosts = origins.map(o => new URL(o).hostname);
    if (!await turnstile(env, form.get("cf-turnstile-response"), ip, hosts)) return answer(403, "check", "turnstile");

    // counted once the check has passed, so bots without a token can't spend the counters
    await env.LIMITS.put(visitor, String(await count(env.LIMITS, visitor) + 1), { expirationTtl: 3600 });
    await env.LIMITS.put(today, String(await count(env.LIMITS, today) + 1), { expirationTtl: 2 * 86400 });

    try {
      await env.EMAIL.send(letter(note, env));
    } catch (err) {
      return answer(503, "unavailable", `send failed ${err?.code || err?.name || "error"}`);
    }
    return answer(200, "sent");
  },
};
