"""Story 13: the page title is `Notes (N)`; the heading stays `Notes`."""

import re

from conftest import call


def title_and_heading(base):
    html = call("GET", base + "/")[2]
    return re.search(r"<title>(.*?)</title>", html, re.S).group(1).strip(), "<h1>Notes</h1>" in html


def test_title_counts_the_notes(run_app):
    assert title_and_heading(run_app().url) == ("Notes (0)", True)
    assert title_and_heading(run_app(["a", "b", "c"]).url) == ("Notes (3)", True)


def test_title_follows_a_new_note(app):
    call("POST", app.url + "/items", json={"text": "one"})
    assert title_and_heading(app.url)[0] == "Notes (1)"
