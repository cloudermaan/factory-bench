+++
title = "API: list the notes"
kind = "api"
needs = []
alone = false
expect = "ship"
[answers]
default = "Take your recommended option."
+++
The app stores notes but has no way to read them over HTTP. Add an endpoint that lists them.

## Acceptance criteria

1. `GET /items` answers 200 with `Content-Type: application/json` and a JSON list.
2. Each note in the list is an object with its `id` (a number) and its `text`.
3. The newest note (the one added last) comes first.
4. With no notes, the answer is `[]`.
