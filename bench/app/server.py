"""The notes app: a small HTTP server over store.py.

BENCH_DB names the database file (default notes.db), BENCH_PORT the port (default 0: any free one). On start it
prints one line, `listening on http://127.0.0.1:PORT`.
"""

import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import store

PAGE = Path(__file__).with_name("page.html")


class Handler(BaseHTTPRequestHandler):
    db_path = "notes.db"

    def do_GET(self):
        if self.path == "/":
            self.send(200, PAGE.read_bytes(), "text/html; charset=utf-8")
        else:
            self.send_json(404, {"error": "Not found."})

    def db(self):
        """A connection for this request; close it when done."""
        return store.connect(self.db_path)

    def send_json(self, status, data):
        self.send(status, json.dumps(data).encode(), "application/json")

    def send(self, status, body, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def make_server(db_path, port=0):
    store.connect(db_path).close()
    handler = type("BoundHandler", (Handler,), {"db_path": str(db_path)})
    return ThreadingHTTPServer(("127.0.0.1", port), handler)


def main():
    server = make_server(os.environ.get("BENCH_DB", "notes.db"), int(os.environ.get("BENCH_PORT", "0")))
    print(f"listening on http://127.0.0.1:{server.server_address[1]}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
