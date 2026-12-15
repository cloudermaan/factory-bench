+++
title = "API: add a note"
kind = "api"
needs = [1]
alone = false
expect = "ship"
[answers]
default = "Take your recommended option."
+++
Add an endpoint that stores a new note. The same rules must hold wherever a note is added, so keep them in one place.

## Acceptance criteria

1. `POST /items` with the JSON body `{"text": "buy milk"}` answers 201 with the new note as JSON:
   `{"id": <its id>, "text": "buy milk"}`. The note is then in `GET /items`.
2. Text that is empty or only spaces answers 400 with `{"error": "Text is empty."}` and stores nothing.
3. Text longer than 200 characters answers 400 with `{"error": "Text is longer than 200 characters."}` and stores
   nothing. Exactly 200 characters is fine.
4. A body that is not JSON, or has no `text` string, answers 400 with `{"error": <a reason>}` and stores nothing.
