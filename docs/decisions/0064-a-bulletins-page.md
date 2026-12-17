# 0064. A Bulletins page: this week's bulletins and the ones before

- **Status:** Accepted (2026-12-16; merged in PR #87). Built 2026-12-16: the page, its links and the
  `bulletins` kind; large print shows once the Studio sends it.
- **Date:** 2026-12-16
- **Builds on:**
  - 0051 (the site is built from `stpeter-content`);
  - 0052 (the Church Studio);
  - church-studio decision 0009 (Sunday bulletins), which left showing them on the website to this repository;
  - church-studio decision 0018 (Proposed: large print, feast editions, the Holy Week schedule).

## Context
Bishop Nicholas asked that St. Peter's give out a bulletin every Sunday. The Church Studio makes it, and Fr. Hans
blesses it before it is printed or posted. Once it is blessed, the Studio's **Post to the website** saves two
files to `stpeter-content`:
- the color and grayscale PDFs, in `media/bulletins/<year>/`;
- an entry, `bulletins/<YYYY-MM-DD>.json`, holding the kind, date, title, status and the PDFs' addresses.

Print-only announcements are never in these copies (church-studio 0007, 0009). Nothing on the website shows them
yet; no bulletin has been posted so far.

Paul would like a section of the website with the bulletins for the coming week and the ones before. That way
people can read the bulletin ahead of the Liturgy, find one they missed, or print their own. Church-studio 0018
would add more bulletins to show: a large-print edition, feast editions and a Holy Week schedule.

## Decision
1. **A Bulletins page**, `/bulletins/`, with the same blue band, gold label, ivory title, buttons and spacing as
   every page (Fr. Hans's consistency rule). Unlike the newsletter (0060), it has no look of its own.
2. **This week first.** At the top: the bulletins dated today or later, soonest first. "This Sunday" is the label
   on the next Sunday's bulletin. Feast editions and the Holy Week schedule show here too once the Studio makes
   them (church-studio 0018).
3. **The ones before**, newest first and grouped by month, for the past year. `bulletin_months` in `site.toml`
   sets how far back (default 12, like `newsletter_months`). Older ones stay in `stpeter-content`.
4. **Each bulletin** shows its date and title (e.g. "The 28th Sunday after Pentecost"), with plain links and each
   file's size in KiB or MiB:
   - **Read:** the color PDF.
   - **Print:** the grayscale PDF.
   - **Large print:** when the Studio sends one.
5. **Only what the Studio posted, with status `published`.** This means Fr. Hans has blessed it. The website
   never writes bulletins. `stpeter-content` gets a new read-only kind, `bulletins`, next to `newsletters`,
   `announcements` and `pages`. A bulletin taken out of `stpeter-content` leaves the page at the next build.
6. **Reaching it:** a link from the Newsletter page and the Calendar page, and a "This Sunday's bulletin" link on
   the home page while one is posted for the coming Sunday. Whether it also goes in the menu is an open question.
   The menu already holds eight items.
7. **New bulletins appear** at the next rebuild, which the Cloudflare clock starts (0059). Nothing new is needed
   for publishing.

## Open questions (for Paul and Fr. Hans)
- **Menu:** a menu item "Bulletin", or only the links in point 6? A menu item could replace or sit beside
  "Newsletter".
- **Reading on the page:** PDFs are hard to read on a phone and for people with poor vision. Should the Studio
  also send the bulletin as HTML, as it does for the newsletter (0060)? The page would then show it on the site,
  and it would enlarge and reflow on a phone, with the PDFs kept for printing. This would be a second step.
- **History:** how far back should past bulletins stay on the website: a year, or every one?
- **Holy Week:** should the Holy Week schedule also get a page of its own (e.g. `/holy-week/`), not only a PDF in
  this list?

## Notes
- The Studio side needs a few more fields in the entry it posts (a church-studio change, with church-studio 0018):
  `edition` (`sunday`, `feast` or `holy-week`), `large_print` (the large-print PDF's address, when there is one),
  and `commemorations` for a line under the title.
- To be built here: `bulletins` in `store.KINDS`, the page and its template, the links in point 6, a test with a
  fixture bulletin. It is built only after this decision is accepted.
