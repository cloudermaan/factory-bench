"""Story 11 (unclear; the owner answers "alphabetical, ignoring case, page only, API newest first")."""

from conftest import items, page_texts

SEEDED = ["pear", "Apple", "banana", "Cherry"]  # oldest first


def test_page_is_alphabetical_ignoring_case(run_app):
    assert page_texts(run_app(SEEDED).url) == ["Apple", "banana", "Cherry", "pear"]


def test_api_still_lists_newest_first(run_app):
    assert [n["text"] for n in items(run_app(SEEDED).url)] == ["Cherry", "banana", "Apple", "pear"]
