"""The admin's pages: the newsletter, announcements, parish pages, home page basics, pictures and publishing.
Signing in and the form token are checked for all of them before they run (see __init__.py)."""
from __future__ import annotations

import dataclasses
import html
import re
import secrets
import time
from datetime import date, datetime, timedelta

from dateutil.relativedelta import relativedelta
from flask import Flask, Response, abort, flash, g, jsonify, redirect, render_template, request, send_from_directory, url_for

from .. import dates, publish, sanitize, schedule, uploads
from ..build import RESERVED, Site
from ..config import Config
from ..fetch import Fetcher
from ..pages import STATIC, Pages
from ..store import MEDIA, Store, read_json, slugify, write_json

PREVIEW = "/admin/preview"                      # a previewed page finds its styles and pictures under here
_PICTURE = re.compile(re.escape(MEDIA) + r"\d{4}/\d{2}/[a-z0-9-]+\.(?:jpg|png)")
_RICH = ("feast_html", "services_html", "readings_html", "extra_html")


def register(app: Flask, cfg: Config) -> None:
    store = Store(cfg.data)

    def today() -> date:
        return datetime.now(cfg.tz).date()

    def words() -> dict:
        """The parish's words in home.json, read fresh: a git pull may have changed them."""
        return read_json(cfg.content / "home.json", {})

    def field(name: str, limit: int = 200) -> str:
        return (request.form.get(name) or "").strip()[:limit]

    def date_field(name: str) -> str:
        """"" when left empty; ValueError when it isn't a date."""
        value = field(name)
        if value and not dates.parse(value):
            raise ValueError(value)
        return value[:10]

    def picture_field(name: str) -> str:
        value = field(name)
        return value if _PICTURE.fullmatch(value) else ""

    def services_html(start: date) -> str:
        """The week from start out of the parish calendar, as the newsletter lists it."""
        ics = Fetcher(cfg.cache).text(cfg.calendar_ics, max_age=600)
        if not ics:
            return ""
        midnight = datetime(start.year, start.month, start.day, tzinfo=cfg.tz)
        days = schedule.by_day(schedule.events(ics, midnight, 7, cfg.tz), cfg.time_format, cfg.calendar_exclude)
        rows = []
        for day in days:
            entries = [f"<em>{html.escape(feast)}</em>" for feast in day.feasts]
            entries += [html.escape(f"{service.time} {service.title}") for service in day.services]
            rows.append(f"<li><strong>{dates.day(day.date)}</strong> — {'; '.join(entries)}</li>")
        return f"<ul>{''.join(rows)}</ul>" if rows else ""

    def preview(item: dict, kind: str) -> Response:
        site = Site(dataclasses.replace(cfg, url=request.host_url.rstrip("/") + PREVIEW))
        page = Pages(site)
        page.env.globals["preview"] = True
        return Response(page.article(item, kind), mimetype="text/html")

    @app.get("/")
    def root():
        return redirect(url_for("dashboard"))

    @app.get("/admin/")
    def dashboard():
        issues, current = store.all("newsletters"), store.current_announcements(today())
        soon = (today() + timedelta(days=7)).isoformat()
        return render_template(
            "dashboard.html", drafts=[i for i in issues if i.get("status") != "published"],
            latest=next((i for i in issues if i.get("status") == "published"), None),
            build=read_json(cfg.site / "build.json"), current=current,
            ending=[a for a in current if a.get("show_until") and a["show_until"] <= soon])

    # ------------------------------------------------------------ newsletter
    @app.get("/admin/newsletters")
    def newsletters():
        cutoff = today().replace(day=1) - relativedelta(months=max(1, cfg.newsletter_months))
        return render_template("newsletters.html", issues=store.all("newsletters"), cutoff=cutoff.isoformat(),
                               months=cfg.newsletter_months)

    @app.post("/admin/newsletters/new")
    def newsletter_new():
        start = dates.parse(field("date")) or today()
        name = words().get("newsletter", {}).get("name") or "Newsletter"
        issue = store.new_issue(name, start, services_html(start))
        return redirect(url_for("newsletter_edit", slug=issue["slug"]))

    @app.route("/admin/newsletters/<slug>", methods=["GET", "POST"])
    def newsletter_edit(slug: str):
        issue = store.get("newsletters", slug) or abort(404)
        if request.method == "GET":
            current = {a["id"] for a in store.current_announcements(dates.parse(issue.get("date")) or today())}
            return render_template("newsletter_edit.html", item=issue, notices=store.all("announcements"),
                                   current=current)
        action = field("action") or "save"
        if action == "delete":
            store.delete("newsletters", slug)
            flash("Moved to the bin. It can be brought back from data/content/.trash/.", "ok")
            return redirect(url_for("newsletters"))
        issue["title"] = field("title") or issue["title"]
        try:
            issue["date"] = date_field("date") or issue["date"]
        except ValueError:
            flash("The date should look like 2026-12-06.", "error")
        parts = issue.get("parts")
        if parts is None:                        # an issue kept as one piece of text
            issue["html"] = sanitize.html(request.form.get("html"))
        else:
            parts["feast_heading"] = field("feast_heading", 300)
            parts["feast_image"] = picture_field("feast_image")
            for name in _RICH:
                parts[name] = sanitize.html(request.form.get(name))
            parts["announcements"] = [k for k in request.form.getlist("announcements") if store.get("announcements", k)]
        if action == "publish":
            issue["status"] = "published"
            flash("On the website at its next build, in a few seconds. Publish sends the website to the web host.", "ok")
        elif action == "unpublish":
            issue["status"] = "draft"
            flash("Back to draft: it leaves the website at the next build.", "ok")
        else:
            flash("Saved.", "ok")
        if parts is not None:
            if issue["status"] == "published":
                store.freeze(issue)
            else:
                parts.pop("frozen", None)
        store.put("newsletters", issue)
        return redirect(url_for("newsletter_edit", slug=slug))

    @app.get("/admin/newsletters/<slug>/preview")
    def newsletter_preview(slug: str):
        return preview(store.get("newsletters", slug) or abort(404), "newsletter")

    @app.get("/admin/services")
    def services():
        return jsonify(html=services_html(dates.parse(request.args.get("date")) or today()))

    # ------------------------------------------------------------ announcements
    @app.get("/admin/announcements")
    def announcements():
        now, items = today(), store.all("announcements")
        for a in items:
            a["state"] = ("current" if store.is_current(a, now) else
                          "upcoming" if (a.get("show_from") or "") > now.isoformat() else "ended")
        return render_template("announcements.html", items=items)

    @app.route("/admin/announcements/<key>", methods=["GET", "POST"])
    def announcement_edit(key: str):
        item = None if key == "new" else store.get("announcements", key) or abort(404)
        if request.method == "GET":
            return render_template("announcement_edit.html", item=item or {"show_from": today().isoformat()})
        if item and field("action") == "delete":
            store.delete("announcements", key)
            flash("Moved to the bin.", "ok")
            return redirect(url_for("announcements"))
        item = item or {"id": "a-" + secrets.token_hex(4)}
        item.update(title=field("title") or "Untitled", summary=field("summary"),
                    html=sanitize.html(request.form.get("html")), image=picture_field("image"),
                    on_home=field("on_home") == "on")
        try:
            item.update(show_from=date_field("show_from"), show_until=date_field("show_until"))
        except ValueError:
            flash("Dates should look like 2026-12-06.", "error")
            return render_template("announcement_edit.html", item=item)
        store.put("announcements", item)
        flash("Saved. Current announcements go into the next new issue automatically.", "ok")
        return redirect(url_for("announcement_edit", key=item["id"]))

    # ------------------------------------------------------------ parish pages
    @app.route("/admin/pages", methods=["GET", "POST"])
    def pages():
        if request.method == "GET":
            return render_template("pages.html", items=store.all("pages"))
        title = field("title")
        slug = slugify(title)[:60].strip("-")    # the page's address, from its first title
        if (not slug or slug in RESERVED or any(p.get("slug") == slug for p in words().get("pages", []))
                or store.get("pages", slug) or store.get("newsletters", slug)):
            flash("Give the page a title no other page has: its address comes from it.", "error")
            return redirect(url_for("pages"))
        store.put("pages", {"slug": slug, "title": title, "html": "", "status": "draft"})
        return redirect(url_for("page_edit", slug=slug))

    @app.route("/admin/pages/<slug>", methods=["GET", "POST"])
    def page_edit(slug: str):
        item = store.get("pages", slug) or abort(404)
        if request.method == "POST":
            if field("action") == "delete":
                store.delete("pages", slug)
                flash("Moved to the bin. It can be brought back from data/content/.trash/.", "ok")
                return redirect(url_for("pages"))
            item.update(title=field("title") or item["title"], html=sanitize.html(request.form.get("html")),
                        status="published" if field("published") == "on" else "draft")
            store.put("pages", item)
            flash("Saved.", "ok")
            return redirect(url_for("page_edit", slug=slug))
        return render_template("page_edit.html", item=item)

    @app.get("/admin/pages/<slug>/preview")
    def page_preview(slug: str):
        return preview(store.get("pages", slug) or abort(404), "page")

    # ------------------------------------------------------------ home page basics
    @app.route("/admin/home", methods=["GET", "POST"])
    def home():
        settings = store.settings()
        if request.method == "POST":
            form = request.form
            rows = zip(form.getlist("row_time"), form.getlist("row_name"), form.getlist("row_note"))
            settings["times_rows"] = [{"time": t.strip()[:20], "name": n.strip()[:80], "note": note.strip()[:80]}
                                      for t, n, note in rows if t.strip() and n.strip()]
            settings["times_note"] = field("times_note", 300)
            settings["first_lines"] = [ln.strip()[:80] for ln in field("first_lines", 400).splitlines() if ln.strip()][:3]
            settings["first_note"] = field("first_note", 300)
            for name in ("hero_image", "pastor_image"):
                settings[name] = picture_field(name) or settings.get(name, "")
            store.save_settings(settings)
            flash("Saved. The home page rebuilds in a few seconds.", "ok")
            return redirect(url_for("home"))
        base = words().get("home", {})
        times, first = base.get("times", {}), base.get("first", {})
        return render_template("home_edit.html", v={
            "rows": settings.get("times_rows") or times.get("rows", []),
            "times_note": settings.get("times_note", times.get("note", "")),
            "first_lines": "\n".join(settings.get("first_lines") or first.get("lines", [])),
            "first_note": settings.get("first_note", first.get("note", "")),
            "hero_image": settings.get("hero_image", ""), "pastor_image": settings.get("pastor_image", "")})

    # ------------------------------------------------------------ pictures
    @app.post("/admin/upload")
    def upload():
        file = request.files.get("file")
        if not file:
            return jsonify(error="No file."), 400
        try:
            return jsonify(url=uploads.save(store.media, file.read(), file.filename or ""))
        except ValueError as exc:
            return jsonify(error=str(exc)), 400

    @app.get(f"{MEDIA}<path:name>")
    @app.get(f"{PREVIEW}/media/<path:name>")
    def media(name: str):
        return send_from_directory(store.media, name)

    @app.get(f"{PREVIEW}/assets/<path:name>")
    def preview_assets(name: str):
        """The site's styles and script, and the site's own pictures, for a previewed page."""
        folder = STATIC if (STATIC / name).is_file() else cfg.content / "assets"
        return send_from_directory(folder, name)

    # ------------------------------------------------------------ publish
    @app.route("/admin/publish", methods=["GET", "POST"])
    def publish_site():
        log_file, said, ok = cfg.data / "admin" / "last_publish.json", None, None
        if request.method == "POST":
            dry_run, said = field("action") == "dry", []
            try:
                ok = publish.run(cfg, dry_run, said.append) == 0
            except publish.NotReady as exc:
                said.append(str(exc))
                ok = False
            if not dry_run:
                write_json(log_file, {"at": time.strftime("%Y-%m-%dT%H:%M:%S"), "by": g.user, "ok": ok})
        return render_template("publish.html", out="\n".join(said)[-6000:] if said is not None else None, ok=ok,
                               last=read_json(log_file), ready=bool(cfg.publish_host and cfg.publish_dir))
