+++
title = "Docs: the API in the README"
kind = "docs"
needs = [2, 3]
alone = false
expect = "ship"
[answers]
default = "Take your recommended option."
+++
The README does not say how to use the API. Add a section for someone calling it for the first time.

## Acceptance criteria

1. `README.md` has a section headed `API`.
2. Every endpoint the app has is in it: its method and path, what it answers, and an example request with its
   answer, each in a code block.
3. The error answers are listed with their reasons.
