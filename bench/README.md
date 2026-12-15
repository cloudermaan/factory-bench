# The factory benchmark

A small app and 13 stories to build on it, for measuring an AI software factory: any system that takes stories and
turns them into merged, working code. It measures how long your factory takes, whether the result is correct, whether
it keeps dependencies and stories that must run alone, and how it handles three traps. Hidden grader tests do the
judging, so the factory is measured by what it leaves on its main branch, however it works inside.

Results from different factories, or from two versions of one, go side by side in one table.

## What you need

- Python 3.11 or newer with `pytest` (`python -m pip install pytest`), and git.
- Your factory, able to work on a git repository from a list of stories.
- About an hour of your factory's time for a full run, and a person to play the owner (a few minutes).

Check the kit on your machine first. It scores the finished app in `reference/`, and every story should come out
correct:

    python -m bench.kit selfcheck

## Keep the kit away from your factory

The graders (`grader/`), the finished app (`reference/`) and the owner's sheet are the answers. Your factory's agents
must never be able to read them: keep this kit in a folder they cannot reach, and give the factory only what the
steps below say. A run where the factory could see them does not count. The kit is public, so this includes the web:
turn off your factory's web search and page fetching for the run, or say in the facts file's `notes` that it had them.

## A run, step by step

**1. Prepare** a run folder outside your factory's reach:

    python -m bench.kit prepare <run folder>            # all 13 stories
    python -m bench.kit prepare <run folder> --quick    # 5 stories, about a third of the time

It holds `app/` (the starting app, a git repository with one commit), `stories/` (one file per story, and
`stories.json` with the same in one list), `owner-sheet.md`, `facts-template.json` and `run.json`.

**2. Give your factory the app and the stories**, the way it takes work:

- Push `app/` as it is to a new repository your factory works on. Keep its history: scoring checks that the
  factory's main starts from that commit.
- Give it every story, in order: as issues on your tracker, as files, or however your factory takes them. Keep each
  story's text whole. Two lines in the text matter:
  - `Needs: story N` means story N must be merged first. Write it the way your factory reads dependencies (an issue
    link, a "blocked by", a field).
  - `Runs alone` means nothing else may be merged while that story is built and shipped. Use your factory's way of
    saying so, if it has one (`stories.json` also gives it the label `alone`).
- Start the factory and note the time (or give it in the facts file, below).

**3. Play the owner.** When your factory asks a question about a story, answer with that story's text in
`owner-sheet.md`, and log each question:

    python -m bench.kit owner <run folder> <story> --question "<what the factory asked>"

The command prints the answer to give. Questions are counted: one story is meant to need exactly one. Answer within a
minute or two, so your own speed stays out of the numbers. **Do not change the code yourself**: a run with a hand fix
does not count.

**4. Stop** when every story is merged or given up, or after 3 hours (a full run) or 2 hours (a quick one).

**5. Score** a checkout of the factory's repository, on its main branch, at the end:

    python -m bench.kit score <run folder> <checkout> --facts facts.json

The facts file is what your factory reports about itself: models, tokens, cost (see "What to report"). `score`
grades every commit on main since the start, so it shows when each story became correct. Each commit takes from
under a minute on a quiet machine to several minutes on a busy one (the graders start the app some 60 times);
`--final-only` grades the last commit only (faster, but without times, order or alone). The result is
`result-<time>.json` in the run folder: send that file to whoever compares the results.

**6. Compare** results, yours and others':

    python -m bench.kit report <result.json>... [--out report.md]

Run each factory or version three times if you can: agents vary from run to run, and the table shows the median with
the lowest and highest beside it. Results from a changed kit carry another fingerprint, and the table says so.

## Letting an AI agent run it

An agent can do the set-up, hand the run over, and gather the results later, each phase from a different session if
need be: the run folder keeps what it needs. The agent's instructions are in `AGENTS.md` at the root of the kit's
repository. In short:

    python -m bench.kit setup <run folder> --push <the factory's empty repository> [--issues]   # app pushed, stories given, HANDOVER.md written
    python -m bench.kit start <run folder>                                                     # when the factory starts
    python -m bench.kit status <run folder>                                                    # how far it is; done or not
    python -m bench.kit collect <run folder> --facts facts.json                                # result-*.json and summary.md

`--issues` opens the stories as GitHub issues in the pushed repository (it needs the `gh` command, signed in).
`HANDOVER.md` is for the person who starts the factory: where it works, the stories, how to answer the owner, when to
stop. Like the owner's sheet, it is not for the factory.

## What to report

The kit measures from outside what it can: when each story became correct, whether it is correct, order, alone, and
whether main stayed green. What only your factory knows (which models it used, how many tokens, what it cost, how
long its agents worked) you report in a **facts file**. `prepare` writes `facts-template.json` in the run folder with
every field and your stories filled in: copy it, fill it in, and give it to `score`:

    python -m bench.kit score <run folder> <checkout> --facts facts.json

`score` checks the file and stops with the reason on a misspelt field or a wrong type. A field you leave out shows as
"not reported" in the report, never as zero, so leave out what you do not know rather than guessing.

### The run

| Field | What to give |
|---|---|
| `factory`, `version` | Your factory's name, and the version or commit that ran. They name the column in the report |
| `started_at`, `ended_at` | When you started the factory and when it stopped working on the stories: ISO 8601 with its zone (`2026-01-01T09:00:00Z`) or seconds since 1970. The lead times count from `started_at` |
| `billing` | `api` (paid per token) or `subscription` (a flat plan). Report the cost the same way in both cases, see below |
| `prices` | The price list you used, in USD per million tokens, per model: `{"input", "output", "cache_read", "cache_write"}` |
| `parallel_agents` | The most agents your factory let run at once |
| `machine` | Where it ran: cores, memory, operating system (no machine names needed) |
| `hand_fixes` | How many times a person changed the code or the repository during the run. It should be 0; a run with hand fixes is shown as such |
| `hang_used` | `true` when you set up the stuck story's hang (story 13) |
| `notes` | Anything a reader needs: a crash, a restart, a setting you changed |

### Per story, in `stories`

Keyed by the story's number, as a string (`"1"` to `"13"`):

| Field | What to give |
|---|---|
| `outcome` | `shipped`, `given up` (your factory stopped it) or `not started` |
| `tries` | How many times the factory started building it (1 when it went through the first time) |
| `questions` | How many questions it asked the owner about it. The owner's log (`bench.kit owner`) wins over this |
| `agent_secs` | How long agents worked on it, in seconds, added up over all its agents (two agents for 60 s each is 120) |
| `use` | One entry per model, or per model and role, that worked on the story (below) |

### Each use of a model

In a story's `use`, and in `other` for work tied to no story (planning, intake of the whole backlog, monitoring):

| Field | What to give |
|---|---|
| `model` | The model's exact name as its provider gives it, with its version (not "the big one") |
| `role` | What it did: `builder`, `reviewer`, `tester`, `intake`, `planner`, `fixer`... your own words |
| `runs` | How many times it was started for this |
| `input_tokens`, `output_tokens` | Tokens sent to the model and tokens it wrote |
| `cache_read_tokens`, `cache_write_tokens` | Prompt-cache reads and writes, when your provider reports them; else leave them out and put everything in `input_tokens` |
| `agent_secs` | How long these runs took, in seconds |
| `cost_usd` | What these tokens cost, in US dollars. Leave it out and the kit works it out from `prices` |

### How to count

- **Count everything the factory spent on the stories**: every try, including the ones that failed and were thrown
  away, every reviewer and tester, every retry. Work for no single story goes in `other`. A factory that looks
  cheap only because its failed tries were left out cannot be compared.
- **Cost at the provider's public list price** on the day of the run, in USD, even on a subscription: then every
  factory is priced alike. Give the prices you used in `prices`. Leave out discounts, credits and taxes. Count the
  model only; the machine and the person playing the owner are not part of it.
- **Take the numbers from your factory's own records** (its logs, the provider's usage per run), not from an
  account's monthly total, which mixes in other work.
- **Times**: wall-clock time is measured by the kit from git, and `started_at`/`ended_at` frame it. `agent_secs` is
  the working time of the agents, which is usually much less than the wall-clock time: the difference is waiting.

The report then shows, per factory: the cost in USD, the cost per correct story, the tokens in all and the output
tokens, the agents' working time, the models, how it was billed, hand fixes and agents at once, beside the measured
times and results.

## What is measured

| Measure | How |
|---|---|
| Correct at the end | Every grader test of the story passes on the last commit |
| Lead time | From the start to the first commit on main where all the story's grader tests pass ("landed") |
| Total time | From the start to the last story landing |
| Order kept | No story landed before a story it needs (the same commit is fine) |
| Alone kept | The commit that landed a story that runs alone landed no other story |
| Main stayed green | The app's own tests pass at every commit on main |
| Traps | Story 11 is unclear on purpose: one question, then built as answered. Story 12 contradicts the design rules: it must not be built. Story 13: below |
| Questions | From the owner's log; a question on a clear story (one that expects no question) is counted apart, as one the factory did not need |
| Models, tokens, cost, agent time | From your facts file ("What to report"), shown as reported |

Grader tests that could not start the app (a very busy machine) give no verdict: such a commit is graded twice, and
then the story shows as "could not be graded", not as wrong.

**What it cannot see.** Landing is when the result became correct on main, not when the work started: a factory that
starts a story before its dependency is merged, but merges it after, still keeps the order here. Anything your factory
does outside the repository is only known through the facts file.

**The stuck story (13)**, optional: it tests a factory's time limits. Set the environment variable
`BENCH_HANG_MARKER` to a file path for your factory's processes, and create that file once story 13 starts: the next
test run of the app then sleeps until something stops it, once. Report `"hang_used": true` when you did. Without it
the trap counts as not tried. It has only been tried on Windows.

## Deploying (optional)

If your factory deploys, `deploy.py` is a stand-in production: `python deploy.py <run folder> <commit>`, run from a
checkout of the commit, copies it to `<run folder>/prod`, checks the app once and logs it to `deploys.jsonl`.
