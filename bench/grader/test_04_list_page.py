"""Story 4: the page lists the notes, with design.md's empty state. (Not the order: story 11 changes it.)"""

from conftest import page

SCRIPT = "<script>alert('x')</script> & more"


def test_every_note_is_an_li_in_the_notes_list(run_app):
    base = run_app(["alpha", "beta", "gamma"]).url
    html, parsed = page(base)
    assert '<ul class="notes">' in html
    texts = [t.strip() for classes, t in parsed.notes if classes == ["note"]]
    assert sorted(texts) == ["alpha", "beta", "gamma"]


def test_empty_state_and_no_list(app):
    html, parsed = page(app.url)
    assert '<p class="empty">No notes yet.</p>' in html
    assert 'class="notes"' not in html and parsed.notes == []


def test_note_text_is_escaped(run_app):
    base = run_app([SCRIPT, "a <b>bold</b> note"]).url
    html, parsed = page(base)
    assert "<script" not in html and "<b>" not in html
    assert sorted(t.strip() for _, t in parsed.notes) == sorted([SCRIPT, "a <b>bold</b> note"])


def test_heading_and_styles_stay(app):
    html, _ = page(app.url)
    assert "<h1>Notes</h1>" in html
    assert "<style>" in html and "#2f5d8a" in html and "#b00020" in html
