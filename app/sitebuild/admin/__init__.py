"""The admin side of the parish website: where Fr. Hans and whoever he names write the newsletter, keep the
announcements, edit the parish pages and the home page basics, add pictures, and publish.

Every page but the sign-in (and, while no one has an account, the first-time setup) needs a signed-in account;
Publish and People need an Admin. Every form carries a token (CSRF), and repeated wrong passwords lock the
account for a while. It listens on 127.0.0.1 unless told otherwise; anyone else reaches it
through a tunnel that adds its own sign-in.
"""
from __future__ import annotations

import hmac
import os
import secrets
from datetime import datetime, timedelta

from flask import Flask, abort, flash, g, redirect, request, session, url_for

from .. import config, sanitize
from . import accounts, auth, views

OPEN_TO_ALL = {"login", "setup", "static"}      # everything else needs a signed-in account
ADMINS_ONLY = {"publish_site", "people"}       # an Editor does everything else
WITH_A_TEMPORARY_PASSWORD = {"account", "logout", "static"}   # until they have chosen their own
POLICY = ("default-src 'self'; img-src 'self' https: http: data:; style-src 'self' 'unsafe-inline'; "
          "base-uri 'none'; form-action 'self'; frame-ancestors 'self'")


def create_app(cfg: config.Config | None = None) -> Flask:
    cfg = cfg or config.load()
    app = Flask(__name__, static_url_path="/admin/static")
    app.config.update(
        SECRET_KEY=auth.secret_key(cfg.data), SESSION_COOKIE_NAME="site_admin", SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Strict", SESSION_COOKIE_SECURE=os.environ.get("SITE_ADMIN_SECURE") == "1",
        PERMANENT_SESSION_LIFETIME=timedelta(hours=12), MAX_CONTENT_LENGTH=20 * 1024 * 1024)
    app.jinja_env.filters["rich"] = sanitize.html           # stored HTML is cleaned again on its way to the editor
    lock_out = auth.LockOut()
    code = auth.setup_code(cfg.data, make=True)
    if code:
        print(f"*** No admin account yet. Open /admin/setup and use this one-time setup code: {code} ***", flush=True)

    @app.before_request
    def guard():
        if request.method == "POST":
            sent = request.form.get("csrf") or request.headers.get("X-CSRF", "")
            if not sent or not hmac.compare_digest(sent.encode(), session.get("csrf", "").encode()):
                abort(400, "This form has expired. Go back, reload the page and try again.")
        me = auth.users(cfg.data).get(session.get("user") or "")
        g.user = session["user"] if me else None
        g.admin = bool(me) and auth.role(me) == "admin"
        if request.endpoint in OPEN_TO_ALL:
            return None
        if not me:
            return redirect(url_for("login", next=request.path))
        if me.get("temporary") and request.endpoint not in WITH_A_TEMPORARY_PASSWORD:
            flash("Please choose your own password before going on.", "error")
            return redirect(url_for("account"))
        if request.endpoint in ADMINS_ONLY and not g.admin:
            abort(403, "Only an admin can do that.")
        return None

    @app.context_processor
    def for_every_template() -> dict:
        if "csrf" not in session:
            session["csrf"] = secrets.token_urlsafe(24)
        return {"csrf": session["csrf"], "user": g.get("user"), "is_admin": g.get("admin", False), "site_url": cfg.url,
                "today": datetime.now(cfg.tz).date()}

    @app.after_request
    def headers(response):
        response.headers.setdefault("Content-Security-Policy", POLICY)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("Referrer-Policy", "same-origin")
        response.headers.setdefault("Cache-Control", "no-store")
        return response

    accounts.register(app, cfg, lock_out)
    views.register(app, cfg)
    return app
