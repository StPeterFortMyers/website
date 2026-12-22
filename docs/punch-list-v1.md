# Punch list for the website, v.1 (Fr. Hans, 2026-12-08)

Fr. Hans's list of corrections for the website, as he wrote it, with what is planned and what was done for each item.
It is kept here so the work can be followed and so Fr. Hans gets a report on every item at the end.

> Web site looks great! Here are some detail items that will really make it pop.

**How this list is kept**
- One entry per point Fr. Hans made, numbered A1, A2, and so on.
- His own words come first, then the plan, then what was done, with the pull request that did it.
- Statuses: **To do**, **In progress**, **Needs a decision** (a question for Fr. Hans or Jason, written under the item),
  **Waiting** (on someone outside the website), **Done**.
- The report for Fr. Hans is made from this file once every item is done or settled. Reports sent so far:
  [report 1, 2026-12-08](reports/punch-list-v1-report-1.md).

| Item | In short | Status |
|---|---|---|
| A1 | The About page's look everywhere: cream background, white boxes, brown band on the left | Done |
| B1 | "FL" after Fort Myers in the header, checked on phones | Done |
| C1 | A new home page picture, not as tall | Lower banner done; waiting for a photo (Christine's, or one Fr. Hans picks from hers) |
| C2 | The three info boxes above the fold | Done |
| C3 | White info boxes (they are foreground); gold border on top kept | Done |
| C4 | "This week at St. Peter" right under the picture | Done |
| C5 | White background on the week's calendar; hover kept | Done |
| C6 | No growing-picture effect on the "Where would you like to begin?" boxes | Done |
| C7 | Second box titled "The faith and parish", so the three titles line up | Done |
| C8 | "Every week" box: a one-line description, so the boxes line up | Done |
| C9 | "Hear Fr. Hans for yourself": less centered on Fr. Hans, e.g. "Latest homilies from Fr. Hans" | Done |
| D1 | Bigger day boxes in the month view of the calendar | Done |
| D2 | White background on the calendar; hover kept | Done |
| D3 | Lent and Holy Week: a page (or a download) of the services, linked at the start of Lent | Waiting: Fr. Hans to put the services in the calendar and say when; then to do (a page and a PDF) |
| D4 | Month view at the size Fr. Hans found right in his browser (150%) | In review |
| D5 | An event over several days shown on every one of its days | In review |
| D6 | Past days off-white; two months back and a year ahead; the calendar opens at today | Done |
| D7 | List starts at today, back arrow shows earlier days; two years ahead | Done |
| D8 | The calendar marks the services that will be live streamed | In review |
| E1 | The live stream easy to find (it is two levels down today) | Done |
| E2 | Listen & Watch more intuitive; the YouTube page better organized | In progress (Jason): channel tidied, Fr. Hans to give feedback; Jason reviewing other channels |
| E3 | Boxes: brown band on the left only, not brown on all sides | Done |
| E4 | Live page: only what will be streamed ("Upcoming live streams"); more past services, as pictures | Done |
| F1 | Newsletter search finds words in the issues, not only titles | Done |
| F2 | Each newsletter in a white box? | Done (B, white boxes) |
| F3 | A more descriptive title than "Every issue" | Done |
| G1 | About: no movement in the pictures | Done |
| G2 | About: "Go deeper", later | Waiting |
| G3 | A page of our own for each of our bishops; nothing leads off the website | Done |
| H1 | Contact: a form on the page instead of opening the visitor's email program | In review: built (decision 0062, accepted); Worker setup and Fr. Hans's wording to finish |
| I1 | Give: Ron is working it out with the new office program | Waiting (Ron and Jason): giving service chosen; how to put it on the site being researched |
| J1 | A favicon that stands out in a browser tab | Done; asked Fr. Hans to look at it in a tab |

---

## A. Consistent background and foreground conventions

**A1.** *"The About page is the best page for background/foreground delineation. Cream background, white foreground in
boxes, left brown margin in boxes."*
- **Plan:** make the About page's convention the rule for every page:
  - the cream page background;
  - content boxes in white (the site's paper color);
  - a brown (gold-ink) band on the left of each box, and no border on the other sides.

  Set once in `site.css`, so every page follows, then check each page on a computer and a phone. Covers C3, C5, D2, E3
  and F2 too.
- **Done (2026-12-08, website #14):** one rule in `site.css` (`--box`, `--box-band`): a white box with the brown band on the left and no
  other border. The About page's boxes, the home page's week, the Calendar's list, the Listen & Watch boxes, the Give
  and Contact boxes and every box without a picture now use it. Checked on every page, computer and phone.

## B. Header

**B1.** *"Add FL after Ft Myers. Have to check this on mobile however. There might not be enough room."*
- **Plan:** the line under the name becomes "Orthodox Church · Fort Myers, FL" (`home.json` → `site.sub`). Check at
  phone widths (320, 375 and 390 px). If it doesn't fit, shorten it on small screens only.
- **Done (2026-12-08, website #15):** the header reads "Orthodox Church · Fort Myers, FL". Checked at every phone width from 320 to 430 px:
  it fits beside the Menu button down to 357 px (the button is a little narrower on small phones); on the very smallest
  phones (356 px and under, which already happened before) only the name shows.

## C. Home page

**C1.** *"Replace home page background image, reduce height."*
- **Plan:** a lower banner, so the info boxes come above the fold (C2), with a new picture.
- **Decided:** Fr. Hans sends the picture. The lower banner comes with the home page changes; the picture goes in
  when it arrives.
- **2026-12-08 (report 1):** waiting for a good photo from Christine. Jason asked Fr. Hans whether one she has already
  taken would do.
- **Done (2026-12-08, website #15):** the banner is lower: about 540 px at most instead of 760, so the page starts with the welcome and
  the times. Fr. Hans's new picture goes in when it comes (it is one line in `home.json`).

**C2.** *"Move three info boxes to above the fold."*
- **Plan:** follows from C1. Every Sunday, Where and First time? are visible without scrolling on a laptop (about
  800 px high) and as high as possible on a phone.
- **Done (2026-12-08, website #15):** on a laptop screen (1440 × 800) the three boxes are now whole above the fold. On a phone the
  Sunday times box is in the first screen.

**C3.** *"Should info box background be white since it is a foreground box? Border on top is OK I think."*
- **Plan:** yes: white boxes (A1), keeping the gold border on top as Fr. Hans likes it.
- **Done (2026-12-08, website #14):** the three boxes are flat white (the cream shading is gone), with the gold border on top and their shadow.

**C4.** *"This week at St. Peter" — "Move up below image (info boxes will be moved up)"*
- **Plan:** the week's services come straight after the banner and the info boxes.
- **Done (2026-12-08, website #15):** with the lower banner, the week's services follow straight after the three boxes, about 700 px
  higher on the page than before.

**C5.** *"White background on calendar, hover color good."*
- **Plan:** the week's list on a white box; the hover color kept.
- **Done (2026-12-08, website #14):** the week is a white box with the brown band on the left; the hover is unchanged.

**C6.** *"Where would you like to begin?" — "I don't think we need the expanding picture effect since the mouse change
indicates a live link."*
- **Plan:** remove the zoom on hover from these boxes. The box still lifts its border color and the pointer shows a link.
- **Done (2026-12-08, website #14):** the pictures no longer grow, and the boxes no longer rise on hover; the pointer still shows the link.

**C7.** *"Can we change second box to 'The faith and parish' in order to have the text in all three boxes line up
horizontally?"*
- **Plan:** retitle it "The faith and parish", and check that the three titles and their texts line up across each row.
- **Done (2026-12-08, website #15):** retitled "The faith and parish". Also, so the boxes line up whatever their words, the boxes in a row
  now share their lines: the labels, the titles, the texts and the links each line up across the row, even when one
  box's text is longer.

**C8.** *"In 'Every week' can we reduce description to one line to make horizontals line up?"*
- **Plan:** shorten the St. Peter News box's line (today: "The saints we remember, the week's services and parish
  news.") to one line, e.g. "The week's saints, services and news." Fr. Hans to approve the words.
- **Done (2026-12-08, website #15):** the line is now "The week's saints, services and news." (approved, Jason,
  2026-12-08) With the boxes sharing their lines
  (C7), the row lines up even where the line wraps on a narrower screen.

**C9.** *"Hear Fr. Hans for yourself" — "Can we change this so it is not so 'Fr. Hans centric'? Maybe latest homilies
from Fr Hans or something like that."*
- **Plan:** heading "Latest homilies from Fr. Hans", with the line under it about the parish's recordings rather than
  Fr. Hans himself. Fr. Hans to approve the words.
- **Done (2026-12-08, website #15):** the heading is now "The latest homilies from Fr. Hans." (Fr. Hans's own suggestion). Approved (Jason, 2026-12-08).

## D. Calendar page

**D1.** *"Any way to increase width and height of day boxes on monthly view? I will adding Lent and Holy Week services
soon. The boxes will be packed."*
- **Plan:**
  - the month view uses the page's full width;
  - day boxes grow with what they hold, with a taller minimum;
  - each service shows its time and a short title on one line.

  Tested with a packed Holy Week.
- **Done (2026-12-08, website #17):**
  - the month view now uses the page's full width (1140 px instead of 820), so each day is about 40% wider;
  - days are taller (at least 9 rem instead of 7.5) and grow with what they hold;
  - every service shows in full, where before only two lines of each could show; services are separated by a fine line;
  - tested with six services on one day (a Holy Friday).

  On phones the month stays a small grid with a dot per service, and a tap opens the day in the list.

**D2.** *"White background, hover OK."*
- **Plan:** white day boxes (A1); the hover kept.
- **Done (2026-12-08, website #14):** the month's day boxes were already white; the list view is now a white box with the brown band.
  The hover is unchanged.

**D3.** *"We will need a link to a downloadable page featuring Holy Week services at the beginning of lent, or maybe even
a display page of Lenten and Holy Week services."*
- **Plan:** a "Great Lent and Holy Week" page made from the parish calendar (so it is never typed twice). It is printable,
  so it doubles as the download, and has a notice on the home page and the calendar from the start of Lent.
- **2026-12-08 (report 1):** asked Fr. Hans to put the Lenten and Holy Week services in the calendar and to say when the
  page should appear (suggested: the Sunday before Lent).
- **Decided:** both, a page and a PDF to download, made from the calendar. Still open: when it appears (the Sunday
  before Lent?). It needs the services in the calendar first.
- **Done:** —

**D4.** *(2026-12-12, reported by Paul)* Fr. Hans zoomed the calendar to 150% in his browser and found the day boxes
then hold everything he needs. On computers only: on phones the month stays the small grid.
- **Plan:** the month view itself grows, so the menu and the rest of the page keep their size (at 150% zoom on a
  laptop the menu folds into "Menu" and the month's heading covers the weekdays).
- **Done (in review):** on a computer the month view is up to 1640 px wide (1140 before), and its text, day numbers and
  box heights grow with the screen: half again their size on a large monitor (about 1700 px wide and up, as at 150%),
  about a quarter on a laptop (1440 px), unchanged on small screens. Phones unchanged.

**D5.** *(2026-12-12)* An event over several days showed only on its first day.
- **Done (in review):** the calendar's end dates are now read. An all-day event over several days, or one with times
  that lasts a day or more, is on each of its days: in the list with "through Sun Dec 20", "continues through …",
  "until 1:00 pm" or "last day"; in the month view as one gold bar across its days in each week, as Google Calendar
  draws it. A service that runs past midnight but less than a day (a New Year moleben, Pascha) stays on its own day.

**D6.** *(2026-12-15, Fr. Hans through Jason)* Days that have passed should be off-white, not the darker shade; the
calendar should reach two months back and a year ahead; and it should always open at today, with the earlier days
still there to look at.
- **Done (in review, website #71):** past days in the month view are the site's off-white (`--paper`, #fdfaf3) with
  their text still quieter; days ahead stay white. The calendar now holds the two months before this one and twelve
  after it, whole (set in `config.py`, so the production settings' older `months_ahead = 3` doesn't override it). Both views open on
  this month, and the list scrolls to today (or the next day with something on it); the earlier days are above it,
  and the arrows turn back to the two months before.

**D7.** *(2026-12-15, Fr. Hans through Jason, after D6 went live)* In the list, today should always be at the top,
with the arrows to go back; and the calendar should reach 24 months ahead.
- **Done (in review, website #72):** in the list, this month starts at today; its earlier days are hidden until the
  back arrow (labelled "Earlier this month" for screen readers) shows them, and the next press turns to the month
  before. Coming back to this month starts at today again. A day chosen in the month view, or a link to an earlier
  day, still shows that day. The month view is unchanged. The calendar reaches 24 months ahead (and 2 back), set in
  `config.py` so the production settings' older `months_ahead` doesn't override it.

**D8.** *(2026-12-15, Jason)* Tag the calendar's events that will be live streamed.
- **Done (in review, website #77):** a service Semantron will stream (decision 0061's `streams`, matched the same
  way) carries the Live page's still lamp and "LIVE STREAM" after its title in the Calendar's list and the home
  page's week, and the lamp in the month view ("(live stream)" for screen readers). Semantron knows the coming 7
  days, so only those are marked; later weeks get theirs as they come. The Live page's own list, where every one is
  streamed, doesn't repeat it.

- *(2026-12-18, Jason)* The lamp alone, no words; every live stream of the month (Semantron 0060: a month ahead, and
  what was streamed); a stream marks exactly the calendar services it covers (Christmas morning's Orthros and
  Liturgy). Website #101; needs Publisher 4.27.0 and Recorder 3.25.0 for the month ahead and the exact match.

## E. Listen and Watch

**E1.** *"I'd like the Live Stream to be easier to find. Right now it is hidden two levels down."*
- **Plan:**
  - "Watch live" in the top menu (or the menu's Listen & Watch going straight to it during services);
  - a "Live now" banner on every page while a service is streaming;
  - the live stream first on the Listen & Watch page.
- **Done (2026-12-08, website #18):**
  - "Watch live" is now in the top menu on every page (and in the phone menu), one click from anywhere; it is lit when
    you are on the live page.
  - While a service is streaming, the existing red "Live now" button in the header takes its place.
  - The live stream was already the first box on Listen & Watch.
  - To make room, the menu's items sit a little closer together; on screens narrower than 1180 px the menu folds into
    the Menu button (it did below 1080 px before).

**E2.** *"This still needs some work. I think it has to be more intuitive. … I also think we need to organize the YouTube
page better."*
- **Plan:** Listen & Watch in three clear parts:
  1. Watch live (and the coming services);
  2. Homilies;
  3. Classes and talks.

  Each has its newest recording first and the rest a click away.
- **2026-12-08 (report 1):** Jason has tidied the YouTube channel to make it less busy and asked Fr. Hans for feedback.
  Jason is reviewing how other Orthodox priests and ministries organize their channels and will bring Fr. Hans an
  analysis to guide the choice.
- **Decided:** the YouTube channel itself is Jason's to organize, in YouTube, outside the website. The Listen &
  Watch page is reworked with E1.
- **Done:** —

**E3.** *"White background in boxes good. Borders have brown on all sides. Better to have the brown band on the left
for consistency."*
- **Plan:** the brown band on the left only (A1).
- **Done (2026-12-08, website #14):** the Listen & Watch boxes have the brown band on the left and no border on the other sides.

**E4.** *(2026-12-15, Fr. Hans through Jason)* The Live page's list beside the player should show only what will be
live streamed, headed "Upcoming live streams" with something that says live (tastefully, or not at all); and more
past services, more pleasingly.
- **Done (in review, website #73; needs Semantron Publisher 4.25.0):** decision 0061. Semantron now says what will be
  streamed (the Recorder's schedule) and gives 24 past services with their thumbnails. The page lists only the
  calendar's services that will be streamed, under "Upcoming live streams" with a small still red lamp ringed in
  gold (the Live now pill's dot, without its pulse). Past services are picture cards with a gold play button, the
  name and the date: eight, then "Show more"; one plays in the player at the top. Until the new Publisher is
  installed the page stays as it was ("Coming up", the whole week).

## F. Newsletter

**F1.** *"It looks like the search only searches titles."*
- **Plan:** search the words of every issue (titles, the saint, news, announcements), with the matching words shown
  under each result. It works in the visitor's browser from a small index made when the site is built: no outside
  service.
- **Done (2026-12-08, website #19):** the search reads every word of every issue, not only the title and the
  first lines.
  - Type several words and it finds the issues that have all of them, in any order, with or without accents.
  - Under each issue found it shows the sentence where the word is, with the word highlighted.
  - The words come from a small file the page fetches the first time someone types (about 100 KB), so the page
    itself stays as light as before. No outside service.

**F2.** *"Do we put each newsletter in white box? Not sure."*
- **Plan:** show the list both ways (each issue as a white box with the brown band, and as plain lines) for Fr. Hans to
  choose.
- **Needs a decision:** Fr. Hans, after seeing both. Sent in report 1 (2026-12-08) as screenshot 7: A, plain lines as
  today; B, each issue in a white box with the brown band.
- **Decided:** B (Jason, 2026-12-08).
- **Done (2026-12-08, website #22):** every issue on the Newsletter page is now a white box with the brown band on
  the left, like the boxes on every other page, with a little space between them. Search works as before: the
  sentence that matches shows inside the issue's box. Checked on a computer and a phone.

**F3.** *"'Every issue' title needs something a bit more descriptive."*
- **Plan:** e.g. "All issues of St. Peter News, newest first" or "The newsletter archive". Fr. Hans to choose the words.
- **Done (2026-12-08, website #19):** the list is now headed "All issues of St. Peter News" (with the number of
  issues beside it), and the search box says "Search every issue". Approved (Jason, 2026-12-08). The words are one
  line in `home.json` (`heads.newsletter.list_heading`).

## G. About

**G1.** *"Layout great. Remove the movement in images."*
- **Plan:** no zoom or movement on the About page's pictures (the "A look inside St. Peter" photographs), and none
  anywhere else (C6).
- **Done (2026-12-08, website #14):** no zoom on the About page's photographs or the home page's boxes, and the home page's picture no longer
  drifts.

**G2.** *"We will figure out 'Go deeper' later."*
- **Waiting:** on Fr. Hans. Nothing changes for now.

**G3.** *(2026-12-15, Fr. Hans through Jason)* Each of our bishops gets his own page on our website, beautiful and
easy to read, with his biography; Fr. Hans doesn't want people led away from the parish's website.
- **Done (in review, website #76):** `/about/patriarch-john/`, `/about/metropolitan-saba/`, `/about/bishop-nicholas/`.
  Each: the blue band with his title; his portrait and the facts at a glance (see, born, ordained, bishop since,
  name day or patron saint) beside his life in four short parts, in the book serif with a gold initial; his
  milestones on a gold line; the Patriarch's books; then our other bishops, and back to About. The About page's
  three cards now open these pages, not the official websites, and no link on them leaves the site.
- The biographies are written in the parish's words from the official ones (the Patriarchate and the University of
  Balamand for Patriarch John, the Diocese of Miami and the Southeast's biographies of Metropolitan Saba and Bishop
  Nicholas); their addresses are kept in `home.json` (`sources`), not shown. **Fr. Hans to read and bless the
  wording before merging.**

## H. Contact

**H1.** *"Anyway to add a mail form instead of it opening up the user's client?"*
- **Plan:** a form on the Contact page (name, email, message) that sends to info@stpeterorthodoxchurch.com.
- **Decided (Jason):** option 1, the Church Studio receives it. The website is static files, so a form needs
  something to receive it. The choices were:
  1. **The Church Studio** receives it and emails it through its mail account, with Cloudflare Turnstile against spam.
     No new company, but the Studio must be reachable.
  2. **A small PHP script on the web host** (Hostinger runs PHP). Simple, but it puts code and a mail login on the host.
  3. **A form service** (e.g. Formspree). Quick, but another company holds the messages; website decision 0049 avoids
     that.

  Option 1 is recommended. It needs a website decision record (0054) and a Studio one before building. The email
  address stays on the page too, for those who prefer it.
- **Changed (Jason, 2026-12-15):** a Cloudflare Worker receives it instead of the Studio, so no parish machine is
  opened to the internet. Fields: name, reply email, phone (optional), topic, note. Everything goes to info@; no
  private option (2026-12-16: private matters are for speaking with Fr. Hans in person, not email). Written up as
  decision 0062 (proposed); to confirm before building: how the Worker sends mail, and the wording (Fr. Hans).
- **Accepted and built (Jason, 2026-12-16):** decision 0062. The Worker `stpeter-contact` is at
  forms.stpeterorthodoxchurch.com with a Turnstile widget; this PR adds its code, tests and setup
  (`tools/cloudflare-contact/`) and the new form. To finish: the KV namespace, email binding and two secrets
  (README there), a real test note, and Fr. Hans to approve the wording.
- **Done:** —

## I. Give

**I1.** *"Ron will work this out with the new office program."*
- **Waiting:** on Ron. When the new program has an online giving link, it goes on the Give page.
- **2026-12-08 (report 1):** Ron has identified "Ziffy" (as Jason wrote it; spelling to confirm) as the transaction
  service that works best, with no fees. Jason is researching how to put it on the website and will work with Ron.
  Anything that changes how the site works (an outside service on the Give page) starts as a decision record.
- **2026-12-22:** the church has a Stripe account; decision 0068 (Proposed) puts online giving by card or bank account on
  the Give page. **To settle first:** whether Stripe replaces the service Ron identified.

## J. Favicon

**J1.** *"It's indistinguishable in a browser tab. Maybe we should have something distinct, like a bold blue cross or
something."*
- **Done (2026-12-08):** the St. Peter icon was replaced by a bold white cross on the site's blue. The cross is the same
  shape as the Church Studio's icon. It covers browser tabs, bookmarks, phones' home screens and `/favicon.ico`
  (website #11, #12).
- **To confirm:** Fr. Hans to see it in a tab (asked in report 1, 2026-12-08). If he'd rather have a blue cross on white, it is a small change.

## K. Search (SEO audit, 2026-12-11)

*Jason asked for an SEO audit of stpeterorthodoxchurch.com; these are its on-site fixes.*

**K1.** Fill out the home page's `Church` structured data.
- **Done (2026-12-11):** `url`, `logo`, `image`, `email` and `sameAs` (Facebook, YouTube) (website #30). Service
  times and `geo` were left out: no end times or coordinates have been given.

**K2.** One name for the parish everywhere.
- **Done (2026-12-11):** the address block on the home and Contact pages says "St. Peter the Apostle Orthodox Church"
  (website #31).

**K3.** A home page description short enough that Google shows all of it.
- **Done (2026-12-11):** wording approved by Jason (website #32).

**K4.** Alt text for the home page's hero and card photos.
- **Done (2026-12-11):** wording approved by Jason (website #33).

**K5.** Large link previews on X/Twitter.
- **Done (2026-12-11):** `twitter:card` on every page (website #34).

**Off the site** (for whoever keeps those accounts): FaithStreet still lists the parish as "St. Peter the Apostle
Mission"; Apple Podcasts calls the show "St Peters Orthodox Church"; the Google Business Profile should carry the
same name, hours and website.

---

## Where the work stands (2026-12-08, for whoever picks it up next)

Done and live: A1, B1, C2–C9, D1, D2, E1, E3, F1, F2, F3, G1, J1 (website #11–#20, #22). Wording of C8, C9 and F3 approved
by Jason.

Next, in order:
1. **H1, the contact form.** Write the decision records first and get Jason's go-ahead before building:
   - website `docs/decisions/0054` (the form posts to the Church Studio; Cloudflare Turnstile; no form service);
   - a Church Studio decision (a public endpoint that accepts messages, rate-limited, emails them to
     info@stpeterorthodoxchurch.com through the Studio's mail account, keeps no copy beyond the log).
   The email address stays on the Contact page.
2. ~~**F2**~~: done (B, website #22).
3. **C1**, when the photo comes: make it a JPEG wide enough for the banner (about 2400 px), metadata removed,
   under 1 MiB; put it in `content/stpeter/assets/` and point `home.json` → `hero.image` at it.
4. **D3**, once the services are in the calendar and Fr. Hans says when: a "Great Lent and Holy Week" page built from
   the calendar, printable, plus a PDF; a notice on the home page and the calendar from the chosen date.
5. **I1**: a decision record for the giving service before it goes on the Give page.
6. A second report to Fr. Hans when these are settled (`docs/reports/`).

Notes:
- Tests in a sandbox without `nh3` show 4 known failures; GitHub's checks are the real ones.
- The publish guard refused twice on 2026-12-08 when a source answered with a web page; #16 makes the log say what
  came back. If it happens again, the log names it.
