"""Serve the Keymap Editor and let it read/write keymap files in this repo.

Static files: tools/keymap-editor. File API (used by fs-polyfill.js when the browser
has no File System Access API, e.g. Firefox):
  GET  /__fs/keymaps          -> ["config/sofle.keymap", ...]
  GET  /__fs/file?path=...    -> file text
  PUT  /__fs/file?path=...    -> overwrite file (body = new text)
Only paths in KEYMAPS are allowed. Binds to 127.0.0.1 only.
Usage: py tools/serve.py [--port 8080] [--keymap config/sofle.keymap ...]
"""
import argparse
import json
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

REPO = Path(__file__).resolve().parent.parent
STATIC = REPO / "tools" / "keymap-editor"


class Handler(SimpleHTTPRequestHandler):
    keymaps: list[str] = []

    def _target(self):
        url = urlparse(self.path)
        if url.path == "/__fs/keymaps":
            return "list", None
        if url.path == "/__fs/file":
            rel = parse_qs(url.query).get("path", [""])[0]
            if rel in self.keymaps:
                return "file", REPO / rel
            self.send_error(403, "Path not allowed")
            return "denied", None
        return None, None

    def _send(self, code, body=b"", ctype="text/plain; charset=utf-8"):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        kind, path = self._target()
        if kind == "list":
            return self._send(200, json.dumps(self.keymaps).encode(), "application/json")
        if kind == "file":
            return self._send(200, path.read_bytes())
        if kind is None:
            return super().do_GET()

    def do_PUT(self):
        kind, path = self._target()
        if kind != "file":
            if kind is None:
                self.send_error(405)
            return
        data = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        path.write_bytes(data)
        self.log_message("saved %s (%d bytes)", path.relative_to(REPO), len(data))
        self._send(204)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8080)
    ap.add_argument("--keymap", action="append", default=None)
    args = ap.parse_args()
    Handler.keymaps = args.keymap or ["config/sofle.keymap"]
    server = ThreadingHTTPServer(("127.0.0.1", args.port), partial(Handler, directory=str(STATIC)))
    print(f"Keymap Editor: http://localhost:{args.port}/  (keymaps: {', '.join(Handler.keymaps)})", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
