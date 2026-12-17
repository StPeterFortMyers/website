# 0065. An issue's page offers its color PDF and a grayscale PDF for printing

- **Status:** Superseded by 0066 for the PDFs (a printable page instead); point 4, the banners' gradient, stands
- **Date:** 2026-12-16
- **Builds on:**
  - 0060 (an issue from the Church Studio looks like the email);
  - church-studio decision 0019 (the newsletter in the website's colors, with a color PDF and a grayscale PDF).

## Context
Fr. Hans asked that the newsletter use the website's colors, and that nothing in it be strongly dark, because some
parishioners print it and dark areas come out black. The Church Studio now draws the newsletter in the site's
blue, gold and ivory (church-studio 0019). With each issue it saves to `stpeter-content` it also saves two
letter-size PDFs:
- `parts.pdf_color`: the newsletter as it looks on screen;
- `parts.pdf_grayscale`: made for a black-and-white laser printer, with white paper, no tinted panels and pictures
  lightened.

Both are in `media/newsletters/<year>/` and are written `/__media__/…` like pictures. The newsletter email now has a
line saying that a black-and-white copy for home printers is on the website. It links to the issue's page.

## Decision
1. **An issue's page offers the two PDFs** when the Studio sent them. A line above the newsletter reads "Print this
   newsletter:" and links to the black-and-white copy (for home printers) and the color copy, each with its size
   in KiB or MiB. The line uses the site's usual notice style (gold band on the left), so the page keeps Fr. Hans's
   consistency rule. Without the PDFs (imported issues, and issues made before church-studio 1.16.0) nothing
   changes.
2. **Only what `stpeter-content` holds.** The website writes no PDF. A draft issue has no page, so its PDFs are
   linked from nowhere until it is published.
3. **The email's frame in the site's colors.** The ground around the email's drawing (`.email-issue`) becomes the
   site's sand (`--sand`), and its links the site's blue (`--link`), matching church-studio 0019. The drawing keeps
   its own inline colors, which the Studio now sets in the site's palette, with the site's blue banners.
4. **The banners' gradient is kept.** `sanitize.email` now allows `background-image`, so the Studio's banners keep
   the site's navy-to-blue gradient. A gradient loads nothing; anything with `url(` is still removed, as before.

## Notes
- The PDFs reach the site with the rest of `media/` (`build.py` copies it whole); nothing new is needed to publish.
- To go back: remove the `print-copies` block in `article.html`; the PDFs stay in `stpeter-content`.
