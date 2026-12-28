// Tests for the website's clock (decision 0070). Run: node --test tools/cloudflare-rebuild/worker.test.mjs
// (tests/test_site.py runs these too, when Node is installed.)
import { test, beforeEach, afterEach } from "node:test";
import assert from "node:assert/strict";
import worker, { always, fingerprint } from "./worker.js";

const event = (uid, title, extra = "", stamp = "20261227T000000Z") =>
  `BEGIN:VEVENT\r\nDTSTART:20270110T171500Z\r\nDTSTAMP:${stamp}\r\nUID:${uid}\r\n${extra}SUMMARY:${title}\r\nEND:VEVENT\r\n`;
const ics = (...events) => `BEGIN:VCALENDAR\r\nVERSION:2.0\r\n${events.join("")}END:VCALENDAR\r\n`;
const CALENDAR = ics(event("1", "Class"), event("2", "Assembly"));
const QUIET = Date.parse("2026-12-28T15:16:00Z");          // 10:16 am in Fort Myers
const SIX = Date.parse("2026-12-28T11:01:00Z");            // 6:01 am

let calendar, google, github, started, kept, env;
const real = globalThis.fetch;
beforeEach(() => {
  calendar = CALENDAR; google = 200; github = 204; started = []; kept = new Map();
  env = { GITHUB_TOKEN: "t", CALENDAR_ICS: "https://calendar.example/basic.ics",
          CLOCK: { get: async k => kept.get(k) ?? null, put: async (k, v) => void kept.set(k, v) } };
  globalThis.fetch = async (url, options) => {
    if (url === env.CALENDAR_ICS) return new Response(calendar, { status: google });
    assert.match(url, /^https:\/\/api\.github\.com\/repos\/StPeterFortMyers\/website\/.*publish\.yml\/dispatches$/);
    if (github === 204) started.push(JSON.parse(options.body));
    return new Response(github === 204 ? null : "no", { status: github });
  };
});
afterEach(() => { globalThis.fetch = real; });
const tick = time => worker.scheduled({ scheduledTime: time }, env, {});

test("a new time stamp or another order is not a change", async () => {
  const other = ics(event("2", "Assembly", "", "20261228T101010Z"), event("1", "Class", "", "20261228T101010Z"));
  assert.equal(await fingerprint(other), await fingerprint(CALENDAR));
});

test("a name, time, place, skipped day or cancelled event is a change", async () => {
  const was = await fingerprint(CALENDAR);
  for (const now of [ics(event("1", "Class"), event("2", "General Assembly")), ics(event("1", "Class")),
    CALENDAR.replace("T171500Z", "T181500Z"), ics(event("1", "Class", "LOCATION:Hall\r\n"), event("2", "Assembly")),
    ics(event("1", "Class", "EXDATE:20270117T171500Z\r\n"), event("2", "Assembly")),
    ics(event("1", "Class", "STATUS:CANCELLED\r\n"), event("2", "Assembly"))]) {
    assert.notEqual(await fingerprint(now), was);
  }
});

test("a change in the second half of a long, folded name counts", async () => {
  const long = end => ics(event("1", `A very long name that Google folds\r\n  over ${end}`));
  assert.notEqual(await fingerprint(long("two lines")), await fingerprint(long("three lines")));
});

test("a page or half a calendar is refused", async () => {
  await assert.rejects(fingerprint("<html>Sorry</html>"));
  await assert.rejects(fingerprint(CALENDAR.slice(0, -20)));
});

test("a run starts when the calendar changed, and only then", async () => {
  await tick(QUIET);
  await tick(QUIET);
  assert.equal(started.length, 1);
  calendar = ics(event("1", "Class"));
  await tick(QUIET);
  await tick(QUIET);
  assert.equal(started.length, 2);
  assert.deepEqual(started[1], { ref: "main", inputs: { dry_run: false, reason: "Cloudflare clock (the calendar changed)" } });
});

test("when GitHub says no, the next check tries again", async () => {
  github = 500;
  await assert.rejects(tick(QUIET), /GitHub answered 500/);
  github = 204;
  await tick(QUIET);
  assert.equal(started.length, 1);
});

test("a calendar that can't be read starts nothing, but never stops the four runs a day", async () => {
  google = 503;
  await assert.rejects(tick(QUIET), /Google answered 503/);
  assert.equal(started.length, 0);
  await assert.rejects(tick(SIX), /Google answered 503/);
  assert.equal(started.length, 1);
  delete env.CLOCK;                                        // nor does a half-finished setup
  await assert.rejects(tick(SIX), /isn't set up/);
  assert.equal(started.length, 2);
});

test("exactly four runs a day for certain, by Fort Myers time, in winter and summer", () => {
  for (const [day, hours] of [["2026-12-28", [5, 11, 17, 23]], ["2027-07-01", [4, 10, 16, 22]]]) {
    const found = [];
    for (let m = 1; m < 24 * 60; m += 15) {
      const time = Date.parse(`${day}T00:00:00Z`) + m * 60000;
      if (always(time)) found.push(new Date(time).toISOString().slice(11, 16));
    }
    assert.deepEqual(found, hours.map(h => `${String(h).padStart(2, "0")}:01`));
  }
});

test("web requests get nothing", async () => {
  assert.equal((await worker.fetch()).status, 404);
});
