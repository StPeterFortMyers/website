// Tests for the contact Worker (decision 0062, point 5: each protection has a test). Run: node --test tools/cloudflare-contact/
// tests/test_site.py runs these too, when Node is installed.
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";
import worker, { check, letter, oneLine, plain } from "./worker.js";

const SITE = "https://stpeterorthodoxchurch.com";
const TOPICS = ["A question", "Planning a visit", "A prayer request", "Something else"];

let sent, kv, verify, env;
beforeEach(() => {
  sent = [];
  kv = new Map();
  verify = { success: true, action: "contact", hostname: "stpeterorthodoxchurch.com" };
  env = {
    TO_ADDRESS: "parish-inbox@example.org",
    FROM_ADDRESS: "website-form@stpeterorthodoxchurch.com",
    TURNSTILE_SECRET: "secret",
    ALLOWED_ORIGINS: `${SITE},https://www.stpeterorthodoxchurch.com`,
    TOPICS: JSON.stringify(TOPICS),
    PER_VISITOR_HOURLY: "3",
    DAILY_LIMIT: "30",
    EMAIL: { send: async m => { sent.push(m); return { messageId: "x" }; } },
    LIMITS: { get: async k => kv.get(k) ?? null, put: async (k, v) => { kv.set(k, v); } },
  };
  globalThis.fetch = async (url, init) => {
    assert.equal(url, "https://challenges.cloudflare.com/turnstile/v0/siteverify");
    assert.equal(init.body.get("secret"), "secret");
    return new Response(JSON.stringify(verify));
  };
});

const fields = over => ({
  name: "Maria", email: "maria@example.com", phone: "", topic: "A question", note: "When is Vespers?",
  website: "", t: String(Date.now() - 60_000), "cf-turnstile-response": "token", ...over,
});
const post = (over = {}, { origin = SITE, path = "/send", method = "POST", type = "application/x-www-form-urlencoded", ip = "203.0.113.9" } = {}) =>
  worker.fetch(new Request(`https://forms.stpeterorthodoxchurch.com${path}`, {
    method, headers: { Origin: origin, "Content-Type": type, "CF-Connecting-IP": ip },
    body: method === "GET" ? undefined : new URLSearchParams(fields(over)).toString(),
  }), env);

test("a good note is sent, once, to the fixed inbox, as plain text, with the writer as Reply-To", async () => {
  const reply = await post({ phone: "(239) 555-0100" });
  assert.equal(reply.status, 200);
  assert.equal(reply.headers.get("Access-Control-Allow-Origin"), SITE);
  assert.deepEqual(await reply.json(), { ok: true, result: "sent" });
  assert.equal(sent.length, 1);
  const [m] = sent;
  assert.equal(m.to, "parish-inbox@example.org");
  assert.equal(m.replyTo, "maria@example.com");
  assert.equal(m.html, undefined);
  assert.match(m.text, /Phone: \(239\) 555-0100/);
  assert.equal(m.subject, "Website note: A question (Maria)");
});

test("the recipient can't be changed from the form", async () => {
  await post({ to: "victim@example.com", cc: "victim@example.com", bcc: "victim@example.com" });
  assert.equal(sent.length, 1);
  assert.equal(sent[0].to, "parish-inbox@example.org");
  assert.equal(sent[0].cc, undefined);
  assert.equal(sent[0].bcc, undefined);
  assert.ok(!JSON.stringify(sent[0]).includes("victim"));
});

test("nothing is ever sent to the writer's address", async () => {
  await post({ email: "stranger@example.com" });
  assert.equal(sent.length, 1);
  assert.notEqual(sent[0].to, "stranger@example.com");
});

test("header injection is refused or flattened", async () => {
  for (const email of ["a@example.com\r\nBcc: x@example.com", "a@example.com, x@example.com", "a@example.com\nx", "<a@example.com>", "a@b"]) {
    assert.equal((await post({ email })).status, 400, email);
  }
  await post({ name: "Maria\r\nBcc: x@example.com" });
  assert.equal(sent.length, 1);
  assert.ok(!/[\r\n]/.test(sent[0].subject));
  assert.ok(!/[\r\n]/.test(oneLine("a\r\nb c")));
  assert.equal(plain("a\r\nb\u0000c"), "a\nbc");
});

test("only the menu's topics are accepted", async () => {
  assert.equal((await post({ topic: "Free money\r\nBcc: x" })).status, 400);
  assert.equal(sent.length, 0);
});

test("lengths and links are limited", async () => {
  assert.equal((await post({ note: "x".repeat(5001) })).status, 400);
  assert.equal((await post({ name: "x".repeat(101) })).status, 400);
  assert.equal((await post({ phone: "555<b>0100" })).status, 400);
  assert.equal((await post({ note: "http://a http://b www.c https://d" })).status, 400);
  assert.equal((await post({ note: "" })).status, 400);
  assert.equal(sent.length, 0);
});

test("the hidden field is dropped quietly", async () => {
  assert.equal((await post({ website: "http://spam.example" })).status, 200);
  assert.equal(sent.length, 0);
  assert.equal(kv.size, 0);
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
    assert.equal((await reply.json()).result, "sent");
  }
  assert.equal(sent.length, 2);
});

test("Turnstile must pass, for this form and this site", async () => {
  verify = { success: false };
  assert.equal((await post()).status, 403);
  verify = { success: true, action: "login", hostname: "stpeterorthodoxchurch.com" };
  assert.equal((await post()).status, 403);
  verify = { success: true, action: "contact", hostname: "evil.example" };
  assert.equal((await post()).status, 403);
  assert.equal((await post({ "cf-turnstile-response": "" })).status, 403);
  assert.equal(sent.length, 0);
  assert.equal(kv.size, 0);                               // failed checks don't spend the counters
});

test("one visitor gets three an hour; everyone together gets the daily ceiling", async () => {
  for (let i = 0; i < 3; i++) assert.equal((await post()).status, 200);
  const fourth = await post();
  assert.equal(fourth.status, 429);
  assert.equal((await fourth.json()).result, "busy");
  assert.equal((await post({}, { ip: "198.51.100.7" })).status, 200);
  env.DAILY_LIMIT = "4";
  assert.equal((await post({}, { ip: "192.0.2.1" })).status, 429);
  assert.equal(sent.length, 4);
  assert.ok([...kv.keys()].every(k => !k.includes("203.0.113.9")));   // no visitor address is stored
});

test("narrow doors: only POST /send, from the parish's pages, as a small form", async () => {
  assert.equal((await post({}, { method: "GET" })).status, 404);
  assert.equal((await post({}, { path: "/" })).status, 404);
  assert.equal((await post({}, { origin: "https://evil.example" })).status, 404);
  assert.equal((await post({}, { origin: "" })).status, 404);
  assert.equal((await post({}, { type: "application/json" })).status, 400);
  assert.equal((await post({ note: "x".repeat(17000) })).status, 413);
  assert.equal(sent.length, 0);
});

test("missing setup fails closed", async () => {
  delete env.TO_ADDRESS;
  assert.equal((await post()).status, 503);
  assert.equal(sent.length, 0);
});

test("a failed send says so, so the page can offer the reader's own email", async () => {
  env.EMAIL.send = async () => { throw Object.assign(new Error("no"), { code: "E_RECIPIENT_NOT_ALLOWED" }); };
  const reply = await post();
  assert.equal(reply.status, 503);
  assert.equal((await reply.json()).result, "unavailable");
});

test("check() and letter() keep the note's words and nothing extra", () => {
  const form = new URLSearchParams(fields({ note: "Line one\r\nLine two" }));
  const { note } = check(form, env);
  const m = letter(note, env);
  assert.match(m.text, /Line one\nLine two/);
  assert.ok(!m.text.includes("Phone:"));
});
