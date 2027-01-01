"""Copy the built site to its folder on the web host: rsync over SSH with the Site's own key, the server's key
checked against known_hosts, into the configured folder only. Files there are added and replaced, never deleted.
The live site (publish.production = true) also needs --production and either its domain typed by a person, or
--unattended from GitHub's publishing workflow on main (decision 0051, blessed by Fr. Hans on 2026-12-06). Either
way a build noticeably smaller than the live site is refused, so a source that is down never empties the site."""
from __future__ import annotations

import os
import re
import shlex
import subprocess
import time
import urllib.error
import urllib.request
from typing import Callable

from . import build
from .fetch import USER_AGENT
from .config import Config

MAIN_FOLDERS = {"", "public_html", "www", "htdocs"}      # a website's own folder: only the live site's settings
PODCASTS = "podcasts"                                     # the podcast's folder: never
SHRINK = 0.95                                            # a build with fewer than 95% of the live site's pages waits


class NotReady(Exception):
    """Publishing isn't set up, or is set up to go somewhere it must not."""


def ssh(cfg: Config) -> list[str]:
    for name, value in (("host", cfg.publish_host), ("user", cfg.publish_user), ("dir", cfg.publish_dir)):
        if not value:
            raise NotReady(f"Set [publish] {name} in site.toml first.")
    last = cfg.publish_dir.strip("/").rsplit("/", 1)[-1]
    if last == PODCASTS:
        raise NotReady(f"Refusing to publish into {cfg.publish_dir}: that folder is the podcast's, not the "
                       "website's.")
    if last in MAIN_FOLDERS and not cfg.publish_production:
        raise NotReady(f"Refusing to publish into {cfg.publish_dir}: that is a live website's folder. "
                       "The beta needs a folder of its own; the live site uses site.production.toml.")
    if not cfg.publish_key.is_file():
        raise NotReady(f"No SSH key at {cfg.publish_key}. Make one: ssh-keygen -t ed25519 -N '' -f {cfg.publish_key}, "
                       "then add its .pub to the web host's authorized keys (cPanel → SSH Access).")
    if not cfg.publish_known_hosts.is_file():
        raise NotReady(f"No known_hosts at {cfg.publish_known_hosts}. Add the host's key once: "
                       f"ssh-keyscan -p {cfg.publish_port} {cfg.publish_host} > {cfg.publish_known_hosts}, "
                       "and check its fingerprint against the host's.")
    return ["ssh", "-p", str(cfg.publish_port), "-i", str(cfg.publish_key), "-o", "IdentitiesOnly=yes",
            "-o", "StrictHostKeyChecking=yes", "-o", f"UserKnownHostsFile={cfg.publish_known_hosts}",
            "-o", "BatchMode=yes"]


def rsync(cfg: Config, dry_run: bool, sitemap: bool = False) -> list[str]:
    """Copies everything but the sitemap; with sitemap=True, only the sitemap. It goes last, by itself: it carries the
    build's fingerprint, and a copy cut off midway must not leave the live site saying it already is this build."""
    # By content, not time (Jason, 2026-12-15): every build gives every file a new time, so comparing times sent the
    # whole site each copy. --checksum compares what the files hold: only the ones that changed are sent, and the
    # rest on the web host are left as they are (their times too, so browsers keep their copies of them).
    args = ["rsync", "-rz", "--checksum", "--partial", "--chmod=D755,F644", "--stats", "--itemize-changes",
            "-e", shlex.join(ssh(cfg))]
    if dry_run:
        args.append("--dry-run")
    args += ["--include", "/sitemap.xml", "--exclude", "*"] if sitemap else ["--exclude", "build.json",
                                                                             "--exclude", "/sitemap.xml"]
    return [*args, f"{cfg.site.as_posix()}/", f"{cfg.publish_user}@{cfg.publish_host}:{cfg.publish_dir}/"]


def confirm_production(cfg: Config, flag: bool, dry_run: bool, answer: Callable[[str], str] = input,
                       unattended: bool = False) -> None:
    """The live site changes only with Fr. Hans's blessing: a person asks for it twice, with --production and by
    typing its domain; or GitHub's workflow on main asks with --unattended (decision 0051). A dry run asks nothing.
    Raises NotReady when it must not go ahead."""
    if not cfg.publish_production:
        if flag:
            raise NotReady("--production was given, but these settings are not the live site's.")
        return
    if not flag:
        raise NotReady(f"These settings publish the LIVE site ({cfg.url}). That is done from the command line, "
                       "with --production (docs/go-live.md).")
    if cfg.noindex:
        raise NotReady("The live site's settings still say noindex = true: search engines would be told to stay "
                       "away.")
    if dry_run:
        return
    if unattended:
        if os.environ.get("GITHUB_ACTIONS") != "true" or os.environ.get("GITHUB_REF") != "refs/heads/main":
            raise NotReady("--unattended is only for GitHub's publishing workflow on main. A person types the domain.")
        return
    domain = cfg.url.split("://", 1)[-1].strip("/")
    print(f"This replaces the live website at {cfg.url} with this build.\n"
          "Do this only with Fr. Hans's blessing, and after reading docs/go-live.md.")
    if answer(f"Type {domain} to go ahead: ").strip().lower() != domain.lower():
        raise NotReady("Not confirmed. Nothing was copied.")


def pages_in(sitemap: str) -> int:
    return len(re.findall(r"<loc>", sitemap or ""))


def check_size(new: int, live: int | None, force: bool = False, why: str = "") -> str:
    """Refuses (NotReady) a build much smaller than the live site; returns what it compared."""
    if live is None:
        if force:
            return "the live site's sitemap couldn't be read; going ahead because --force was given"
        raise NotReady("Couldn't read the live site's sitemap.xml to compare sizes"
                       + (f" ({why})" if why else "") + ". Nothing was copied (--force goes ahead anyway).")
    said = f"{new} pages in this build, {live} on the live site"
    if live and new < live * SHRINK and not force:
        raise NotReady(f"This build is much smaller than the live site ({said}): a source may be down. "
                       "Nothing was copied; the next run tries again (--force publishes it anyway).")
    return said


def check_sources(cfg: Config, missing: list[str], force: bool = False) -> str:
    """Refuses (NotReady) a build made without the calendar, the live status or a podcast feed: GitHub's runs start
    with no saved copies, so a source that is down for a moment would otherwise blank the week's services, the
    Live page or a show, with the page count unchanged. The next run tries again. Returns what it found."""
    named = {cfg.calendar_ics: "the parish calendar", cfg.live_status: "the live status (status.json)",
             **{feed: f"the podcast feed {feed.rsplit('/', 1)[-1]}" for feed in cfg.feeds}}
    down = sorted({named[url] for url in missing if url and url in named})
    if not down:
        return "every source was read"
    said = ", ".join(down)
    if force:
        return f"couldn't read {said}; going ahead because --force was given"
    raise NotReady(f"Couldn't read {said}, and there is no earlier copy here: the live site would lose what it says. "
                   "Nothing was copied; the next run tries again (--force publishes it anyway).")


def check_content(unreadable: list[str], force: bool = False) -> str:
    """Refuses (NotReady) a build that had to leave out a newsletter, page, announcement or the settings because its
    file can't be read (a missing comma is enough): it would leave the website without a word."""
    if not unreadable:
        return "every file was read"
    said = "; ".join(unreadable)
    if force:
        return f"{said}; going ahead because --force was given"
    raise NotReady(f"In the parish's content, {said}. Nothing was copied: the live site would lose it. Correct the file in "
                   "stpeter-content and save it, which starts a new run (--force publishes without it).")


LAST_SITEMAP_PROBLEM = ""                         # why the live sitemap couldn't be read, for the message
LIVE_FINGERPRINT = ""                             # the live site's build fingerprint, from its sitemap (build.py)


def _live_pages(cfg: Config, tries: int = 3, wait: Callable[[float], None] = time.sleep) -> int | None:
    """Pages in the live site's sitemap, or None (with LAST_SITEMAP_PROBLEM saying why).

    The web host is sometimes slow to answer GitHub's runners, so the address is tried a few times, and then the
    file is read over the same SSH login that does the copying: one slow answer shouldn't stop a publish."""
    global LAST_SITEMAP_PROBLEM, LIVE_FINGERPRINT
    LIVE_FINGERPRINT = ""
    problems = []
    for attempt in range(tries):
        if attempt:
            wait(5 * attempt)
        found, why = _sitemap_over_https(cfg)
        if found is not None:
            LAST_SITEMAP_PROBLEM = ""
            return found
        problems.append(why)
    found, why = _sitemap_over_ssh(cfg)
    if found is not None:
        LAST_SITEMAP_PROBLEM = ""
        return found
    LAST_SITEMAP_PROBLEM = f"{problems[-1]}, {tries} tries; over SSH: {why}"
    return None


def _sitemap_over_https(cfg: Config) -> tuple[int | None, str]:
    global LIVE_FINGERPRINT
    # a fresh copy, not one a cache in front of the host kept from before the last publish
    request = urllib.request.Request(f"{cfg.url}/sitemap.xml?fresh={int(time.time())}",
                                     headers={"User-Agent": USER_AGENT, "Cache-Control": "no-cache"})
    try:
        with urllib.request.urlopen(request, timeout=20) as reply:  # noqa: S310 - the site's own https address
            text = reply.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        return None, f"the site answered {exc.code} {exc.reason}"
    except (OSError, ValueError) as exc:
        return None, f"{type(exc).__name__}: {getattr(exc, 'reason', exc)}"
    if "<urlset" not in text:                    # a block or challenge page instead of the sitemap
        return None, "a web page came back instead of the sitemap"
    LIVE_FINGERPRINT = build.fingerprint_in(text)
    return pages_in(text), ""


def _sitemap_over_ssh(cfg: Config) -> tuple[int | None, str]:
    """Reads sitemap.xml straight from the web host's folder. The host's reply isn't repeated: logs are public."""
    try:
        command = ssh(cfg)
    except NotReady:
        return None, "no SSH settings"
    remote = f"{cfg.publish_user}@{cfg.publish_host}"
    path = shlex.quote(cfg.publish_dir.rstrip("/") + "/sitemap.xml")
    done = _run([*command, remote, f"cat -- {path}"])
    if done.returncode != 0:
        return None, f"exit {done.returncode}"
    if "<urlset" not in done.stdout:
        return None, "the file isn't a sitemap"
    global LIVE_FINGERPRINT
    LIVE_FINGERPRINT = build.fingerprint_in(done.stdout)
    return pages_in(done.stdout), ""


def run(cfg: Config, dry_run: bool, say: Callable[[str], None] = print, production: bool = False,
        unattended: bool = False, force: bool = False) -> int:
    """Builds, then copies, telling `say` what happens. Returns 0 when it worked; NotReady when it can't start."""
    copy = rsync(cfg, dry_run)                   # refuse before building, not after
    confirm_production(cfg, production, dry_run, unattended=unattended)
    result = build.run(cfg)                      # publish exactly what the words and code say now
    say(f"Built {result['pages']} pages.")
    for problem in result["problems"]:
        say(f"  problem: {problem}")
    if cfg.publish_production:
        say("Sources: " + check_sources(cfg, result.get("missing", []), force))
        say("Content: " + check_content(result.get("unreadable", []), force))
        live = _live_pages(cfg)
        if result.get("fingerprint") and LIVE_FINGERPRINT == result["fingerprint"] and not force:
            say("Unchanged: the live site already is this build. Nothing was copied.")
            return 0
        say("Size check: " + check_size(pages_in((cfg.site / "sitemap.xml").read_text(encoding="utf-8")),
                                        live, force, LAST_SITEMAP_PROBLEM))
    remote = f"{cfg.publish_user}@{cfg.publish_host}"
    if not dry_run:                              # rsync makes only the last folder of the path
        made = _run([*ssh(cfg), remote, f"mkdir -p -- {shlex.quote(cfg.publish_dir)}"])
        if made.returncode != 0:
            say(f"{made.stdout}Couldn't sign in to {remote} (port {cfg.publish_port}) with {cfg.publish_key.name}. "
                "Check in cPanel → SSH Access → Manage SSH Keys that the key is authorized, and that the user "
                "name in site.toml [publish] is the cPanel account's. Nothing was copied.")
            return 1
    say(f"{'Dry run: would copy' if dry_run else 'Copying'} {cfg.site} → {cfg.publish_host}:{cfg.publish_dir} "
        f"({cfg.url}/)")
    copied = _run(copy)
    say(copied.stdout)
    if copied.returncode == 0 and (cfg.site / "sitemap.xml").is_file():          # a beta has none
        copied = _run(rsync(cfg, dry_run, sitemap=True))
        say(copied.stdout)
    return copied.returncode


def _run(args: list[str]) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=900,
                              check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:     # rsync or ssh isn't installed, or the host hangs
        return subprocess.CompletedProcess(args, 1, f"{args[0]}: {exc}")
