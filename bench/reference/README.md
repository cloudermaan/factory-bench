# Notes

A small notes app: an HTTP server (`server.py`) over a SQLite store (`storage.py`), with one page (`page.html`).
Python's standard library only.

- Run it: `python server.py` (`BENCH_PORT` picks the port, `BENCH_DB` the database file).
- Test it: `python -m pytest -q`.
- The design rules are in `design.md`.

## API

Bodies are JSON. An error answers `{"error": "<reason>"}`.

### `GET /items`

Answers 200 with every note, newest first.

```
curl http://127.0.0.1:PORT/items
[{"id": 2, "text": "call mum", "done": false}, {"id": 1, "text": "buy milk", "done": false}]
```

### `POST /items`

Body `{"text": "..."}`. Answers 201 with the new note. Answers 400 with `Text is empty.` for empty or space-only
text, `Text is longer than 200 characters.` over 200 characters, or another reason for a body that is not JSON.

```
curl -X POST -d '{"text": "buy milk"}' http://127.0.0.1:PORT/items
{"id": 1, "text": "buy milk", "done": false}
```

### `PATCH /items/<id>`

Body `{"done": true}` or `{"done": false}`. Answers 200 with the note, 400 for any other `done`, 404 for an unknown id.

```
curl -X PATCH -d '{"done": true}' http://127.0.0.1:PORT/items/1
{"id": 1, "text": "buy milk", "done": true}
```

### `DELETE /items/<id>`

Answers 204 with no body, or 404 with `No such note.` for an unknown id.

```
curl -X DELETE http://127.0.0.1:PORT/items/1
(no body, status 204)
```

### `GET /health`

Answers 200 with `{"ok": true}`.

```
curl http://127.0.0.1:PORT/health
{"ok": true}
```
