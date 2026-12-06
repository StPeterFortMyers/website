"""Accounts without the command line: a first-time setup page, a People page, Admins and Editors."""
from __future__ import annotations

import html
import re

from sitebuild import admin
from sitebuild.admin import auth
from test_admin import PASSWORD, cfg, client, sign_in, token  # noqa: F401  (fixtures and helpers)


def post(client, path, **data):
    return client.post(path, data={"csrf": token(client, path), **data})


def said(response) -> str:
    return html.unescape(response.get_data(as_text=True))


def test_first_person_sets_up_with_the_code(cfg, capsys):
    app = admin.create_app(cfg)
    app.config["TESTING"] = True
    c = app.test_client()
    code = (cfg.data / "admin" / "setup-code").read_text(encoding="utf-8").strip()
    assert re.fullmatch(r"[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}", code)
    assert f"use this one-time setup code: {code} ***" in capsys.readouterr().out   # in the admin's log
    assert c.get("/admin/login").headers["Location"].endswith("/admin/setup")      # nobody yet: setup instead
    assert c.get("/admin/").headers["Location"].endswith("/admin/login?next=/admin/")
    mine = {"email": "Jason@example.org", "password": PASSWORD, "password2": PASSWORD}
    wrong = post(c, "/admin/setup", code="wrong-code-0000", **mine)
    assert "isn't right" in said(wrong) and not auth.users(cfg.data)
    assert "don't match" in said(post(c, "/admin/setup", code=code, **{**mine, "password2": "something else"}))
    done = post(c, "/admin/setup", code=code.upper(), name="Jason", **mine)
    assert done.status_code == 302
    assert auth.users(cfg.data)["jason@example.org"]["role"] == "admin"
    assert not (cfg.data / "admin" / "setup-code").exists()                        # used once, then gone
    assert c.get("/admin/setup").headers["Location"].endswith("/admin/login")
    assert c.get("/admin/login").status_code == 200


def test_wrong_setup_codes_lock_the_setup_page(cfg):
    app = admin.create_app(cfg)
    app.config["TESTING"] = True
    c = app.test_client()
    code = (cfg.data / "admin" / "setup-code").read_text(encoding="utf-8").strip()
    mine = {"email": "jason@example.org", "password": PASSWORD, "password2": PASSWORD}
    for _ in range(auth.LOCK_AFTER):
        assert post(c, "/admin/setup", code="0000-0000-0000", **mine).status_code == 200
    assert post(c, "/admin/setup", code=code, **mine).status_code == 429           # locked, even with the right one
    assert not auth.users(cfg.data)


def test_admin_adds_an_editor_who_must_choose_a_password(client, cfg):
    sign_in(client)
    assert "Add someone" in client.get("/admin/people").get_data(as_text=True)
    added = post(client, "/admin/people", action="add", name="David", email="david@example.org", role="editor")
    temporary = re.search(r'<code class="secret">([^<]+)</code>', added.get_data(as_text=True)).group(1)
    david = auth.users(cfg.data)["david@example.org"]
    assert david["role"] == "editor" and david["temporary"]
    # David signs in with the temporary password and is sent to choose his own
    d = client.application.test_client()
    d.post("/admin/login", data={"csrf": token(d), "email": "david@example.org", "password": temporary})
    assert d.get("/admin/newsletters").headers["Location"].endswith("/admin/account")
    post(d, "/admin/account", name="David", password="davids own password", password2="davids own password")
    assert not auth.users(cfg.data)["david@example.org"]["temporary"]
    assert d.get("/admin/newsletters").status_code == 200                          # editors write
    assert d.get("/admin/publish").status_code == 403                              # but don't publish
    assert d.get("/admin/people").status_code == 403                               # or manage people
    assert d.post("/admin/publish", data={"csrf": token(d, "/admin/"), "action": "dry"}).status_code == 403
    menu = d.get("/admin/newsletters").get_data(as_text=True)
    assert "/admin/publish" not in menu and "/admin/people" not in menu and "/admin/account" in menu
    # the admin can change his role, give him a new temporary password, and remove him
    post(client, "/admin/people", action="role", email="david@example.org", role="admin")
    assert auth.users(cfg.data)["david@example.org"]["role"] == "admin" and d.get("/admin/people").status_code == 200
    post(client, "/admin/people", action="reset", email="david@example.org")
    assert auth.users(cfg.data)["david@example.org"]["temporary"]
    post(client, "/admin/people", action="remove", email="david@example.org")
    assert "david@example.org" not in auth.users(cfg.data)
    assert d.get("/admin/newsletters").headers["Location"].endswith("/admin/login?next=/admin/newsletters")


def test_the_last_admin_stays_and_nobody_removes_themselves(client, cfg):
    sign_in(client)
    assert "last admin" in said(post(client, "/admin/people", action="role", email="frhans@example.org", role="editor"))
    assert auth.users(cfg.data)["frhans@example.org"]["role"] == "admin"
    assert "your own account" in said(post(client, "/admin/people", action="remove", email="frhans@example.org"))
    assert auth.users(cfg.data)["frhans@example.org"]
    auth.set_password(cfg.data, "paul@example.org", PASSWORD, "Paul", role="editor")
    auth.remove(cfg.data, "paul@example.org")                                      # an editor can go
    try:
        auth.remove(cfg.data, "frhans@example.org")
    except ValueError as exc:
        assert "last admin" in str(exc)
    else:
        raise AssertionError("the last admin was removed")


def test_changing_your_own_password_needs_the_current_one(client, cfg):
    sign_in(client)
    new = {"password": "another long password", "password2": "another long password"}
    assert "isn't right" in said(post(client, "/admin/account", current="wrong", **new))
    post(client, "/admin/account", current=PASSWORD, **new)
    assert auth.check_password(cfg.data, "frhans@example.org", "another long password")
    assert auth.users(cfg.data)["frhans@example.org"]["name"] == "Fr. Hans"         # the name stays when left empty


def test_accounts_from_before_roles_are_admins(client, cfg):
    everyone = auth.users(cfg.data)
    del everyone["frhans@example.org"]["role"], everyone["frhans@example.org"]["temporary"]
    auth._save(cfg.data, everyone)
    assert auth.role(auth.users(cfg.data)["frhans@example.org"]) == "admin"
    sign_in(client)
    assert client.get("/admin/people").status_code == 200 and client.get("/admin/publish").status_code == 200
