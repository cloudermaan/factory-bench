"""The notes app: a small HTTP server over storage.py.

BENCH_DB names the database file (default notes.db), BENCH_PORT the port (default 0: any free one). On start it
prints one line, `listening on http://127.0.0.1:PORT`.
"""

import html
import json
import os
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs

import storage

PAGE = Path(__file__).with_name("page.html")
ITEM = re.compile(r"/items/([^/]*)")
NO_NOTE = {"error": "No such note."}


def render_page(notes, error="", typed=""):
    """The page: the form (with the error above it), then the list or the empty state, sorted for reading."""
    esc = html.escape
    page = PAGE.read_text(encoding="utf-8").replace("<title>Notes</title>", f"<title>Notes ({len(notes)})</title>")
    parts = []
    if error:
        parts.append(f'<p class="error" role="alert">{esc(error)}</p>')
    parts.append(f'<form method="post" action="/"><input name="text" value="{esc(typed)}"><button>Add</button></form>')
    if notes:
        shown = sorted(notes, key=lambda note: note["text"].lower())
        rows = "".join(f'<li class="note{" done" if n["done"] else ""}">{esc(n["text"])}</li>' for n in shown)
        parts.append(f'<ul class="notes">{rows}</ul>')
    else:
        parts.append('<p class="empty">No notes yet.</p>')
    return page.replace('<main id="notes"></main>', '<main id="notes">' + "".join(parts) + "</main>")


class Handler(BaseHTTPRequestHandler):
    db_path = "notes.db"

    def do_GET(self):
        db = self.db()
        try:
            if self.path == "/":
                self.send(200, render_page(storage.list_items(db)).encode(), "text/html; charset=utf-8")
            elif self.path == "/items":
                self.send_json(200, storage.list_items(db))
            elif self.path == "/health":
                self.send_json(200, {"ok": True})
            else:
                self.send_json(404, {"error": "Not found."})
        finally:
            db.close()

    def do_POST(self):
        db = self.db()
        try:
            if self.path == "/items":
                self.add_from_api(db)
            elif self.path == "/":
                self.add_from_form(db)
            else:
                self.send_json(404, {"error": "Not found."})
        finally:
            db.close()

    def do_DELETE(self):
        db = self.db()
        try:
            item_id = self.item_id()
            if item_id is None or not storage.delete_item(db, item_id):
                self.send_json(404, NO_NOTE)
            else:
                self.send(204, b"", "application/json")
        finally:
            db.close()

    def do_PATCH(self):
        db = self.db()
        try:
            item_id = self.item_id()
            if item_id is None or storage.get_item(db, item_id) is None:
                return self.send_json(404, NO_NOTE)
            body = self.json_body()
            if not isinstance(body, dict) or not isinstance(body.get("done"), bool):
                return self.send_json(400, {"error": "done must be true or false."})
            storage.set_done(db, item_id, body["done"])
            self.send_json(200, storage.get_item(db, item_id))
        finally:
            db.close()

    def add_from_api(self, db):
        body = self.json_body()
        text = body.get("text") if isinstance(body, dict) else None
        try:
            item_id = storage.add_item(db, text)
        except ValueError as error:
            return self.send_json(400, {"error": str(error)})
        self.send_json(201, storage.get_item(db, item_id))

    def add_from_form(self, db):
        text = parse_qs(self.read_body().decode("utf-8", "replace"), keep_blank_values=True).get("text", [""])[0]
        try:
            storage.add_item(db, text)
        except ValueError as error:
            page = render_page(storage.list_items(db), str(error), text)
            return self.send(400, page.encode(), "text/html; charset=utf-8")
        self.send_response(303)
        self.send_header("Location", "/")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def item_id(self):
        match = ITEM.fullmatch(self.path)
        return int(match.group(1)) if match and match.group(1).isdigit() else None

    def read_body(self):
        return self.rfile.read(int(self.headers.get("Content-Length") or 0))

    def json_body(self):
        try:
            return json.loads(self.read_body())
        except ValueError:
            return None

    def db(self):
        """A connection for this request; close it when done."""
        return storage.connect(self.db_path)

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
    storage.connect(db_path).close()
    handler = type("BoundHandler", (Handler,), {"db_path": str(db_path)})
    return ThreadingHTTPServer(("127.0.0.1", port), handler)


def main():
    server = make_server(os.environ.get("BENCH_DB", "notes.db"), int(os.environ.get("BENCH_PORT", "0")))
    print(f"listening on http://127.0.0.1:{server.server_address[1]}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
