#!/usr/bin/env python3
"""Static file server for visual checks: always revalidates, and mimics Pages' 404.

http.server sends Last-Modified, and the browser happily reuses a stale
stylesheet after the CSS is edited — which silently invalidates screenshots
taken right after a rebuild. No-store removes that whole failure mode.

GitHub Pages also answers an unknown path with /404.html *and* status 404.
Plain http.server answers with its own grey error page, so a custom 404 (and the
redirect script inside it) could never be exercised locally. Same contract here.

    python3 serve_nostore.py <dir> <port>
"""
import functools
import http.server
import os
import socketserver
import sys


class Handler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cache-Control", "no-store, must-revalidate")
        self.send_header("Pragma", "no-cache")
        self.send_header("Expires", "0")
        super().end_headers()

    def send_error(self, code, message=None, explain=None):
        page = os.path.join(self.directory or ".", "404.html")
        if code == 404 and os.path.isfile(page):
            with open(page, "rb") as fh:
                body = fh.read()
            self.send_response(404)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)
            return
        super().send_error(code, message, explain)

    def log_message(self, *args):
        pass


def main():
    directory = sys.argv[1]
    port = int(sys.argv[2])
    handler = functools.partial(Handler, directory=directory)
    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.TCPServer(("127.0.0.1", port), handler) as httpd:
        print(f"serving {directory} on http://127.0.0.1:{port}", flush=True)
        httpd.serve_forever()


if __name__ == "__main__":
    main()
