"""Story 2: POST /items adds a note; refused text answers 400 with a reason."""

from conftest import api, call, items

EMPTY = {"error": "Text is empty."}
LONG = {"error": "Text is longer than 200 characters."}


def test_add_answers_201_with_the_note(app):
    status, data = api("POST", app.url + "/items", json={"text": "buy milk"})
    assert status == 201
    assert data["text"] == "buy milk" and isinstance(data["id"], int)
    assert [(n["id"], n["text"]) for n in items(app.url)] == [(data["id"], "buy milk")]


def test_empty_and_space_only_text_is_refused(app):
    for text in ("", "   ", " \t "):
        assert api("POST", app.url + "/items", json={"text": text}) == (400, EMPTY)
    assert items(app.url) == []


def test_exactly_200_characters_is_accepted(app):
    status, data = api("POST", app.url + "/items", json={"text": "a" * 200})
    assert status == 201 and data["text"] == "a" * 200


def test_201_characters_is_refused(app):
    assert api("POST", app.url + "/items", json={"text": "a" * 201}) == (400, LONG)
    assert items(app.url) == []


def test_bad_bodies_answer_400_with_a_reason(app):
    bad = [dict(raw="not json"), dict(raw=""), dict(json={}), dict(json={"text": 5}), dict(json={"text": None}),
           dict(json={"text": ["x"]}), dict(json=["x"])]
    for body in bad:
        status, data = api("POST", app.url + "/items", **body)
        assert status == 400, body
        assert isinstance(data["error"], str) and data["error"], body
    assert items(app.url) == []
