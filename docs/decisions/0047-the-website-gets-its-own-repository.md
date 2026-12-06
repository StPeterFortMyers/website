# 0047. The website gets its own repository, owned by the parish

- **Status:** Accepted
- **Date:** 2026-12-05

## Context
The parish website was built as the Site component inside the Semantron repository (0045, 0046). Paul wants to
develop it with Fr. Hans and another parishioner, working with Claude, and to share it with them without sharing
Semantron. Fr. Hans should own it, and Paul must be able to control it, since Fr. Hans is very busy.

## Decision
1. The website moves to its own private repository in a **parish GitHub organization**. **Fr. Hans and Paul are
   co-owners** (both organization Owners, equal rights): Paul runs it day to day; Fr. Hans has the final word on
   what it says and never needs to act for it to keep running. Two owners also mean neither can be locked out.
   Others who work on the website are members with write access to this repository only.
2. Its history comes across from Semantron (the `site/` folder, 24 commits), with decisions 0044–0046, which keep
   their numbers. New decisions continue from 0047 here.
3. **Semantron is unchanged** and remains the source of the podcasts, the live stream status and the calendar's
   use (0045): the website still only reads Semantron's public output.
4. Working rules for people and Claude are in `CLAUDE.md`: a branch and pull request per change, Fr. Hans's word on
   what the website says, nobody (and never Claude) publishes without a person deciding to.

## Notes
- The copy in Semantron (`site/`, pull request #127) is retired there once this repository is in use.
- The running containers keep their names (`semantron-site`) until the move to nucbox-01, so lt-paul isn't disturbed.

Accepted by Paul, 2026-12-05.
