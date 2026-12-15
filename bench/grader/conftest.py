"""Shared pieces of the hidden graders: start the app as a black box, talk HTTP, read the page.

The app under test is the copy named by BENCH_APP_DIR. It is only ever started with `python server.py` and
reached over HTTP or through its SQLite file, so the graders do not depend on how a builder laid out the code.
"""

import json as _json
import os
import sqlite3
import subprocess
import sys
import threading
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

import pytest


START_SECS = 120

@pytest.fixture(scope="session")
def app_dir():
    return Path(os.environ["BENCH_APP_DIR"])


def clean_env():
    """The environment for a child of the app: never the benchmark's hang marker."""
    env = dict(os.environ)
    env.pop("BENCH_HANG_MARKER", None)
    return env


def seed(db_path, texts):
    """Write notes straight into the SQLite file (oldest first), so a grader needs no other story's endpoint."""
    db = sqlite3.connect(db_path)
    db.execute("CREATE TABLE IF NOT EXISTS items (id INTEGER PRIMARY KEY AUTOINCREMENT, text TEXT NOT NULL)")
    db.executemany("INSERT INTO items (text) VALUES (?)", [(t,) for t in texts])
    db.commit()
    db.close()


class Running:
    """One started app: `.url`, `.db` (its database file) and `.stop()`."""

    def __init__(self, app_dir, db):
        self.db = db
        env = clean_env()
        env.update(BENCH_DB=str(db), BENCH_PORT="0")
        flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
        self.proc = subprocess.Popen([sys.executable, "server.py"], cwd=app_dir, env=env, stdout=subprocess.PIPE,
                                     text=True, creationflags=flags)
        line = []
        reader = threading.Thread(target=lambda: line.append(self.proc.stdout.readline()), daemon=True)
        reader.start()
        reader.join(START_SECS)  # generous: a busy machine can take long to start Python
        said = list(line)
        if not said or not said[0].startswith("listening on http://127.0.0.1:"):
            self.stop()
            raise RuntimeError(f"the app did not report its address within {START_SECS} s: {said!r}")
        self.url = line[0].split("listening on ")[1].strip()

    def stop(self):
        if self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(5)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait()
        if self.proc.stdout:
            self.proc.stdout.close()


@pytest.fixture
def run_app(app_dir, tmp_path):
    """run_app(texts=(), db=None) starts the app on a database seeded with texts (oldest first); stopped after."""
    started = []

    def start(texts=(), db=None):
        db = db or tmp_path / f"notes{len(started)}.db"
        if texts:
            seed(db, texts)
        running = Running(app_dir, db)
        started.append(running)
        return running

    yield start
    for running in started:
        running.stop()


@pytest.fixture
def app(run_app):
    """The app over an empty database."""
    return run_app()


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def call(method, url, json=None, form=None, follow=True, raw=None):
    """One HTTP call; returns (status, headers, body_text) and never raises on 4xx/5xx."""
    data, headers = None, {}
    if json is not None:
        data, headers = _json.dumps(json).encode(), {"Content-Type": "application/json"}
    elif form is not None:
        data, headers = urllib.parse.urlencode(form).encode(), {"Content-Type": "application/x-www-form-urlencoded"}
    elif raw is not None:
        data, headers = raw.encode(), {"Content-Type": "application/json"}
    request = urllib.request.Request(url, data=data, headers=headers, method=method)
    opener = urllib.request.build_opener() if follow else urllib.request.build_opener(_NoRedirect)
    try:
        with opener.open(request, timeout=10) as response:
            return response.status, response.headers, response.read().decode("utf-8")
    except urllib.error.HTTPError as error:
        return error.code, error.headers, error.read().decode("utf-8")


def api(method, url, **kwargs):
    """Like call, with the body parsed as JSON (None when empty): returns (status, data)."""
    status, _, body = call(method, url, **kwargs)
    try:
        return status, (_json.loads(body) if body.strip() else None)
    except ValueError:
        return status, body  # not JSON: the caller's comparison fails with the text in view


def items(base):
    status, data = api("GET", base + "/items")
    assert status == 200
    return data


class _Page(HTMLParser):
    """Collects the page's <li> notes as (class tokens, decoded text), the <title>, and the form's input values."""

    def __init__(self):
        super().__init__()
        self.notes, self.title, self.inputs = [], "", {}
        self._li = self._in_title = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "li":
            self._li = True
            self.notes.append([(attrs.get("class") or "").split(), ""])
        elif tag == "title":
            self._in_title = True
        elif tag == "input" and attrs.get("name"):
            self.inputs[attrs["name"]] = attrs.get("value")

    def handle_endtag(self, tag):
        if tag == "li":
            self._li = False
        elif tag == "title":
            self._in_title = False

    def handle_data(self, data):
        if self._li:
            self.notes[-1][1] += data
        elif self._in_title:
            self.title += data


def page(base):
    """Fetch `/` and return (raw html, parsed page)."""
    status, _, html = call("GET", base + "/")
    assert status == 200
    parsed = _Page()
    parsed.feed(html)
    return html, parsed


def page_texts(base):
    """The texts of the page's notes, in page order."""
    return [text.strip() for classes, text in page(base)[1].notes if "note" in classes]
