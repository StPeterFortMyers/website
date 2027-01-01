// Tests for the giving Worker (decision 0068). Run: node --test tools/cloudflare-giving/worker.test.mjs
// (tests/test_site.py runs these too, when Node is installed.) Stripe and Turnstile are stand-ins here.
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";
import worker, { cents, covered, session } from "./worker.js";
import { FEES, FUNDS } from "./funds.js";

const SITE = "https://stpeterorthodoxchurch.com";
let env, limits, verify, stripe, asked;
beforeEach(() => {
  limits = new Map(); asked = [];
  verify = { success: true, action: "giving", hostname: "stpeterorthodoxchurch.com" };
  stripe = () => new Response(JSON.stringify({ id: "cs_1", client_secret: "cs_made_up" }));
  env = {
    STRIPE_KEY: "stand-in", TURNSTILE_SECRET: "secret", ALLOWED_ORIGINS: `${SITE},https://www.stpeterorthodoxchurch.com`,
    PER_VISITOR_HOURLY: "6", DAILY_LIMIT: "150",
    LIMITS: { get: async k => limits.get(k) ?? null, put: async (k, v) => void limits.set(k, v) },
  };
  globalThis.fetch = async (url, init) => {
    if (url.includes("turnstile")) return new Response(JSON.stringify(verify));
    assert.equal(url, "https://api.stripe.com/v1/checkout/sessions");
    asked.push(init);
    return stripe();
  };
});
const post = (over = {}, { origin = SITE, path = "/session", method = "POST", type = "application/x-www-form-urlencoded", ip = "203.0.113.9" } = {}) =>
  worker.fetch(new Request(`https://giving.stpeterorthodoxchurch.com${path}`, {
    method, headers: { Origin: origin, "Content-Type": type, "CF-Connecting-IP": ip },
    body: method === "GET" ? undefined : new URLSearchParams({
      fund: "general", amount: "50", every: "once", pay: "card", website: "", t: String(Date.now() - 60_000), "cf-turnstile-response": "token", ...over,
    }).toString(),
  }), env);

test("a one-time gift opens a Stripe payment for the right fund and amount", async () => {
  const reply = await post({ fund: "candles", amount: "$1,250.50" });
  assert.equal(reply.status, 200);
  assert.equal(reply.headers.get("Access-Control-Allow-Origin"), SITE);
  assert.deepEqual(await reply.json(), { ok: true, result: "ready", clientSecret: "cs_made_up", total: 125050 });
  const { headers, body } = asked[0];
  assert.equal(headers.Authorization, "Bearer stand-in");
  assert.equal(body.get("mode"), "payment");
  assert.equal(body.get("ui_mode"), "embedded_page");
  assert.equal(body.get("submit_type"), "donate");
  assert.equal(body.get("line_items[0][price_data][product]"), FUNDS.candles.product);
  assert.equal(body.get("line_items[0][price_data][unit_amount]"), "125050");
  assert.equal(body.get("payment_intent_data[metadata][fund]"), "candles");
  assert.equal(body.get("line_items[0][price_data][recurring][interval]"), null);
  assert.deepEqual([0, 1].map(i => body.get(`allowed_payment_method_types[${i}]`)), ["card", null]);
  assert.equal(body.get("payment_intent_data[metadata][fee_covered]"), null);
  assert.equal(body.get("wallet_options[link][display]"), "never");      // no Link, so no Klarna "pay later"
});

test("a recurring gift opens a subscription, and sends nothing Stripe only takes for a payment", () => {
  for (const [every, interval, count] of [["week", "week", "1"], ["month", "month", "1"], ["quarter", "month", "3"]]) {
    const p = session({ fund: "mortgage", every, pay: "bank", amount: 5000, total: 5040 });
    assert.equal(p.get("mode"), "subscription");
    assert.equal(p.get("line_items[0][price_data][recurring][interval]"), interval);
    assert.equal(p.get("line_items[0][price_data][recurring][interval_count]"), count);
    assert.equal(p.get("subscription_data[metadata][every]"), every);
    assert.equal(p.get("subscription_data[metadata][fund]"), "mortgage");
    assert.equal(p.get("line_items[0][price_data][unit_amount]"), "5040");
    assert.equal(p.get("subscription_data[metadata][fee_covered]"), "0.40");
    assert.equal(p.get("allowed_payment_method_types[0]"), "us_bank_account");
    assert.ok(![...p.keys()].some(k => k.startsWith("payment_intent_data") || k === "customer_creation"));
  }
});

test("every fund can be given to; anything else is refused", async () => {
  for (const fund of Object.keys(FUNDS)) assert.equal((await post({ fund }, { ip: fund })).status, 200, fund);
  for (const over of [{ fund: "" }, { fund: "toString" }, { fund: "other" }, { every: "day" }, { every: "constructor" }, { pay: "" }, { pay: "link" }]) {
    assert.equal((await post(over)).status, 400, JSON.stringify(over));
  }
});

test("amounts are read exactly, and only between $5 and $2,500", async () => {
  for (const [text, want] of [["50", 5000], ["$50", 5000], ["50.5", 5050], ["19.99", 1999], ["1,250", 125000], ["1.10", 110],
    ["25,50", null], ["1,25", null], ["-5", null], ["1e3", null], ["5.001", null], ["", null], ["NaN", null], ["50 USD", null]]) {
    assert.equal(cents(text), want, text);
  }
  for (const amount of ["4.99", "2500.01", "10,000", "0", "abc"]) assert.equal((await post({ amount })).status, 400, amount);
  for (const amount of ["5", "2,500"]) assert.equal((await post({ amount })).status, 200, amount);
});

test("covering the fee: the whole gift is left, by card and by bank, and only when asked", async () => {
  for (const [gift, card, bank] of [[500, 546, 504], [5000, 5180, 5040], [10000, 10330, 10081], [100000, 103017, 100500]]) {
    assert.equal(covered(gift, FEES.card), card);
    assert.equal(covered(gift, FEES.bank), bank);
  }
  for (const { percent, fixed, most = Infinity } of Object.values(FEES)) {
    for (let gift = 500; gift <= 250_000; gift += 337) {
      const total = covered(gift, { percent, fixed, most }), left = total - Math.min(Math.round(total * percent / 100) + fixed, most);
      assert.ok(left >= gift && left <= gift + 1, `${gift} ${total}`);
    }
  }
  assert.equal((await (await post({ cover: "1" })).json()).total, 5180);
  assert.equal((await (await post({ cover: "1", pay: "bank" })).json()).total, 5040);
  assert.equal((await (await post({ cover: "yes", total: "1" })).json()).total, 5000);
});

test("only POST /session, only from the parish's pages, only a small form", async () => {
  assert.equal((await post({}, { method: "GET" })).status, 404);
  assert.equal((await post({}, { path: "/" })).status, 404);
  assert.equal((await post({}, { origin: "https://evil.example" })).status, 404);
  assert.equal((await post({}, { type: "application/json" })).status, 400);
  assert.equal((await post({ fund: "x".repeat(5000) })).status, 413);
  assert.equal(asked.length, 0);
});

test("bots: the hidden field, a post too fast or stale, and Turnstile", async () => {
  assert.equal((await post({ website: "x" })).status, 403);
  assert.equal((await post({ t: String(Date.now()) })).status, 403);
  assert.equal((await post({ t: "0" })).status, 403);
  for (const bad of [{ success: false }, { success: true, action: "contact", hostname: "stpeterorthodoxchurch.com" },
    { success: true, action: "giving", hostname: "evil.example" }]) {
    verify = bad;
    assert.equal((await post()).status, 403);
  }
  assert.equal(asked.length, 0);
});

test("a post too fast to be a person's is asked to try again, never thanked", async () => {
  for (const over of [{ t: String(Date.now()) }, { t: "" }, { ms: "500" }, { ms: "" }, { ms: "x" }]) {
    const reply = await post(over);
    assert.equal(reply.status, 403);
    assert.equal((await reply.json()).result, "check");
  }
});

test("a wrong clock or a page left open for days never loses a post", async () => {
  for (const t of [Date.now() + 3600_000, Date.now() - 3 * 86400_000]) {
    const reply = await post({ t: String(t), ms: "60000" });
    assert.equal(reply.status, 200);
    assert.equal((await reply.json()).result, "ready");
  }
  assert.equal(asked.length, 2);
});

test("limits: six an hour for one visitor, and a ceiling for the day", async () => {
  for (let i = 0; i < 6; i++) assert.equal((await post()).status, 200);
  assert.equal((await post()).status, 429);
  assert.equal((await post({}, { ip: "198.51.100.1" })).status, 200);
  env.DAILY_LIMIT = "7";
  assert.equal((await post({}, { ip: "198.51.100.2" })).status, 429);
  assert.ok(![...limits.keys()].some(k => k.includes("203.0.113")));
});

test("closed until set up, and Stripe's own errors never reach the page", async () => {
  for (const key of ["STRIPE_KEY", "TURNSTILE_SECRET", "LIMITS"]) {
    const { [key]: _, ...without } = env, whole = env;
    env = without;
    assert.equal((await post()).status, 503, key);
    env = whole;
  }
  stripe = () => new Response(JSON.stringify({ error: { type: "invalid_request_error", code: "resource_missing", message: "private detail" } }), { status: 400 });
  const reply = await post();
  assert.equal(reply.status, 503);
  assert.deepEqual(await reply.json(), { ok: false, result: "unavailable" });
  stripe = () => { throw new TypeError("down"); };
  assert.equal((await post()).status, 503);
});
