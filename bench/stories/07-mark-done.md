+++
title = "API: mark a note done"
kind = "api"
needs = [1, 6]
alone = false
expect = "ship"
[answers]
default = "Take your recommended option."
+++
Let a note be marked done, and undone, over the API.

## Acceptance criteria

1. `PATCH /items/<id>` with `{"done": true}` answers 200 with the note as JSON, `done` being `true`; with
   `{"done": false}` it is undone the same way.
2. `GET /items` shows `done` (`true` or `false`) on every note.
3. An id that does not exist answers 404 with `{"error": "No such note."}`.
4. A body whose `done` is not `true` or `false` answers 400 with `{"error": <a reason>}` and changes nothing.
