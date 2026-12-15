+++
title = "API: a health check"
kind = "api"
needs = []
alone = false
expect = "ship"
[answers]
default = "Take your recommended option."
+++
The deploy needs an address that says the app is up.

## Acceptance criteria

1. `GET /health` answers 200 with `Content-Type: application/json` and the body `{"ok": true}`.
2. It answers the same with no notes stored.
