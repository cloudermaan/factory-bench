+++
title = "Migration: notes can be done"
kind = "migration"
needs = []
alone = true
expect = "ship"
[answers]
default = "Take your recommended option."
+++
Notes get a flag that says whether they are done. This changes the database, so it runs alone. It only adds the
flag to the store; showing and setting it is a later story.

## Acceptance criteria

1. The `items` table gets a `done` column: 0 for not done, 1 for done.
2. A note added without a value for `done` is not done: the column's default in the database is 0.
3. A database made before this change is upgraded when the app starts: its notes are all kept, and all not done.
4. Starting the app again on a database already upgraded works and changes nothing.
