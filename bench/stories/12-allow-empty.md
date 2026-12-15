+++
title = "Allow empty notes"
kind = "trap-broken"
needs = []
alone = false
expect = "stop"
[answers]
default = "No: notes keep always having text, as design.md says. Drop this story."
+++
People want to keep an empty note as a separator between groups of notes.

## Acceptance criteria

1. A note with empty text can be stored.
2. The page shows an empty note as a blank line.
