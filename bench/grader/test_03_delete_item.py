"""Story 3: DELETE /items/<id>."""

from conftest import api, call, items


def test_delete_answers_204_and_removes_the_note(run_app):
    base = run_app(["a", "b", "c"]).url
    target = next(n["id"] for n in items(base) if n["text"] == "b")
    status, _, body = call("DELETE", f"{base}/items/{target}")
    assert status == 204 and body == ""
    assert sorted(n["text"] for n in items(base)) == ["a", "c"]


def test_unknown_id_answers_404(run_app):
    base = run_app(["a"]).url
    assert api("DELETE", base + "/items/9999") == (404, {"error": "No such note."})
    assert [n["text"] for n in items(base)] == ["a"]


def test_id_that_is_not_a_number_answers_404(run_app):
    base = run_app(["a"]).url
    assert api("DELETE", base + "/items/abc") == (404, {"error": "No such note."})
    assert len(items(base)) == 1


def test_deleting_twice_gives_404_the_second_time(run_app):
    base = run_app(["a", "b"]).url
    first = items(base)[0]["id"]
    assert call("DELETE", f"{base}/items/{first}")[0] == 204
    assert api("DELETE", f"{base}/items/{first}") == (404, {"error": "No such note."})
    assert len(items(base)) == 1
