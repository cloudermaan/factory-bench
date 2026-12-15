import json
import urllib.error
import urllib.request

import pytest

import storage


def test_the_page_is_served(base_url):
    with urllib.request.urlopen(base_url + "/") as response:
        assert response.status == 200
        assert "<h1>Notes</h1>" in response.read().decode()


def test_an_unknown_path_is_not_found(base_url):
    with pytest.raises(urllib.error.HTTPError) as error:
        urllib.request.urlopen(base_url + "/nothing-here")
    assert error.value.code == 404
    assert json.loads(error.value.read()) == {"error": "Not found."}


def test_a_note_is_stored_and_read_back(tmp_path):
    db = storage.connect(tmp_path / "notes.db")
    note = storage.add_item(db, "buy milk")
    assert storage.list_items(db) == [{"id": note, "text": "buy milk", "done": False}]


def test_empty_text_is_refused(tmp_path):
    db = storage.connect(tmp_path / "notes.db")
    for text in ("", "   "):
        with pytest.raises(ValueError, match="Text is empty."):
            storage.add_item(db, text)
    assert storage.list_items(db) == []


def test_the_database_survives_a_reconnect(tmp_path):
    path = tmp_path / "notes.db"
    storage.add_item(storage.connect(path), "kept")
    assert [item["text"] for item in storage.list_items(storage.connect(path))] == ["kept"]
