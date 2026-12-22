// What a gift can be for (decision 0068). Each fund is one Product in Stripe, with this fixed id in the sandbox and in
// the live account alike, so Stripe's own reports add up by fund. setup-stripe.mjs makes them.
// The Give page's menu (home.json, give.online.funds) must list exactly these keys; a test checks it.
// Never reuse or rename a key once gifts have been made with it; the name may change.
export const FUNDS = {
  general: "General fund",
  stewardship: "Stewardship",
  building: "Building fund",
  mortgage: "Mortgage payoff",
  candles: "Candles",
  bookstore: "Bookstore",
  mercy: "Good Samaritan Mercy Fund",
};
export const productId = fund => `stpeter_fund_${fund}`;
