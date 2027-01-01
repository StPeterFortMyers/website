// Online giving (decision 0068): a Cloudflare Worker at giving.stpeterorthodoxchurch.com that starts one gift at a time.
// The Give page posts a fund, an amount and how often; this Worker checks them and asks Stripe for a Checkout Session,
// and answers with the session's client secret, which lets Stripe's own form open inside the page. Card and bank
// numbers go from the giver's browser to Stripe; they never reach the website or this Worker, which stores nothing
// about anyone. Setup: tools/cloudflare-giving/README.md.
//
// Forms that take small gifts are used by thieves to try out stolen cards, so, in the order a post meets it (0062 point 5):
//   - only POST /session, only from the parish's own pages (Origin), only a small form body; anything else is "Not found"
//   - a hidden field people never fill in, and a post faster than a person could type, are refused
//   - the fund must be one of ours, the amount between MIN_CENTS and MAX_CENTS, how often one of four choices
//   - at most PER_VISITOR_HOURLY starts an hour from one visitor and DAILY_LIMIT a day in all (counted in LIMITS)
//   - Cloudflare Turnstile, checked here on the server: fresh, used once, for this site and this form
// Logs say what happened to a post ("started", "refused: busy"), never an amount or a person.
import { FEES, FUNDS } from "./funds.js";

const MAX_BODY = 4 * 1024;
const MIN_MS = 2000;
const MAX_MS = 24 * 3600 * 1000;                          // only for a page that sends `t` (unhurried, below)
export const MIN_CENTS = 500, MAX_CENTS = 250_000;        // $5 to $2,500; home.json and site.js say the same
const OPEN_SECONDS = 3600;                                // an unfinished form closes after an hour (Stripe: 30 min to 24 h)
const PAY = { card: "card", bank: "us_bank_account" };   // card brings Apple Pay and Google Pay, where the browser has them
const EVERY = { once: null, week: ["week", 1], month: ["month", 1], quarter: ["month", 3] };   // Stripe's interval and how many
const VERIFY = "https://challenges.cloudflare.com/turnstile/v0/siteverify";
const STRIPE = "https://api.stripe.com/v1/checkout/sessions";
const STRIPE_VERSION = "2026-12-16.endive";               // goes with js.stripe.com/endive/ on the Give page

const list = s => String(s ?? "").split(",").map(x => x.trim()).filter(Boolean);

// "50", "$50", "1,250.00" -> cents, or null. Commas only between thousands, so "25,50" is refused, never read as 2550.
export function cents(text) {
  const m = /^\$?\s*(\d{1,3}(?:,\d{3})+|\d{1,7})(?:\.(\d{1,2}))?$/.exec(String(text ?? "").trim());
  return m ? Number(m[1].replace(/,/g, "")) * 100 + Number((m[2] || "").padEnd(2, "0")) : null;
}

// The least that leaves the whole gift after Stripe's fee. site.js has the same sum, to show it; this one is charged.
export function covered(gift, { percent, fixed, most = Infinity }) {
  const fee = total => Math.min(Math.round(total * percent / 100) + fixed, most);
  let total = Math.min(Math.floor((gift + fixed) / (1 - percent / 100)) - 2, gift + most);
  while (total - fee(total) < gift) total++;
  return total;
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

export function check(form, now = Date.now()) {
  if (form.get("website")) return { error: "trap" };
  if (!unhurried(form, now)) return { error: "timing" };
  const fund = form.get("fund") ?? "", every = form.get("every") ?? "", pay = form.get("pay") ?? "", amount = cents(form.get("amount"));
  if (!Object.hasOwn(FUNDS, fund)) return { error: "fund" };
  if (!Object.hasOwn(EVERY, every)) return { error: "every" };
  if (!Object.hasOwn(PAY, pay)) return { error: "pay" };
  if (amount === null || amount < MIN_CENTS || amount > MAX_CENTS) return { error: "amount" };
  return { gift: { fund, every, pay, amount, total: form.get("cover") === "1" ? covered(amount, FEES[pay]) : amount } };
}

// What Stripe is asked for. The fund is on the line item (its Product) and, for exports, in the metadata of the payment
// or the subscription. Stripe doesn't copy a subscription's metadata onto each later payment; the Product is on all.
export function session({ fund, every, pay, amount, total = amount }, now = Date.now()) {
  const p = new URLSearchParams({
    mode: EVERY[every] ? "subscription" : "payment",
    ui_mode: "embedded_page",
    redirect_on_completion: "never",                      // the Give page says thank you itself
    submit_type: "donate",
    expires_at: String(Math.floor(now / 1000) + OPEN_SECONDS),
    "allowed_payment_method_types[0]": PAY[pay],          // only the one chosen, since the fee differs
    "wallet_options[link][display]": "never",             // Stripe's Link shows otherwise, and brings Klarna (pay later) with it
    "line_items[0][quantity]": "1",
    "line_items[0][price_data][currency]": "usd",
    "line_items[0][price_data][product]": FUNDS[fund].product,
    "line_items[0][price_data][unit_amount]": String(total),
    "metadata[fund]": fund,
    "metadata[every]": every,
  });
  const what = EVERY[every] ? "subscription_data" : "payment_intent_data";
  p.set(`${what}[description]`, `Gift: ${FUNDS[fund].name}`);
  p.set(`${what}[metadata][fund]`, fund);
  p.set(`${what}[metadata][every]`, every);
  if (total > amount) p.set(`${what}[metadata][fee_covered]`, ((total - amount) / 100).toFixed(2));   // for the treasurer
  if (EVERY[every]) {
    p.set("line_items[0][price_data][recurring][interval]", EVERY[every][0]);
    p.set("line_items[0][price_data][recurring][interval_count]", String(EVERY[every][1]));
  } else p.set("customer_creation", "always");              // so a giver's one-time gifts can be found under their name
  return p;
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
    const result = await (await fetch(VERIFY, { method: "POST", body })).json();
    return result.success === true && result.action === "giving" && hosts.includes(result.hostname);
  } catch {
    return false;
  }
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (request.method !== "POST" || url.pathname !== "/session") return new Response("Not found", { status: 404 });
    const origins = list(env.ALLOWED_ORIGINS), origin = request.headers.get("Origin") || "";
    if (!origins.includes(origin)) return new Response("Not found", { status: 404 });
    const answer = (status, result, why, extra = {}) => {
      console.log(status === 200 ? "started" : `refused: ${why}`);
      return new Response(JSON.stringify({ ok: status === 200, result, ...extra }), {
        status,
        headers: { "Content-Type": "application/json", "Access-Control-Allow-Origin": origin, Vary: "Origin", "Cache-Control": "no-store" },
      });
    };

    if (!env.STRIPE_KEY || !env.TURNSTILE_SECRET || !env.LIMITS) return answer(503, "unavailable", "not set up");
    if (!(request.headers.get("Content-Type") || "").startsWith("application/x-www-form-urlencoded")) {
      return answer(400, "invalid", "content type");
    }
    if (Number(request.headers.get("Content-Length") || 0) > MAX_BODY) return answer(413, "invalid", "too large");
    const raw = await request.text();
    if (raw.length > MAX_BODY) return answer(413, "invalid", "too large");
    const form = new URLSearchParams(raw), now = Date.now();
    const { gift, error } = check(form, now);
    if (error === "trap" || error === "timing") return answer(403, "check", error);
    if (error) return answer(400, "invalid", error);

    const ip = request.headers.get("CF-Connecting-IP") || "";
    const hour = new Date(now).toISOString().slice(0, 13);
    const visitor = `v:${await hash(`${ip}|${hour}`)}`, today = `d:${hour.slice(0, 10)}`;   // no address is stored
    if (await count(env.LIMITS, visitor) >= Number(env.PER_VISITOR_HOURLY || 6)) return answer(429, "busy", "visitor");
    if (await count(env.LIMITS, today) >= Number(env.DAILY_LIMIT || 150)) return answer(429, "busy", "daily ceiling");
    if (!await turnstile(env, form.get("cf-turnstile-response"), ip, origins.map(o => new URL(o).hostname))) {
      return answer(403, "check", "turnstile");
    }
    await env.LIMITS.put(visitor, String(await count(env.LIMITS, visitor) + 1), { expirationTtl: 3600 });
    await env.LIMITS.put(today, String(await count(env.LIMITS, today) + 1), { expirationTtl: 2 * 86400 });

    try {
      const reply = await fetch(STRIPE, {
        method: "POST",
        headers: { Authorization: `Bearer ${env.STRIPE_KEY}`, "Stripe-Version": STRIPE_VERSION },
        body: session(gift, now),
      });
      const made = await reply.json();
      if (!reply.ok || !made.client_secret) {
        // Stripe's codes only: enough to find the cause in Stripe's own log, nothing about the gift
        return answer(503, "unavailable", `stripe ${reply.status} ${made.error?.type || ""} ${made.error?.code || ""}`.trim());
      }
      return answer(200, "ready", undefined, { clientSecret: made.client_secret, total: gift.total });
    } catch (err) {
      return answer(503, "unavailable", `stripe ${err?.name || "error"}`);
    }
  },
};
