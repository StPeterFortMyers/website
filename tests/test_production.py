"""The live site: the podcast's old file addresses move for good, and publishing it takes a person asking twice.

Run:  python3 -m pytest -q tests/test_production.py
"""
from __future__ import annotations

import dataclasses
import re
import shutil
import subprocess
import tomllib
from pathlib import Path

import pytest

from sitebuild import build, config, publish
from test_site import NOW, cfg  # noqa: F401  (fixture)

ROOT = Path(__file__).resolve().parents[1]
DATA = "https://podcasts.semantron.app/stpeter"


def live(c, **kw):
    return dataclasses.replace(c, url="https://stpeterorthodoxchurch.com", noindex=False, podcast_data=DATA,
                               publish_host="stpeterorthodoxchurch.com", publish_port=65002,
                               publish_user="parish-login", publish_dir="websites/site-id/public_html",
                               publish_production=True, **kw)


def test_old_podcast_file_addresses_move_for_good_and_pages_stay(cfg):
    c = live(cfg)
    build.run(c, NOW)
    site = c.site
    ht = (site / "podcasts" / ".htaccess").read_text(encoding="utf-8")
    rule = re.search(r"RewriteRule \^\(\.\+\\\.\((.+?)\)\)\$ (\S+) \[R=301,L,NE\]", ht)
    assert rule and rule.group(2) == f"{DATA}/$1"
    kinds = rule.group(1).split("|")
    assert {"xml", "json", "mp3", "vtt"} <= set(kinds) and "html" not in kinds     # pages are served here
    assert "R=302" in ht and "^(.*)$" not in ht                                     # no catch-all: pages are ours
    assert (site / "podcasts" / "homilies-of-father-hans" / "index.html").is_file()
    root = (site / ".htaccess").read_text(encoding="utf-8")
    assert "DirectoryIndex index.html index.php" in root                           # ahead of WordPress's index.php
    assert "noindex" not in root and "Allow: /" in (site / "robots.txt").read_text(encoding="utf-8")


def test_beta_writes_no_podcast_redirects(cfg):
    build.run(cfg, NOW)
    assert not (cfg.site / "podcasts" / ".htaccess").exists()


def _key(c, tmp_path):
    k, kh = tmp_path / "k", tmp_path / "kh"
    k.write_text("x")
    kh.write_text("x")
    return dataclasses.replace(c, publish_key=k, publish_known_hosts=kh)


def test_live_folder_needs_production_settings(cfg, tmp_path):
    beta = _key(dataclasses.replace(cfg, publish_host="h", publish_user="u", publish_dir="websites/X/public_html"), tmp_path)
    with pytest.raises(publish.NotReady, match="live website"):
        publish.rsync(beta, dry_run=True)
    args = publish.rsync(_key(live(cfg), tmp_path), dry_run=True)
    assert args[-1].endswith(":websites/site-id/public_html/")
    assert "--checksum" in args and "-rz" in args and not any(a.startswith("-") and "t" in a[1:] and not a.startswith("--") for a in args)
    podcast_folder = dataclasses.replace(_key(live(cfg), tmp_path), publish_dir="websites/X/public_html/podcasts")
    with pytest.raises(publish.NotReady, match="podcast"):
        publish.rsync(podcast_folder, dry_run=True)


def test_publishing_the_live_site_takes_the_flag_and_the_domain(cfg):
    c = live(cfg)
    with pytest.raises(publish.NotReady, match="--production"):
        publish.confirm_production(c, flag=False, dry_run=False)
    with pytest.raises(publish.NotReady, match="Not confirmed"):
        publish.confirm_production(c, flag=True, dry_run=False, answer=lambda _: "yes")
    publish.confirm_production(c, flag=True, dry_run=False, answer=lambda _: "stpeterorthodoxchurch.com")
    publish.confirm_production(c, flag=True, dry_run=True, answer=lambda _: pytest.fail("a dry run asks nothing"))
    with pytest.raises(publish.NotReady, match="noindex"):
        publish.confirm_production(dataclasses.replace(c, noindex=True), flag=True, dry_run=False)
    with pytest.raises(publish.NotReady, match="not the live site"):
        publish.confirm_production(cfg, flag=True, dry_run=False)
    publish.confirm_production(cfg, flag=False, dry_run=False)                      # the beta: no questions


def test_production_example_reads_as_the_live_site(tmp_path):
    p = tmp_path / "site.production.toml"
    p.write_text((ROOT / "site.production.example.toml").read_text(encoding="utf-8"), encoding="utf-8")
    c = config.load(p)
    assert c.url == "https://stpeterorthodoxchurch.com" and not c.noindex and c.publish_production
    assert c.podcast_data == DATA and c.podcast_path == "/podcasts" and c.out.as_posix().endswith("/work/out/production")
    assert all(f.startswith(DATA + "/feeds/") for f in c.feeds) and c.live_status == DATA + "/live/status.json"
    assert "wordpress" not in tomllib.loads((ROOT / "site.example.toml").read_text(encoding="utf-8"))


def test_unattended_publishing_is_only_for_githubs_workflow_on_main(cfg, monkeypatch):
    """Decision 0051: GitHub publishes the live site from main without a person typing the domain; nothing else can."""
    c = live(cfg)
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)
    with pytest.raises(publish.NotReady, match="only for GitHub"):
        publish.confirm_production(c, flag=True, dry_run=False, unattended=True)
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    monkeypatch.setenv("GITHUB_REF", "refs/heads/some-branch")
    with pytest.raises(publish.NotReady, match="only for GitHub"):
        publish.confirm_production(c, flag=True, dry_run=False, unattended=True)
    monkeypatch.setenv("GITHUB_REF", "refs/heads/main")
    publish.confirm_production(c, flag=True, dry_run=False, unattended=True,
                               answer=lambda _: pytest.fail("unattended asks nothing"))
    with pytest.raises(publish.NotReady):                                      # still needs --production
        publish.confirm_production(c, flag=False, dry_run=False, unattended=True)


def test_a_much_smaller_build_is_not_published():
    """A source that is down must never empty the live site."""
    assert "104 pages" in publish.check_size(104, 104)
    assert publish.check_size(100, 104)                                        # a few fewer: fine
    with pytest.raises(publish.NotReady, match="much smaller"):
        publish.check_size(60, 104)                                            # the podcasts missing, say
    assert publish.check_size(60, 104, force=True)
    with pytest.raises(publish.NotReady, match="sitemap"):
        publish.check_size(104, None)
    assert publish.pages_in("<urlset><url><loc>a</loc></url><url><loc>b</loc></url></urlset>") == 2


def test_when_the_live_sitemap_cant_be_read_the_message_says_why():
    with pytest.raises(publish.NotReady, match=r"\(the site answered 403 Forbidden\)"):
        publish.check_size(104, None, why="the site answered 403 Forbidden")


def test_a_web_page_instead_of_a_feed_is_named_in_the_problem():
    """A block or challenge page in front of a source answers 200 with HTML; the build report should say so."""
    from sitebuild.fetch import Fetcher
    f = Fetcher(cache=None)
    url = "https://podcasts.example/feeds/homilies.xml"
    f.came_back[url] = (200, "text/html; charset=UTF-8",
                        b"<!DOCTYPE html><html><head><title>Just a\n moment...</title></head><body></body></html>")
    f.problem(url, "mismatched tag: line 93, column 2")
    assert f.problems == [f"{url}: mismatched tag: line 93, column 2; a web page came back instead (status 200, "
                          "titled “Just a moment...”): something in front of the source may be blocking the build"]
    f.came_back["https://x.example/f.xml"] = (200, "application/rss+xml", b"<rss>")
    f.problem("https://x.example/f.xml", "not an RSS feed")
    assert f.problems[-1] == "https://x.example/f.xml: not an RSS feed"


def test_a_slow_live_site_is_tried_again_and_then_read_over_ssh(cfg, monkeypatch):
    """The web host sometimes doesn't answer GitHub in time: one slow answer mustn't stop a publish."""
    c = live(cfg)
    answers = iter([(None, "URLError: timed out"), (3, "")])
    monkeypatch.setattr(publish, "_sitemap_over_https", lambda _c: next(answers))
    monkeypatch.setattr(publish, "_sitemap_over_ssh", lambda _c: pytest.fail("the second try answered"))
    assert publish._live_pages(c, wait=lambda _s: None) == 3 and publish.LAST_SITEMAP_PROBLEM == ""

    monkeypatch.setattr(publish, "_sitemap_over_https", lambda _c: (None, "URLError: timed out"))
    monkeypatch.setattr(publish, "_sitemap_over_ssh", lambda _c: (5, ""))
    assert publish._live_pages(c, wait=lambda _s: None) == 5

    monkeypatch.setattr(publish, "_sitemap_over_ssh", lambda _c: (None, "exit 255"))
    assert publish._live_pages(c, wait=lambda _s: None) is None
    assert publish.LAST_SITEMAP_PROBLEM == "URLError: timed out, 3 tries; over SSH: exit 255"


def test_the_ssh_read_counts_pages_and_never_repeats_the_hosts_reply(cfg, monkeypatch, tmp_path):
    key, known = tmp_path / "k", tmp_path / "kh"
    key.write_text("x"), known.write_text("x")
    c = live(cfg, publish_key=key, publish_known_hosts=known)
    ran = []
    def fake(args, out="<urlset><url><loc>a</loc></url></urlset>", code=0):
        ran.append(args)
        return publish.subprocess.CompletedProcess(args, code, out)
    monkeypatch.setattr(publish, "_run", fake)
    assert publish._sitemap_over_ssh(c) == (1, "")
    assert ran[-1][-1] == "cat -- websites/site-id/public_html/sitemap.xml"
    monkeypatch.setattr(publish, "_run", lambda a: fake(a, "Permission denied (websites/site-id)", 255))
    found, why = publish._sitemap_over_ssh(c)
    assert found is None and why == "exit 255" and "site-id" not in why


def test_a_build_without_the_calendar_status_or_a_feed_is_not_published(cfg):
    """GitHub's runs have no saved copies: a source that is down would blank the week, the Live page or a show with
    the page count unchanged, so the size check alone can't catch it (review item 3, 2026-12-12)."""
    c = live(cfg, calendar_ics=(cfg.data / "nowhere.ics").as_uri())
    result = build.run(c, NOW)
    assert c.calendar_ics in result["missing"]
    with pytest.raises(publish.NotReady, match="the parish calendar"):
        publish.check_sources(c, result["missing"])
    assert "--force" in publish.check_sources(c, result["missing"], force=True)
    assert publish.check_sources(live(cfg), build.run(live(cfg), NOW)["missing"]) == "every source was read"
    with pytest.raises(publish.NotReady, match="live status.*homilies.xml|homilies.xml.*live status"):
        publish.check_sources(c, [c.live_status, c.feeds[0]])
    assert publish.check_sources(c, ["https://www.youtube.com/oembed?x"]) == "every source was read"   # a title only


@pytest.mark.parametrize("sent", ["<!doctype html><title>Sorry</title>", "BEGIN:VCALENDAR\r\nBEGIN:VEVENT\r\nUID:1\r\n"])
def test_something_other_than_a_whole_calendar_is_not_published(cfg, tmp_path, sent):
    """An error page or a calendar cut short, answered as if all were well, would blank the week's services (2027-01-01)."""
    bad = tmp_path / "bad.ics"
    bad.write_text(sent, encoding="utf-8")
    c = live(cfg, calendar_ics=bad.as_uri())
    result = build.run(c, NOW)
    assert any("not a whole calendar" in p for p in result["problems"])
    with pytest.raises(publish.NotReady, match="the parish calendar"):
        publish.check_sources(c, result["missing"])


def test_a_calendar_with_nothing_on_it_is_still_a_calendar():
    from sitebuild import schedule
    assert schedule.whole("\ufeffBEGIN:VCALENDAR\r\nVERSION:2.0\r\nEND:VCALENDAR\r\n")


def test_a_moments_hiccup_at_a_source_is_tried_again(tmp_path, monkeypatch):
    """One failed fetch is tried once more before the source counts as missing."""
    from sitebuild import fetch
    calls = []

    class Reply:
        status, headers = 200, {"Content-Type": "text/calendar"}
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def read(self, n): return b"BEGIN:VCALENDAR"

    def flaky(request, timeout):
        calls.append(request.full_url)
        if len(calls) == 1:
            raise OSError("connection reset")
        return Reply()

    monkeypatch.setattr(fetch.urllib.request, "urlopen", flaky)
    f = fetch.Fetcher(tmp_path / "cache")
    f.wait = lambda _s: None
    assert f.get("https://calendar.example/basic.ics", max_age=0) == b"BEGIN:VCALENDAR"
    assert len(calls) == 2 and f.missing == [] and f.problems == []
    monkeypatch.setattr(fetch.urllib.request, "urlopen", lambda r, timeout: (_ for _ in ()).throw(OSError("down")))
    assert f.get("https://down.example/x.ics", max_age=0) is None and f.missing == ["https://down.example/x.ics"]


@pytest.mark.parametrize("file, text", [("newsletters/st-peter-news-november-24-2026.json", '{"slug": "x"\n "title": "y"}'),
                                        ("pages/our-story.json", "[]"), ("announcements/a.json", "{"), ("settings.json", "{")])
def test_a_file_that_cant_be_read_is_reported_and_not_published(cfg, monkeypatch, file, text):
    """A missing comma took a newsletter off the list without a word (2027-01-01). GitHub's logs are public: there the
    file isn't named."""
    c = live(cfg)
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)
    assert build.run(c, NOW)["unreadable"] == []
    path = c.data / "content" / file
    path.parent.mkdir(exist_ok=True)
    path.write_text(text, encoding="utf-8")
    result = build.run(c, NOW)
    assert len(result["unreadable"]) == 1 and file in result["unreadable"][0] and result["unreadable"][0] in result["problems"]
    with pytest.raises(publish.NotReady, match="can't be read"):
        publish.check_content(result["unreadable"])
    assert "--force" in publish.check_content(result["unreadable"], force=True)
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    said = build.run(c, NOW)["unreadable"][0]
    assert path.name not in said or file == "settings.json"
    assert publish.check_content([]) == "every file was read"


def test_publishing_stops_at_a_file_that_cant_be_read(cfg, tmp_path, monkeypatch):
    c = _key(live(cfg), tmp_path)
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    monkeypatch.setenv("GITHUB_REF", "refs/heads/main")
    monkeypatch.setattr(publish, "_run", lambda args: pytest.fail("signed in or copied"))
    monkeypatch.setattr(publish.build, "run", lambda *_: {"pages": 1, "problems": [], "missing": [], "unreadable": ["a file in "
                                                          "newsletters/ can't be read (line 2, column 2)"]})
    with pytest.raises(publish.NotReady, match="newsletters/"):
        publish.run(c, dry_run=False, say=lambda _s: None, production=True, unattended=True)


def test_the_build_carries_a_fingerprint_that_changes_only_with_what_is_published(cfg):
    """Jason, 2026-12-15: the same words and sources build the same site, byte for byte; the fingerprint of every
    published file goes into sitemap.xml."""
    c = live(cfg)
    first = build.run(c, NOW)["fingerprint"]
    sitemap = (c.site / "sitemap.xml").read_text(encoding="utf-8")
    assert build.fingerprint_in(sitemap) == first and len(first) == 64 and sitemap.rstrip().endswith("-->")
    assert publish.pages_in(sitemap) > 0                                         # still a sitemap search engines read
    assert build.run(c, NOW)["fingerprint"] == first                             # build.json's time doesn't count
    assert build.fingerprint(c.site) == first
    (c.site / "about" / "index.html").write_text("changed", encoding="utf-8")   # any published file counts
    assert build.fingerprint(c.site) != first
    assert build.fingerprint_in("<urlset></urlset>") == ""                       # a sitemap from before


def test_a_run_with_nothing_new_neither_signs_in_nor_copies(cfg, tmp_path, monkeypatch):
    c = _key(live(cfg), tmp_path)
    stamp = build.run(c, NOW)["fingerprint"]
    monkeypatch.setenv("GITHUB_ACTIONS", "true")                                 # GitHub's workflow on main
    monkeypatch.setenv("GITHUB_REF", "refs/heads/main")
    ran = []
    monkeypatch.setattr(publish, "_run", lambda args: ran.append(args) or pytest.fail("signed in or copied"))
    monkeypatch.setattr(publish.build, "run", lambda _c, *a: {"pages": 1, "problems": [], "missing": [],
                                                              "fingerprint": stamp})

    def live_sitemap(_c):
        publish.LIVE_FINGERPRINT = stamp
        return 9, ""
    monkeypatch.setattr(publish, "_sitemap_over_https", live_sitemap)
    said = []
    assert publish.run(c, dry_run=False, say=said.append, production=True, unattended=True) == 0
    assert said[-1].startswith("Unchanged") and ran == []
    # something new: it goes on to the size check and the copy
    monkeypatch.setattr(publish.build, "run", lambda _c, *a: {"pages": 1, "problems": [], "missing": [],
                                                              "fingerprint": "f" * 64})
    with pytest.raises(BaseException, match="signed in or copied"):
        publish.run(c, dry_run=False, say=said.append, production=True, unattended=True, force=True)


def test_the_calendars_order_doesnt_depend_on_the_order_google_sends():
    """Google sends events that start together in a changing order: the build must come out the same, or every run
    of the clock signs in to the web host and copies (2026-12-27)."""
    from datetime import datetime
    from zoneinfo import ZoneInfo
    from sitebuild import schedule
    tz = ZoneInfo("America/New_York")

    def event(uid, title, start):
        return f"BEGIN:VEVENT\r\nUID:{uid}\r\nDTSTART{start}\r\nSUMMARY:{title}\r\nEND:VEVENT\r\n"
    sent = [event("1", "Vasilopita Sunday", ";VALUE=DATE:20270110"),
            event("2", "Sunday After Theophany", ";VALUE=DATE:20270110"),
            event("3", "St Peter General Assembly", ":20270110T171500Z"),
            event("4", "No Catechism Class", ":20270110T171500Z")]

    def days(items):
        ics = "BEGIN:VCALENDAR\r\n" + "".join(items) + "END:VCALENDAR\r\n"
        return schedule.by_day(schedule.events(ics, datetime(2027, 1, 1, tzinfo=tz), 31, tz))
    assert days(sent) == days(sent[::-1])
    assert days(sent)[0].feasts == ["Sunday After Theophany", "Vasilopita Sunday"]
    assert [s.title for s in days(sent)[0].services] == ["No Catechism Class", "St Peter General Assembly"]


@pytest.mark.skipif(shutil.which("rsync") is None, reason="rsync is not installed")
def test_a_copy_cut_off_midway_is_finished_by_the_next_run(cfg, tmp_path, monkeypatch):
    """The sitemap carries the build's fingerprint: copied before the pages, a dropped connection would leave old pages
    up and the next run saying "Unchanged" (2027-01-01). Real rsync, into a folder on this computer."""
    c, host = _key(live(cfg), tmp_path), tmp_path / "host"
    host.mkdir()
    (host / "sitemap.xml").write_text("<urlset><url><loc>x</loc></url></urlset>", encoding="utf-8")     # the live site before
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    monkeypatch.setenv("GITHUB_REF", "refs/heads/main")
    monkeypatch.setattr(publish, "_sitemap_over_https", lambda _c: _read(host))
    drop, copies = [True], []

    def _read(folder):
        text = (folder / "sitemap.xml").read_text(encoding="utf-8")
        publish.LIVE_FINGERPRINT = build.fingerprint_in(text)
        return publish.pages_in(text), ""

    def run(args):
        if args[0] == "ssh":
            return subprocess.CompletedProcess(args, 0, "")
        at = args.index("-e")
        args = [*args[:at], *args[at + 2:-1], f"{host}/"]
        if drop[0]:                                          # the connection drops before the newsletter's folder
            args[1:1] = ["--exclude", "/newsletter/"]
        done = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, check=False)
        copies.append(done.returncode)
        return subprocess.CompletedProcess(args, 12 if drop[0] else done.returncode, done.stdout)
    monkeypatch.setattr(publish, "_run", run)
    real = build.run
    monkeypatch.setattr(publish.build, "run", lambda a, *_: real(a, NOW))

    def go():
        said = []
        return publish.run(c, dry_run=False, say=said.append, production=True, unattended=True), said
    assert go()[0] == 12 and (host / "index.html").is_file() and not (host / "newsletter").exists()
    drop[0] = False
    code, said = go()
    assert code == 0 and (host / "newsletter" / "index.html").is_file() and not said[-1].startswith("Unchanged")
    assert (host / "sitemap.xml").read_bytes() == (c.site / "sitemap.xml").read_bytes()
    assert not (host / "build.json").exists() and copies == [0, 0, 0]
    assert go()[1][-1].startswith("Unchanged")
