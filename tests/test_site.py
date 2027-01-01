"""The builder: reads the parish's public sources and writes the whole website, read-only towards those sources."""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import stat
import threading
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
from markupsafe import Markup

from sitebuild import build, dates, live, podcasts, publish, sanitize, schedule, serve
from sitebuild.config import Config
from sitebuild.store import Store

# Fr. Hans's former cell number, only as a SHA-256 of its ten digits, so the test can look for it without showing it.
CELL = {"a38208189e282fe0b18b4e96620afb8a276257c29ddce9f00bd9c697750e3c64"}

FX = Path(__file__).parent / "fixtures"
CONTENT = Path(__file__).resolve().parents[1] / "content" / "stpeter"
NOW = datetime(2026, 12, 4, 5, 0, tzinfo=timezone.utc)          # Friday 4 Dec, 00:00 in Fort Myers
TZ = ZoneInfo("America/New_York")


@pytest.fixture()
def cfg(tmp_path):
    feed = tmp_path / "homilies.xml"
    feed.write_text((FX / "homilies.xml").read_text(encoding="utf-8").replace("file://FIXTURES", FX.as_uri()),
                    encoding="utf-8")
    shutil.copytree(FX / "content", tmp_path / "data" / "content")
    return Config(url="https://batt.org/stpeter-beta", content=CONTENT, data=tmp_path / "data", out=tmp_path / "out",
                  feeds=[feed.as_uri(), (FX / "catechumen.xml").as_uri()], live_status=(FX / "status.json").as_uri(),
                  live_channel="https://www.youtube.com/@StPeterFortMyers",
                  calendar_ics=(FX / "calendar.ics").as_uri(),
                  video_titles=False)


def page(cfg, path: str) -> str:
    return (cfg.site / path).read_text(encoding="utf-8")


def test_dates_read_the_same_on_every_computer():
    assert dates.long(date(2026, 12, 6)) == "December 6, 2026" and dates.day(date(2026, 12, 6)) == "Sun Dec 6"
    assert dates.clock(datetime(2026, 1, 1, 0, 5)) == "12:05 am" and dates.clock(datetime(2026, 1, 1, 13, 0), "24h") == "13:00"
    assert dates.parse("2026-11-23T13:15:01") == date(2026, 11, 23) and dates.parse("soon") is None


def test_feed_is_read_like_a_podcast_app():
    show = podcasts.parse((FX / "catechumen.xml").read_bytes())
    assert show.slug == "st-peter-catechumen-classes"
    episode = show.episodes[0]
    assert episode.slug == "04-praying-with-attention" and episode.duration == 2 * 3600 + 24
    assert episode.audio.startswith("https://stpeterorthodoxchurch.com/podcasts/episodes/")


def test_feed_addresses_that_are_not_web_addresses_are_dropped():
    feed = """<rss><channel><title>T</title><link>javascript:alert(1)</link>
      <item><title>Bad</title><pubDate>Wed, 02 Dec 2026 06:00:00 -0500</pubDate><enclosure url="javascript:alert(1)"/></item>
      <item><title>Same Name</title><pubDate>Wed, 02 Dec 2026 06:00:00 -0500</pubDate><enclosure url="https://x.example/a.mp3"/></item>
      <item><title>Same Name</title><pubDate>Thu, 03 Dec 2026 06:00:00 -0500</pubDate><enclosure url="https://x.example/b.mp3"/></item>
    </channel></rss>"""
    show = podcasts.parse(feed.encode())
    assert show.link == "" and [e.slug for e in show.episodes] == ["same-name-2", "same-name"]
    with pytest.raises(ValueError):
        podcasts.parse(b"<html></html>")


def test_calendar_expands_repeats_overrides_and_cancellations():
    found = schedule.events((FX / "calendar.ics").read_text(encoding="utf-8"), NOW, 10, TZ)
    days = schedule.by_day(found)
    entries = {(dates.day(d.date), s.time, s.title) for d in days for s in d.services}
    assert ("Sun Dec 6", "8:15 am", "Orthros (Matins)") in entries
    assert ("Sun Dec 6", "9:30 am", "Divine Liturgy") in entries
    assert ("Fri Dec 4", "9:00 am", "Divine Liturgy St. Barbara") in entries           # a UTC time, shown locally
    assert ("Sat Dec 12", "6:00 pm", "Great Vespers (moved)") in entries                # one changed occurrence
    assert not any(day == "Sat Dec 12" and time == "5:30 pm" for day, time, _ in entries)
    assert not any(day == "Sun Dec 13" and title.startswith("Orthros") for day, _, title in entries)   # EXDATE
    assert not any("Cancelled" in title for _, _, title in entries)
    assert ("Fri Dec 4", "7:00 pm", "St Paisios Brotherhood") in entries                # UNTIL as a plain date
    assert ("Wed Dec 9", "6:00 am", "Early Morning Liturgy") in entries                 # UNTIL as a local time
    assert not any("nobody" in title for _, _, title in entries)                        # a bad rule is skipped
    sunday = next(d for d in days if d.date == date(2026, 12, 6))
    assert sunday.feasts == ["St. Nicholas the Wonderworker, Archbishop of Myra"]
    assert not schedule.by_day(found, exclude=["."])                                    # every title excluded


MULTI_DAY = """BEGIN:VCALENDAR
BEGIN:VEVENT
DTSTART;VALUE=DATE:20261218
DTEND;VALUE=DATE:20261221
UID:retreat@example
SUMMARY:PARISH RETREAT
END:VEVENT
BEGIN:VEVENT
DTSTART;TZID=America/New_York:20261228T090000
DTEND;TZID=America/New_York:20261230T130000
UID:camp@example
SUMMARY:Youth Camp
END:VEVENT
BEGIN:VEVENT
DTSTART;TZID=America/New_York:20261231T230000
DTEND;TZID=America/New_York:20270101T010000
UID:moleben@example
SUMMARY:New Year Moleben
END:VEVENT
BEGIN:VEVENT
DTSTART;VALUE=DATE:20261201
DTEND;VALUE=DATE:20261206
UID:begun@example
SUMMARY:Already begun
END:VEVENT
BEGIN:VEVENT
DTSTART;VALUE=DATE:20261211
DURATION:P2D
UID:duration@example
SUMMARY:Given as a length
END:VEVENT
BEGIN:VEVENT
DTSTART;VALUE=DATE:20261125
DTEND;VALUE=DATE:20261127
RRULE:FREQ=WEEKLY;BYDAY=WE
UID:weekly@example
SUMMARY:Two days every week
END:VEVENT
END:VCALENDAR
"""


def test_events_over_several_days_are_on_each_of_their_days():
    """Fr. Hans, 2026-12-12: an event over several days showed only on its first."""
    found = schedule.events(MULTI_DAY, NOW, 35, TZ)
    days = schedule.by_day(found, within=(date(2026, 12, 4), date(2027, 1, 7)))
    on = {d.date: [s.title for s in d.spans] for d in days}
    has = lambda title: sorted(day for day, titles in on.items() if title in titles)
    assert has("Parish Retreat") == [date(2026, 12, d) for d in (18, 19, 20)]          # whole days: DTEND is the day after
    assert has("Youth Camp") == [date(2026, 12, d) for d in (28, 29, 30)]               # two days and more, with times
    assert has("Already begun") == [date(2026, 12, 4), date(2026, 12, 5)]              # began before: from today on
    assert has("Given as a length") == [date(2026, 12, 11), date(2026, 12, 12)]
    assert date(2026, 12, 9) in has("Two days every week") and date(2026, 12, 10) in has("Two days every week")
    assert not any("Moleben" in t for titles in on.values() for t in titles)            # past midnight, under a day:
    moleben = next(d for d in days if d.date == date(2026, 12, 31))                     # a service on its own day
    assert [s.title for s in moleben.services] == ["New Year Moleben"]
    camp = next(d for d in days if d.date == date(2026, 12, 28)).spans[0]
    assert camp.time(date(2026, 12, 28)) == "9:00 am" and camp.time(date(2026, 12, 29)) == ""
    assert camp.note(date(2026, 12, 28)) == "through Wed Dec 30"
    assert camp.note(date(2026, 12, 29)) == "continues through Wed Dec 30"
    assert camp.note(date(2026, 12, 30)) == "until 1:00 pm"
    retreat = next(d for d in days if d.date == date(2026, 12, 20)).spans[0]
    assert retreat.note(date(2026, 12, 20)) == "last day" and retreat.time(date(2026, 12, 18)) == ""
    clipped = schedule.by_day(found, within=(date(2026, 12, 4), date(2026, 12, 19)))
    assert max(d.date for d in clipped if d.spans) == date(2026, 12, 19)                # not past the calendar's reach


def test_month_view_draws_one_bar_per_week_in_lanes_that_line_up():
    from sitebuild.pages import month_grids
    a = schedule.Span("Retreat", date(2026, 12, 18), date(2026, 12, 21), True)        # Fri to Mon: two weeks
    b = schedule.Span("Camp", date(2026, 12, 19), date(2026, 12, 19), True)
    days = [schedule.Day(date(2026, 12, d), spans=s) for d, s in ((18, [a]), (19, [a, b]), (20, [a]), (21, [a]))]
    cells = {c["date"]: c for _, weeks in month_grids(days, date(2026, 12, 12), 35) for w in weeks for c in w}
    fri, sat, sun, mon = (cells[date(2026, 12, d)]["lanes"] for d in (18, 19, 20, 21))
    assert fri[0]["head"] and fri[0]["days"] == 2 and fri[0]["after"] and not fri[0]["before"]
    assert not sat[0]["head"] and sat[1]["head"] and sat[1]["span"] is b               # the camp below, in its own lane
    assert sun[0]["head"] and sun[0]["before"] and sun[0]["days"] == 2 and not sun[0]["after"]
    assert not mon[0]["head"] and cells[date(2026, 12, 22)]["lanes"] == []


def test_calendar_page_shows_an_event_on_every_one_of_its_days(cfg, tmp_path):
    ics = tmp_path / "multi.ics"
    ics.write_text(MULTI_DAY, encoding="utf-8")
    cfg.calendar_ics = ics.as_uri()
    build.run(cfg, datetime(2026, 12, 12, 9, 0, tzinfo=TZ))
    html = page(cfg, "calendar/index.html")
    listed = html[html.index('data-panel="list"'):html.index('data-panel="month"')]
    for d in (18, 19, 20):
        entry = listed[listed.index(f'id="d-2026-12-{d}"'):]
        assert "Parish Retreat" in entry[:entry.index("</li>")]
    assert "continues through Sun Dec 20" in listed and "last day" in listed
    month = html[html.index('data-panel="month"'):]
    assert month.count('class="cb d2 after">Parish Retreat') == 1                       # Fri and Sat, then
    assert month.count('class="cb d1 before">Parish Retreat') == 1                      # Sunday's week
    assert month.count('class="cb d3"><b>9:00 am</b> Youth Camp') == 1                 # Mon to Wed: one bar


def test_sanitize_keeps_text_and_drops_what_is_unsafe():
    out = sanitize.html('<p style="color:red;text-align:center" onclick="x()">Hi <a href="javascript:alert(1)">x</a></p>'
                        '<script>bad()</script><iframe src="https://evil"></iframe><h4 class="center big">T</h4>'
                        '<div>&nbsp;</div><p><br></p><img src="data:image/png;base64,AAAA" onerror="x()"><svg><script>1</script></svg>')
    for unsafe in ("script", "iframe", "onclick", "onerror", "javascript", "data:", "color", "svg", "bad()", "big"):
        assert unsafe not in out, unsafe
    assert '<h4 class="center">T</h4>' in out and "text-align:center" in out and "<div>" not in out and "<p></p>" not in out and "<p><br>" not in out
    assert sanitize.text("<p>One</p><p>two &amp; three</p><script>x</script>") == "One two & three"
    assert sanitize.text("word " * 100, 20).endswith("…")
    assert sanitize.text(Markup("<p>Safe text</p>")) == "Safe text"                     # not escaped a second time


def test_live_addresses_are_built_here_not_copied():
    status = {"state": "live", "hero": {"video_id": "rCo9wdirGVs", "name": "Liturgy", "kind": "live", "label": "Live · 17:30",
                                        "watch": "javascript:alert(1)", "embed": "https://evil.example/"},
              "past": ["dOh5kWLJuNU", "not a video id!", 7]}
    now = live.read(status)
    assert now.featured.watch == "https://www.youtube.com/watch?v=rCo9wdirGVs"
    assert now.featured.embed.startswith("https://www.youtube-nocookie.com/embed/rCo9wdirGVs")
    assert [v.id for v in now.recent] == ["dOh5kWLJuNU"] and now.featured.label == "Live · 5:30 pm"
    assert live.read(status, time_format="24h").featured.label == "Live · 17:30"
    assert live.read({"hero": {"video_id": "\"><script>"}}).featured is None and live.read(None).featured is None


def test_transcript_becomes_paragraphs():
    found = podcasts.paragraphs((FX / "Homilies-0086.vtt").read_text(encoding="utf-8"))
    assert found and found[0].startswith("In the name of the Father, and of the Son")


def test_build_makes_the_whole_site(cfg):
    result = build.run(cfg, NOW)
    assert result["shows"] == 2 and result["newsletters"] == 2 and not result["problems"]
    home = page(cfg, "index.html")
    assert "<h1>Come and see</h1>" in home and "8:15 am" in home
    assert 'name="robots" content="noindex, nofollow"' in home
    assert 'src="/stpeter-beta/assets/candles.jpg"' in home and (cfg.site / "assets/candles.jpg").is_file()
    assert "This week at St. Peter" in home and "Divine Liturgy St. Barbara" in home
    assert 'href="/stpeter-beta/what-to-expect/"' in home and "Step by step." not in home    # the home page is short
    assert 'href="/stpeter-beta/calendar/"' in home and "You Don&#39;t Get to Make It Up" not in home   # no homily band (2026-12-15)
    expect = page(cfg, "what-to-expect/index.html")
    assert "Step by step." in expect and 'id="creed"' in expect and 'href="/stpeter-beta/what-to-expect/#creed"' in expect
    assert 'href="/stpeter-beta/podcasts/st-peter-catechumen-classes/"' in expect       # @show: links
    about = page(cfg, "about/index.html")
    assert "Archpriest Hans Jacobse." in about and "elevated to Archpriest by His Grace Bishop NICHOLAS" in about and "Holiday Inn" in about and 'href="/stpeter-beta/our-story/"' in about
    assert 'href="/stpeter-beta/glossary/"' not in about                                # not a page here: not listed
    # the calendar looks further ahead than the home page's week
    calendar = page(cfg, "calendar/index.html")
    assert "December 2026" in calendar and "January 2027" in calendar and "Great Vespers (moved)" in calendar
    assert "Great Vespers (moved)" not in home and 'href="webcal://' not in calendar    # a file:// calendar: no button
    # podcasts keep the Publisher's paths; the audio stays where the Publisher keeps it
    episode = page(cfg, "podcasts/homilies-of-father-hans/you-don-t-get-to-make-it-up-tradition-and-the-saints/index.html")
    assert 'data-play="https://stpeterorthodoxchurch.com/podcasts/episodes/homilies-of-father-hans/Homilies-0086.mp3"' in episode
    assert "In the name of the Father" in episode                                       # the transcript
    assert "<script>alert" not in episode and "javascript:" not in episode
    assert "/stpeter-beta/assets/site.css" in episode
    assert '<link rel="canonical" href="https://batt.org/stpeter-beta/podcasts/homilies-of-father-hans/you-don-t' in episode
    show = page(cfg, "podcasts/homilies-of-father-hans/index.html")
    assert "podcasts.apple.com" in show and "open.spotify.com" in show and "Copy the feed address" in show
    assert (cfg.site / "podcasts/index.html").is_file()
    watch = page(cfg, "podcasts/live/index.html")
    assert "St. Barbara the Great Martyr Divine Liturgy" in watch and "youtube-nocookie.com/embed/rCo9wdirGVs" in watch
    # Fr. Hans, 2026-12-12: the next service is in YouTube's player as the page loads (its countdown), not behind a click
    assert re.search(r'<iframe src="https://www\.youtube-nocookie\.com/embed/rCo9wdirGVs\?autoplay=1&amp;rel=0&amp;playsinline=1" data-featured', watch)
    assert "mute=1" not in watch and watch.count("<iframe") == 1                       # upcoming: nothing to mute
    # no feeds of its own; nothing for search engines
    assert not list(cfg.site.rglob("*.xml")) and page(cfg, "robots.txt").strip().endswith("Disallow: /")
    # each issue at /<slug>/; links inside stored text follow the site's address
    issue = page(cfg, "st-peter-news-november-24-2026/index.html")
    assert 'href="/stpeter-beta/our-story/"' in issue and 'href="/stpeter-beta/podcasts/live/"' in issue
    assert "text-align" in issue and "The Holy Martyr Paramon" in page(cfg, "newsletter/index.html")
    assert (cfg.site / "our-story/index.html").is_file() and (cfg.site / "404.html").is_file()
    assert json.loads(page(cfg, "build.json"))["pages"] == result["pages"]
    assert not list(cfg.out.glob(".build-*"))                                           # nothing left behind


def test_an_indexed_site_has_a_sitemap_and_no_noindex(cfg):
    cfg.url, cfg.noindex = "https://example.org", False
    build.run(cfg, NOW)
    sitemap = page(cfg, "sitemap.xml")
    assert "<loc>https://example.org/</loc>" in sitemap and "<loc>https://example.org/calendar/</loc>" in sitemap
    assert "/404" not in sitemap and "Sitemap: https://example.org/sitemap.xml" in page(cfg, "robots.txt")
    assert "noindex" not in page(cfg, "index.html") and 'href="/what-to-expect/"' in page(cfg, "index.html")


@pytest.mark.skipif(os.name == "nt", reason="Windows has no file modes to check")
def test_published_files_are_readable_whatever_the_source_permissions(cfg, tmp_path):
    content = tmp_path / "content"
    shutil.copytree(CONTENT, content)
    (content / "assets" / "mark.png").chmod(0o600)
    cfg.content = content
    build.run(cfg, NOW)
    for path in cfg.site.rglob("*"):
        assert stat.S_IMODE(path.stat().st_mode) == (0o755 if path.is_dir() else 0o644), path


def test_a_missing_source_keeps_the_site_building(cfg):
    cfg.feeds.append((FX / "nonexistent.xml").as_uri())
    cfg.feeds.append("ftp://example.org/feed.xml")
    cfg.calendar_ics = ""
    result = build.run(cfg, NOW)
    assert result["shows"] == 2 and len(result["problems"]) == 2 and (cfg.site / "index.html").is_file()
    assert (cfg.site / "calendar/index.html").is_file()


def test_a_missing_home_json_is_said_plainly(cfg, tmp_path):
    cfg.content = tmp_path / "nowhere"
    with pytest.raises(FileNotFoundError, match="home.json"):
        build.run(cfg, NOW)


def test_publish_refuses_the_live_folder(cfg, tmp_path):
    key, known_hosts = tmp_path / "key", tmp_path / "known_hosts"
    key.write_text("x")
    known_hosts.write_text("x")
    cfg.publish_host, cfg.publish_user, cfg.publish_key, cfg.publish_known_hosts = "beta.example.org", "beta-login", key, known_hosts
    for folder in ("public_html/podcasts", "public_html", ""):
        cfg.publish_dir = folder
        with pytest.raises(publish.NotReady):
            publish.rsync(cfg, dry_run=True)
    cfg.publish_dir = "public_html/stpeter-beta"
    args = publish.rsync(cfg, dry_run=True)
    assert "--dry-run" in args and "--delete" not in args and args[-1] == "beta-login@beta.example.org:public_html/stpeter-beta/"
    assert "StrictHostKeyChecking=yes" in " ".join(args) and "BatchMode=yes" in " ".join(args)
    cfg.publish_key = tmp_path / "no-key"
    with pytest.raises(publish.NotReady, match="No SSH key"):
        publish.run(cfg, dry_run=True)
    assert not cfg.site.exists()                                                        # refused before building


def test_links_inside_stored_text_follow_the_site(cfg):
    Store(cfg.data).put("pages", {"slug": "worship", "title": "Worship", "status": "published", "html":
                                  '<p>See <a href="/our-story/">our story</a>, <a href="//evil.example/">x</a> and '
                                  '<a href="https://example.org/a">elsewhere</a>.</p><img src="/__media__/2026/12/a.jpg">'})
    build.run(cfg, NOW)
    text = page(cfg, "worship/index.html")
    assert 'href="/stpeter-beta/our-story/"' in text and 'href="https://example.org/a"' in text
    assert 'href="//evil.example/"' in text and 'src="/stpeter-beta/media/2026/12/a.jpg"' in text


def test_a_stored_page_cannot_take_an_address_the_site_uses(cfg):
    store = Store(cfg.data)
    for slug in ("calendar", "about", "podcasts"):
        store.put("pages", {"slug": slug, "title": "Impostor", "html": "<p>impostor</p>", "status": "published"})
    build.run(cfg, NOW)
    for path in ("calendar/index.html", "about/index.html", "podcasts/index.html"):
        assert "impostor" not in page(cfg, path)


def test_the_preview_server_serves_the_site_at_its_address(cfg):
    build.run(cfg, NOW)
    httpd = serve.server(cfg, port=0)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{httpd.server_address[1]}"
    try:
        with urllib.request.urlopen(base + "/") as response:                            # sent on to the site's path
            assert response.url == base + "/stpeter-beta/" and b"<h1>Come and see</h1>" in response.read()
        with pytest.raises(urllib.error.HTTPError) as missing:
            urllib.request.urlopen(base + "/stpeter-beta/nothing-here/")
        assert missing.value.code == 404 and b"That page isn" in missing.value.read()
        with pytest.raises(urllib.error.HTTPError):                                     # nothing outside the site
            urllib.request.urlopen(base + "/stpeter-beta/../../data/site.toml")
    finally:
        httpd.shutdown()
        httpd.server_close()


def test_give_and_contact_exist_only_once_the_parish_has_written_them(cfg, tmp_path):
    build.run(cfg, NOW)
    home = page(cfg, "index.html")
    assert 'href="/stpeter-beta/give/"' in home and 'href="/stpeter-beta/contact/"' in home
    give = page(cfg, "give/index.html")
    assert "7470 Hickory Drive" in give and "paypal.com" not in give         # by mail only, for now (2026-12-05)
    contact = page(cfg, "contact/index.html")
    assert 'data-email="info@stpeterorthodoxchurch.com"' in contact and 'data-sms=""' in contact and "<form" in contact and 'id="visit"' in contact
    # the note is posted to the contact Worker (0062), with its checks, and Turnstile is loaded on this page only
    assert 'data-endpoint="https://forms.stpeterorthodoxchurch.com/send"' in contact
    assert 'name="email" type="email"' in contact and 'name="phone" type="tel"' in contact and 'name="website"' in contact
    assert 'data-sitekey="0x4AAAAAAHFEEczclE15UHsf"' in contact and 'data-action="contact"' in contact
    assert "challenges.cloudflare.com/turnstile" in contact and "challenges.cloudflare.com" not in home
    assert "Fr. Hans only" not in contact and "speak with him in person" in contact    # no private notes by email (2026-12-16)
    # the mailing address on its own lines (Paul, 2026-12-19)
    assert "<address>St. Peter the Apostle Orthodox Church<br>7470 Hickory Drive<br>Fort Myers, FL 33967</address>" in contact

    words = json.loads((CONTENT / "home.json").read_text(encoding="utf-8"))
    del words["give"], words["contact"]
    bare = tmp_path / "bare"
    bare.mkdir()
    (bare / "home.json").write_text(json.dumps(words), encoding="utf-8")
    cfg.content = bare
    build.run(cfg, NOW)
    assert not (cfg.site / "give").exists() and not (cfg.site / "contact").exists()
    assert "/give/" not in page(cfg, "index.html")                           # and nothing links to them


def test_podcast_pages_send_search_engines_to_this_site(cfg):
    """Search engines should list the parish's pages, not wherever the audio and feed are hosted."""
    import re
    build.run(cfg, NOW)
    show_dir = cfg.site / "podcasts" / "homilies-of-father-hans"
    ep_dir = next(p for p in show_dir.iterdir() if p.is_dir())
    found = {}
    for file, kind in ((show_dir / "index.html", "PodcastSeries"), (ep_dir / "index.html", "PodcastEpisode")):
        text = file.read_text(encoding="utf-8")
        here = f"{cfg.url}/{file.parent.relative_to(cfg.site).as_posix()}/"
        assert f'<link rel="canonical" href="{here}">' in text and f'<meta property="og:url" content="{here}">' in text
        data = found[kind] = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', text, re.S).group(1))
        assert data["@type"] == kind and data["url"] == here
        assert data["publisher"] == {"@type": "Church", "name": "St. Peter the Apostle Orthodox Church", "url": f"{cfg.url}/"}
    series, episode = found["PodcastSeries"], found["PodcastEpisode"]
    assert series["webFeed"].endswith("homilies.xml") and series["description"]
    media = episode["associatedMedia"]
    assert media["@type"] == "AudioObject" and media["contentUrl"].endswith(".mp3") and media["encodingFormat"] == "audio/mpeg"
    assert re.fullmatch(r"PT\d+H\d+M\d+S", media["duration"]) and episode["partOfSeries"]["url"].startswith(cfg.url)


def test_month_view_covers_the_calendars_reach_and_marks_what_lies_beyond():
    from datetime import date
    from sitebuild.pages import month_grids
    days = [schedule.Day(date(2026, 12, 6), ["St. Nicholas"], [schedule.Service("9:30 am", "Divine Liturgy")])]
    grids = month_grids(days, date(2026, 12, 4), 35)
    assert [name for name, _ in grids] == ["December 2026", "January 2027"]     # Dec 4 + 34 days = Jan 7
    cells = {c["date"]: c for _, weeks in grids for week in weeks for c in week if c["in_month"]}
    assert all(len(week) == 7 and week[0]["date"].weekday() == 6 for _, weeks in grids for week in weeks)  # Sunday first
    assert cells[date(2026, 12, 3)]["past"] and not cells[date(2026, 12, 4)]["past"]
    assert cells[date(2026, 12, 6)]["day"].services[0].title == "Divine Liturgy"
    assert not cells[date(2027, 1, 7)]["beyond"] and cells[date(2027, 1, 8)]["beyond"]


def test_calendar_page_offers_list_and_month(cfg):
    import re
    build.run(cfg)
    html = page(cfg, "calendar/index.html")
    assert '<div class="views" role="group" aria-label="Show the calendar as" hidden>' in html  # shown by the script
    assert 'data-panel="list">' in html and '<div data-panel="month" hidden>' in html
    for link in re.findall(r'<a class="cell" href="#(d-[\d-]+)"', html):           # every day in the grid has its list entry
        assert f'<li id="{link}"' in html
    assert html.count('<table class="cal">') >= 1


def test_fr_hans_cell_number_is_nowhere(cfg):
    """He is reached by email at info@ now (2026-12-05): no page may show his cell number or offer texting him."""
    build.run(cfg)
    for page in (cfg.out / "site").rglob("*.html"):
        text = page.read_text(encoding="utf-8")
        digits = {d for d in (re.sub(r"\D", "", m) for m in re.findall(r"\+?1?[\s.(-]*\d{3}[\s.)-]*\d{3}[\s.-]*\d{4}", text))}
        assert not {hashlib.sha256(d[-10:].encode()).hexdigest() for d in digits} & CELL, page  # his number, kept hashed
        assert 'href="sms:' not in text, page


def test_about_shows_our_bishops_and_the_clergy_page_moves_there(cfg):
    """The bishops are on About under Fr. Hans (2026-12-05); the old Our Clergy address leads there."""
    build.run(cfg)
    about = page(cfg, "about/index.html")
    assert "Metropolitan SABA" in about and "Bishop NICHOLAS" in about
    assert 'href="/stpeter-beta/about/bishop-nicholas/"' in about                 # our own page (2026-12-15)
    assert "our-clergy" not in about
    assert not (cfg.out / "site" / "our-clergy").exists()
    assert f"Redirect 301 {cfg.root}/our-clergy/ {cfg.root}/about/" in (cfg.out / "site" / ".htaccess").read_text()


def test_who_we_are_is_the_about_page(cfg):
    """What We Are said what About says (2026-12-05): its address leads to About, and nothing links to it."""
    build.run(cfg)
    assert "what-we-are" not in page(cfg, "about/index.html")
    assert not (cfg.out / "site" / "what-we-are").exists()
    assert f"Redirect 301 {cfg.root}/what-we-are/ {cfg.root}/about/" in (cfg.out / "site" / ".htaccess").read_text()


def test_newsletters_and_pages_can_come_from_the_parish_content_repository(cfg, tmp_path):
    """Decision 0051: with parish_content set, stored pages and issues come from that folder, not data/content/."""
    import dataclasses
    parish = tmp_path / "stpeter-content"
    Store(tmp_path / "unused", parish).put("pages", {"slug": "from-the-repo", "title": "From the repository",
                                                     "status": "published", "html": "<p>Kept in git.</p>"})
    c = dataclasses.replace(cfg, parish=parish)
    build.run(c)
    assert "Kept in git." in page(c, "from-the-repo/index.html")
    assert not (cfg.data / "content" / "pages" / "from-the-repo.json").exists()


def test_an_empty_parish_content_folder_stops_the_build(cfg, tmp_path):
    """A content repository that is not cloned yet must not publish a site without its newsletters."""
    import dataclasses
    with pytest.raises(SystemExit, match="no newsletters"):
        build.run(dataclasses.replace(cfg, parish=tmp_path / "missing"))


def test_cloudflare_counts_only_the_live_site_and_only_with_a_token(cfg, tmp_path):
    """Decision 0053: the beacon is on every page of the indexed site once home.json has a site token; never on
    the beta (noindex), never with an empty or malformed token, and no cookie or other script comes with it."""
    build.run(cfg, NOW)
    plain = json.loads((CONTENT / "home.json").read_text(encoding="utf-8"))
    assert re.fullmatch(r"[0-9a-f]{32}", plain["site"]["analytics"]["cloudflare"])   # the live token is set
    assert "cloudflareinsights" not in page(cfg, "index.html")                # but the beta is never counted
    words = json.loads((CONTENT / "home.json").read_text(encoding="utf-8"))
    token = "0123456789abcdef0123456789abcdef"
    words["site"]["analytics"] = {"cloudflare": token}
    own = tmp_path / "own"
    shutil.copytree(CONTENT, own)
    (own / "home.json").write_text(json.dumps(words), encoding="utf-8")
    cfg.content = own
    build.run(cfg, NOW)
    assert "cloudflareinsights" not in page(cfg, "index.html")                # the beta is never counted
    cfg.url, cfg.noindex = "https://example.org", False
    build.run(cfg, NOW)
    for path in ("index.html", "calendar/index.html", "contact/index.html", "404.html"):
        html = page(cfg, path)
        assert html.count("static.cloudflareinsights.com/beacon.min.js") == 1
        assert f'data-cf-beacon=\'{{"token": "{token}"}}\'' in html
    words["site"]["analytics"] = {"cloudflare": '"><script>alert(1)</script>'}
    (own / "home.json").write_text(json.dumps(words), encoding="utf-8")
    build.run(cfg, NOW)
    assert "cloudflareinsights" not in page(cfg, "index.html") and "alert(1)" not in page(cfg, "index.html")


def test_the_favicon_is_the_studios_cross_white_on_the_sites_blue(cfg):
    """Fr. Hans, 2026-12-08: a cross, not the icon of St. Peter; the Church Studio's cross, on the website's blue. Every
    page names the SVG, a PNG for older browsers and the phones' icon; /favicon.ico is at the root."""
    build.run(cfg, NOW)
    for path in ("index.html", "calendar/index.html", "404.html"):
        html = page(cfg, path)
        assert "/assets/favicon.svg?v=" in html and 'type="image/svg+xml"' in html
        assert "/assets/favicon-48.png?v=" in html and 'rel="apple-touch-icon"' in html
        assert 'rel="icon" href="' + cfg.root + '/assets/mark.png' not in html          # the icon stays in the header only
    site = cfg.out / "site"
    for name in ("assets/favicon.svg", "assets/favicon-48.png", "assets/apple-touch-icon.png", "favicon.ico"):
        assert (site / name).is_file() and (site / name).stat().st_size < 64 * 1024, name
    svg = (site / "assets" / "favicon.svg").read_text()
    assert "#2a62bd" in svg and "#102a56" in svg and svg.count("<polygon") == 1 and "<script" not in svg
    points = re.findall(r'<polygon points="([^"]+)"', svg)[0].split()
    assert len(points) == 20 and points[0] == "22.375,14.125"                      # the Studio's cross, point for point


def test_the_live_stream_is_in_the_menu_on_every_page(cfg):
    """Fr. Hans's punch list E1: the live stream one click from anywhere, and lit in the menu on its own page."""
    build.run(cfg, NOW)
    for path in ("index.html", "calendar/index.html", "about/index.html"):
        nav = page(cfg, path).split('<nav class="menu"', 1)[1].split("</nav>", 1)[0]
        assert f'href="{cfg.root}/podcasts/live/"' in nav and ">Watch live</a>" in nav, path
    nav = page(cfg, "podcasts/live/index.html").split('<nav class="menu"', 1)[1].split("</nav>", 1)[0]
    assert f'href="{cfg.root}/podcasts/live/" aria-current="page">Watch live' in nav


def test_the_newsletter_search_reads_every_word_of_every_issue(cfg):
    """Fr. Hans's punch list F1: the search found only titles and the first lines; now the page fetches every issue's
    words (newsletter/search.json) when someone types."""
    import json
    build.run(cfg, NOW)
    listing = page(cfg, "newsletter/index.html")
    assert f'data-index="{cfg.root}/newsletter/search.json"' in listing and 'data-slug="' in listing
    words = json.loads((cfg.out / "site" / "newsletter" / "search.json").read_text(encoding="utf-8"))
    assert words and all(f'data-slug="{slug}"' in listing for slug in words)
    assert "All issues of St. Peter News" in listing
    assert '<h2 class="issues-head">All issues of St. Peter News <span class="count">' in listing   # smaller on a phone (2026-12-21)


def test_subscribing_to_the_newsletter_stays_on_the_page(cfg):
    """Decision 0063: an email box and the gold button in the Newsletter band, sending only the address and Mailchimp's
    trap field to the parish audience; without the script, the button to Mailchimp's own page. No Mailchimp script or
    style is on any page, and the footer keeps its link."""
    import json
    build.run(cfg, NOW)
    listing, home = page(cfg, "newsletter/index.html"), page(cfg, "index.html")
    su = json.loads((CONTENT / "home.json").read_text(encoding="utf-8"))["newsletter"]["signup"]
    assert su["action"].startswith("https://stpeterorthodoxchurch.us5.list-manage.com/subscribe/post?u=")
    assert f'data-action="{su["action"].replace("&", "&amp;")}"' in listing and 'name="EMAIL" type="email"' in listing
    assert f'name="{su["trap"]}" tabindex="-1"' in listing and su["trap"].startswith("b_")
    assert 'class="actions sub-link"' in listing and 'href="http://eepurl.com/hvjMLL"' in home   # without the script; the footer
    for html in (listing, home):
        assert "mc-validate" not in html and "chimpstatic" not in html and "<script src=\"https://" not in html
    assert 'class="subscribe"' not in home                                                      # the form is on one page
    # Jason, 2026-12-16: a heading over the box, and the button says just Subscribe (the fallback link too)
    assert '<h2 class="sub-head" id="subscribe">Subscribe to St. Peter News</h2>' in listing
    assert listing.index('class="sub-head"') < listing.index('class="subscribe"')
    assert '<button class="btn gold">Subscribe</button>' in listing and ">Subscribe</a>" in listing
    assert listing.count("Get it by email") == 1 and '>Get it by email</a>\n      </nav>' in listing   # only the footer's


def test_class_pages_show_their_notes_and_video_from_the_json_copy(cfg):
    """Decision 0054: the JSON copy beside the feed adds the class notes and the class video; only https is used."""
    result = build.run(cfg, NOW)
    assert not result["problems"]                     # the homilies have no JSON copy here: not a problem
    ep = page(cfg, "podcasts/st-peter-catechumen-classes/04-praying-with-attention/index.html")
    # Decision 0054 as changed 2026-12-11: everything is a button at the top; no boxes at the bottom
    actions = ep.split('<p class="actions">', 1)[1].split("</p>", 1)[0]
    assert ">Listen</button>" in actions and ">Play<" not in ep
    # Fr. Hans, 2026-12-12: no Watch button; the video's screen is always on the page, a poster that opens the player
    # there when pressed (decision 0057); without the script it is still the link
    embed = "https://www.youtube-nocookie.com/embed/AbCdEf12345?autoplay=1&amp;rel=0&amp;playsinline=1&amp;enablejsapi=1"
    assert "Watch" not in actions and "data-watch" not in actions
    assert '<div class="screen" id="screen">' in ep and "Open on YouTube" not in ep      # 2026-12-19: no link under it
    assert f'<a class="poster" href="https://www.youtube.com/watch?v=AbCdEf12345" data-watch="{embed}"' in ep
    assert "The class on video" in ep
    assert '>MP3<svg class="dl"' in actions and "Download audio" not in ep
    # Semantron 0055: the MP3 and the files ask to be saved (?download=1); Listen plays the plain address
    assert actions.count("?download=1") + actions.count("&amp;download=1") == 3
    assert "Class-4-notes.pdf?download=1" in actions and '>Class 4 notes<svg class="dl"' in actions and 'title="PDF · 240 KB"' in actions
    assert '>A short prayer rule<svg class="dl"' in actions and 'title="Word · 1.3 MB"' in actions
    order = [actions.index(w) for w in ("Listen", ">MP3<", "Class 4 notes", "A short prayer rule")]
    assert order == sorted(order)
    assert "javascript:" not in ep and "Not a file" not in ep
    assert ep.count("AbCdEf12345") == 2 and "This class" not in ep      # the poster's link and player
    assert 'class="extras"' not in ep and "<h2 class=\"kicker\">Downloads</h2>" not in ep
    # the playlist, once, as a button under the follow row (this show's follow row doesn't have it)
    assert ep.count("PLclassesOnly") == 1 and "Watch on YouTube: all classes" in ep
    # nothing of YouTube's loaded on the page until the video is pressed: no player, picture or script from YouTube
    assert ep.count("youtube-nocookie") == 1 and "<iframe" not in ep and "ytimg" not in ep and "ZZZZZZZZZZZ" not in ep
    # the show page: the playlist, once, and never a javascript: address
    show = page(cfg, "podcasts/st-peter-catechumen-classes/index.html")
    assert show.count("PLclassesOnly") == 1 and "Watch on YouTube: all classes" in show and "javascript:" not in show
    # the homilies have no JSON copy: their pages are as before
    homily = page(cfg, "podcasts/homilies-of-father-hans/index.html")
    assert "Watch on YouTube: all" not in homily


def test_a_playlist_already_in_follow_links_is_not_repeated(cfg, tmp_path):
    content = tmp_path / "content"
    shutil.copytree(CONTENT, content)
    home = json.loads((content / "home.json").read_text(encoding="utf-8"))
    home.setdefault("shows", {})["st-peter-catechumen-classes"] = {
        "listen": [{"label": "YouTube", "url": "https://www.youtube.com/playlist?list=PLclassesOnly"}], "more": []}
    (content / "home.json").write_text(json.dumps(home), encoding="utf-8")
    cfg.content = content
    build.run(cfg, NOW)
    show = page(cfg, "podcasts/st-peter-catechumen-classes/index.html")
    assert show.count("PLclassesOnly") == 1 and "Watch on YouTube: all classes" not in show
    ep = page(cfg, "podcasts/st-peter-catechumen-classes/04-praying-with-attention/index.html")
    assert ep.count("PLclassesOnly") == 1 and "Watch on YouTube: all classes" not in ep   # the YouTube pill has it


def test_the_json_copy_is_matched_by_id_and_bad_data_is_skipped():
    show = podcasts.parse((FX / "catechumen.xml").read_bytes())
    assert podcasts.add_extras(show, None) == 0 and podcasts.add_extras(show, {"items": "nonsense"}) == 0
    assert podcasts.add_extras(show, {"items": [{"id": "c4", "_semantron": {"video": "http://insecure.example/v"}}]}) == 0
    ep = show.episodes[0]
    assert ep.guid == "c4" and ep.video == "" and ep.files == []
    assert podcasts.size(245760) == "240 KB" and podcasts.size(0) == ""


def test_only_a_youtube_video_plays_in_the_page():
    """Decision 0057: the player is YouTube's own (youtube-nocookie); any other video stays a plain link."""
    from datetime import datetime
    from sitebuild.podcasts import Episode
    def embed(video):
        return Episode("t", "s", "l", datetime(2026, 12, 11), "a", 0, "", "", "", "", "", "", video=video).embed
    for video in ("https://www.youtube.com/watch?v=AbCdEf12345", "https://youtu.be/AbCdEf12345?t=30",
                  "https://www.youtube.com/live/AbCdEf12345", "https://www.youtube.com/watch?list=PLx&v=AbCdEf12345"):
        assert embed(video).startswith("https://www.youtube-nocookie.com/embed/AbCdEf12345?"), video
    for video in ("", "https://vimeo.com/123456", "https://example.com/?https://youtu.be/AbCdEf12345",
                  "http://www.youtube.com/watch?v=AbCdEf12345", "https://www.youtube.com/watch?v=Ab\"onload=x"):
        assert embed(video) == "", video


def test_a_withdrawn_page_or_issue_leaves_the_site_and_its_address_answers_gone(cfg):
    """Decision 0058: publishing never deletes, so a page taken down would stay on the web host. Marked "withdrawn",
    it isn't built, and .htaccess answers 410 Gone at its address (the 404 page is shown)."""
    content = cfg.data / "content"
    story = json.loads((content / "pages" / "our-story.json").read_text(encoding="utf-8"))
    (content / "pages" / "our-story.json").write_text(json.dumps({**story, "status": "withdrawn"}), encoding="utf-8")
    issue = content / "newsletters" / "st-peter-news-november-24-2026.json"
    (issue).write_text(json.dumps({**json.loads(issue.read_text(encoding="utf-8")), "status": "withdrawn"}),
                       encoding="utf-8")
    build.run(cfg, now=NOW)
    htaccess = (cfg.site / ".htaccess").read_text()
    assert f"Redirect gone {cfg.root}/our-story/\n" in htaccess
    assert f"Redirect gone {cfg.root}/st-peter-news-november-24-2026/\n" in htaccess
    assert f"ErrorDocument 410 {cfg.root}/404.html" in htaccess
    assert not (cfg.site / "our-story").exists() and not (cfg.site / "st-peter-news-november-24-2026").exists()
    assert (cfg.site / "st-peter-news-november-17-2026" / "index.html").is_file()      # the others as before


def test_a_bad_slug_is_left_off_and_reported_not_written(cfg):
    """A slug written by hand in stpeter-content with a space, a capital or ../ would break .htaccess for the whole
    site, or write outside it: the build leaves the item off and says why (review item 5, 2026-12-12)."""
    content = cfg.data / "content"
    old = {"title": "Old News", "date": "2020-01-05", "status": "published", "html": "<p>x</p>"}
    (content / "newsletters" / "bad-space.json").write_text(json.dumps({**old, "slug": "old news"}), encoding="utf-8")
    (content / "pages" / "escape.json").write_text(json.dumps({"slug": "../escape", "title": "Escape",
                                                               "status": "published", "html": "<p>x</p>"}),
                                                   encoding="utf-8")
    (content / "pages" / "caps.json").write_text(json.dumps({"slug": "Caps", "title": "Caps",
                                                             "status": "published", "html": "<p>x</p>"}),
                                                 encoding="utf-8")
    result = build.run(cfg, now=NOW)
    htaccess = (cfg.site / ".htaccess").read_text()
    assert "old news" not in htaccess and not (cfg.out / "escape").exists() and not (cfg.site / "Caps").exists()
    said = " ".join(result["problems"])
    assert "Old News" in said and "Escape" in said and "Caps" in said
    assert (cfg.site / "our-story" / "index.html").is_file()       # good items are built as before


def test_a_live_service_starts_in_the_page_muted(cfg, tmp_path):
    """While a service is live, its player is on the Live page at once and starts muted (browsers allow a video to
    start by itself only without sound); the reader turns the sound on with one tap."""
    import dataclasses
    status = json.loads((FX / "status.json").read_text(encoding="utf-8"))
    status["state"], status["hero"]["kind"] = "live", "live"
    (tmp_path / "live.json").write_text(json.dumps(status), encoding="utf-8")
    c = dataclasses.replace(cfg, live_status=(tmp_path / "live.json").as_uri())
    build.run(c, now=NOW)
    watch = page(c, "podcasts/live/index.html")
    assert 'embed/rCo9wdirGVs?autoplay=1&amp;rel=0&amp;playsinline=1&amp;mute=1" data-featured' in watch
    under = watch.split('id="stage"', 1)[1].split('class="coming"', 1)[0]              # between the player and "Coming up"
    assert "Open on YouTube" not in under and 'class="meta"' not in under             # nothing under the player (2026-12-12)


def test_the_about_page_names_our_hierarchs_patriarch_first_with_their_photos(cfg):
    """Patriarch, Metropolitan, Bishop, in that order, each with Fr. Hans's photo (2026-12-12)."""
    build.run(cfg, now=NOW)
    about = page(cfg, "about/index.html")
    hierarchs = about.split('class="hierarchs"', 1)[1].split("</ul>", 1)[0]    # the cards only: Fr. Hans's story
    order = [hierarchs.index(n) for n in ("Patriarch JOHN X", "Metropolitan SABA", "Bishop NICHOLAS")]  # names him too
    assert order == sorted(order) and "Patriarch of Antioch and All the East" in hierarchs
    assert 'href="/stpeter-beta/about/patriarch-john/"' in hierarchs              # our own page (2026-12-15)
    assert hierarchs.count("<img") == 3 and 'alt="Patriarch John X lighting a candle"' in hierarchs
    for name in ("patriarch-john", "metropolitan-saba", "bishop-nicholas"):
        assert f"/assets/{name}.jpg" in hierarchs and (cfg.site / "assets" / f"{name}.jpg").is_file()


def test_the_calendar_covers_two_months_back_and_a_year_ahead_whole():
    """Fr. Hans, 2026-12-12: the full current month and three months ahead."""
    from datetime import date
    assert schedule.reach(date(2026, 12, 12), 3) == (date(2027, 4, 1) - date(2026, 12, 12)).days   # to Mar 31
    assert schedule.reach(date(2026, 1, 31), 3) == (date(2026, 5, 1) - date(2026, 1, 31)).days     # to Apr 30
    assert schedule.reach(date(2026, 12, 1), 0) == 31                                             # this month only
    from sitebuild.pages import month_grids
    grids = month_grids([], date(2026, 12, 12), schedule.reach(date(2026, 12, 12), 3))
    assert [n for n, _ in grids] == ["December 2026", "January 2027", "February 2027", "March 2027"]
    back = month_grids([], date(2026, 1, 12), schedule.reach(date(2026, 1, 12), 12), 2)      # across a new year
    assert [n for n, _ in back][:3] == ["November 2025", "December 2025", "January 2026"]
    assert [n for n, _ in back][-1] == "January 2027" and len(back) == 15
    assert all(c["past"] for _, weeks in back[:2] for w in weeks for c in w)
    assert not any(c["beyond"] for _, weeks in grids for w in weeks for c in w if c["in_month"])   # all of it is read


def test_the_calendar_page_turns_a_month_at_a_time(cfg):
    """Both views hold the same months in the same order, two back and two years ahead (Fr. Hans, 2026-12-15); the
    page's script shows one, with arrows, opening on this month."""
    build.run(cfg, now=NOW)
    html = page(cfg, "calendar/index.html")
    listed = html[html.index('data-panel="list"'):html.index('data-panel="month"')]
    month = html[html.index('data-panel="month"'):]
    names = re.findall(r'<div class="mo" data-mo="(\d+)" data-name="([^"]+)">', listed)
    from datetime import date as _d
    expected = [f"{_d(2026 + (9 + i) // 12, (9 + i) % 12 + 1, 1):%B %Y}" for i in range(27)]   # Oct 2026 … Dec 2028
    assert [n for _, n in names] == expected
    assert re.findall(r'<div class="mo" data-mo="(\d+)">', month) == [i for i, _ in names]
    assert '<nav class="month-nav" aria-label="Months" data-now="2" hidden>' in html          # opens on December
    assert '<h2 class="month-now" aria-live="polite">December 2026</h2>' in html
    assert 'aria-label="Previous month"' in html and 'aria-label="Next month"' in html


def test_the_calendar_shows_the_whole_month_including_what_has_passed(cfg):
    """Fr. Hans, 2026-12-12: all of this month's events, the earlier ones too (shown quieter); "This week" on the home
    page still starts today."""
    build.run(cfg, now=datetime(2026, 12, 12, 17, 0, tzinfo=timezone.utc))          # Sat Dec 12, noon in Fort Myers
    html = page(cfg, "calendar/index.html")
    listed = html[html.index('data-panel="list"'):html.index('data-panel="month"')]
    assert '<li id="d-2026-12-06" class=" past sunday">' in listed                  # St. Nicholas, a week ago
    assert '<li id="d-2026-12-12" class="today">' in listed
    month = html[html.index('data-panel="month"'):]
    assert re.search(r'<td class=" past sunday has">\s*<a class="cell" href="#d-2026-12-06"', month)
    home = page(cfg, "index.html")
    week = home[home.index('id="week"'):]
    assert 'id="d-2026-12-06"' not in week and 'id="d-2026-12-12"' in week


def test_an_issue_from_the_studio_looks_like_the_email(cfg):
    """Decision 0060 (Paul Batt, 2026-12-15): an issue that carries the Church Studio's email drawing
    (parts.email_html) is shown as the email looks, cleaned but keeping its colours and layout."""
    content = cfg.data / "content"
    drawing = (Path(__file__).parent / "fixtures" / "email-issue.html").read_text(encoding="utf-8")
    bad = ('<script>alert(1)</script><iframe src="https://x.test"></iframe>'
           '<p style="color:red;position:fixed;background:url(https://x.test/t.png)" onclick="steal()">bad</p>'
           '<a href="javascript:steal()">x</a>')
    issue = content / "newsletters" / "st-peter-news-november-24-2026.json"
    old = json.loads(issue.read_text(encoding="utf-8"))
    issue.write_text(json.dumps({**old, "parts": {**old.get("parts", {}), "feast_heading": "Old heading",
                                                  "email_html": drawing.replace("</table>", bad + "</table>", 1)}}),
                     encoding="utf-8")
    build.run(cfg, now=NOW)
    page = (cfg.site / "st-peter-news-november-24-2026" / "index.html").read_text()
    body = page[page.index('<div class="as-email">'):]
    assert '<div class="email-issue">' in body and 'class="em-wrap"' in body and 'class="prose"' not in body[:200]
    assert "St. Herman of Alaska" in body and "Choir practice" in body and "St. Peter News" in body
    assert "background:#fbf7ef" in body.replace(" ", "") and "border:1px solid #b08a3e" in body     # the email's look
    assert f'src="{cfg.root}/media/design/cross-gold.png"' in body                                 # the site's media
    for gone in ("<script", "alert(1)", "<iframe", "onclick", "position", "url(", "javascript:", "Old heading"):
        assert gone not in body, gone
    css = (cfg.site / "static" / "site.css").read_text() if (cfg.site / "static" / "site.css").exists() else ""
    assert not css or ".email-issue .em-wrap" in css
    # an issue without the drawing reads as before
    other = (cfg.site / "st-peter-news-november-17-2026" / "index.html").read_text()
    assert '<div class="prose">' in other and "email-issue" not in other


def test_an_issue_has_a_printable_page_with_a_print_button_and_printer_tips(cfg):
    """Decision 0066 (church-studio 0020): an issue the Studio sent with its printable format gets a print page,
    linked from the issue's page; on paper only the newsletter prints, on Letter pages. Without it, nothing changes."""
    content = cfg.data / "content"
    issue = content / "newsletters" / "st-peter-news-november-24-2026.json"
    old = json.loads(issue.read_text(encoding="utf-8"))
    drawing = ('<table class="wrap" width="640"><tr><td class="pad"><p class="lbl" style="color:#3a3a3a">Living the week</p>'
               '<h2 style="color:#000000">Each day\'s feast</h2><img src="/__media__/design/cross-gold.png" alt="">'
               '<script>alert(1)</script></td></tr></table>')
    issue.write_text(json.dumps({**old, "parts": {**old.get("parts", {}), "print_html": drawing}}), encoding="utf-8")
    build.run(cfg, now=NOW)
    page = (cfg.site / "st-peter-news-november-24-2026" / "print" / "index.html").read_text()
    sheet = page[page.index('<div class="print-issue">'):]
    assert 'class="em-wrap"' in sheet and 'class="em-lbl"' in sheet and "Each day&#39;s feast" in sheet.replace("'", "&#39;")
    assert f'src="{cfg.root}/media/design/cross-gold.png"' in sheet and "<script" not in sheet and "alert(1)" not in sheet
    assert '<meta name="robots" content="noindex, nofollow">' in page                  # the issue's page is the one to find
    assert '<button class="btn" type="button" data-print hidden>Print this newsletter</button>' in page
    for tip in ("Letter, portrait", "Black and white", "Headers and footers:</strong> off", "flip on the long edge", "Ctrl+P"):
        assert tip in page, tip
    assert f'href="{cfg.root}/st-peter-news-november-24-2026/"' in page                  # back to the newsletter
    issue_page = (cfg.site / "st-peter-news-november-24-2026" / "index.html").read_text()
    assert f'<a href="{cfg.root}/st-peter-news-november-24-2026/print/">See the printable format</a>' in issue_page
    css = (Path(__file__).resolve().parents[1] / "app" / "sitebuild" / "static" / "site.css").read_text()
    assert "@page newsletter { size: letter portrait; margin: 0.5in; }" in css and ".print-page { page: newsletter; }" in css
    js = (Path(__file__).resolve().parents[1] / "app" / "sitebuild" / "static" / "site.js").read_text()
    assert 'button.addEventListener("click", () => window.print())' in js
    # an issue without a printable format has neither the page nor the link
    assert not (cfg.site / "st-peter-news-november-17-2026" / "print").exists()
    assert "printable format" not in (cfg.site / "st-peter-news-november-17-2026" / "index.html").read_text()


def test_the_email_cleaner_keeps_the_banners_gradient_but_never_a_picture():
    """Decision 0065: the Studio's blue banners are a gradient (church-studio 0019); a gradient loads nothing, url() still goes."""
    from sitebuild import sanitize
    ok = sanitize.email('<table><tr><td style="background-color:#102a56;background-image:linear-gradient(135deg,#0a1a38,#102a56 55%,#173d78)">x</td></tr></table>')
    assert "linear-gradient(135deg" in ok and "#102a56" in ok
    bad = sanitize.email('<table><tr><td style="background-image:url(https://x.test/t.png)">x</td></tr></table>')
    assert "url(" not in bad


def test_the_email_cleaner_renames_classes_and_keeps_safe_styles():
    out = sanitize.email('<table class="wrap Pad"><tr><td class="x&quot;y" style="padding:4px;color:#8c1d1d;'
                         'position:absolute" onmouseover="x()">a</td></tr></table><img src="/__media__/a.jpg">',
                         lambda u: "/root" + u if u.startswith("/") else u)
    assert 'class="em-wrap em-pad"' in out and 'class="em-xy"' in out
    assert "padding:4px" in out and "color:#8c1d1d" in out and "position" not in out and "onmouseover" not in out
    assert 'src="/root/__media__/a.jpg"' in out or 'src="/__media__/a.jpg"' in out


def _bar(html: str) -> str:
    return html.split('<nav class="bar"', 1)[1].split("</nav>", 1)[0]


def test_on_a_phone_the_main_places_are_at_the_bottom_of_every_page(cfg):
    """Asked 2026-12-15: a parishioner could not find Listen & Watch behind the Menu at the top. On a phone the bar at
    the bottom of every page names the main places, marks the one you're on, and its Menu opens the same list (or,
    without JavaScript, goes to the list of pages in the footer)."""
    build.run(cfg, NOW)
    r = cfg.root
    for path in ("index.html", "calendar/index.html", "about/index.html", "podcasts/index.html", "podcasts/live/index.html"):
        html = page(cfg, path)
        bar = _bar(html)
        for href, label in ((f"{r}/", "Home"), (f"{r}/calendar/", "Calendar"), (f"{r}/podcasts/", "Listen &amp; Watch"),
                            (f"{r}/podcasts/live/", "Watch live")):
            assert f'href="{href}"' in bar and f"</svg>{label}</a>" in bar, (path, label)
        assert 'class="bar-menu" href="#pages" aria-controls="menu"' in bar and 'id="pages"' in html, path
        assert "<svg" in html.split('class="menu-btn"', 1)[1].split("</button>", 1)[0]          # the Menu button shows ☰
    assert f'href="{r}/podcasts/" aria-current="page">' in _bar(page(cfg, "podcasts/index.html"))
    assert f'href="{r}/" aria-current="page">' in _bar(page(cfg, "index.html"))
    assert "aria-current" not in _bar(page(cfg, "about/index.html"))                      # About lives in the Menu


def test_the_home_page_doesnt_repeat_the_bottom_bar(cfg):
    """2026-12-16 (Jason): the big buttons under the welcome went to the same places as the bar at the bottom of a
    phone's screen, so they're gone; the welcome keeps its two buttons."""
    build.run(cfg, NOW)
    hero = page(cfg, "index.html").split('class="hero"', 1)[1].split("</section>", 1)[0]
    assert 'class="go"' not in hero and "Plan your visit" in hero
    assert not re.search(r"\.go\b", (Path(__file__).resolve().parents[1] / "app/sitebuild/static/site.css").read_text(encoding="utf-8"))


def test_while_live_the_bar_says_live_now(cfg, tmp_path):
    import dataclasses
    status = json.loads((FX / "status.json").read_text(encoding="utf-8"))
    status["state"], status["hero"]["kind"] = "live", "live"
    (tmp_path / "live.json").write_text(json.dumps(status), encoding="utf-8")
    c = dataclasses.replace(cfg, live_status=(tmp_path / "live.json").as_uri())
    build.run(c, now=NOW)
    bar = _bar(page(c, "calendar/index.html"))
    assert f'class="bar-live" href="{c.root}/podcasts/live/">' in bar and "</svg>Live now</a>" in bar


def test_the_home_page_has_no_coming_up_line_and_no_homilies_band(cfg):
    """Asked 2026-12-15: the "Coming up" line under the welcome and the "latest homilies" band left the home page.
    Listen & Watch is in the menu, the bar on a phone and the home page's buttons."""
    build.run(cfg, NOW)
    home = page(cfg, "index.html")
    assert "Coming up" not in home and 'class="next"' not in home
    assert 'class="listen"' not in home and 'id="listen"' not in home
    assert f'href="{cfg.root}/podcasts/"' in home                                      # still a way to listen


def test_the_band_carries_no_buttons_on_the_menu_pages(cfg):
    """Asked 2026-12-15: the band that opens each page is short and the same height on all of them, so a page's buttons
    sit just under it (the Calendar's: Add to your calendar, Copy the calendar address)."""
    build.run(cfg, NOW)
    for path in ("what-to-expect/", "calendar/", "podcasts/", "podcasts/live/", "newsletter/", "about/", "contact/", "give/"):
        band = page(cfg, path + "index.html").split('<section class="band">', 1)[1].split("</section>", 1)[0]
        assert 'class="btn' not in band, path
    tools = page(cfg, "calendar/index.html").split('class="cal-tools"', 1)[1].split('data-panel="list"', 1)[0]
    assert 'class="views"' in tools


def test_an_old_months_ahead_in_the_settings_doesnt_shorten_the_calendar(tmp_path):
    """The production settings (a GitHub secret) may still say months_ahead = 3; the reach is set in the code."""
    from sitebuild import config
    toml = tmp_path / "site.toml"
    toml.write_text('[calendar]\nics = "https://example.org/basic.ics"\nmonths_ahead = 3\n', encoding="utf-8")
    cfg = config.load(toml)
    assert (cfg.calendar_months, cfg.calendar_months_back) == (24, 2)


def test_the_live_page_lists_only_what_will_be_streamed_and_more_past_services(cfg, tmp_path):
    """Decision 0061 (Semantron 0058): with `streams`, only the calendar's services that will be streamed, under
    "Upcoming live streams", and a stream the calendar lacks under Semantron's name; `recent` as pictures from
    Semantron's host. Without them, the page is as before."""
    import dataclasses
    build.run(cfg, now=NOW)
    before = page(cfg, "podcasts/live/index.html")
    assert "<h2>Coming up</h2>" in before and "Upcoming live streams" not in before and "St Paisios" in before
    status = json.loads((FX / "status.json").read_text(encoding="utf-8"))
    status["streams"] = [{"start": "2026-12-04T14:05:00+00:00", "name": "Divine Liturgy"},     # St. Barbara, 9:00
                         {"start": "2026-12-05T22:30:00+00:00", "name": "Great Vespers"},      # Sat 5:30 pm
                         {"start": "2026-12-06T14:30:00+00:00", "name": "Divine Liturgy"},     # Sun 9:30 am
                         {"start": "2026-12-08T23:00:00+00:00", "name": "Akathist"}]           # not in the calendar
    status["recent"] = [{"video_id": f"Past{i:07d}", "name": "Divine Liturgy", "title": "x",
                         "start": f"2026-11-{29 - i:02d}T14:30:00+00:00",
                         "thumb": f"live/thumbs/Past{i:07d}.jpg" if i else ""} for i in range(10)]
    status["recent"].append({"video_id": "Evil0000000", "name": "Bad", "start": "", "thumb": "../../etc/x.jpg"})
    (tmp_path / "live").mkdir()
    (tmp_path / "live" / "status.json").write_text(json.dumps(status), encoding="utf-8")
    c = dataclasses.replace(cfg, live_status=(tmp_path / "live" / "status.json").as_uri())
    build.run(c, now=NOW)
    watch = page(c, "podcasts/live/index.html")
    coming = watch.split('class="coming"', 1)[1].split('class="past-streams"', 1)[0]
    assert "Upcoming live streams" in coming and "<h2>Coming up</h2>" not in coming
    assert "DIVINE LITURGY St. Barbara" in coming or "Divine Liturgy St. Barbara" in coming
    assert "Great Vespers" in coming and "Akathist" in coming and "6:00 pm" in coming
    assert "St Paisios" not in coming and "Orthros" not in coming and "Early Morning" not in coming.title()
    assert coming.index("Vespers") < coming.index("Akathist")
    past = watch.split('class="past-streams"', 1)[1]
    assert past.count("<li>") == 11 and "data-more-replays hidden" in past
    assert (tmp_path / "live" / "thumbs" / "Past0000001.jpg").as_uri() in past and "Past0000000.jpg" not in past
    assert "etc/x.jpg" not in past and "i.ytimg.com" not in watch                      # nothing from YouTube until play
    assert '<span class="wd">Saturday, </span>November 28, 2026' in past            # in Fort Myers time
    status["streams"] = []
    (tmp_path / "live" / "status.json").write_text(json.dumps(status), encoding="utf-8")
    build.run(c, now=NOW)
    assert "No live streams are planned this week." in page(c, "podcasts/live/index.html")


def test_each_bishop_has_a_page_of_our_own(cfg):
    """Fr. Hans, 2026-12-15: a page for each of our bishops on our website, so no one is led away from it."""
    build.run(cfg, now=NOW)
    for slug, name, other in (("patriarch-john", "Patriarch JOHN X", "Metropolitan Saba"),
                              ("metropolitan-saba", "Metropolitan SABA", "Bishop Nicholas"),
                              ("bishop-nicholas", "Bishop NICHOLAS", "Patriarch John X")):
        html = page(cfg, f"about/{slug}/index.html")
        main = html.split("<main", 1)[1].split("</main>", 1)[0]
        assert f"<h1>His " in main and name in main and 'class="glance"' in main and 'class="milestones"' in main
        assert f'href="/stpeter-beta/about/{slug}/"' not in main                     # the others, not himself
        assert f"About {other}" in main and 'href="/stpeter-beta/about/"' in main
        assert not re.findall(r'href="https?://', main), "nothing on the page leads off the website"
        assert 'aria-current="page"' in html.split('href="/stpeter-beta/about/"', 1)[1][:30]   # About lit in the menu
    assert 'class="books"' in page(cfg, "about/patriarch-john/index.html")
    assert 'class="books"' not in page(cfg, "about/bishop-nicholas/index.html")

def test_one_stream_covers_the_next_service_it_names():
    """A Sunday stream "Orthros and Divine Liturgy" from 8:15 also covers the 9:30 Liturgy, not the 12:15 class
    (decision 0061; the real status.json of 2026-12-15)."""
    from datetime import date
    from zoneinfo import ZoneInfo
    from sitebuild.schedule import Day, Service
    tz = ZoneInfo("America/New_York")
    at = lambda h, m: datetime(2026, 12, 20, h, m, tzinfo=tz)  # noqa: E731
    week = [Day(date(2026, 12, 20), feasts=["St. Ignatius of Antioch"],
                services=[Service("8:15 am", "Orthros (Matins)", start=at(8, 15)),
                          Service("9:30 am", "Divine Liturgy", start=at(9, 30)),
                          Service("12:15 pm", "Catechism Class", start=at(12, 15))]),
            Day(date(2026, 12, 19), services=[Service("10:00 am", "Parish Council Meeting", start=datetime(2026, 12, 19, 10, tzinfo=tz))])]
    streams = [(datetime(2026, 12, 20, 13, 15, tzinfo=timezone.utc), "Sunday before Nativity Orthros and Divine Liturgy")]
    days = live.streamed(week, streams, tz, today=date(2026, 12, 15))
    assert [(d.date.day, [s.title for s in d.services], d.feasts) for d in days] == \
        [(20, ["Orthros (Matins)", "Divine Liturgy"], ["St. Ignatius of Antioch"])]


def test_the_calendar_marks_what_will_be_streamed(cfg, tmp_path):
    """2026-12-15: a service Semantron will stream carries the lamp and "Live stream" in the Calendar's list and
    on the home page's week, and the lamp in the month view; nothing else does, and the Live page's own list
    (where every one is streamed) doesn't repeat it."""
    import dataclasses
    status = json.loads((FX / "status.json").read_text(encoding="utf-8"))
    status["streams"] = [{"start": "2026-12-04T14:05:00+00:00", "name": "Divine Liturgy"},          # St. Barbara
                         {"start": "2026-12-06T13:15:00+00:00", "name": "Orthros and Divine Liturgy"}]
    (tmp_path / "s.json").write_text(json.dumps(status), encoding="utf-8")
    c = dataclasses.replace(cfg, live_status=(tmp_path / "s.json").as_uri())
    build.run(c, now=NOW)
    cal = page(c, "calendar/index.html")
    listed = cal[cal.index('data-panel="list"'):cal.index('data-panel="month"')]
    assert listed.count('class="streamed"') == 3                    # St. Barbara; Sunday's Orthros and Liturgy
    day = listed.split('id="d-2026-12-04"', 1)[1].split("</li>", 1)[0]
    assert re.search(r"St\. Barbara[^<]*<span class=\"streamed\" title=\"Live stream\"><span class=\"air\"[^>]*></span>"
                     r"<span class=\"vh\">Live stream</span>", day, re.I)          # the lamp alone (2026-12-18)
    assert "Brotherhood" in day and day.count('class="streamed"') == 1
    month = cal[cal.index('data-panel="month"'):]
    assert month.count('<span class="air" title="Live stream">') == 3 and "(live stream)" in month
    assert 'class="streamed"' in page(c, "index.html")
    watch = page(c, "podcasts/live/index.html")
    assert "Upcoming live streams" in watch and 'class="streamed"' not in watch
    build.run(cfg, now=NOW)                                         # Semantron says nothing: nothing is marked
    assert 'class="streamed"' not in page(cfg, "calendar/index.html")

CONTACT_WORKER = Path(__file__).resolve().parents[1] / "tools" / "cloudflare-contact"


def _jsonc(path: Path) -> dict:
    return json.loads("\n".join(line for line in path.read_text(encoding="utf-8").splitlines()
                                 if not line.lstrip().startswith("//")))


def test_the_contact_worker_accepts_exactly_the_pages_topics_and_holds_nothing_private():
    config = _jsonc(CONTACT_WORKER / "wrangler.jsonc")
    words = json.loads((CONTENT / "home.json").read_text(encoding="utf-8"))
    assert json.loads(config["vars"]["TOPICS"]) == words["contact"]["form"]["topics"]
    assert config["workers_dev"] is False and "TO_ADDRESS" not in config["vars"] and "TURNSTILE_SECRET" not in config["vars"]
    assert config["send_email"] == [{"name": "EMAIL", "allowed_sender_addresses": [config["vars"]["FROM_ADDRESS"]]}]
    for path in CONTACT_WORKER.iterdir():                    # the recipient's inbox stays out of this public repository
        assert "gmail.com" not in path.read_text(encoding="utf-8"), path.name


@pytest.mark.skipif(shutil.which("node") is None, reason="Node is not installed")
def test_the_contact_worker_refuses_every_kind_of_misuse():
    import subprocess
    run = subprocess.run(["node", "--test", str(CONTACT_WORKER / "worker.test.mjs")], capture_output=True, text=True)
    assert run.returncode == 0, run.stdout[-3000:] + run.stderr[-2000:]


@pytest.mark.skipif(shutil.which("node") is None, reason="Node is not installed")
def test_the_clock_starts_a_run_only_when_the_calendar_changed_and_four_times_a_day():
    import subprocess
    tests = Path(__file__).resolve().parents[1] / "tools" / "cloudflare-rebuild" / "worker.test.mjs"
    run = subprocess.run(["node", "--test", str(tests)], capture_output=True, text=True)
    assert run.returncode == 0, run.stdout[-3000:] + run.stderr[-2000:]


PRAYERS_WORKER = Path(__file__).resolve().parents[1] / "tools" / "cloudflare-prayers"


def _with_prayers_key(cfg, tmp_path, key="0x4AAAAAAATestPrayersKey"):
    """home.json as it is, with the prayers form's Turnstile key set (it stays empty until the Worker is in place)."""
    words = json.loads((CONTENT / "home.json").read_text(encoding="utf-8"))
    words["prayers"]["form"]["turnstile"] = key
    folder = tmp_path / "with-prayers"
    folder.mkdir()
    (folder / "home.json").write_text(json.dumps(words), encoding="utf-8")
    for other in CONTENT.iterdir():
        if other.name != "home.json" and not (folder / other.name).exists():
            (folder / other.name).symlink_to(other)
    cfg.content = folder
    return words


def test_the_prayers_page_waits_for_its_worker_and_turnstile_key(cfg, tmp_path):
    """0067: no page, home line, footer link or Contact button until the form's endpoint and Turnstile key are both set."""
    _with_prayers_key(cfg, tmp_path, key="")
    build.run(cfg, NOW)
    assert not (cfg.site / "prayers").exists()
    home, contact = page(cfg, "index.html"), page(cfg, "contact/index.html")
    assert "/prayers/" not in home and "/prayers/" not in contact
    assert "<option>A prayer request</option>" in contact                  # still a topic on Contact until then
    assert "pray-card" not in contact


def test_the_prayers_page_asks_living_or_reposed_and_orthodox_or_not_and_posts_to_its_worker(cfg, tmp_path):
    words = _with_prayers_key(cfg, tmp_path)
    build.run(cfg, NOW)
    pray, home, contact = page(cfg, "prayers/index.html"), page(cfg, "index.html"), page(cfg, "contact/index.html")
    f = words["prayers"]["form"]
    # easy to find without crowding the header (2026-12-19): a line on the home page, the footer, and a button on
    # Contact, whose form no longer offers "A prayer request" (0067 points 1 and 9)
    header = home.split('<nav class="menu"')[1].split("</nav>")[0]
    assert "/prayers/" not in header
    assert 'class="sec pray-line"' in home and home.count('href="/stpeter-beta/prayers/"') >= 2   # the card and the footer
    assert 'class="fact pray-box"' in home and "<h2>May we pray for someone you love?</h2>" in home   # a card of its own
    band, rest = contact.split('class="band"')[1].split("</section>", 1)
    assert "To ask for prayers" in band and 'class="btn' not in band       # buttons never in the band (2026-12-15)
    # a card of its own, with a heading, above the ways to reach us, beside the form (Paul, 2026-12-19)
    card = rest.split('class="fact pray-card"')[1].split("</section>")[0]
    assert "<h2>Prayers at the Divine Liturgy</h2>" in card and 'class="btn" href="/stpeter-beta/prayers/"' in card
    assert rest.index("pray-card") < rest.index('class="reach"') < rest.index('class="compose')
    assert "<option>A prayer request</option>" not in contact and "<option>A question</option>" in contact
    # Fr. Hans's words, as he gave them (points 3 and 5)
    text = pray.replace("&#39;", "'")
    assert all(para in text for para in words["prayers"]["words"])
    assert " ".join(words["prayers"]["words"]) == (
        "Prayer for those we love is important, and prayers in the Church are particularly strong. The names you submit "
        "will be read at the next four Divine Liturgies on Sunday. If you would like them to be read longer, please send "
        "us another request after the fourth Sunday. Please indicate if the person for whom you are requesting prayers is "
        "living or reposed, and Orthodox or non-Orthodox. We pray for everyone; only the order in which we pray "
        "differs.")   # Fr. Hans's words; "living or reposed, and" added by 0069 point 4
    assert 'class="pray-open"' in pray
    assert f["thanks"] in pray.replace("&#39;", "'")
    assert "only the order in which we pray differs" in pray and "for the three weeks that follow" in pray
    # the form: names with Orthodox / non-Orthodox and no default, the requester, an optional email, the checks
    assert 'data-endpoint="https://prayers.stpeterorthodoxchurch.com/send"' in pray
    assert 'data-sitekey="0x4AAAAAAATestPrayersKey"' in pray and 'data-action="prayers"' in pray
    assert "challenges.cloudflare.com/turnstile" in pray and "challenges.cloudflare.com" not in home
    assert 'value="orthodox"' in pray and 'value="non-orthodox"' in pray and " checked" not in pray
    # living or reposed for each name, no default (0069 point 1); the acknowledgement's four groups in Fr. Hans's order
    assert 'name="state-0" value="living" required' in pray and 'name="state-0" value="reposed"' in pray
    assert 'value="living"' in pray and 'value="reposed"' in pray
    groups = re.findall(r'class="group" data-group="([a-z-]+)"><h3>([^<]+)</h3>', pray)
    assert groups == [("living-orthodox", "Living Orthodox"), ("living-non-orthodox", "Living non-Orthodox"),
                      ("reposed-orthodox", "Reposed Orthodox"), ("reposed-non-orthodox", "Reposed non-Orthodox")]
    assert 'name="name"' in pray and 'maxlength="60"' in pray and 'name="from"' in pray and 'name="website"' in pray
    assert re.search(r'<input name="email" type="email"[^>]*>', pray) and not re.search(r'name="email"[^>]*required', pray)
    assert 'data-max="10"' in pray
    # first names only, and the baptismal name for the Orthodox (0067 point 2; Jason, 2026-12-21)
    assert "<legend>First names</legend>" in pray and 'placeholder="First name"' in pray
    assert '<p class="hint" id="names-hint">First name only. For an Orthodox Christian, the baptismal name.</p>' in pray
    assert pray.count('aria-describedby="names-hint"') == 2                     # the first row and the template

    # nothing about Fr. Hans's permanent lists (0067 point 2), and no note, Liturgy or offering
    for word in ("ermanent", "departed", "memory", "textarea", "offering", "Offering"):
        assert word not in pray, word
    # without script, or if sending fails: email info@ instead (point 8)
    assert 'class="fact pray-fallback"' in pray and "mailto:info@stpeterorthodoxchurch.com" in pray




def test_the_prayers_worker_holds_nothing_private_and_sends_no_email():
    """0067: the Worker stores ciphertext only; its setup file holds no secret and never the Studio's private key."""
    config = _jsonc(PRAYERS_WORKER / "wrangler.jsonc")
    assert config["workers_dev"] is False and "TURNSTILE_SECRET" not in config["vars"]
    assert "send_email" not in config                         # it never sends email
    assert [kv["binding"] for kv in config["kv_namespaces"]] == ["INBOX", "LIMITS"]
    key = config["vars"]["STUDIO_PUBLIC_KEY"]
    if key:
        jwk = json.loads(key)
        assert jwk["kty"] == "EC" and jwk["crv"] == "P-256" and "d" not in jwk
    for path in PRAYERS_WORKER.iterdir():
        text = path.read_text(encoding="utf-8")
        assert "gmail.com" not in text and '"d":' not in text, path.name


@pytest.mark.skipif(shutil.which("node") is None, reason="Node is not installed")
def test_the_prayers_worker_refuses_every_kind_of_misuse_and_encrypts_what_it_keeps():
    import subprocess
    run = subprocess.run(["node", "--test", str(PRAYERS_WORKER / "worker.test.mjs")], capture_output=True, text=True)
    assert run.returncode == 0, run.stdout[-3000:] + run.stderr[-2000:]


GIVING_WORKER = Path(__file__).resolve().parents[1] / "tools" / "cloudflare-giving"


def _with_giving_keys(cfg, tmp_path, **keys):
    """home.json as it is, with the online giving form's keys as given."""
    words = json.loads((CONTENT / "home.json").read_text(encoding="utf-8"))
    words["give"]["online"].update({"paused": "", **keys})
    folder = tmp_path / "with-giving"
    folder.mkdir()
    for other in CONTENT.iterdir():
        if other.name != "home.json":
            (folder / other.name).symlink_to(other)
    (folder / "home.json").write_text(json.dumps(words), encoding="utf-8")
    cfg.content = folder
    return words["give"]["online"]


def test_online_giving_waits_for_its_keys(cfg, tmp_path):
    """0068: until the Stripe and Turnstile keys are both set, the Give page is as it was, with no outside script."""
    _with_giving_keys(cfg, tmp_path, stripe="pk_live_x", turnstile="")
    build.run(cfg, NOW)
    give = page(cfg, "give/index.html")
    assert "7470 Hickory Drive" in give and "give-form" not in give and "js.stripe.com" not in give


def test_online_giving_can_be_paused(cfg, tmp_path):
    """With words in give.online.paused, the page says them instead of the form, and loads nothing from Stripe."""
    _with_giving_keys(cfg, tmp_path, stripe="pk_live_x", turnstile="0x4AAAAAAATestGivingKey", paused="Online giving is coming soon.")
    cfg.noindex = False
    build.run(cfg, NOW)
    give = page(cfg, "give/index.html")
    assert "Online giving is coming soon." in give and "7470 Hickory Drive" in give
    assert not any(x in give for x in ("give-form", "js.stripe.com", "turnstile", "billing.stripe.com"))


@pytest.mark.parametrize("key, live, shown", [("pk_live_x", True, True), ("pk_test_x", False, True),
                                              ("pk_test_x", True, False), ("sk_live_x", True, False), ("rk_test_x", False, False)])
def test_the_live_site_never_shows_a_giving_form_with_a_test_or_secret_key(cfg, tmp_path, key, live, shown):
    _with_giving_keys(cfg, tmp_path, stripe=key, turnstile="0x4AAAAAAATestGivingKey")
    cfg.noindex = not live
    build.run(cfg, NOW)
    give = page(cfg, "give/index.html")
    assert ("give-form" in give) is shown and (key in give) is shown


def test_the_give_form_asks_for_a_fund_an_amount_and_how_often(cfg, tmp_path):
    o = _with_giving_keys(cfg, tmp_path, stripe="pk_live_x", turnstile="0x4AAAAAAATestGivingKey")
    build.run(cfg, NOW)
    give, home = page(cfg, "give/index.html"), page(cfg, "index.html")
    for key, name in o["funds"].items():
        assert f'<option value="{key}">{name}</option>' in give
    assert set(o["choices"]) == {"once", "week", "month", "quarter"} == set(o["cover"]["often"]) and all(f'name="every" value="{k}"' in give for k in o["choices"])
    assert 'data-endpoint="https://giving.stpeterorthodoxchurch.com/session"' in give and 'data-action="giving"' in give
    assert set(o["ways"]) == set(o["fees"]) == {"card", "bank"} and all(f'name="pay" value="{k}"' in give for k in o["ways"])
    assert 'name="cover" value="1"' in give and 'name="cover" value="1" checked' not in give     # the giver's choice
    assert "js.stripe.com" in give and "js.stripe.com" not in home       # Stripe's script on this page only
    assert "7470 Hickory Drive" in give                                  # by mail is still there


def test_the_giving_worker_has_the_pages_funds_and_holds_nothing_private():
    import re
    config = _jsonc(GIVING_WORKER / "wrangler.jsonc")
    words = json.loads((CONTENT / "home.json").read_text(encoding="utf-8"))["give"]["online"]
    funds = re.findall(r'^  (\w+): \{ name: "([^"]+)", product: "(prod_\w+)" \},$',
                       (GIVING_WORKER / "funds.js").read_text(encoding="utf-8"), re.M)
    assert [(key, name) for key, name, _ in funds] == list(words["funds"].items()) and len(funds) == 7    # and in that order
    fees = {way: {k: float(v) for k, v in re.findall(r"(\w+): ([\d.]+)", rates)} for way, rates in
            re.findall(r"^  (card|bank): \{ (.+) \},$", (GIVING_WORKER / "funds.js").read_text(encoding="utf-8"), re.M)}
    assert fees == words["fees"]                                         # what the page says is what is charged
    worker = (GIVING_WORKER / "worker.js").read_text(encoding="utf-8")
    most = int(re.search(r"MAX_CENTS = ([\d_]+)", worker)[1].replace("_", ""))
    assert all(f"${most // 100:,}" in words[k] for k in ("amount_hint", "invalid"))      # one limit, in all three places
    assert f"amount <= {most} ?" in (Path(build.__file__).parent / "static" / "site.js").read_text(encoding="utf-8")
    assert len({product for _, _, product in funds}) == 7                # no two funds share a Product
    assert config["workers_dev"] is False and not {"STRIPE_KEY", "TURNSTILE_SECRET"} & set(config["vars"])
    assert not words["stripe"].startswith(("sk_", "rk_"))
    for path in GIVING_WORKER.iterdir():
        if path.is_file() and not path.name.startswith(".dev.vars"):
            assert not re.search(r"\b[sr]k_(live|test)_[A-Za-z0-9]{10,}", path.read_text(encoding="utf-8")), path.name


@pytest.mark.skipif(shutil.which("node") is None, reason="Node is not installed")
def test_the_giving_worker_refuses_every_kind_of_misuse():
    import subprocess
    run = subprocess.run(["node", "--test", str(GIVING_WORKER / "worker.test.mjs")], capture_output=True, text=True)
    assert run.returncode == 0, run.stdout[-3000:] + run.stderr[-2000:]


def test_the_live_cards_play_buttons_dont_restyle_the_episode_buttons():
    """2026-12-16: the Live page's card button had taken the class `play`, which the episode lists' buttons use, and
    its position and size spilled onto them. It has its own class now."""
    css = (Path(__file__).resolve().parents[1] / "app/sitebuild/static/site.css").read_text(encoding="utf-8")
    assert not re.search(r"(^|[\s,}])\.play\s*\{[^}]*position:\s*absolute", css)
    live = (Path(__file__).resolve().parents[1] / "app/sitebuild/templates/live.html").read_text(encoding="utf-8")
    assert 'class="shot-play"' in live and 'class="play"' not in live


def test_the_stylesheet_has_no_stray_braces():
    """2026-12-16: #84 left a `}` behind, and phones skipped the whole next block of rules (the header's second line,
    tap sizes). Every `{` has its `}`, never one too many."""
    css = (Path(__file__).resolve().parents[1] / "app/sitebuild/static/site.css").read_text(encoding="utf-8")
    depth = 0
    for n, line in enumerate(re.sub(r"/\*.*?\*/", "", css, flags=re.S).split("\n"), 1):
        for ch in line:
            depth += {"{": 1, "}": -1}.get(ch, 0)
            assert depth >= 0, f"a stray }} near line {n}"
    assert depth == 0


def test_listen_and_watch_has_no_live_stream_card(cfg):
    """2026-12-18 (Jason): the Live stream card at the top of Listen & Watch repeated Watch live in the menu and the
    bar; the page lists the podcasts only."""
    build.run(cfg, NOW)
    main = page(cfg, "podcasts/index.html").split("<main", 1)[1].split("</main>", 1)[0]
    assert "live-art" not in main and ">Live stream</a></h2>" not in main and 'class="shows"' in main


def test_the_home_page_offers_where_to_begin_before_this_week(cfg):
    """Fr. Hans, 2026-12-18: "Where would you like to begin?" comes before "This week at St. Peter"."""
    build.run(cfg, NOW)
    html = page(cfg, "index.html")
    assert html.index("Where would you like to begin?") < html.index("This week at St. Peter")


def test_the_calendar_marks_a_streams_calendar_parts_and_what_was_streamed(cfg, tmp_path):
    """2026-12-18 (Semantron 0060): a stream that names its parts marks exactly those services, whatever their names
    (Nativity Orthros at 8:00 and the Nativity Divine Liturgy at 9:00, not the brunch at 11:00); a recent service
    marks what was streamed; the lamp stands alone."""
    import dataclasses
    from datetime import date
    from zoneinfo import ZoneInfo
    from sitebuild.schedule import Day, Service
    tz = ZoneInfo("America/New_York")
    at = lambda h, m=0: datetime(2026, 12, 25, h, m, tzinfo=tz)  # noqa: E731
    day = Day(date(2026, 12, 25), services=[Service("8:00 am", "Nativity Orthros (Matins)", start=at(8)),
                                            Service("9:00 am", "Nativity Divine Liturgy", start=at(9)),
                                            Service("11:00 am", "Christmas Brunch in Fellowship Hall", start=at(11))])
    stream = (at(8).astimezone(timezone.utc), "Great Feast: Nativity of Christ Orthros and Divine Liturgy",
              (at(8), at(9)))
    marked = live.on_stream([day], [stream], tz)
    assert marked == {live.stream_key(day.services[0]), live.stream_key(day.services[1])}
    status = json.loads((FX / "status.json").read_text(encoding="utf-8"))
    status["streams"] = []
    status["recent"] = [{"video_id": "Past0000001", "name": "St. Barbara Divine Liturgy", "start": "2026-12-04T14:00:00+00:00",
                         "parts": [{"title": "Divine Liturgy St. Barbara", "start": "2026-12-04T14:00:00+00:00"}]}]
    (tmp_path / "s.json").write_text(json.dumps(status), encoding="utf-8")
    c = dataclasses.replace(cfg, live_status=(tmp_path / "s.json").as_uri())
    build.run(c, now=NOW + timedelta(days=1))
    cal = page(c, "calendar/index.html")
    listed = cal[cal.index('data-panel="list"'):cal.index('data-panel="month"')]
    barbara = listed.split('id="d-2026-12-04"', 1)[1].split("</li>", 1)[0]
    assert barbara.count('class="streamed"') == 1 and "Brotherhood</span></p>" in barbara
    assert ">Live stream</span></span>" in barbara and "LIVE STREAM" not in cal


def test_the_lamp_has_a_legend_where_it_is_shown(cfg, tmp_path):
    """2026-12-19 (Jason): where the calendar's services carry the lamp (the Calendar, the home page's week), a legend
    says what it means; with nothing marked, no legend."""
    import dataclasses
    build.run(cfg, now=NOW)
    assert 'class="stream-legend"' not in page(cfg, "calendar/index.html")
    status = json.loads((FX / "status.json").read_text(encoding="utf-8"))
    status["streams"] = [{"start": "2026-12-04T14:05:00+00:00", "name": "Divine Liturgy"}]
    (tmp_path / "s.json").write_text(json.dumps(status), encoding="utf-8")
    c = dataclasses.replace(cfg, live_status=(tmp_path / "s.json").as_uri())
    build.run(c, now=NOW)
    for path in ("calendar/index.html", "index.html"):
        html = page(c, path)
        assert re.search(r'class="stream-legend"><span class="air" aria-hidden="true"></span>Live streamed</p>', html), path
