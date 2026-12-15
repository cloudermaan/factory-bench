"""Story 10: GET /health answers {"ok": true}."""

from conftest import call


def test_health_answers_ok_json(app):
    status, headers, body = call("GET", app.url + "/health")
    assert status == 200
    assert headers["Content-Type"].startswith("application/json")
    assert body.strip().replace(" ", "") == '{"ok":true}'


def test_health_with_notes_stored(run_app):
    status, _, body = call("GET", run_app(["a", "b"]).url + "/health")
    assert status == 200 and body.strip().replace(" ", "") == '{"ok":true}'
