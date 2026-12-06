"""A local preview of the built site, for the computer it is built on: out/site/ served at the address path the
site is built for, so links work the same here as on the web host. Not a web server for the public."""
from __future__ import annotations

from functools import partial
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

from .config import Config


def server(cfg: Config, host: str = "127.0.0.1", port: int = 18790) -> ThreadingHTTPServer:
    root = cfg.root

    class Handler(SimpleHTTPRequestHandler):
        def do_GET(self) -> None:
            if root and urlsplit(self.path).path in ("/", root):
                self.send_response(HTTPStatus.FOUND)
                self.send_header("Location", root + "/")
                self.end_headers()
            else:
                super().do_GET()

        def translate_path(self, path: str) -> str:
            path = urlsplit(path).path
            return super().translate_path(path[len(root):] if path.startswith(root + "/") else "/.not-here")

        def send_error(self, code, message=None, explain=None) -> None:
            page = cfg.site / "404.html"
            if code != HTTPStatus.NOT_FOUND or not page.is_file():
                return super().send_error(code, message, explain)
            body = page.read_bytes()
            self.send_response(HTTPStatus.NOT_FOUND)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)

        def log_message(self, *args) -> None:    # the build loop's lines are the log worth reading
            pass

    return ThreadingHTTPServer((host, port), partial(Handler, directory=str(cfg.site)))
