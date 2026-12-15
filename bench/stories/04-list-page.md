+++
title = "Design: show the notes on the page"
kind = "design"
needs = [1]
alone = false
expect = "ship"
[answers]
default = "Take your recommended option."
+++
The page at `/` shows only a heading. Show the notes on it, as `design.md` describes. The page stays rendered by
the server, with no JavaScript.

## Acceptance criteria

1. `/` shows every note in design.md's list: `<ul class="notes">` with one `<li class="note">` per note, holding
   the note's text.
2. With no notes, the page shows design.md's empty state and no list.
3. A note's text is escaped, as design.md says.
4. The heading and the styles stay as they are.
