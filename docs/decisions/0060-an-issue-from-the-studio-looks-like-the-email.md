# 0060. An issue from the Church Studio looks like the email

- **Status:** Accepted (Paul Batt, 2026-12-15); Fr. Hans to confirm, since it departs from his look rule below
- **Date:** 2026-12-15

## Context
The Church Studio (Semantron decision 0052) prepares the weekly *St. Peter News*. Mailchimp sends it as an email in
the bulletin's dress: ivory paper in a double gold frame, red capitals, the homily card, the week day by day, the
fast and the practice side by side. Until now the website got the issue as five blocks of simple HTML and showed
them in its own blue, gold and ivory style, so the page and the email looked like two different newsletters.

Paul asked on 2026-12-15 that the newsletter on the website look like it does in the email, and chose the email's
own look over the email's layout in the site's colours, and the order Fr. Hans sets for the email.

This departs from "Look (Fr. Hans): consistency across every page … Don't give one page its own style" in
`CLAUDE.md`, for the body of a newsletter issue only.

## Decision
1. **The Studio sends the email's drawing.** Each issue it saves to `stpeter-content` also carries
   `parts.email_html`: the newsletter as the email draws it (the 640 px paper, in the order set for the email),
   without Mailchimp's lines (unsubscribe, "View in your browser") or its web font, never with email-only news, and
   with pictures from the website's media (`/__media__/…`).
2. **The website shows it as it is.** An issue page with `email_html` shows it inside the site's usual band, menu,
   pager and footer, on the email's own beige ground, instead of the five parts. It is cleaned by
   `sanitize.email`: tables and the email's inline styles stay (a fixed list of properties; nothing that loads a
   file), scripts, frames, forms, event handlers and `javascript:` links go as everywhere, and its classes are
   renamed `em-*` so the site's `.wrap`, `.btn`, `.prose`… can't change it. The email's phone rules are in
   `site.css` under `.email-issue`.
3. **No font is downloaded.** The email's capitals font (Cinzel, from Google) isn't loaded; Palatino stands in, as
   it does in most mail programs.
4. **Older issues are unchanged**: an issue without `email_html` (imported ones, and any made before the Studio's
   1.11.0) shows its parts as before. The five parts are still sent, for the newsletter list, search and the home
   page.

## Notes
- Builds on 0051 (content from `stpeter-content`) and Semantron 0052. The Studio side is church-studio 1.11.0.
- To go back: remove the `{% if p.email_html %}` branch in `partials/issue.html`; the parts are still there.
