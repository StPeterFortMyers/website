"""Signing in and out, the first-time setup, your own account, and People (who else may sign in)."""
from __future__ import annotations

import hmac
import secrets

from flask import Flask, flash, g, redirect, render_template, request, session, url_for

from ..config import Config
from . import auth

SETUP = "first-time setup"                      # wrong setup codes are counted under this name


def register(app: Flask, cfg: Config, lock_out: auth.LockOut) -> None:
    data = cfg.data

    def field(name: str, limit: int = 200) -> str:
        return (request.form.get(name) or "").strip()[:limit]

    def locked(account: str, template: str):
        wait = lock_out.seconds_left(account)
        if wait:
            flash(f"Too many tries. Wait {wait // 60 + 1} minutes, then try again.", "error")
            return render_template(template), 429
        return None

    @app.route("/admin/login", methods=["GET", "POST"])
    def login():
        if not auth.users(data):
            return redirect(url_for("setup"))
        if request.method == "POST":
            email = field("email").lower()
            if refused := locked(email, "login.html"):
                return refused
            if auth.check_password(data, email, request.form.get("password") or ""):
                lock_out.right(email)
                session.clear()
                session.permanent = True
                session["user"], session["csrf"] = email, secrets.token_urlsafe(24)
                after = request.args.get("next") or ""
                return redirect(after if after.startswith("/admin/") else url_for("dashboard"))
            lock_out.wrong(email)
            flash("That email and password don't match.", "error")
        return render_template("login.html")

    @app.post("/admin/logout")
    def logout():
        session.clear()
        return redirect(url_for("login"))

    @app.route("/admin/setup", methods=["GET", "POST"])
    def setup():
        code = auth.setup_code(data, make=True)
        if not code:                             # someone has an account: this page is closed
            return redirect(url_for("login"))
        if request.method == "POST":
            if refused := locked(SETUP, "setup.html"):
                return refused
            password = request.form.get("password") or ""
            if not hmac.compare_digest(field("code").lower().encode(), code.encode()):
                lock_out.wrong(SETUP)
                flash("That setup code isn't right. It's in the admin's log (see below).", "error")
            elif password != (request.form.get("password2") or ""):
                flash("The two passwords don't match.", "error")
            else:
                try:
                    auth.set_password(data, field("email"), password, field("name", 80), role="admin")
                except ValueError as exc:
                    flash(str(exc), "error")
                else:
                    auth.setup_code(data)        # used once, then gone
                    lock_out.right(SETUP)
                    flash("Your account is ready. Sign in.", "ok")
                    return redirect(url_for("login"))
        return render_template("setup.html")

    @app.route("/admin/account", methods=["GET", "POST"])
    def account():
        me = auth.users(data)[g.user]
        if request.method == "POST":
            password = request.form.get("password") or ""
            if not me.get("temporary") and not auth.check_password(data, g.user, request.form.get("current") or ""):
                flash("Your current password isn't right.", "error")
            elif password != (request.form.get("password2") or ""):
                flash("The two new passwords don't match.", "error")
            else:
                try:
                    auth.set_password(data, g.user, password, field("name", 80) or me.get("name", ""))
                except ValueError as exc:
                    flash(str(exc), "error")
                else:
                    flash("Saved. Your new password is in use.", "ok")
                    return redirect(url_for("dashboard"))
        return render_template("account.html", me=me, role=auth.ROLES[auth.role(me)])

    @app.route("/admin/people", methods=["GET", "POST"])
    def people():
        shown = None
        if request.method == "POST":
            action, email, everyone = field("action"), field("email").lower(), auth.users(data)
            try:
                if action in ("add", "reset"):
                    if action == "add" and email in everyone:
                        raise ValueError("That person already has an account. Give them a new temporary password "
                                         "instead.")
                    if action == "reset" and email not in everyone:
                        raise ValueError("No such person.")
                    old, temporary = everyone.get(email, {}), secrets.token_urlsafe(9)
                    auth.set_password(data, email, temporary, field("name", 80) or old.get("name", ""),
                                      role=field("role") or old.get("role") or "editor", temporary=True)
                    shown = {"email": email, "password": temporary}
                elif action == "role":
                    auth.set_role(data, email, field("role"))
                    flash("Role changed.", "ok")
                elif action == "remove":
                    if email == g.user:
                        raise ValueError("You can't remove your own account here.")
                    auth.remove(data, email)
                    flash(f"{email} can no longer sign in.", "ok")
            except ValueError as exc:
                flash(str(exc), "error")
        everyone = sorted(auth.users(data).items())
        return render_template("people.html", people=[(email, person, auth.role(person)) for email, person in everyone],
                               roles=auth.ROLES, shown=shown)
