# 0058. A page or newsletter taken down is marked "withdrawn" and its address answers "gone"

- **Status:** Proposed (code review of 2026-12-12, item 4; Paul chose this way)
- **Date:** 2026-12-12

## Context
Publishing adds and replaces files on the web host and never deletes any (0051): a source that is down can never
empty the site. The other side of that: a parish page or newsletter issue that is deleted from `stpeter-content`, or
set back to draft, stops being built, but the page already on the web host stays there, readable at its old
address, for good. Only issues older than a year were redirected (to the Newsletter page). A parish will sometimes
need something gone: a name that shouldn't be there, a notice published by mistake.

## Decision
1. **To take a page or an issue down, set its `status` to `"withdrawn"` in `stpeter-content`; don't delete the
   file.** The build leaves it off the website (menus, the newsletter list and search, the sitemap) and writes
   `Redirect gone /<slug>/` into the site's `.htaccess`, so the web host answers **410 Gone** at that address,
   showing the site's not-found page. The old file on the web host is never served again.
2. **Nothing about a withdrawn item is in this public repository.** The status lives in the private
   `stpeter-content`; only the built `.htaccess` (which the web server doesn't serve) names the address.
3. To bring it back, set the status back to `"published"`: the page is built again and the rule disappears.
4. A slug that a live page or issue uses again is never answered "gone".

## Notes
- Built in `build.py` (`Site.withdrawn`, `_add_files`); tested in `tests/test_site.py`.
- Deleting the file still leaves the old page up. `stpeter-content`'s `CLAUDE.md` should say: take down by
  `"withdrawn"`, never by deleting (a change in that repository).
- Search engines drop a 410 address sooner than a 404; old copies in their caches go in time, or at once through
  Google Search Console → Removals.
