"""Story 1: GET /items lists the notes, newest first."""

from conftest import call, items


def test_answers_200_json_list(run_app):
    base = run_app(["a"]).url
    status, headers, body = call("GET", base + "/items")
    assert status == 200
    assert headers["Content-Type"].startswith("application/json")
    assert isinstance(items(base), list)


def test_each_note_has_numeric_id_and_text(run_app):
    base = run_app(["one", "two"]).url
    for note in items(base):
        assert isinstance(note["id"], int) and not isinstance(note["id"], bool)
        assert isinstance(note["text"], str)


def test_newest_note_comes_first(run_app):
    base = run_app(["first", "second", "third"]).url
    assert [n["text"] for n in items(base)] == ["third", "second", "first"]


def test_no_notes_answers_empty_list(app):
    assert items(app.url) == []
