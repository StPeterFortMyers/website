# 0049. Give, Contact, PDFs, and a simpler menu

- **Status:** Proposed
- **Date:** 2026-12-05

## Context
The new site (0048) had no way to give, no one place that says how to reach the parish, and no way to attach a
document. Its menu had two entries for the same thing (Listen & Watch, Live) and ended in a link to the bottom of
the home page. Pages kept from before had dead links, pictures on the old server and theme leftovers.

## Decision
1. **Two new pages, written in `home.json`:** `/give/` (`give`) and `/contact/` (`contact`), opened by the same band
   as every page (`heads.give`, `heads.contact`). Each exists only while its words do; the menu, footer and links
   leave out what doesn't exist. `@give` and `@contact` join the link names.
2. **The site still sends and keeps nothing.** Giving is a link to the parish's own PayPal page. The note on the
   Contact page is written there and handed to the reader's own messages (or mail, once `contact.email` is set);
   no form posts to us, so there is no inbox to guard and no spam.
3. **The newsletter by email** is a link to whatever mailing service the parish chooses (`newsletter.signup.url`);
   empty, so hidden, until there is one. The site does not collect addresses.
4. **PDFs in the admin.** The editor's PDF button uploads a file (up to 25 MB) into `data/media/` and links it;
   pictures are handled as before. `pictures.py` becomes `uploads.py`.
5. **Menu:** New here? · Calendar · Listen & Watch · Newsletter · About · Contact · Give. Live is reached from
   Listen & Watch, the home page and a "Live now" pill in the header while a service is on. The footer carries the
   address and phones, the menu, and the parish's other places on the web.
6. **Home page:** what is next on the calendar sits under the welcome; the week is an agenda; six photograph
   tiles lead on into the site; a line of Scripture (`home.quote`); the gallery moves to About, where photographs
   open large.
7. **Motion is CSS only**, small, and off for readers who ask for less. No library, no tracking, nothing downloaded
   from elsewhere; the site's script is under 3 KB compressed and every page reads without it.
   *Amended by 0053:* Cloudflare's cookieless counting script is the one thing loaded from elsewhere, and only once its
   token is set.

## Notes
- **Needs the parish's word before publishing:** the PayPal link (taken from the previous website's donate page);
  all wording on Give and Contact; the verse on the home page (John 6:68); the "Our parish" group on About; "New here?" in the menu.
- Stored pages were tidied on the machine that holds the parish's data (pictures and PDFs copied into
  `data/media/`, dead links unwrapped, theme leftovers removed, thin or broken pages set to draft). That is data,
  not code: it completes the note in 0048 and is not part of this repository.
