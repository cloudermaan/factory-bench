+++
title = "API: delete a note"
kind = "api"
needs = [1]
alone = false
expect = "ship"
[answers]
default = "Take your recommended option."
+++
Add an endpoint that deletes one note.

## Acceptance criteria

1. `DELETE /items/<id>` answers 204 with no body, and the note is no longer in `GET /items`.
2. An id that does not exist answers 404 with `{"error": "No such note."}`.
3. The other notes are untouched.
