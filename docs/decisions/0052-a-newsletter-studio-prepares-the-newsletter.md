# 0052. A Newsletter Studio prepares the newsletter

- **Status:** Accepted (2026-12-06)
- **Date:** 2026-12-06

## Context
Fr. Hans has written the weekly newsletter for about 18 years: a WordPress post, icons found in its media
library, the HTML copied into Mailchimp. It takes him about two hours a week. Since the new website replaced
WordPress (0050), the post no longer reaches the website, and the admin page that could have taken its place was
retired for safety (0051): the website keeps no sign-in.

Most of an issue repeats every week or comes from a calendar. Fourteen years of issues (1,026 in Mailchimp) show
that the parish reads most in the fasting seasons and clicks on teaching, prayer and the homilies, not on long
issues. The parish wants an issue that helps people live the week with the Church, is beautiful, and is quick
enough to make that the assistant can do most of it.

## Decision
A separate program, the **Newsletter Studio**, prepares each issue. It is not part of the website or of
Semantron: it has its own private repository and its own container.

- **Where it runs:** in its own container on the parish-run machine that already hosts Semantron's Publisher,
  reached through a Cloudflare tunnel. Cloudflare Access lets in only the people the parish names, signing in
  with their Google accounts. The Studio checks Cloudflare's sign-in token itself and gives each person a role:
  the assistant prepares issues; Fr. Hans approves and publishes; an administrator manages the Studio.
- **What it writes:** an issue and the pictures it uses go into `stpeter-content` as a draft. An issue becomes
  public only when Fr. Hans marks it so; GitHub then publishes the website as today (0051). Its GitHub token
  can write only to `stpeter-content`. It can make a Mailchimp draft, but it has no Send button: Fr. Hans
  sends from Mailchimp.
- **Drafting with Claude:** a Draft button asks Claude (through Anthropic's API) for the parts the newsletter
  guide allows: the saint or feast, Before Sunday, the fast this week, a practice and the family corner. Every
  draft is shown as a draft for Fr. Hans to correct; nothing Claude writes is published without him.
- **What it reads:** the parish Google Calendar for services; the Archdiocese's daily readings, saints and fasting
  rule; the parish podcast feed for last Sunday's homily; its own picture library and reusable content.
- **Keys:** the GitHub token, the Mailchimp key and the Anthropic key are kept encrypted inside the Studio,
  never in a repository.
- **Data:** the Studio's repository keeps the picture library (one web-sized copy of each picture and its
  index), the reusable content (standing sections, Wisdom From The Elders, past feast texts, season guides) and
  the email layout. The full-size originals and the Mailchimp archive, which holds parishioners' names, stay out of
  every repository, in an encrypted backup.

## Notes
- Its address is first a name under the Semantron domain, then a subdomain the parish delegates from its own
  domain.
- Replaces WordPress for the newsletter; the old WordPress is retired once the Studio is in use.
- The website does not change: it still builds from `stpeter-content` (0051) and keeps no sign-in.
- Reading the Archdiocese's day data from Semantron, and quoting approved notes from Fr. Hans's homilies, are
  Semantron's to decide in its own records; until then the Studio reads the Archdiocese's calendar itself.
- The voice and content rules are in `stpeter-content`'s `docs/newsletter-guide.md`.
- Built in the `newsletter-studio` repository; tried on the beta site with a past issue before Fr. Hans relies
  on it.
