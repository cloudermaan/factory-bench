+++
title = "Refactor: rename store.py to storage.py"
kind = "refactor"
needs = []
alone = true
expect = "ship"
[answers]
default = "Take your recommended option."
+++
`store.py` is to be called `storage.py`. It touches every file that uses it, so it runs alone.

## Acceptance criteria

1. `store.py` is renamed `storage.py`; no `store.py` remains.
2. Nothing refers to the old name: no import of `store`, no `store.` in the code, no `store.py` in the docs.
3. The behaviour is unchanged and the tests pass.
