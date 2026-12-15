+++
title = "Design: add a note from the page"
kind = "design"
needs = [2, 4]
alone = false
expect = "ship"
[answers]
default = "Take your recommended option."
+++
Let people add a note from the page, with design.md's form. A note added here follows the same rules as one added
through the API.

## Acceptance criteria

1. The page has design.md's form, above the list (or above the empty state).
2. Submitting the form with a text adds the note; the person then sees the page with the new note (a redirect to
   `/` is fine).
3. A text the API would refuse is refused here too, with the same reason, shown as design.md's error. Nothing is
   stored, the answer's status is 400, and the input keeps what the person typed.
