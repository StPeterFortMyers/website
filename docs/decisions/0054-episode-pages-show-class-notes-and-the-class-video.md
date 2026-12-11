# 0054. Episode pages show class notes and the class video

- **Status:** Accepted (Jason, 2026-12-09)
- **Date:** 2026-12-09
- **Depends on:** Semantron decision 0051 (the JSON feed carries class notes and episode videos; Publisher 4.21.0), installed.

## Context
Before this website, each catechumen class's page (built by Semantron) offered the class notes to download and a
link to the class's video on YouTube. They were never in the podcast's RSS feed, on purpose: podcast apps don't use
them. This website reads the RSS feed (0048, 0051), so since it went live the class pages have had neither. Catechumens
following the class from home need both.

Semantron now puts them in the JSON copy of each feed (`feeds/<show>.json`), which it publishes for parish websites.

## Decision
1. **The episodes still come from the RSS feed**, exactly as now. The build also reads the JSON copy beside each
   feed (the same address ending `.json`), only for these extras: the episode's files and video, the heading for
   the files, and the show's playlist. Episodes are matched by their id (the RSS `guid` is the JSON `id`).
2. **On an episode's page**, under the show notes:
   - **its files** (the class notes) under **Downloads**: each a download link with its title, kind and size.
     The files stay on podcasts.semantron.app and are never copied here;
   - **its video**, as on the old class pages: under **Watch on YouTube**, a plain link to this class's video and
     one to the show's playlist. Nothing of YouTube's is shown or loaded on the page (Jason, 2026-12-09).
   - The two sit side by side in the site's boxes (one above the other on a phone), each link with its own small
     icon.
3. **On the show's page:** a **Watch on YouTube** link to the show's playlist, when Semantron gives one.
4. **Any show** gets them when its switches are on in Semantron, not only the class.
5. **When the JSON copy can't be read** or has none of these, the pages are built as now, without them. It never
   stops a publish.
6. Only `https` addresses are used; nothing new loads from another site.

## Notes
- **Words to approve (Fr. Hans):** the headings "Watch on YouTube" and "Downloads", the links "This class" and "All classes" (for
  other shows: "This episode", "All episodes"), and the show page's "Watch on YouTube: all classes".
- **Built in** `app/sitebuild/podcasts.py` (the episode id from the RSS, and reading the JSON extras),
  `build.py` (fetching the JSON beside each feed), `templates/episode.html` and `show.html`, with tests in
  `tests/`. Styled with the site's existing box and button rules (decision 0048, punch list A1).
- **Before building:** check in the Publisher that past classes still have their files and video links. Any that
  are missing are re-added there, not here.
- The held drafts for the contact form and the DNS move will take the next numbers.

## Changed 2026-12-11 (Jason)
- The episode's buttons at the top are now **Listen**, **Watch** (its video, when it has one; PR #39),
  **MP3**, then one button per file with the file's title (e.g. "Class Notes"); the MP3 and file buttons carry a
  small download arrow; a file's kind and size
  show when you point at its button. The boxes under the show notes are gone.
- The playlist is not repeated on the episode page when the follow row already links to it (as on the show's page);
  when it doesn't, it is a "Watch on YouTube: all classes" button under the follow row.
- A file's button reads whatever title it has in the Publisher, so the wording is changed there, not here.
