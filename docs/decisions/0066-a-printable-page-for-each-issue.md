# 0066. A printable page for each issue, with a Print button and printer tips

- **Status:** Proposed (Jason, 2026-12-17; for Paul)
- **Date:** 2026-12-17
- **Changes:** 0065 (the color and grayscale PDFs on an issue's page).
- **Builds on:** 0060 (an issue from the Church Studio looks like the email); church-studio decision 0020.

## Context
Fr. Hans asked for the newsletter in the website's look, with a version for black-and-white home printers. Decision
0065 put two PDFs on each issue's page. Jason found a PDF a poor way to print from the website: the reader has to
open it in another program, and it is one more file to keep in step with the issue. A web page prints directly. Its
styles can tell the browser the paper size, orientation and margins, and the page can tell the reader the best
printer settings.

The Church Studio now sends each issue's **printable format** (`parts.print_html`): the newsletter's own layout in
grays, with white paper and nothing filled, and no PDFs (church-studio 0020).

## Decision
1. **A print page for each issue** that has a printable format: `/<slug>/print/`. On screen it opens with the site's
   band ("Printable format") and a box with a **Print this newsletter** button (the browser's own print dialog) and
   short **printer tips**: Letter and portrait, Black and white, Scale and Margins at Default, Headers and footers
   off, Background graphics off, both sides flipped on the long edge, and where each setting is found in Chrome or
   Edge, Safari and on a phone. Under it, the newsletter in its printable format.
2. **On paper only the newsletter prints.** The site's menu, band, tips and footer are left out. The page asks the
   browser for **Letter, portrait, 0.5-inch margins** (a named `@page`; browsers that honour it fill these in). It
   keeps each row, picture and heading with what follows it, and prints pictures in gray.
3. **The print page is kept out of search engines** (`noindex`): the issue's own page is the one to find.
4. **The issue's page says "See the printable format"** in the site's notice style, above the newsletter, linked to
   its print page. The email says the same and opens the same page. The PDF links of 0065 are removed.
5. Without the site's script the Print button is hidden, and the tips say to use the browser's Print (Ctrl+P, or
   ⌘P on a Mac).

## Notes
- Settings a page cannot choose (black and white, both sides, headers and footers) are the reader's; the tips name
  them.
- To go back: remove the print page in `pages.py` and the link in `article.html`; `print_html` stays in
  `stpeter-content`.
