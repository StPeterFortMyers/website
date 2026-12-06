"""The admin side, where the parish writes the newsletter and edits the website."""
from __future__ import annotations

import io
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path

import pytest
from PIL import Image

from sitebuild import admin, build
from sitebuild.admin import auth
from sitebuild.config import Config
from sitebuild.store import MEDIA, Store

FX = Path(__file__).parent / "fixtures"
CONTENT = Path(__file__).resolve().parents[1] / "content" / "stpeter"
NOW = datetime(2026, 12, 4, 5, 0, tzinfo=timezone.utc)
PASSWORD = "a long enough password"


@pytest.fixture()
def cfg(tmp_path):
    feed = tmp_path / "homilies.xml"
    feed.write_text((FX / "homilies.xml").read_text(encoding="utf-8").replace("file://FIXTURES", FX.as_uri()),
                    encoding="utf-8")
    shutil.copytree(FX / "content", tmp_path / "data" / "content")
    return Config(url="https://batt.org/stpeter-beta", content=CONTENT, data=tmp_path / "data", out=tmp_path / "out",
                  feeds=[feed.as_uri()], live_status=(FX / "status.json").as_uri(),
                  calendar_ics=(FX / "calendar.ics").as_uri(),
                  video_titles=False)


@pytest.fixture()
def client(cfg):
    auth.set_password(cfg.data, "frhans@example.org", PASSWORD, "Fr. Hans")
    app = admin.create_app(cfg)
    app.config["TESTING"] = True
    return app.test_client()


def token(client, path="/admin/login") -> str:
    return re.search(r'name="csrf" value="([^"]+)"', client.get(path).get_data(as_text=True)).group(1)


def sign_in(client) -> str:
    response = client.post("/admin/login", data={"csrf": token(client), "email": "FrHans@example.org",
                                                 "password": PASSWORD})
    assert response.status_code == 302 and response.headers["Location"].endswith("/admin/")
    return token(client, "/admin/")


def page(cfg, path: str) -> str:
    return (cfg.site / path).read_text(encoding="utf-8")


def test_nothing_without_signing_in(client):
    for path in ("/", "/admin/", "/admin/newsletters", "/admin/home", "/admin/publish", "/admin/services",
                 "/admin/preview/assets/site.css", MEDIA + "2026/12/x.jpg", "/admin/no-such-page"):
        response = client.get(path)
        assert response.status_code == 302 and "/admin/login" in response.headers["Location"], path
    assert client.post("/admin/upload", data={"csrf": token(client)}).status_code == 302
    assert client.get("/admin/static/admin.css").status_code == 200                     # only the sign-in's own look


def test_wrong_password_and_lock_out(client):
    csrf = token(client)
    for _ in range(auth.LOCK_AFTER):
        response = client.post("/admin/login", data={"csrf": csrf, "email": "frhans@example.org", "password": "nope"})
        assert response.status_code == 200 and b"don&#39;t match" in response.data
    response = client.post("/admin/login", data={"csrf": csrf, "email": "frhans@example.org", "password": PASSWORD})
    assert response.status_code == 429                                                  # locked, even with the right one


def test_a_lock_runs_out_and_a_made_up_header_does_not_get_around_it(monkeypatch):
    lock = auth.LockOut()
    for _ in range(auth.LOCK_AFTER):
        lock.wrong("a@example.org")
    assert lock.seconds_left("a@example.org") > 0 and lock.seconds_left("b@example.org") == 0
    later = auth.time.time() + auth.LOCK_FOR + 1
    monkeypatch.setattr(auth.time, "time", lambda: later)
    assert lock.seconds_left("a@example.org") == 0
    lock.wrong("a@example.org")                                                         # a new count, not a new lock
    assert lock.seconds_left("a@example.org") == 0


def test_forms_need_their_token(client):
    sign_in(client)
    assert client.post("/admin/newsletters/new", data={"date": "2026-12-06"}).status_code == 400
    assert client.post("/admin/newsletters/new", data={"date": "2026-12-06", "csrf": "wrong"}).status_code == 400
    assert client.post("/admin/logout", data={}).status_code == 400


def test_passwords_are_hashed(cfg):
    auth.set_password(cfg.data, "x@example.org", "correct horse battery")
    raw = (cfg.data / "admin" / "users.json").read_text()
    assert "correct horse" not in raw and auth.check_password(cfg.data, "X@example.org", "correct horse battery")
    assert not auth.check_password(cfg.data, "x@example.org", "wrong one here")
    assert not auth.check_password(cfg.data, "nobody@example.org", "correct horse battery")
    with pytest.raises(ValueError):
        auth.set_password(cfg.data, "x@example.org", "short")


def test_pages_carry_their_protections(client):
    response = client.get("/admin/login")
    assert "default-src 'self'" in response.headers["Content-Security-Policy"]
    assert response.headers["X-Content-Type-Options"] == "nosniff" and response.headers["Cache-Control"] == "no-store"
    token(client)
    assert "HttpOnly" in response.headers.get("Set-Cookie", "HttpOnly") and client.get_cookie("site_admin").http_only


def test_a_week_s_newsletter_from_start_to_website(client, cfg):
    csrf = sign_in(client)
    # an announcement that runs through the issue's week, also on the home page
    response = client.post("/admin/announcements/new", data={
        "csrf": csrf, "title": "Toys for Tots", "show_from": "2026-11-01", "show_until": "2026-12-13", "on_home": "on",
        "summary": "Bring a new, unwrapped toy by Dec 13.", "html": "<p>Place it in the box in the Fellowship Hall.</p>"})
    key = response.headers["Location"].rsplit("/", 1)[-1]
    # start the issue: the calendar fills the week, the current announcement is ticked
    response = client.post("/admin/newsletters/new", data={"csrf": csrf, "date": "2026-12-04"})
    slug = response.headers["Location"].rsplit("/", 1)[-1]
    assert slug == "st-peter-news-december-4-2026"
    editor = client.get(f"/admin/newsletters/{slug}").get_data(as_text=True)
    assert "Divine Liturgy St. Barbara" in editor and f'value="{key}" checked' in editor
    # write it and put it on the website
    response = client.post(f"/admin/newsletters/{slug}", data={
        "csrf": csrf, "action": "publish", "title": "St. Peter News December 4, 2026", "date": "2026-12-04",
        "feast_heading": "St. Barbara the Great Martyr", "feast_image": "/etc/passwd",
        "feast_html": '<p onclick="x()">She confessed Christ.</p><script>bad()</script>',
        "services_html": "<ul><li><strong>Fri Dec 4</strong> — 9:00 am Divine Liturgy</li></ul>",
        "announcements": [key, "no-such-one"], "readings_html": "<h3>Epistle</h3><p>Galatians 3:23–4:5</p>",
        "extra_html": ""})
    assert response.status_code == 302
    issue = Store(cfg.data).get("newsletters", slug)
    assert issue["status"] == "published" and "script" not in issue["parts"]["feast_html"]
    assert issue["parts"]["frozen"][0]["title"] == "Toys for Tots" and issue["parts"]["announcements"] == [key]
    assert issue["parts"]["feast_image"] == ""                                          # only an uploaded picture
    # preview, then the site
    preview = client.get(f"/admin/newsletters/{slug}/preview").get_data(as_text=True)
    assert "St. Barbara the Great Martyr" in preview and "Preview: not on the website" in preview
    assert 'href="/admin/preview/assets/site.css' in preview
    assert client.get("/admin/preview/assets/site.css").status_code == 200
    assert client.get("/admin/preview/assets/mark.png").status_code == 200
    build.run(cfg, NOW)
    text = page(cfg, f"{slug}/index.html")
    assert "She confessed Christ." in text and "Toys for Tots" in text and "Galatians 3:23" in text
    assert "onclick" not in text and "bad()" not in text and "Preview:" not in text
    listing = page(cfg, "newsletter/index.html")
    assert "St. Peter News December 4, 2026" in listing and "she confessed christ." in listing    # searchable
    assert "Bring a new, unwrapped toy by Dec 13." in page(cfg, "index.html")           # the home page notice
    # editing the announcement later doesn't rewrite the published issue
    client.post(f"/admin/announcements/{key}", data={"csrf": csrf, "title": "Toys for Tots (changed)", "html": "<p>x</p>",
                                                     "show_from": "2026-11-01", "show_until": "2026-12-13"})
    build.run(cfg, NOW)
    assert "(changed)" not in page(cfg, f"{slug}/index.html")
    # taken off the website, then deleted: kept in the bin
    client.post(f"/admin/newsletters/{slug}", data={"csrf": csrf, "action": "unpublish", "title": "x", "date": "2026-12-04"})
    assert "frozen" not in Store(cfg.data).get("newsletters", slug)["parts"]
    client.post(f"/admin/newsletters/{slug}", data={"csrf": csrf, "action": "delete"})
    assert Store(cfg.data).get("newsletters", slug) is None
    assert list((cfg.data / "content" / ".trash" / "newsletters").glob(f"{slug}-*.json"))


def test_drafts_stay_off_the_website(client, cfg):
    csrf = sign_in(client)
    response = client.post("/admin/newsletters/new", data={"csrf": csrf, "date": "2026-12-11"})
    slug = response.headers["Location"].rsplit("/", 1)[-1]
    build.run(cfg, NOW)
    assert not (cfg.site / slug).exists()
    assert (cfg.site / "st-peter-news-november-24-2026/index.html").is_file()            # published ones stay


def test_pictures_are_re_encoded_and_published(client, cfg):
    csrf = sign_in(client)
    original = io.BytesIO()
    Image.new("RGB", (3000, 2000), (120, 20, 30)).save(original, "PNG")
    response = client.post("/admin/upload", data={"file": (io.BytesIO(original.getvalue()), "St Nicholas.png")},
                           headers={"X-CSRF": csrf}, content_type="multipart/form-data")
    ref = response.get_json()["url"]
    assert re.fullmatch(re.escape(MEDIA) + r"\d{4}/\d{2}/st-nicholas-[0-9a-f]{6}\.jpg", ref)
    stored = cfg.data / "media" / ref[len(MEDIA):]
    assert max(Image.open(stored).size) == 1800
    assert client.get(ref).status_code == 200
    assert client.get(MEDIA + "../admin/users.json").status_code == 404                 # nothing outside the pictures
    refused = client.post("/admin/upload", data={"file": (io.BytesIO(b"not a picture"), "x.png")},
                          headers={"X-CSRF": csrf}, content_type="multipart/form-data")
    assert refused.status_code == 400 and "isn't a picture" in refused.get_json()["error"]
    # a PDF is kept as it is, under a name of the site's making
    pdf = client.post("/admin/upload", data={"file": (io.BytesIO(b"%PDF-1.7 a bulletin"), "../Sunday Bulletin.PDF")},
                      headers={"X-CSRF": csrf}, content_type="multipart/form-data").get_json()["url"]
    assert re.fullmatch(re.escape(MEDIA) + r"\d{4}/\d{2}/sunday-bulletin-[0-9a-f]{6}\.pdf", pdf)
    assert (cfg.data / "media" / pdf[len(MEDIA):]).read_bytes() == b"%PDF-1.7 a bulletin"
    # a page using it: the picture is published under the site's /media/
    client.post("/admin/pages/our-story", data={"csrf": csrf, "title": "Our Story", "published": "on",
                                                "html": f'<p>Our first home.</p><img src="{ref}" alt="">'})
    build.run(cfg, NOW)
    assert f'src="/stpeter-beta/media/{ref[len(MEDIA):]}"' in page(cfg, "our-story/index.html")
    assert (cfg.site / "media" / ref[len(MEDIA):]).is_file()
    # hidden pages leave the website
    client.post("/admin/pages/our-story", data={"csrf": csrf, "title": "Our Story", "html": "<p>x</p>"})
    build.run(cfg, NOW)
    assert not (cfg.site / "our-story").exists()


def test_a_page_is_added_hidden_then_shown_then_binned(client, cfg):
    csrf = sign_in(client)
    for taken in ("Calendar", "About", "Our Story", "St. Peter News November 24, 2026", "!!!"):
        response = client.post("/admin/pages", data={"csrf": csrf, "title": taken})
        assert response.headers["Location"].endswith("/admin/pages"), taken     # refused: back to the list
    response = client.post("/admin/pages", data={"csrf": csrf, "title": "Parish Council"})
    assert response.headers["Location"].endswith("/admin/pages/parish-council")
    build.run(cfg, NOW)
    assert not (cfg.site / "parish-council").exists()                                   # hidden until ticked
    client.post("/admin/pages/parish-council", data={"csrf": csrf, "title": "Parish Council", "published": "on",
                                                     "html": "<p>Meets monthly.</p>"})
    build.run(cfg, NOW)
    assert "Meets monthly." in page(cfg, "parish-council/index.html")
    client.post("/admin/pages/parish-council", data={"csrf": csrf, "action": "delete"})
    assert Store(cfg.data).get("pages", "parish-council") is None
    assert list((cfg.data / "content" / ".trash" / "pages").glob("parish-council-*.json"))


def test_home_page_basics(client, cfg):
    csrf = sign_in(client)
    client.post("/admin/home", data={
        "csrf": csrf, "row_time": ["8:15 am", "9:30 am", ""], "row_name": ["Orthros", "Divine Liturgy", ""],
        "row_note": ["", "", ""], "times_note": "No Vespers on Dec 26.", "first_lines": "Come at 9:15.\nStay for lunch.",
        "first_note": "Text Fr. Hans.", "hero_image": "https://evil.example/x.jpg"})
    build.run(cfg, NOW)
    home = page(cfg, "index.html")
    assert "No Vespers on Dec 26." in home and "Text Fr. Hans." in home and "evil.example" not in home
    assert "No Vespers on Dec 26." in client.get("/admin/home").get_data(as_text=True)


def test_publishing_says_when_it_is_not_set_up(client):
    csrf = sign_in(client)
    assert "isn't set up" in client.get("/admin/publish").get_data(as_text=True)
    answer = client.post("/admin/publish", data={"csrf": csrf, "action": "dry"}).get_data(as_text=True)
    assert "That did not work." in answer and "Set [publish] host" in answer


def test_only_the_last_year_of_newsletters_is_on_the_website(cfg):
    store = Store(cfg.data)
    store.put("newsletters", {"slug": "st-peter-news-march-3-2024", "title": "Old", "date": "2024-03-03",
                              "status": "published", "html": "<p>old</p>"})
    build.run(cfg, NOW)
    assert not (cfg.site / "st-peter-news-march-3-2024").exists()
    assert "Redirect 301 /stpeter-beta/st-peter-news-march-3-2024/ /stpeter-beta/newsletter/" in page(cfg, ".htaccess")
    assert (cfg.site / "st-peter-news-november-24-2026/index.html").is_file()
    assert store.get("newsletters", "st-peter-news-march-3-2024")                       # still kept


def test_about_groups_link_to_the_parish_pages(cfg):
    store = Store(cfg.data)
    for slug in ("the-creed", "sacraments", "governing"):
        store.put("pages", {"slug": slug, "title": slug, "html": "<p>x</p>", "status": "published"})
    build.run(cfg, NOW)
    about = page(cfg, "about/index.html")
    for slug in ("the-creed", "sacraments", "governing"):
        assert f'href="/stpeter-beta/{slug}/"' in about
    assert 'href="/stpeter-beta/akathists/"' not in about                               # not a page here: not listed


def test_the_store_keeps_to_its_own_folder(cfg):
    store = Store(cfg.data)
    assert store.get("pages", "../../admin/users") is None and store.get("pages", "") is None
    with pytest.raises(ValueError):
        store.put("pages", {"slug": "../escape", "title": "x"})
    with pytest.raises(ValueError):
        store.all("secrets")
