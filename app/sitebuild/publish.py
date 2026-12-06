"""Copy the built site to its folder on the web host: rsync over SSH with the Site's own key, the server's key
checked against known_hosts, into the configured folder only. Files there are added and replaced, never deleted.
A person runs this; nothing here runs on a timer. The live site (publish.production = true) also needs
--production and its domain typed: it changes only with Fr. Hans's blessing."""
from __future__ import annotations

import shlex
import subprocess
from typing import Callable

from . import build
from .config import Config

MAIN_FOLDERS = {"", "public_html", "www", "htdocs"}      # a website's own folder: only the live site's settings
PODCASTS = "podcasts"                                     # the podcast's folder: never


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


def rsync(cfg: Config, dry_run: bool) -> list[str]:
    args = ["rsync", "-rtz", "--partial", "--chmod=D755,F644", "--stats", "--itemize-changes",
            "--exclude", "build.json", "-e", shlex.join(ssh(cfg))]
    if dry_run:
        args.append("--dry-run")
    return [*args, f"{cfg.site.as_posix()}/", f"{cfg.publish_user}@{cfg.publish_host}:{cfg.publish_dir}/"]


def confirm_production(cfg: Config, flag: bool, dry_run: bool, answer: Callable[[str], str] = input) -> None:
    """The live site changes only with Fr. Hans's blessing: a person asks for it twice, with --production and by
    typing its domain. A dry run asks nothing. Raises NotReady when it must not go ahead."""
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
    domain = cfg.url.split("://", 1)[-1].strip("/")
    print(f"This replaces the live website at {cfg.url} with this build.\n"
          "Do this only with Fr. Hans's blessing, and after reading docs/go-live.md.")
    if answer(f"Type {domain} to go ahead: ").strip().lower() != domain.lower():
        raise NotReady("Not confirmed. Nothing was copied.")


def run(cfg: Config, dry_run: bool, say: Callable[[str], None] = print, production: bool = False) -> int:
    """Builds, then copies, telling `say` what happens. Returns 0 when it worked; NotReady when it can't start."""
    copy = rsync(cfg, dry_run)                   # refuse before building, not after
    confirm_production(cfg, production, dry_run)
    result = build.run(cfg)                      # publish exactly what the words and code say now
    say(f"Built {result['pages']} pages.")
    for problem in result["problems"]:
        say(f"  problem: {problem}")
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
    return copied.returncode


def _run(args: list[str]) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=900,
                              check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:     # rsync or ssh isn't installed, or the host hangs
        return subprocess.CompletedProcess(args, 1, f"{args[0]}: {exc}")
