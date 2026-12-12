"""site <command>

  build                     build the website once into out/site/
  loop [minutes]            build now, then every N minutes (default 5) and whenever the parish's words change
  serve                     loop, and show the site at http://127.0.0.1:18790 (for working on it without Docker)
  publish [--dry-run] [--production]
                            copy out/site/ to the web host (a person runs this); the live site needs
                            --production and its own settings (docs/go-live.md)
"""
from __future__ import annotations

import argparse
import threading
import time
from pathlib import Path

from . import build, config, publish
from .config import Config

HERE = Path(__file__).parent


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="site", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command")
    commands.add_parser("build")
    commands.add_parser("loop").add_argument("minutes", nargs="?", type=float, default=5.0)
    serve = commands.add_parser("serve")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=18790)
    serve.add_argument("--minutes", type=float, default=5.0)
    publishing = commands.add_parser("publish")
    publishing.add_argument("--dry-run", action="store_true")
    publishing.add_argument("--production", action="store_true")
    publishing.add_argument("--unattended", action="store_true", help="GitHub's publishing workflow on main only")
    publishing.add_argument("--force", action="store_true", help="publish even if much smaller than the live site")
    args = parser.parse_args(argv)
    cfg = config.load()
    try:
        match args.command:
            case "build" | None:
                return _build(cfg)
            case "loop":
                return _loop(cfg, args.minutes)
            case "serve":
                return _serve(cfg, args.host, args.port, args.minutes)
            case "publish":
                return publish.run(cfg, args.dry_run, production=args.production, unattended=args.unattended,
                                   force=args.force)
    except (FileNotFoundError, publish.NotReady) as exc:
        print(exc)
        return 1
    return 2


def _build(cfg: Config) -> int:
    result = build.run(cfg)
    print(f"Built {result['pages']} pages ({result['shows']} shows, {result['newsletters']} newsletters) "
          f"into {cfg.site}")
    for problem in result["problems"]:
        print("  problem:", problem)
    return 0


def _loop(cfg: Config, minutes: float) -> int:
    """Builds on a timer, and at once when the parish's words, pictures or the templates change."""
    while True:
        seen = _fingerprint(cfg)
        try:
            result = build.run(cfg)
            print(time.strftime("%Y-%m-%dT%H:%M:%S"), f"built {result['pages']} pages",
                  *(f"| {p}" for p in result["problems"]), flush=True)
        except Exception as exc:  # noqa: BLE001 - keep serving the last good build; say what went wrong
            print(time.strftime("%Y-%m-%dT%H:%M:%S"), "build failed:", repr(exc), flush=True)
        until = time.monotonic() + max(60.0, minutes * 60)
        while time.monotonic() < until and _fingerprint(cfg) == seen:
            time.sleep(5)


def _fingerprint(cfg: Config) -> frozenset:
    """Changes when anything the site is built from changes on this computer."""
    watched = (cfg.content, cfg.parish or cfg.data / "content", cfg.media, HERE / "templates", HERE / "static")
    found = set()
    for folder in watched:
        for path in folder.rglob("*"):
            try:
                stat = path.stat()
                found.add((str(path), stat.st_mtime_ns, stat.st_size))
            except OSError:                      # gone between the listing and the look
                pass
    return frozenset(found)


def _serve(cfg: Config, host: str, port: int, minutes: float) -> int:
    from . import serve
    httpd = serve.server(cfg, host, port)
    threading.Thread(target=_loop, args=(cfg, minutes), daemon=True).start()
    print(f"The site is at http://{host}:{port}{cfg.root}/ (Ctrl+C stops it)", flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0
