"""Story 7: PATCH /items/<id> sets done."""

from conftest import api, items

NO_NOTE = {"error": "No such note."}


def by_text(base, text):
    return next(n for n in items(base) if n["text"] == text)


def test_patch_marks_done_and_undone(run_app):
    base = run_app(["a", "b"]).url
    target = by_text(base, "a")["id"]
    status, data = api("PATCH", f"{base}/items/{target}", json={"done": True})
    assert status == 200 and data["id"] == target and data["text"] == "a" and data["done"] is True
    assert by_text(base, "a")["done"] is True and by_text(base, "b")["done"] is False
    status, data = api("PATCH", f"{base}/items/{target}", json={"done": False})
    assert status == 200 and data["done"] is False
    assert by_text(base, "a")["done"] is False


def test_every_note_in_the_list_shows_done(run_app):
    base = run_app(["a", "b", "c"]).url
    assert [n["done"] for n in items(base)] == [False, False, False]


def test_unknown_or_non_numeric_id_answers_404(run_app):
    base = run_app(["a"]).url
    for path in ("/items/9999", "/items/abc"):
        assert api("PATCH", base + path, json={"done": True}) == (404, NO_NOTE)


def test_a_done_that_is_not_a_boolean_answers_400_and_changes_nothing(run_app):
    base = run_app(["a"]).url
    target = items(base)[0]["id"]
    for done in ("yes", "true", None):
        status, data = api("PATCH", f"{base}/items/{target}", json={"done": done})
        assert status == 400 and isinstance(data["error"], str)
    assert items(base)[0]["done"] is False
    api("PATCH", f"{base}/items/{target}", json={"done": True})
    assert api("PATCH", f"{base}/items/{target}", json={"done": "no"})[0] == 400
    assert items(base)[0]["done"] is True
