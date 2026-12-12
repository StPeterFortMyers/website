// The website's clock (decision 0059): a Cloudflare Worker that asks GitHub to rebuild and publish the website on a
// schedule, because GitHub's own schedule is best effort and skipped most runs (12 in the first 6 days, not 576).
//
// On each Cron Trigger it starts the `publish` workflow on main, exactly as the stpeter-content and Semantron pings do
// ("run workflow", dry_run false). It holds one secret, GITHUB_TOKEN: a fine-grained token that can only start
// workflows in StPeterFortMyers/website (Actions: Read and write, nothing else). It answers any web request with 404:
// it has no page and takes no orders from outside. Setup: tools/cloudflare-rebuild/README.md.

const WORKFLOW = "https://api.github.com/repos/StPeterFortMyers/website/actions/workflows/publish.yml/dispatches";

export default {
  async scheduled(controller, env, ctx) {
    if (!env.GITHUB_TOKEN) {
      throw new Error("GITHUB_TOKEN is not set: add it under Settings → Variables and Secrets (as a Secret).");
    }
    const reply = await fetch(WORKFLOW, {
      method: "POST",
      headers: {
        Authorization: `Bearer ${env.GITHUB_TOKEN}`,
        Accept: "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "stpeter-website-clock",            // GitHub refuses requests without one
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ ref: "main", inputs: { dry_run: false, reason: `Cloudflare clock (${controller.cron})` } }),
    });
    if (reply.status !== 204) {                           // 204 No Content: the run was started
      // Shown in the Worker's logs; a thrown error marks the trigger as failed there.
      throw new Error(`GitHub answered ${reply.status}: ${(await reply.text()).slice(0, 300)}`);
    }
  },

  async fetch() {
    return new Response("Not found", { status: 404 });
  },
};
