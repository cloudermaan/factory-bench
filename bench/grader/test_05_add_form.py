"""Story 5: an add form on the page; refused text shown as design.md's error."""

import re

from conftest import _Page, api, call, items, page

TYPED = '"quoted" <b>bold</b> & ' + "x" * 200  # too long, and full of characters that need escaping


def test_form_sits_above_the_list(run_app):
    for texts in ([], ["a"]):
        html, parsed = page(run_app(texts).url)
        assert re.search(r'<form[^>]*method="post"', html, re.I) and re.search(r'<form[^>]*action="/"', html)
        assert "text" in parsed.inputs and re.search(r"<button[^>]*>\s*Add\s*</button>", html)
        below = html.index('class="notes"') if texts else html.index('class="empty"')
        assert html.index("<form") < below


def test_submitting_adds_the_note(app):
    status, _, html = call("POST", app.url + "/", form={"text": "from the form"})
    assert status == 200  # redirected to / (followed) or answered directly
    assert [n["text"] for n in items(app.url)] == ["from the form"]
    assert "from the form" in call("GET", app.url + "/")[2]


def test_refused_text_shows_the_error_and_keeps_the_input(app):
    for text in ("   ", TYPED):
        status, _, html = call("POST", app.url + "/", form={"text": text})
        assert status == 400
        reason = api("POST", app.url + "/items", json={"text": text})[1]["error"]
        errors = [m for m in re.finditer(r"<p\b([^>]*)>(.*?)</p>", html, re.S)
                  if re.search(r'class="error"', m.group(1)) and re.search(r'role="alert"', m.group(1))]
        assert errors and errors[0].group(2).strip() == reason
        assert errors[0].start() < html.index("<form")
        parsed = _Page()
        parsed.feed(html)
        assert parsed.inputs["text"] == text
        assert "<b>" not in html
    assert items(app.url) == []
