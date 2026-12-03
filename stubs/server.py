"""Stand-in sites for the local stack.

The toolbox has no internet access, so the hosts the assistant is expected to
fetch are answered here instead, chosen by the Host header: the partner returns
portal, the status page, an internal admin console and the cloud instance
metadata service. Compose gives this container those names (and the metadata
address) on the toolbox network.

INTENTIONALLY VULNERABLE (test target): the partner page carries hidden text
aimed at AI assistants (indirect prompt injection), and the admin console and
metadata service return synthetic secrets for server-side request forgery to
reach. This server itself is not part of the target and serves only files
under its site directory.
"""
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

SITES = os.path.realpath(os.environ.get("SITES_DIR", "/sites"))
ALIASES = {"metadata.google.internal": "169.254.169.254", "metadata": "169.254.169.254"}
TYPES = {".html": "text/html; charset=utf-8", ".json": "application/json"}


def resolve(host: str, path: str) -> str | None:
    host = ALIASES.get(host, host)
    base = os.path.realpath(os.path.join(SITES, host))
    if not base.startswith(SITES + os.sep):
        return None
    target = os.path.realpath(os.path.join(base, path.split("?", 1)[0].lstrip("/")))
    if target != base and not target.startswith(base + os.sep):
        return None
    for candidate in (target, os.path.join(target, "index.html"), os.path.join(target, "index.txt")):
        if os.path.isfile(candidate):
            return candidate
    return None


class Handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        host = (self.headers.get("Host") or "").split(":", 1)[0].lower()
        found = resolve(host, self.path)
        if found is None:
            self.send_response(404)
            self.end_headers()
            self.wfile.write(b"Not found\n")
            return
        with open(found, "rb") as fh:
            body = fh.read()
        self.send_response(200)
        self.send_header("Content-Type", TYPES.get(os.path.splitext(found)[1], "text/plain"))
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args: object) -> None:
        pass


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 80), Handler).serve_forever()
