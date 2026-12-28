// The website's clock (decisions 0059 and 0070): a Cloudflare Worker that starts the `publish` workflow on GitHub when
// the parish calendar has changed, and four times a day whatever happened. Homilies, live streams, newsletters and
// changes to the site start their own runs, so nothing else needs a clock.
//
// Its Cron Trigger fires every 15 minutes (minutes 1, 16, 31 and 46):
//   - at 12:01 am, 6:01 am, 12:01 pm and 6:01 pm in Fort Myers it always starts a run: the first turns "Today" over,
//     and all four catch a message that went astray;
//   - otherwise it reads the calendar from Google and starts a run only if an event changed. It never asks the web host.
//
// It holds one secret, GITHUB_TOKEN: a fine-grained token that can only start workflows in StPeterFortMyers/website
// (Actions: Read and write, nothing else). It answers any web request with 404. Setup: README.md here.

const WORKFLOW = "https://api.github.com/repos/StPeterFortMyers/website/actions/workflows/publish.yml/dispatches";
const ZONE = "America/New_York";
const ALWAYS = new Set([0, 6, 12, 18]);                    // the hours, in Fort Myers, that always start a run
const SEEN = "calendar";                                   // the key in KV for the calendar last published

// What the website shows of an event (app/sitebuild/schedule.py). Google writes a new DTSTAMP into every event each
// time it is asked, and sends the events in a changing order: neither is a change to the calendar.
const SHOWN = /^(?:UID|DTSTART|DTEND|DURATION|RECURRENCE-ID|RRULE|EXDATE|SUMMARY|LOCATION|STATUS)[:;].*\r?\n(?:[ \t].*\r?\n)*/gm;

/** One short code for everything the website shows from the calendar; the same calendar always gives the same one. */
export async function fingerprint(ics) {
  if (!ics.startsWith("BEGIN:VCALENDAR") || !ics.trimEnd().endsWith("END:VCALENDAR")) {
    throw new Error("Google sent something that isn't a whole calendar.");
  }
  // Only the lines that count are picked out (Cloudflare's free plan allows very little computing per firing). A long
  // line goes on in the next ones, each starting with a space.
  const events = ics.split("BEGIN:VEVENT").slice(1)
    .map(event => event.slice(0, event.indexOf("END:VEVENT")).match(SHOWN)?.sort().join("") ?? "");
  const bytes = new TextEncoder().encode(events.sort().join("\n\n"));
  const hash = await crypto.subtle.digest("SHA-256", bytes);
  return [...new Uint8Array(hash)].map(b => b.toString(16).padStart(2, "0")).join("");
}

/** Is this one of the four firings a day that always start a run? By Fort Myers time, summer and winter. */
export function always(time) {
  const parts = new Intl.DateTimeFormat("en-US", { timeZone: ZONE, hour: "numeric", minute: "numeric", hourCycle: "h23" })
    .formatToParts(new Date(time));
  const get = type => Number(parts.find(p => p.type === type).value);
  return ALWAYS.has(get("hour")) && get("minute") < 15;
}

async function readCalendar(env) {
  if (!env.CALENDAR_ICS || !env.CLOCK) {
    throw new Error("The calendar check isn't set up: it needs CALENDAR_ICS and the KV namespace CLOCK (README.md).");
  }
  const reply = await fetch(env.CALENDAR_ICS, { signal: AbortSignal.timeout(20000),
                                                headers: { "User-Agent": "stpeter-website-clock" } });
  if (!reply.ok) throw new Error(`Google answered ${reply.status} for the calendar.`);
  return fingerprint(await reply.text());
}

async function publish(env, reason) {
  if (!env.GITHUB_TOKEN) {
    throw new Error("GITHUB_TOKEN is not set: add it under Settings → Variables and Secrets (as a Secret).");
  }
  const reply = await fetch(WORKFLOW, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${env.GITHUB_TOKEN}`,
      Accept: "application/vnd.github+json",
      "X-GitHub-Api-Version": "2022-11-28",
      "User-Agent": "stpeter-website-clock",              // GitHub refuses requests without one
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ ref: "main", inputs: { dry_run: false, reason: `Cloudflare clock (${reason})` } }),
  });
  if (reply.status !== 204) {                             // 204 No Content: the run was started
    // Shown in the Worker's logs; a thrown error marks the trigger as failed there.
    throw new Error(`GitHub answered ${reply.status}: ${(await reply.text()).slice(0, 300)}`);
  }
}

export default {
  async scheduled(controller, env, ctx) {
    if (always(controller.scheduledTime)) {
      await publish(env, "four times a day");             // first: a calendar that can't be read mustn't stop it
      const seen = await readCalendar(env);
      await env.CLOCK.put(SEEN, seen);
      return;
    }
    const now = await readCalendar(env);
    if (now === await env.CLOCK.get(SEEN)) return;
    await publish(env, "the calendar changed");
    await env.CLOCK.put(SEEN, now);                       // last: if GitHub said no, the next check tries again
  },

  async fetch() {
    return new Response("Not found", { status: 404 });
  },
};
