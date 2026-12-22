// Makes the six funds in Stripe as Products (decision 0068), with the ids the Worker uses. Safe to run again: a fund
// that is there already is left alone, except that its name is brought up to date from funds.js.
// Run once for the sandbox and once for the live account (README.md, step 2):
//   read -rs STRIPE_SETUP_KEY && export STRIPE_SETUP_KEY      (paste the key; nothing shows)
//   node setup-stripe.mjs
import { FUNDS, productId } from "./funds.js";

const key = process.env.STRIPE_SETUP_KEY || "";
const mode = /^(rk|sk)_(test|live)_/.exec(key)?.[2];
if (!mode) {
  console.error("Set STRIPE_SETUP_KEY to a Stripe key with Products: Write (README.md, step 2).");
  process.exit(1);
}
const call = async (path, params) => {
  const reply = await fetch(`https://api.stripe.com/v1/${path}`, {
    method: params ? "POST" : "GET",
    headers: { Authorization: `Bearer ${key}`, "Stripe-Version": "2026-12-16.endive" },
    body: params && new URLSearchParams(params),
  });
  const body = await reply.json();
  if (reply.status === 404) return null;
  if (!reply.ok) throw new Error(body.error?.message || `Stripe answered ${reply.status}`);
  return body;
};
console.log(mode === "live" ? "The LIVE account:" : "The sandbox:");
try {
  for (const [fund, name] of Object.entries(FUNDS)) {
    const id = productId(fund), there = await call(`products/${id}`);
    if (!there) await call("products", { id, name, "metadata[fund]": fund });
    else if (there.name !== name) await call(`products/${id}`, { name });
    console.log(`  ${name}: ${!there ? "made" : there.name !== name ? `renamed from ${there.name}` : "already there"}`);
  }
} catch (err) {
  console.error(`Stopped: ${err.message}`);
  process.exit(1);
}
