# Punch list for the website, v.1 (Fr. Hans, 2026-12-08)

Fr. Hans's list of corrections for the website, as he wrote it, with what is planned and what was done for each item.
It is kept here so the work can be followed and so Fr. Hans gets a report on every item at the end.

> Web site looks great! Here are some detail items that will really make it pop.

**How this list is kept**
- One entry per point Fr. Hans made, numbered A1, A2, and so on.
- His own words come first, then the plan, then what was done, with the pull request that did it.
- Statuses: **To do**, **In progress**, **Needs a decision** (a question for Fr. Hans or Jason, written under the item),
  **Waiting** (on someone outside the website), **Done**.
- The report for Fr. Hans is made from this file once every item is done or settled.

| Item | In short | Status |
|---|---|---|
| A1 | The About page's look everywhere: cream background, white boxes, brown band on the left | To do |
| B1 | "FL" after Fort Myers in the header, checked on phones | To do |
| C1 | A new home page picture, not as tall | Needs a decision |
| C2 | The three info boxes above the fold | To do |
| C3 | White info boxes (they are foreground); gold border on top kept | To do |
| C4 | "This week at St. Peter" right under the picture | To do |
| C5 | White background on the week's calendar; hover kept | To do |
| C6 | No growing-picture effect on the "Where would you like to begin?" boxes | To do |
| C7 | Second box titled "The faith and parish", so the three titles line up | To do |
| C8 | "Every week" box: a one-line description, so the boxes line up | To do |
| C9 | "Hear Fr. Hans for yourself": less centered on Fr. Hans, e.g. "Latest homilies from Fr. Hans" | To do |
| D1 | Bigger day boxes in the month view of the calendar | To do |
| D2 | White background on the calendar; hover kept | To do |
| D3 | Lent and Holy Week: a page (or a download) of the services, linked at the start of Lent | Needs a decision |
| E1 | The live stream easy to find (it is two levels down today) | To do |
| E2 | Listen & Watch more intuitive; the YouTube page better organized | Needs a decision |
| E3 | Boxes: brown band on the left only, not brown on all sides | To do |
| F1 | Newsletter search finds words in the issues, not only titles | To do |
| F2 | Each newsletter in a white box? | Needs a decision |
| F3 | A more descriptive title than "Every issue" | To do |
| G1 | About: no movement in the pictures | To do |
| G2 | About: "Go deeper", later | Waiting |
| H1 | Contact: a form on the page instead of opening the visitor's email program | Needs a decision |
| I1 | Give: Ron is working it out with the new office program | Waiting |
| J1 | A favicon that stands out in a browser tab | Done; Fr. Hans to see |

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
- **Done:** —

## B. Header

**B1.** *"Add FL after Ft Myers. Have to check this on mobile however. There might not be enough room."*
- **Plan:** the line under the name becomes "Orthodox Church · Fort Myers, FL" (`home.json` → `site.sub`). Check at
  phone widths (320, 375 and 390 px). If it doesn't fit, shorten it on small screens only.
- **Done:** —

## C. Home page

**C1.** *"Replace home page background image, reduce height."*
- **Plan:** a lower banner, so the info boxes come above the fold (C2), with a new picture.
- **Needs a decision:** which picture? The site's own photographs are: the church outside, the nave, the
  iconostasis, the sanctuary, the narthex, candles, censing, the icon stands and the sign. Or Fr. Hans sends one.
- **Done:** —

**C2.** *"Move three info boxes to above the fold."*
- **Plan:** follows from C1. Every Sunday, Where and First time? are visible without scrolling on a laptop (about
  800 px high) and as high as possible on a phone.
- **Done:** —

**C3.** *"Should info box background be white since it is a foreground box? Border on top is OK I think."*
- **Plan:** yes: white boxes (A1), keeping the gold border on top as Fr. Hans likes it.
- **Done:** —

**C4.** *"This week at St. Peter" — "Move up below image (info boxes will be moved up)"*
- **Plan:** the week's services come straight after the banner and the info boxes.
- **Done:** —

**C5.** *"White background on calendar, hover color good."*
- **Plan:** the week's list on a white box; the hover color kept.
- **Done:** —

**C6.** *"Where would you like to begin?" — "I don't think we need the expanding picture effect since the mouse change
indicates a live link."*
- **Plan:** remove the zoom on hover from these boxes. The box still lifts its border color and the pointer shows a link.
- **Done:** —

**C7.** *"Can we change second box to 'The faith and parish' in order to have the text in all three boxes line up
horizontally?"*
- **Plan:** retitle it "The faith and parish", and check that the three titles and their texts line up across each row.
- **Done:** —

**C8.** *"In 'Every week' can we reduce description to one line to make horizontals line up?"*
- **Plan:** shorten the St. Peter News box's line (today: "The saints we remember, the week's services and parish
  news.") to one line, e.g. "The week's saints, services and news." Fr. Hans to approve the words.
- **Done:** —

**C9.** *"Hear Fr. Hans for yourself" — "Can we change this so it is not so 'Fr. Hans centric'? Maybe latest homilies
from Fr Hans or something like that."*
- **Plan:** heading "Latest homilies from Fr. Hans", with the line under it about the parish's recordings rather than
  Fr. Hans himself. Fr. Hans to approve the words.
- **Done:** —

## D. Calendar page

**D1.** *"Any way to increase width and height of day boxes on monthly view? I will adding Lent and Holy Week services
soon. The boxes will be packed."*
- **Plan:**
  - the month view uses the page's full width;
  - day boxes grow with what they hold, with a taller minimum;
  - each service shows its time and a short title on one line.

  Tested with a packed Holy Week.
- **Done:** —

**D2.** *"White background, hover OK."*
- **Plan:** white day boxes (A1); the hover kept.
- **Done:** —

**D3.** *"We will need a link to a downloadable page featuring Holy Week services at the beginning of lent, or maybe even
a display page of Lenten and Holy Week services."*
- **Plan:** a "Great Lent and Holy Week" page made from the parish calendar (so it is never typed twice). It is printable,
  so it doubles as the download, and has a notice on the home page and the calendar from the start of Lent.
- **Needs a decision:** a page (recommended, and printable), a PDF to download, or both? When it should appear (the
  Sunday before Lent?). It needs the services in the calendar first.
- **Done:** —

## E. Listen and Watch

**E1.** *"I'd like the Live Stream to be easier to find. Right now it is hidden two levels down."*
- **Plan:**
  - "Watch live" in the top menu (or the menu's Listen & Watch going straight to it during services);
  - a "Live now" banner on every page while a service is streaming;
  - the live stream first on the Listen & Watch page.
- **Done:** —

**E2.** *"This still needs some work. I think it has to be more intuitive. … I also think we need to organize the YouTube
page better."*
- **Plan:** Listen & Watch in three clear parts:
  1. Watch live (and the coming services);
  2. Homilies;
  3. Classes and talks.

  Each has its newest recording first and the rest a click away.
- **Needs a decision:** "the YouTube page" means the parish's YouTube channel itself (organized in YouTube, with
  playlists and sections), or the website's pages for the recordings? If the channel, Jason can set up playlists and the
  website can then link to each.
- **Done:** —

**E3.** *"White background in boxes good. Borders have brown on all sides. Better to have the brown band on the left
for consistency."*
- **Plan:** the brown band on the left only (A1).
- **Done:** —

## F. Newsletter

**F1.** *"It looks like the search only searches titles."*
- **Plan:** search the words of every issue (titles, the saint, news, announcements), with the matching words shown
  under each result. It works in the visitor's browser from a small index made when the site is built: no outside
  service.
- **Done:** —

**F2.** *"Do we put each newsletter in white box? Not sure."*
- **Plan:** show the list both ways (each issue as a white box with the brown band, and as plain lines) for Fr. Hans to
  choose.
- **Needs a decision:** Fr. Hans, after seeing both.
- **Done:** —

**F3.** *"'Every issue' title needs something a bit more descriptive."*
- **Plan:** e.g. "All issues of St. Peter News, newest first" or "The newsletter archive". Fr. Hans to choose the words.
- **Done:** —

## G. About

**G1.** *"Layout great. Remove the movement in images."*
- **Plan:** no zoom or movement on the About page's pictures (the "A look inside St. Peter" photographs), and none
  anywhere else (C6).
- **Done:** —

**G2.** *"We will figure out 'Go deeper' later."*
- **Waiting:** on Fr. Hans. Nothing changes for now.

## H. Contact

**H1.** *"Anyway to add a mail form instead of it opening up the user's client?"*
- **Plan:** a form on the Contact page (name, email, message) that sends to info@stpeterorthodoxchurch.com.
- **Needs a decision (Jason):** the website is static files, so a form needs something to receive it. The choices:
  1. **The Church Studio** receives it and emails it through its mail account, with Cloudflare Turnstile against spam.
     No new company, but the Studio must be reachable.
  2. **A small PHP script on the web host** (Hostinger runs PHP). Simple, but it puts code and a mail login on the host.
  3. **A form service** (e.g. Formspree). Quick, but another company holds the messages; website decision 0049 avoids
     that.

  Option 1 is recommended. It needs a website decision record (0054) and a Studio one before building. The email
  address stays on the page too, for those who prefer it.
- **Done:** —

## I. Give

**I1.** *"Ron will work this out with the new office program."*
- **Waiting:** on Ron. When the new program has an online giving link, it goes on the Give page.

## J. Favicon

**J1.** *"It's indistinguishable in a browser tab. Maybe we should have something distinct, like a bold blue cross or
something."*
- **Done (2026-12-08):** the St. Peter icon was replaced by a bold white cross on the site's blue. The cross is the same
  shape as the Church Studio's icon. It covers browser tabs, bookmarks, phones' home screens and `/favicon.ico`
  (website #11, #12).
- **To confirm:** Fr. Hans to see it in a tab. If he'd rather have a blue cross on white, it is a small change.
