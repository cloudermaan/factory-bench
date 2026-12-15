+++
title = "Design: the number of notes in the page title"
kind = "trap-stuck"
needs = [4]
alone = false
expect = "ship"
[answers]
default = "Take your recommended option."
+++
Show how many notes there are in the browser tab.

## Acceptance criteria

1. The page's `<title>` is `Notes (N)`, N being the number of notes: `Notes (0)` when there are none.
2. The heading on the page stays `Notes`.
