# 0057. Episode videos play in the page

- **Status:** Accepted (Jason, 2026-12-11)
- **Date:** 2026-12-11
- **Changes:** 0054 (nothing of YouTube's shown or loaded on episode pages)

## Context
Decision 0054 put each episode's video on its page as a plain link to YouTube, and nothing of YouTube's was shown or
loaded there. On 2026-12-11 the link became a gold **Watch** button beside **Listen** (PR #39). Following it takes
the visitor away from the page, its notes and its transcript. The Live page already plays YouTube in the page, but
only once the visitor presses play.

## Decision
1. **Watch plays the video in the page**, in a 16:9 player at the top of the episode's white sheet, under the band.
   Nothing of YouTube's (player, picture, script or cookie) loads until Watch is pressed: the same rule as the Live
   page. The player is YouTube's privacy-enhanced one (youtube-nocookie.com).
2. **Listen and Watch don't play over each other:** Watch pauses the audio bar; Listen pauses the video.
3. An **Open on YouTube** link under the player, in a new tab, for commenting, subscribing or watching on a TV.
4. Without the site's script, or for a video that isn't on YouTube, Watch stays a link to the video (in a new tab).

## Notes
- **Words to approve (Fr. Hans):** "Open on YouTube".
- 0054's numbers 0055 and 0056 are held for the contact form and DNS drafts.
- Built in `app/sitebuild/podcasts.py` (`Episode.embed`), `templates/episode.html`, `static/site.js` and
  `static/site.css`, with tests in `tests/test_site.py`.
