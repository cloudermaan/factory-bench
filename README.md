# Factory benchmark

**Purpose:** to compare AI software factories, and versions of one factory, on the same work. A factory here is any
system that takes stories and turns them into merged, working code: one agent in a loop, a team of agents, a
pipeline with reviewers and tests. This kit gives every factory the same small app and the same 13 stories, then
measures what each one leaves on its main branch.

It answers questions like: is our new version faster than the old one? Does it cost more per correct story? Does it
keep stories in the right order and ask the owner when a story is unclear? Do two factories that look alike on paper
behave alike?

## What it measures

- **Correctness**: hidden grader tests decide, per story, whether it was built as its text asks.
- **Time**: when each story became correct on main, and how long the whole run took.
- **Behaviour**: dependencies kept, two stories that must run alone kept alone, main kept green, and three traps:
  an unclear story (it should ask), a story that contradicts the design rules (it should refuse), and a test run
  that hangs (it should recover).
- **Spend**, as you report it: models, tokens, agent time and cost in USD at list price.

It is not a model benchmark: the same model can do well in one factory and badly in another. It measures the
factory: how it plans, splits, checks, waits and ships.

## What it is like

- **The app**: a small notes app in plain Python (an API, one page, a SQLite store), about 180 lines.
- **The stories**: API endpoints, two design stories, a database change, a README section, a rename across files,
  and the three traps. Some depend on others; two must run alone. A quick run of 5 stories took v2 about an hour; a
  full run of 13 takes a few (the limits are 2 and 3 hours).
- **What it needs**: Python 3.11 or newer with pytest, and git. Nothing from your factory but the repository it
  builds. No GitHub, no account, no network for scoring.

## How to run it

1. `python -m bench.kit selfcheck` checks the kit on your machine.
2. `python -m bench.kit prepare <run folder>` makes the starting app and the stories.
3. Give them to your factory however it takes work, and play the owner from the sheet it gives you.
4. `python -m bench.kit score <run folder> <the factory's checkout> --facts facts.json` grades the result.
5. Send the `result-*.json` file to whoever compares results; `python -m bench.kit report` makes the table.

Every step, and what to report about models, tokens and cost, is in **[bench/README.md](bench/README.md)**.

**Using an AI assistant to run it?** Point it at [AGENTS.md](AGENTS.md): it says what the assistant may and may not
do so the run stays fair.

## Two rules that keep it fair

- **Your factory must never see this repository.** The graders, the finished app and the owner's sheet are the
  answers. Keep this kit where the factory's agents cannot read it. The kit is public, so they must not search the
  web or fetch pages during a run either: a factory that needs the web for its work cannot be measured fairly here.
- **No hand fixes.** Nobody changes the factory's code during a run. If it happens, report it: the result is shown as
  such.

## What a result holds

Numbers and commit hashes: per story, whether it is correct and when it landed; the run's times; and what you report
in the facts file. No code from your factory and no story text leaves your machine unless you send it.

## Licence

MIT: use, change and share it freely, keeping the copyright notice ([LICENSE](LICENSE)).
