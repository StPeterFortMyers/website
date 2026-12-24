# 0069. The prayer form asks whether each person is living or reposed

- **Status:** Proposed
- **Date:** 2026-12-23

## Context
The Ask for Prayers page (0067) took names of the living only, and said nothing about the reposed: Fr. Hans keeps the
reposed list himself, and did not want it advertised (2026-12-19).

On 2026-12-23 Fr. Hans asked that the form also say, for each name, whether the person is **living or reposed**. Names
of the reposed sent through the form are **not permanent**: like the living, they are read at the next four Sunday
Liturgies and then drop off. His own reposed and permanent names, kept by hand in the Church Studio, are unchanged.

## Decision
1. **Each name is marked living or reposed**, as well as Orthodox or non-Orthodox, with no default for either: the
   person must choose both. Everything else in 0067 point 2 stands (first names, at most 10, the requester's name, an
   optional email, nothing more).
2. **The four groups**, in Fr. Hans's order: Living Orthodox, Living non-Orthodox, Reposed Orthodox, Reposed
   non-Orthodox. The page's acknowledgement shows the names in these groups, and the Church Studio puts them on the
   matching lists (Studio decision 0023).
3. **Read for four Sundays, then gone**, living and reposed alike (0067 point 4). The page offers no way to add a name
   to the permanent lists.
4. **Fr. Hans's words** gain "living or reposed" where they ask about each person (point 3 of 0067):
   *"Please indicate if the person for whom you are requesting prayers is living or reposed, and Orthodox or
   non-Orthodox."* His approval of this wording is still needed before the page changes.
5. **Requests already collected, and any sent from the page as it was** (no living or reposed), count as **living**.
   The Worker treats a post with no living-or-reposed answers at all that way; a post with some but not all is refused.
6. **The encrypted entry** gains `"living": true | false` for each name (`tools/cloudflare-prayers/README.md`, "The
   format"). The Studio reads entries without it as living.
7. **Order of changes:** the Studio first (so it understands `living`), then the Worker (`npx wrangler deploy` from
   `tools/cloudflare-prayers/`), then the page (this merge).

## Notes
- Amends 0067 points 2, 3 and 5. The reason in point 2 for saying nothing about the reposed (not advertising Fr.
  Hans's own list) still holds for his permanent list, which the page doesn't mention.
- Goes with Church Studio decision 0023.
