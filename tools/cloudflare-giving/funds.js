// What a gift can be for (decision 0068), and each fund's Product in the church's live Stripe account (Product catalog →
// the fund → Product ID; these ids aren't secret), so Stripe's own reports add up by fund. The prices saved on a
// Product are not used: the Worker sends the amount the giver typed.
// The Give page's menu (home.json, give.online.funds) must list the same keys and names, in the order givers see; a test
// checks it. Never reuse or rename a key once gifts have been made with it; the name may change.
export const FUNDS = {
  stewardship: { name: "Stewardship", product: "prod_VmHTFMKvAi8tne" },
  general: { name: "General Fund", product: "prod_VrKqVC1qBj7hCp" },
  candles: { name: "Candles", product: "prod_VrKsjleHHHIF6f" },
  bookstore: { name: "Bookstore", product: "prod_VrKtIeUjoyCCYQ" },
  mortgage: { name: "Mortgage Payoff", product: "prod_VrKthxyzdA0g1Y" },
  building: { name: "Building Fund", product: "prod_VrKumeWPTxCucD" },
  mercy: { name: "Good Samaritan Mercy Fund", product: "prod_VrKu58j9yy8yvR" },
};

// Stripe's fees, for a giver who chooses to cover them: a percentage, plus cents, up to a most (in cents). Standard US
// rates; if the parish gets Stripe's nonprofit rate, change them here and in home.json (give.online.fees) together.
export const FEES = {
  card: { percent: 2.9, fixed: 30 },
  bank: { percent: 0.8, fixed: 0, most: 500 },
};
