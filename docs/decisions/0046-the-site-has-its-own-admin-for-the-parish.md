# 0046. The Site has its own admin, so the parish edits the website without WordPress

- **Status:** Accepted
- **Date:** 2026-12-04

## Context
0045 copies the newsletters and parish pages out of WordPress once. Fr. Hans writes a newsletter every week, and the
website is leaving WordPress, so he needs another way to write it (Paul, 2026-12-04: "him continuing to update it via
WordPress doesn't make sense").

The last six issues show the same four parts each week: the saint or feast of the day (new), the week's services and
events (typed by hand, though the parish calendar already holds them), about ten announcements (most repeated
unchanged for weeks), and the Sunday readings. Most of the weekly work is re-copying.

## Decision
1. The Site gets an **admin side**, served by the same container image, for the people who keep the website.
2. It edits what changes often:
   - **Newsletter issues**, in parts: the saint or feast (heading, picture, text), the week's services (filled
     from the parish calendar, then editable), the announcements to include, the readings, and anything else.
     Draft, preview, publish.
   - **Announcements**, kept once and reused: each has a first and last date to show, and may also appear on the
     home page. A new issue starts with the announcements that are current.
   - **Parish pages** (Our Story, Worship, …) and the **home page basics** (Sunday times, the notes under them, the
     first-visit lines, the pictures).
   - **Pictures**: uploaded, checked and re-encoded; nothing is published byte-for-byte as uploaded.
3. Content lives in the Site's `data/content/` as files, seeded from the WordPress import. The builder publishes only
   what is marked published. Service times stay in the parish calendar (0001).
4. **Publishing** stays a person's act (charter 3): the admin's Publish button builds and copies the site.
5. **Sign-in, for now:** the admin's own accounts (scrypt-hashed passwords, CSRF on every form, a lock-out after
   repeated failures), listening on `127.0.0.1` only. People reach it on the host, or through a tunnel that adds its
   own sign-in in front. **Later:** semantron.app becomes the sign-in (0037), when the Site moves to nucbox-01.

## Notes
- Replaces 0045's "how new newsletters are written is decided later", and the interim idea of writing in WordPress.
- The Publisher doesn't change. Newsletters could move into the Publisher's portal later if the Site joins it.
- Built in Site 0.2.0.

Accepted by Paul, 2026-12-04.
