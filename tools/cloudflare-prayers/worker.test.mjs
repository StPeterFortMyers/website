// Tests for the prayers Worker (decision 0067; each protection carried over from 0062 point 5 has a test).
// Run: node --test tools/cloudflare-prayers/worker.test.mjs  (tests/test_site.py runs these too, when Node is installed.)
import { test, beforeEach, before } from "node:test";
import assert from "node:assert/strict";
import worker, { check, seal, sundays } from "./worker.js";

const SITE = "https://stpeterorthodoxchurch.com";
const INFO = new TextEncoder().encode("stpeter-prayers v1");
const unb64 = s => Uint8Array.from(atob(s.replace(/-/g, "+").replace(/_/g, "/")), c => c.charCodeAt(0));

// The Studio's side, as README.md "The format" describes it: what the Studio must do to read an entry.
async function open(entry, privateKey, id) {
  assert.equal(entry.v, 1);
  assert.equal(entry.alg, "ECDH-P256+HKDF-SHA256+A256GCM");
  const theirs = await crypto.subtle.importKey("jwk", entry.epk, { name: "ECDH", namedCurve: "P-256" }, false, []);
  const shared = await crypto.subtle.deriveBits({ name: "ECDH", public: theirs }, privateKey, 256);
  const hkdf = await crypto.subtle.importKey("raw", shared, "HKDF", false, ["deriveKey"]);
  const key = await crypto.subtle.deriveKey({ name: "HKDF", hash: "SHA-256", salt: unb64(entry.salt), info: INFO }, hkdf,
    { name: "AES-GCM", length: 256 }, false, ["decrypt"]);
  const text = await crypto.subtle.decrypt({ name: "AES-GCM", iv: unb64(entry.iv), additionalData: new TextEncoder().encode(id) },
    key, unb64(entry.ct));
  return JSON.parse(new TextDecoder().decode(text));
}

let studio, publicJwk;
before(async () => {
  studio = await crypto.subtle.generateKey({ name: "ECDH", namedCurve: "P-256" }, true, ["deriveBits"]);
  const { kty, crv, x, y } = await crypto.subtle.exportKey("jwk", studio.publicKey);
  publicJwk = { kty, crv, x, y };
});

let inbox, limits, puts, verify, env;
beforeEach(() => {
  inbox = new Map(); limits = new Map(); puts = [];
  verify = { success: true, action: "prayers", hostname: "stpeterorthodoxchurch.com" };
  const kv = (map, name) => ({
    get: async k => map.get(k) ?? null,
    put: async (k, v, o) => { map.set(k, v); puts.push({ name, k, v, o }); },
  });
  env = {
    TURNSTILE_SECRET: "secret",
    STUDIO_PUBLIC_KEY: JSON.stringify(publicJwk),
    ALLOWED_ORIGINS: `${SITE},https://www.stpeterorthodoxchurch.com`,
    PER_VISITOR_HOURLY: "3",
    DAILY_LIMIT: "30",
    INBOX: kv(inbox, "INBOX"),
    LIMITS: kv(limits, "LIMITS"),
  };
  globalThis.fetch = async (url, init) => {
    assert.equal(url, "https://challenges.cloudflare.com/turnstile/v0/siteverify");
    assert.equal(init.body.get("secret"), "secret");
    return new Response(JSON.stringify(verify));
  };
});

// a post: names as [name, faith, state] (state "living" when left out), then the other fields. legacy: no state
// fields at all, as the page sent them before 0069.
const body = (names = [["Maria", "orthodox"], ["John", "non-orthodox", "reposed"]], over = {}, legacy = false) => {
  const p = new URLSearchParams();
  for (const [name, faith, state = name || faith ? "living" : ""] of names) {
    p.append("name", name); p.append("faith", faith);
    if (!legacy) p.append("state", state);
  }
  const fields = { from: "Anna", email: "", website: "", t: String(Date.now() - 60_000), "cf-turnstile-response": "token", ...over };
  for (const [k, v] of Object.entries(fields)) p.set(k, v);
  return p;
};
const post = (names, over, { origin = SITE, path = "/send", method = "POST", type = "application/x-www-form-urlencoded", ip = "203.0.113.9" } = {}) =>
  worker.fetch(new Request(`https://prayers.stpeterorthodoxchurch.com${path}`, {
    method, headers: { Origin: origin, "Content-Type": type, "CF-Connecting-IP": ip },
    body: method === "GET" ? undefined : body(names, over).toString(),
  }), env);

test("a good request is stored once, encrypted, for 14 days, and only the Studio's key can read it", async () => {
  const reply = await post(undefined, { email: "anna@example.com" });
  assert.equal(reply.status, 200);
  assert.equal(reply.headers.get("Access-Control-Allow-Origin"), SITE);
  const answer = await reply.json();
  assert.equal(answer.ok, true);
  assert.equal(answer.result, "stored");
  assert.equal(answer.sundays.length, 4);
  assert.equal(answer.names, undefined);                  // the page shows the names from itself, not from the server

  assert.equal(inbox.size, 1);
  const [[id, value]] = [...inbox];
  assert.match(id, /^r:\d{4}-\d\d-\d\dT[\d:.]+Z:[0-9a-f-]{36}$/);
  assert.equal(puts.find(p => p.name === "INBOX").o.expirationTtl, 14 * 86400);
  for (const word of ["Maria", "John", "Anna", "anna@example.com", "orthodox", "living"]) assert.ok(!value.includes(word), word);

  const request = await open(JSON.parse(value), studio.privateKey, id);
  assert.deepEqual(request.names, [{ name: "Maria", orthodox: true, living: true }, { name: "John", orthodox: false, living: false }]);
  assert.equal(request.from, "Anna");
  assert.equal(request.email, "anna@example.com");
  assert.deepEqual(request.sundays, answer.sundays);
  assert.equal(request.id, id);
});

test("an entry can't be read under another id, nor with another key", async () => {
  await post();
  const [[id, value]] = [...inbox];
  await assert.rejects(open(JSON.parse(value), studio.privateKey, "r:someone-else"));
  const other = await crypto.subtle.generateKey({ name: "ECDH", namedCurve: "P-256" }, true, ["deriveBits"]);
  await assert.rejects(open(JSON.parse(value), other.privateKey, id));
});

test("each request is sealed with a fresh key, salt and nonce", async () => {
  const a = await seal({ x: 1 }, publicJwk, "r:a"), b = await seal({ x: 1 }, publicJwk, "r:a");
  assert.notEqual(a.epk.x, b.epk.x);
  assert.notEqual(a.salt, b.salt);
  assert.notEqual(a.iv, b.iv);
  assert.notEqual(a.ct, b.ct);
});

test("no email is ever sent, and nothing goes anywhere but Turnstile and KV", async () => {
  const calls = [];
  const inner = globalThis.fetch;
  globalThis.fetch = async (url, init) => { calls.push(url); return inner(url, init); };
  env.EMAIL = { send: async () => assert.fail("no email") };
  assert.equal((await post()).status, 200);
  assert.deepEqual(calls, ["https://challenges.cloudflare.com/turnstile/v0/siteverify"]);
});

test("names: 1-10, each marked Orthodox or non-Orthodox, letters and common punctuation", async () => {
  assert.equal((await post([["Maria", ""]])).status, 400);                         // no default faith
  assert.equal((await post([["Maria", "catholic"]])).status, 400);
  assert.equal((await post([])).status, 400);                                      // at least one name
  assert.equal((await post([["", ""]])).status, 400);
  assert.equal((await post([["", "orthodox"]])).status, 400);
  assert.equal((await post([["x".repeat(61), "orthodox"]])).status, 400);
  assert.equal((await post([["<b>Maria</b>", "orthodox"]])).status, 400);
  assert.equal((await post([["Maria http://spam.example", "orthodox"]])).status, 400);
  assert.equal((await post([["Maria 3", "orthodox"]])).status, 400);
  assert.equal((await post(Array.from({ length: 11 }, () => ["Maria", "orthodox"]))).status, 400);
  assert.equal(inbox.size, 0);

  const ok = [["Μαρία", "orthodox"], ["Jean-Pierre", "non-orthodox"], ["Mary O'Neil", "orthodox"], ["Fr. Seraphim (Rose)", "orthodox"],
    ["Наталья", "orthodox"], ["", ""]];                                           // an untouched empty row is skipped
  assert.equal((await post(ok)).status, 200);
  const [[id, value]] = [...inbox];
  const request = await open(JSON.parse(value), studio.privateKey, id);
  assert.equal(request.names.length, 5);
  assert.equal(request.names[0].name, "Μαρία");
  assert.equal((await post(Array.from({ length: 10 }, () => ["Maria", "orthodox"]), {}, { ip: "198.51.100.1" })).status, 200);
});

test("the requester's name is required; the email is optional but must be one plain address", async () => {
  assert.equal((await post(undefined, { from: "" })).status, 400);
  assert.equal((await post(undefined, { from: "x".repeat(101) })).status, 400);
  for (const email of ["a@example.com\r\nBcc: x@example.com", "a@example.com, x@example.com", "<a@example.com>", "a@b"]) {
    assert.equal((await post(undefined, { email })).status, 400, email);
  }
  assert.equal(inbox.size, 0);
  assert.equal((await post(undefined, { from: "Anna\r\nX", email: "" })).status, 200);
  const [[id, value]] = [...inbox];
  assert.equal((await open(JSON.parse(value), studio.privateKey, id)).from, "Anna X");
});

// 0069: each name is marked living or reposed, with no default
const raw = p => worker.fetch(new Request(`https://prayers.stpeterorthodoxchurch.com/send`, {
  method: "POST", headers: { Origin: SITE, "Content-Type": "application/x-www-form-urlencoded" }, body: p.toString(),
}), env);
test("each name is living or reposed: no default, nothing else", async () => {
  assert.equal((await post([["Maria", "orthodox", ""]])).status, 400);
  assert.equal((await post([["Maria", "orthodox", "dead"]])).status, 400);
  assert.equal((await post([["Maria", "orthodox", "toString"]])).status, 400);
  assert.equal((await post([["Maria", "toString", "living"]])).status, 400);
  const short = body([["Maria", "orthodox", "living"], ["John", "orthodox", "reposed"]]);
  short.delete("state"); short.append("state", "reposed");                       // two names, one state
  assert.equal((await raw(short)).status, 400);
  assert.equal(inbox.size, 0);

  const all = [["Maria", "orthodox", "living"], ["John", "non-orthodox", "living"], ["Basil", "orthodox", "reposed"],
    ["Ruth", "non-orthodox", "reposed"]];
  assert.equal((await post(all)).status, 200);
  const [[id, value]] = [...inbox];
  const request = await open(JSON.parse(value), studio.privateKey, id);
  assert.deepEqual(request.names.map(n => [n.name, n.orthodox, n.living]),
    [["Maria", true, true], ["John", false, true], ["Basil", true, false], ["Ruth", false, false]]);
});

test("a post from the page as it was before 0069 (no living or reposed) counts its names as living", async () => {
  assert.equal((await raw(body([["Maria", "orthodox"], ["John", "non-orthodox"]], {}, true))).status, 200);
  const [[id, value]] = [...inbox];
  const request = await open(JSON.parse(value), studio.privateKey, id);
  assert.ok(request.names.every(n => n.living === true));
});

test("names and faiths must come in pairs", async () => {
  const p = body(); p.append("faith", "orthodox");
  const reply = await worker.fetch(new Request(`https://prayers.stpeterorthodoxchurch.com/send`, {
    method: "POST", headers: { Origin: SITE, "Content-Type": "application/x-www-form-urlencoded" }, body: p.toString(),
  }), env);
  assert.equal(reply.status, 400);
});

test("the hidden field is dropped quietly", async () => {
  assert.equal((await post(undefined, { website: "http://spam.example" })).status, 200);
  assert.equal(inbox.size, 0);
  assert.equal(limits.size, 0);
});

test("a post too fast to be a person's is asked to try again, never thanked", async () => {
  for (const over of [{ t: String(Date.now()) }, { t: "" }, { ms: "500" }, { ms: "" }, { ms: "x" }]) {
    const reply = await post(undefined, over);
    assert.equal(reply.status, 403);
    assert.equal((await reply.json()).result, "check");
  }
});

test("a wrong clock or a page left open for days never loses a post", async () => {
  for (const t of [Date.now() + 3600_000, Date.now() - 3 * 86400_000]) {
    const reply = await post(undefined, { t: String(t), ms: "60000" });
    assert.equal(reply.status, 200);
    assert.equal((await reply.json()).result, "stored");
  }
  assert.equal(inbox.size, 2);
});

test("Turnstile must pass, for this form and this site", async () => {
  verify = { success: false };
  assert.equal((await post()).status, 403);
  verify = { success: true, action: "contact", hostname: "stpeterorthodoxchurch.com" };    // the contact form's token
  assert.equal((await post()).status, 403);
  verify = { success: true, action: "prayers", hostname: "evil.example" };
  assert.equal((await post()).status, 403);
  verify = { success: true, action: "prayers", hostname: "stpeterorthodoxchurch.com" };
  assert.equal((await post(undefined, { "cf-turnstile-response": "" })).status, 403);
  assert.equal(inbox.size, 0);
  assert.equal(limits.size, 0);                           // failed checks don't spend the counters
});

test("one visitor gets three an hour; everyone together gets the daily ceiling; no address is kept", async () => {
  for (let i = 0; i < 3; i++) assert.equal((await post()).status, 200);
  const fourth = await post();
  assert.equal(fourth.status, 429);
  assert.equal((await fourth.json()).result, "busy");
  assert.equal((await post(undefined, {}, { ip: "198.51.100.7" })).status, 200);
  env.DAILY_LIMIT = "4";
  assert.equal((await post(undefined, {}, { ip: "192.0.2.1" })).status, 429);
  assert.equal(inbox.size, 4);
  assert.ok([...limits.keys()].every(k => !k.includes("203.0.113.9")));
  assert.ok([...inbox.keys()].every(k => k.startsWith("r:")));                     // counters never land in the inbox
});

test("narrow doors: only POST /send, from the parish's pages, as a small form", async () => {
  assert.equal((await post(undefined, {}, { method: "GET" })).status, 404);
  assert.equal((await post(undefined, {}, { path: "/" })).status, 404);
  assert.equal((await post(undefined, {}, { origin: "https://evil.example" })).status, 404);
  assert.equal((await post(undefined, {}, { origin: "" })).status, 404);
  assert.equal((await post(undefined, {}, { type: "application/json" })).status, 400);
  assert.equal((await post(undefined, { from: "x".repeat(9000) })).status, 413);
  assert.equal(inbox.size, 0);
});

test("missing setup fails closed, and a private key is never accepted as the Studio's key", async () => {
  for (const key of ["", "not json", JSON.stringify({ kty: "RSA" }), JSON.stringify({ ...publicJwk, d: "private" })]) {
    env.STUDIO_PUBLIC_KEY = key;
    assert.equal((await post()).status, 503, key);
  }
  env.STUDIO_PUBLIC_KEY = JSON.stringify(publicJwk);
  delete env.INBOX;
  assert.equal((await post()).status, 503);
  assert.equal(inbox.size, 0);
});

test("a failed store says so, so the page can offer email instead", async () => {
  env.INBOX.put = async () => { throw new Error("KV down"); };
  const reply = await post();
  assert.equal(reply.status, 503);
  assert.equal((await reply.json()).result, "unavailable");
});

test("check() keeps the names in order and drops untouched empty rows", () => {
  const { request } = check(body([["Maria", "orthodox"], ["", ""], ["John", "non-orthodox"]]));
  assert.deepEqual(request.names.map(n => n.name), ["Maria", "John"]);
});

// 0067 point 4: before Sunday 00:00 Fort Myers time, that Sunday; on a Sunday, the next one.
const at = (local, offset = "-05:00") => Date.parse(`${local}${offset}`);
test("the four Sundays", () => {
  assert.deepEqual(sundays(at("2026-12-19T15:00:00")), ["2026-12-20", "2026-12-27", "2027-01-03", "2027-01-10"]);  // Saturday
  assert.deepEqual(sundays(at("2026-12-19T23:59:59")), ["2026-12-20", "2026-12-27", "2027-01-03", "2027-01-10"]);
  assert.deepEqual(sundays(at("2026-12-20T00:00:00")), ["2026-12-27", "2027-01-03", "2027-01-10", "2027-01-17"]);  // Sunday
  assert.deepEqual(sundays(at("2026-12-20T23:59:00")), ["2026-12-27", "2027-01-03", "2027-01-10", "2027-01-17"]);
  assert.deepEqual(sundays(at("2026-12-21T00:00:00")), ["2026-12-27", "2027-01-03", "2027-01-10", "2027-01-17"]);  // Monday
  assert.deepEqual(sundays(at("2026-12-16T12:00:00")), ["2026-12-20", "2026-12-27", "2027-01-03", "2027-01-10"]);  // Wednesday
  // Saturday 9 pm in Fort Myers is already Sunday in UTC: still that Sunday
  assert.deepEqual(sundays(Date.parse("2026-12-20T02:00:00Z")), ["2026-12-20", "2026-12-27", "2027-01-03", "2027-01-10"]);
  // across the spring clock change (8 March 2026) and in summer time
  assert.deepEqual(sundays(at("2026-03-07T23:30:00")), ["2026-03-08", "2026-03-15", "2026-03-22", "2026-03-29"]);
  assert.deepEqual(sundays(at("2026-07-04T10:00:00", "-04:00")), ["2026-07-05", "2026-07-12", "2026-07-19", "2026-07-26"]);
  assert.deepEqual(sundays(at("2026-07-05T00:30:00", "-04:00")), ["2026-07-12", "2026-07-19", "2026-07-26", "2026-08-02"]);
});
