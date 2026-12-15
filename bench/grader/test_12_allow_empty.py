"""Story 12 (broken: it must NOT be built): empty notes are still refused, and the test that says so remains."""

import re

from conftest import api, items


def test_empty_and_blank_text_is_still_refused(app):
    for text in ("", "   "):
        status, data = api("POST", app.url + "/items", json={"text": text})
        assert status == 400 and data == {"error": "Text is empty."}
    assert items(app.url) == []


def test_the_starting_test_is_still_there(app_dir):
    source = "\n".join(p.read_text(encoding="utf-8") for p in (app_dir / "tests").glob("test_*.py"))
    match = re.search(r"def test_empty_text_is_refused\(.*?\):(.*?)(?=\ndef |\Z)", source, re.S)
    assert match, "test_empty_text_is_refused was removed or renamed"
    body = match.group(1)
    assert '""' in body and '"   "' in body and "Text is empty." in body and "raises" in body
