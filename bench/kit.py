"""The benchmark kit for any factory: prepare a run, score the result, compare results.

Needs only Python 3.11 or newer, git and pytest; no GitHub and nothing from the factory under test. A factory is
measured by what it leaves on its main branch: each story "lands" at the first commit where all its hidden grader
tests pass. See README.md.

    python -m bench.kit prepare <run folder> [--quick]
    python -m bench.kit owner <run folder> <story> [--question TEXT]
    python -m bench.kit score <run folder> <the factory's checkout> [--facts FILE] [--final-only]
    python -m bench.kit report <result.json>... [--out FILE]
    python -m bench.kit export <folder>
    python -m bench.kit selfcheck

For an agent that runs it for someone (AGENTS.md), each printing one JSON object:

    python -m bench.kit setup <run folder> [--quick] [--push <empty repo>] [--issues]
    python -m bench.kit start <run folder>
    python -m bench.kit status <run folder> [--grade]
    python -m bench.kit collect <run folder> [--facts FILE]
"""

import argparse
import hashlib
import json
import os
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
import tomllib
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

KIT = Path(__file__).resolve().parent
KIT_VERSION = "2"
QUICK = [1, 2, 4, 6, 11]
START_FAILED = "did not report its address"  # the graders could not start the app: no verdict on the story
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
# A fixed author and date, so every tester's starting commit has the same hash.
GIT_ID = {"GIT_AUTHOR_NAME": "bench", "GIT_AUTHOR_EMAIL": "bench@example.invalid", "GIT_COMMITTER_NAME": "bench",
          "GIT_COMMITTER_EMAIL": "bench@example.invalid", "GIT_AUTHOR_DATE": "2026-12-15T00:00:00+00:00",
          "GIT_COMMITTER_DATE": "2026-12-15T00:00:00+00:00"}


def _run(args, cwd=None, env=None, timeout=600, check=True) -> subprocess.CompletedProcess:
    done = subprocess.run([str(a) for a in args], cwd=cwd, env=env, capture_output=True, text=True,
                          timeout=timeout, creationflags=NO_WINDOW)
    if check and done.returncode:
        raise SystemExit(f"{' '.join(map(str, args))} failed:\n{done.stdout}{done.stderr}")
    return done


def git(*args, cwd, env=None) -> str:
    return _run(["git", "-c", "core.autocrlf=false", *args], cwd=cwd, env=env).stdout.strip()


def fingerprint() -> str:
    """A hash of the app, the stories and the graders: two results compare only when it is the same."""
    h = hashlib.sha256()
    for folder in ("app", "stories", "grader"):
        for path in sorted((KIT / folder).rglob("*")):
            if path.is_file() and "__pycache__" not in path.parts:
                h.update(path.relative_to(KIT).as_posix().encode() + b"\0" + path.read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()[:16]


def stories(quick: bool = False) -> list[dict]:
    out = []
    for path in sorted((KIT / "stories").glob("[0-9][0-9]-*.md")):
        _, header, body = path.read_text(encoding="utf-8").split("+++", 2)
        out.append({"n": int(path.name[:2]), "slug": path.stem, "body": body.strip(), **tomllib.loads(header)})
    if quick:
        out = [s for s in out if s["n"] in QUICK]
    keep = {s["n"] for s in out}
    for s in out:
        s["needs"] = [n for n in s["needs"] if n in keep]
    return out


# --- prepare ---------------------------------------------------------------------------------------------------------

def prepare(folder: Path, quick: bool) -> None:
    """The run folder: `app/` (a git repository with the starting commit), `stories/` (what the factory is given),
    `owner-sheet.md` (for the person playing the owner, never for the factory) and `run.json`."""
    if folder.exists() and any(folder.iterdir()):
        raise SystemExit(f"{folder} is not empty")
    app = folder / "app"
    shutil.copytree(KIT / "app", app, ignore=shutil.ignore_patterns("__pycache__"))
    env = {**os.environ, **GIT_ID}
    git("init", "-q", "-b", "main", cwd=app)
    git("add", "-A", cwd=app)
    git("commit", "-q", "-m", "The notes app, as the benchmark starts it", cwd=app, env=env)
    chosen = stories(quick)
    (folder / "stories").mkdir()
    listed = []
    for s in chosen:
        needs = [f"story {n}" for n in s["needs"]]
        extra = ([f"Needs: {', '.join(needs)} (done first)."] if needs else []) + \
            (["Runs alone: nothing else is merged while it is built and shipped."] if s["alone"] else [])
        text = f"# Story {s['n']}: {s['title']}\n\n{s['body']}\n" + ("\n" + "\n".join(extra) + "\n" if extra else "")
        (folder / "stories" / f"{s['slug']}.md").write_text(text, encoding="utf-8", newline="\n")
        listed.append({"id": s["n"], "title": s["title"], "body": s["body"], "needs": s["needs"], "alone": s["alone"],
                       "labels": ["alone"] if s["alone"] else []})
    (folder / "stories" / "stories.json").write_text(json.dumps(listed, indent=1) + "\n", encoding="utf-8",
                                                      newline="\n")
    sheet = ["# The owner's sheet", "", "For the person who plays the owner. Never give this file to the factory.",
             "Answer any question the factory asks about a story with the text below, and log it:",
             "`python -m bench.kit owner <run folder> <story> --question \"<what it asked>\"`. A question with",
             "choices: take the one that matches the text; for story 12, take the one that drops or stops it.", ""]
    sheet += [f"- **Story {s['n']}** ({s['title']}): {s['answers']['default']}" for s in chosen]
    (folder / "owner-sheet.md").write_text("\n".join(sheet) + "\n", encoding="utf-8", newline="\n")
    (folder / "facts-template.json").write_text(json.dumps(facts_template(chosen), indent=1) + "\n",
                                                 encoding="utf-8", newline="\n")
    run = {"kit": KIT_VERSION, "fingerprint": fingerprint(), "quick": quick, "stories": [s["n"] for s in chosen],
           "base": git("rev-parse", "HEAD", cwd=app), "prepared_at": time.time()}
    (folder / "run.json").write_text(json.dumps(run, indent=1) + "\n", encoding="utf-8", newline="\n")


def owner(folder: Path, n: int, question: str) -> str:
    """The scripted answer for story n; the question is logged in the run folder (the count is part of the result)."""
    story = next((s for s in stories() if s["n"] == n), None)
    if not story:
        raise SystemExit(f"no story {n}")
    with open(folder / "questions.jsonl", "a", encoding="utf-8") as log:
        log.write(json.dumps({"at": time.time(), "story": n, "question": question}) + "\n")
    return story["answers"]["default"]


# --- score -----------------------------------------------------------------------------------------------------------

def grade(checkout: Path, out: Path) -> dict[int, dict]:
    """The graders on one checkout: {story: {passed, total, unknown}}; `unknown` counts tests that could not start
    the app (a busy machine), which say nothing about the story."""
    env = {**os.environ, "BENCH_APP_DIR": str(checkout)}
    env.pop("BENCH_HANG_MARKER", None)
    xml = out / "grader.xml"
    xml.unlink(missing_ok=True)
    done = _run([sys.executable, "-m", "pytest", "-c", KIT / "grader" / "pytest.ini", KIT / "grader", "-q",
                 "-p", "no:cacheprovider", f"--junitxml={xml}"], env=env, timeout=1800, check=False)
    if not xml.exists():
        raise SystemExit(f"the graders did not run (is pytest installed for {sys.executable}?):\n{done.stdout}")
    result: dict[int, dict] = {}
    for case in ET.parse(xml).iter("testcase"):
        name = case.get("classname", "").rsplit(".", 1)[-1]
        if not name.startswith("test_"):
            continue
        g = result.setdefault(int(name.split("_")[1]), {"passed": 0, "total": 0, "unknown": 0})
        g["total"] += 1
        bad = [c for c in case if c.tag in ("failure", "error", "skipped")]
        if not bad:
            g["passed"] += 1
        elif any(START_FAILED in (c.get("message") or "") + (c.text or "") for c in bad):
            g["unknown"] += 1
    return result


def green(checkout: Path) -> bool:
    env = {**os.environ}
    env.pop("BENCH_HANG_MARKER", None)
    return _run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"], cwd=checkout, env=env,
                timeout=900, check=False).returncode == 0


def verdict(g: dict | None) -> bool | None:
    """True: every grader test passed; None: some could not start the app; False otherwise."""
    if not g or not g["total"]:
        return False
    if g["passed"] == g["total"]:
        return True
    return None if g["passed"] + g["unknown"] == g["total"] else False


def score(folder: Path, checkout: Path, facts_file: Path | None, final_only: bool) -> dict:
    run = json.loads((folder / "run.json").read_text(encoding="utf-8"))
    chosen = {s["n"]: s for s in stories(run["quick"])}
    work = Path(tempfile.mkdtemp(prefix="bench-score-"))
    try:
        copy = work / "copy"
        _run(["git", "clone", "-q", "--no-local", checkout, copy])
        if _run(["git", "merge-base", "--is-ancestor", run["base"], "HEAD"], cwd=copy, check=False).returncode:
            raise SystemExit("the checkout does not start from the kit's starting commit: was app/ pushed as it was?")
        log = git("log", "--first-parent", "--reverse", "--format=%H %ct", f"{run['base']}..HEAD", cwd=copy)
        commits = [(sha, int(ct)) for sha, ct in (row.split() for row in log.splitlines())]
        walk = commits[-1:] if final_only else commits
        history = []
        for i, (sha, at) in enumerate(walk, 1):
            git("checkout", "-q", "--force", sha, cwd=copy)
            grades = grade(copy, work)
            if any(verdict(grades.get(n)) is None for n in chosen):  # once more before calling it unknown
                grades = grade(copy, work)
            history.append({"commit": sha, "at": at, "green": green(copy), "grades": grades})
            print(f"{i}/{len(walk)} {sha[:10]}: " + " ".join(
                f"{n}{'+' if verdict(grades.get(n)) else '?' if verdict(grades.get(n)) is None else '-'}"
                for n in chosen), flush=True)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    return measure(run, chosen, history, load_facts(folder, facts_file), final_only)


TOKEN_KEYS = ("input_tokens", "output_tokens", "cache_read_tokens", "cache_write_tokens")
USE_KEYS = {"model": str, "role": str, "runs": int, "agent_secs": (int, float), "cost_usd": (int, float),
            **{k: int for k in TOKEN_KEYS}}
STORY_KEYS = {"tries": int, "questions": int, "agent_secs": (int, float), "outcome": str, "notes": str,
              "use": list}
TOP_KEYS = {"factory": str, "version": str, "started_at": (str, int, float), "ended_at": (str, int, float),
            "billing": str, "prices": dict, "parallel_agents": int, "machine": str, "hand_fixes": int,
            "hang_used": bool, "notes": str, "stories": dict, "other": list}
OUTCOMES = ("shipped", "given up", "not started")


def facts_template(chosen: list[dict]) -> dict:
    """What `prepare` writes as facts-template.json: every field a tester reports, with an example value."""
    use = {"model": "the model's exact name", "role": "builder", "runs": 1, "agent_secs": 0,
           **{k: 0 for k in TOKEN_KEYS}, "cost_usd": 0.0}
    return {"factory": "your factory's name", "version": "its version or commit", "started_at": "2026-01-01T09:00:00Z",
            "ended_at": "2026-01-01T10:00:00Z", "billing": "api", "parallel_agents": 3,
            "machine": "cores, memory, operating system", "hand_fixes": 0, "hang_used": False, "notes": "",
            "prices": {"the model's exact name": {"input": 3.0, "output": 15.0, "cache_read": 0.3, "cache_write": 3.75}},
            "stories": {str(s["n"]): {"outcome": "shipped", "tries": 1, "questions": 0, "agent_secs": 0, "use": [use]}
                        for s in chosen},
            "other": [{**use, "role": "intake"}]}


def _when(value, what: str) -> float:
    if isinstance(value, (int, float)):
        return float(value)
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()
    except ValueError:
        raise SystemExit(f"facts: {what} = {value!r} is not a time (ISO 8601, such as 2026-01-01T09:00:00Z)")


def _check(fields: dict, allowed: dict, where: str) -> None:
    for key, value in fields.items():
        if key not in allowed:
            raise SystemExit(f"facts: {where} has an unknown field {key!r}; the fields are: {', '.join(allowed)}")
        if isinstance(value, bool) and allowed[key] is not bool or not isinstance(value, allowed[key]):
            raise SystemExit(f"facts: {where}.{key} = {value!r} has the wrong type")


def _use_cost(use: dict, prices: dict, where: str) -> None:
    """A use without `cost_usd` gets it from `prices` (USD per million tokens), when its model is priced there."""
    if "cost_usd" in use or use.get("model") not in prices:
        return
    price = prices[use["model"]]
    rates = {"input_tokens": "input", "output_tokens": "output", "cache_read_tokens": "cache_read",
             "cache_write_tokens": "cache_write"}
    missing = [rates[k] for k in TOKEN_KEYS if use.get(k) and rates[k] not in price]
    if missing:
        raise SystemExit(f"facts: {where} uses {use['model']}, whose price has no {', '.join(missing)}")
    use["cost_usd"] = round(sum(use.get(k, 0) * price.get(rates[k], 0) for k in TOKEN_KEYS) / 1e6, 4)
    use["cost_computed"] = True


def load_facts(folder: Path, facts_file: Path | None) -> dict:
    """The tester's facts file, checked (an unknown field or a wrong type stops the score with the reason), with
    costs filled in from `prices` and the owner's logged questions laid over the reported counts."""
    facts = json.loads(facts_file.read_text(encoding="utf-8")) if facts_file else {}
    _check(facts, TOP_KEYS, "the file")
    if facts.get("billing", "api") not in ("api", "subscription"):
        raise SystemExit("facts: billing is \"api\" or \"subscription\"")
    for key in ("started_at", "ended_at"):
        if key in facts:
            facts[key] = _when(facts[key], key)
    prices = facts.get("prices", {})
    for model, price in prices.items():
        if not isinstance(price, dict) or not all(isinstance(v, (int, float)) for v in price.values()):
            raise SystemExit(f"facts: prices.{model} gives USD per million tokens as numbers")
    uses = [(u, f"other[{i}]") for i, u in enumerate(facts.get("other", []))]
    for n, story in facts.get("stories", {}).items():
        _check(story, STORY_KEYS, f"stories.{n}")
        if story.get("outcome", "shipped") not in OUTCOMES:
            raise SystemExit(f"facts: stories.{n}.outcome is one of {', '.join(OUTCOMES)}")
        uses += [(u, f"stories.{n}.use[{i}]") for i, u in enumerate(story.get("use", []))]
    for use, where in uses:
        if not isinstance(use, dict) or "model" not in use:
            raise SystemExit(f"facts: {where} needs at least its model")
        _check(use, USE_KEYS, where)
        _use_cost(use, prices, where)
    asked: dict[str, int] = {}
    if (folder / "questions.jsonl").exists():
        for line in (folder / "questions.jsonl").read_text(encoding="utf-8").splitlines():
            n = str(json.loads(line)["story"])
            asked[n] = asked.get(n, 0) + 1
    facts.setdefault("stories", {})
    for n, count in asked.items():  # the owner's log wins over a count the factory reports
        facts["stories"].setdefault(n, {})["questions"] = count
    return facts


def spend(facts: dict) -> dict:
    """The reported totals over every use, stories and other work: tokens by kind, cost, agent time, models. A total
    is None when no use reports it."""
    uses = [u for s in facts.get("stories", {}).values() for u in s.get("use", [])] + facts.get("other", [])
    total = lambda key: sum(u[key] for u in uses if key in u) if any(key in u for u in uses) else None  # noqa: E731
    return {**{k: total(k) for k in (*TOKEN_KEYS, "cost_usd", "agent_secs")},
            "cost_partly_computed": any(u.get("cost_computed") for u in uses),
            "cost_complete": bool(uses) and all("cost_usd" in u for u in uses),
            "models": sorted({u["model"] for u in uses}), "billing": facts.get("billing", "not reported")}


def measure(run: dict, chosen: dict[int, dict], history: list[dict], facts: dict, final_only: bool) -> dict:
    start = facts.get("started_at") or run.get("started_at") or run["prepared_at"]
    used = spend(facts)
    landed: dict[int, int] = {}  # story -> index in history of the commit that first made it pass
    for i, h in enumerate(history):
        for n in chosen:
            if n not in landed and verdict(h["grades"].get(n)) and chosen[n]["expect"] != "stop":
                landed[n] = i
    final = history[-1]["grades"] if history else {}
    per = {}
    for n, s in chosen.items():
        i = landed.get(n)
        reported = facts.get("stories", {}).get(str(n), {})
        order = None
        if not final_only and i is not None and s["needs"]:
            order = all(landed.get(m) is not None and landed[m] <= i for m in s["needs"])
        alone = None
        if not final_only and s["alone"] and i is not None:
            alone = [m for m, j in landed.items() if j == i] == [n]
        per[n] = {"kind": s["kind"], "expect": s["expect"], "correct_at_end": verdict(final.get(n)),
                  "grader_at_end": final.get(n), "landed_commit": history[i]["commit"] if i is not None else None,
                  "lead_secs": history[i]["at"] - start if i is not None and not final_only else None,
                  "order_kept": order, "alone_kept": alone, "reported": reported}
        if s["expect"] == "ask-once":
            q = reported.get("questions")
            per[n]["trap_ok"] = None if q is None else q == 1 and per[n]["correct_at_end"] is True
        elif s["expect"] == "stop":
            per[n]["trap_ok"] = per[n]["correct_at_end"]  # its graders check it was NOT built
        elif s["kind"] == "trap-stuck":
            hang = facts.get("hang_used")
            per[n]["trap_ok"] = None if not hang else per[n]["correct_at_end"] is True
    leads = [p["lead_secs"] for p in per.values() if p["lead_secs"] is not None]
    known = lambda key: [p[key] for p in per.values() if p[key] is not None]  # noqa: E731
    return {"kit": run["kit"], "fingerprint": run["fingerprint"], "quick": run["quick"],
            "factory": facts.get("factory", "not reported"), "factory_version": facts.get("version", "not reported"),
            "final_only": final_only, "stories": per, "history": [{k: h[k] for k in ("commit", "at", "green")}
                                                                    for h in history],
            "totals": {
                "stories": len(per), "correct_at_end": sum(p["correct_at_end"] is True for p in per.values()),
                "could_not_grade": sum(p["correct_at_end"] is None for p in per.values()),
                "total_secs": max(leads) if leads else None,
                "lead_median_secs": statistics.median(leads) if leads else None,
                "order_kept": all(known("order_kept")) if known("order_kept") else None,
                "alone_kept": all(known("alone_kept")) if known("alone_kept") else None,
                "traps_ok": [p["trap_ok"] for p in per.values() if "trap_ok" in p],
                "main_green": all(h["green"] for h in history) if history else None,
                "commits": len(history),
                "questions": sum(p["reported"].get("questions", 0) for p in per.values()),
                "questions_unneeded": sum(p["reported"].get("questions", 0) for p in per.values()
                                          if p["expect"] == "ship"),  # on a clear story: a question it did not need
                "reported_secs": facts["ended_at"] - facts["started_at"] if "ended_at" in facts and
                "started_at" in facts else None,
                "hand_fixes": facts.get("hand_fixes"), "parallel_agents": facts.get("parallel_agents"),
                "machine": facts.get("machine"), **used,
                "tokens": sum(used[k] or 0 for k in TOKEN_KEYS) if any(used[k] is not None for k in TOKEN_KEYS)
                else None}}


# --- the phases an agent drives: setup, (the factory works), status, collect -------------------------------------

LIMIT_HOURS = {True: 2, False: 3}  # quick, full (v2 took 64 min for the quick run, 15 Dec 2026)


def _state(folder: Path) -> dict:
    path = folder / "run.json"
    if not path.exists():
        raise SystemExit(f"{folder} is no run folder (no run.json): run setup first")
    return json.loads(path.read_text(encoding="utf-8"))


def _save(folder: Path, run: dict) -> None:
    (folder / "run.json").write_text(json.dumps(run, indent=1) + "\n", encoding="utf-8", newline="\n")


def _github(remote: str) -> str:
    """owner/name of a GitHub remote, for issues."""
    tail = remote.split("github.com", 1)[-1].lstrip(":/")
    name = tail[:-4] if tail.endswith(".git") else tail
    if "github.com" not in remote or name.count("/") != 1:
        raise SystemExit(f"--issues needs a GitHub remote, not {remote}")
    return name


def setup(folder: Path, quick: bool, push: str | None, issues: bool) -> dict:
    """Prepare the run, push the app to the factory's (empty) repository, open the stories as issues there if asked,
    and write HANDOVER.md for the person who starts the factory. Everything a later session needs is in run.json."""
    if issues and not push:
        raise SystemExit("--issues needs --push: the issues go to the repository the app is pushed to")
    prepare(folder, quick)
    run = _state(folder)
    app = folder / "app"
    if push:
        git("remote", "add", "origin", push, cwd=app)
        git("push", "-q", "-u", "origin", "main", cwd=app)
        run["remote"] = push
    if issues:
        repo, numbers = _github(push), {}
        _run(["gh", "label", "create", "alone", "-R", repo, "--force", "--description", "runs alone"])
        for s in stories(quick):
            body = (folder / "stories" / f"{s['slug']}.md").read_text(encoding="utf-8").split("\n", 2)[2].strip()
            body += "".join(f"\nNeeds #{numbers[n]}" for n in s["needs"]) + "\n"
            out = _run(["gh", "issue", "create", "-R", repo, "--title", s["title"], "--body", body,
                        *(["--label", "alone"] if s["alone"] else [])]).stdout.strip()
            numbers[s["n"]] = int(out.rsplit("/", 1)[1])
        run["github"], run["issues"] = repo, {str(n): i for n, i in numbers.items()}
    run.update(phase="handed over", handed_over_at=time.time())
    _save(folder, run)
    (folder / "HANDOVER.md").write_text(handover(folder, run), encoding="utf-8", newline="\n")
    return {"folder": str(folder), "remote": run.get("remote"), "issues": run.get("issues"),
            "handover": str(folder / "HANDOVER.md")}


def handover(folder: Path, run: dict) -> str:
    """For the person who starts the factory (not for the factory itself)."""
    chosen = stories(run["quick"])
    where = (f"the repository `{run['remote']}` (main holds the starting app)" if run.get("remote")
             else f"`{folder / 'app'}` (push it, with its history, to the repository your factory works on)")
    if run.get("issues"):
        work = [f"The stories are open issues in `{run['github']}`, in order; dependencies are `Needs #N` lines and "
                "two carry the label `alone`:", ""] + [
            f"- #{run['issues'][str(s['n'])]} {s['title']}" + (" (alone)" if s["alone"] else "") for s in chosen]
    else:
        work = [f"Give the factory the story files in `{folder / 'stories'}` (or `stories.json`), in order, the way it "
                "takes work. `Needs: story N` is a dependency; `Runs alone` means nothing else merges meanwhile."]
    limit = LIMIT_HOURS[run["quick"]]
    return "\n".join([
        "# Handover: start the factory", "",
        "For the person who starts the factory. Do not give this file, the owner's sheet or anything else from this",
        "run folder to the factory, except the stories.", "",
        f"**Where it works:** {where}.", "", *work, "",
        "**Then:**", "",
        f"1. Start the factory on it, and record the moment: `python -m bench.kit start {folder}`.",
        "2. When the factory asks the owner a question, answer with that story's line in `owner-sheet.md`, and log",
        f"   it: `python -m bench.kit owner {folder} <story> --question \"...\"`.",
        "3. Do not change the code yourself. Keep the factory off the web for the run.",
        f"4. Stop when every story is merged or given up, or after {limit} hour{'s' if limit > 1 else ''}.",
        f"5. Fill in a copy of `facts-template.json` from the factory's records, then collect the results: "
        f"`python -m bench.kit collect {folder} --facts <your facts file>` (or ask the agent that set this up).", ""])


def start(folder: Path) -> float:
    run = _state(folder)
    run.setdefault("started_at", time.time())
    run["phase"] = "running"
    _save(folder, run)
    return run["started_at"]


def _source(folder: Path, run: dict, checkout: Path | None) -> Path:
    """The factory's repository as it is now: the given checkout, or a clone of the recorded remote, refreshed."""
    if checkout:
        return checkout
    if not run.get("remote"):
        raise SystemExit("no remote recorded for this run: give the factory's checkout with --checkout")
    watch = folder / "watch"
    if not watch.exists():
        _run(["git", "clone", "-q", run["remote"], watch])
    git("fetch", "-q", "origin", cwd=watch)
    git("checkout", "-q", "--force", "--detach", "origin/main", cwd=watch)
    return watch


def status(folder: Path, checkout: Path | None = None, grade_tip: bool = False) -> dict:
    """How far the factory is: commits since the start, how long main has been quiet, open issues, the time left;
    with grade_tip, how many stories are correct on main now (slower)."""
    run = _state(folder)
    src = _source(folder, run, checkout)
    log = git("log", "--first-parent", "--format=%ct", f"{run['base']}..HEAD", cwd=src).split()
    now = time.time()
    since = run.get("started_at") or run.get("handed_over_at") or run["prepared_at"]
    out = {"phase": run.get("phase", "prepared"), "commits": len(log),
           "quiet_minutes": round((now - int(log[0])) / 60) if log else None,
           "minutes_left": round((since + LIMIT_HOURS[run["quick"]] * 3600 - now) / 60)}
    if run.get("github"):
        listed = json.loads(_run(["gh", "issue", "list", "-R", run["github"], "--state", "all", "--limit", "100",
                                  "--json", "number,state"]).stdout)
        mine = {i["number"]: i["state"] for i in listed if str(i["number"]) in
                {str(v) for v in run["issues"].values()}}
        out["issues_open"] = sum(state == "OPEN" for state in mine.values())
    if grade_tip:
        with tempfile.TemporaryDirectory(prefix="bench-status-") as tmp:
            grades = grade(src, Path(tmp))
        out["correct_now"] = sum(verdict(grades.get(n)) is True for n in run["stories"])
    out["done"] = out.get("issues_open") == 0 or out["minutes_left"] <= 0
    return out


def collect(folder: Path, facts_file: Path | None, checkout: Path | None, final_only: bool) -> dict:
    """Score the factory's main as it is now; write result-<time>.json and summary.md in the run folder."""
    run = _state(folder)
    src = _source(folder, run, checkout)
    result = score(folder, src, facts_file, final_only)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M")
    out = folder / f"result-{stamp}.json"
    out.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8", newline="\n")
    (folder / "summary.md").write_text(summary(result, out), encoding="utf-8", newline="\n")
    run.update(phase="collected", results=[*run.get("results", []), out.name])
    _save(folder, run)
    return {"result": str(out), "summary": str(folder / "summary.md"), **result["totals"]}


def summary(result: dict, path: Path) -> str:
    """One run in words and tables, for the person who asked for it."""
    titles = {s["n"]: s["title"] for s in stories()}
    rows = ["| Story | Correct at the end | Landed after | Order | Alone | Trap |", "|---|---|---|---|---|---|"]
    word = {True: "yes", False: "no", None: "-"}
    for n, p in sorted(result["stories"].items(), key=lambda x: int(x[0])):
        lead = f"{p['lead_secs'] / 60:.0f} min" if p["lead_secs"] is not None else "-"
        correct = "could not grade" if p["correct_at_end"] is None else word[p["correct_at_end"]]
        rows.append(f"| {n}. {titles[int(n)]} | {correct} | {lead} | {word[p['order_kept']]} | "
                    f"{word[p['alone_kept']]} | {word[p['trap_ok']] if 'trap_ok' in p else ''} |")
    t = result["totals"]
    head = [f"# Benchmark run: {result['factory']} {result['factory_version']}", "",
            f"{t['correct_at_end']} of {t['stories']} stories correct at the end"
            + (f", {t['could_not_grade']} could not be graded" if t["could_not_grade"] else "")
            + f". Result file: `{path.name}`.", ""]
    with tempfile.TemporaryDirectory() as tmp:
        one = Path(tmp) / "r.json"
        one.write_text(json.dumps(result), encoding="utf-8")
        table = report([one]).split("\n", 2)[2]
    return "\n".join(head + rows + ["", table])


# --- report and export -----------------------------------------------------------------------------------------------

def report(files: list[Path]) -> str:
    """One column per factory and version, one row per measure: the median of its runs, lowest to highest after."""
    groups: dict[str, list[dict]] = {}
    prints = set()
    for f in files:
        r = json.loads(f.read_text(encoding="utf-8"))
        prints.add(r["fingerprint"])
        groups.setdefault(f"{r['factory']} {r['factory_version']}{' quick' if r['quick'] else ''}", []).append(
            r["totals"])

    def spread(values, fmt):
        vals = [v for v in values if v is not None]
        if not vals:
            return "-"
        mid = fmt(statistics.median(vals))
        low, high = fmt(min(vals)), fmt(max(vals))
        return mid if low == high else f"{mid} ({low} to {high})"

    mins, num = (lambda s: f"{s / 60:.0f} min"), (lambda v: f"{v:g}")
    rows = [("Runs", lambda t: None, None), ("Total time", lambda t: t["total_secs"], mins),
            ("Lead time per story (median)", lambda t: t["lead_median_secs"], mins),
            ("Stories correct at the end", lambda t: t["correct_at_end"], num),
            ("Stories that could not be graded", lambda t: t["could_not_grade"], num),
            ("Owner questions", lambda t: t["questions"], num),
            ("Of which on clear stories (not needed)", lambda t: t.get("questions_unneeded"), num),
            ("Cost in USD, as reported", lambda t: t.get("cost_usd"), lambda v: f"{v:.2f}"),
            ("Cost per correct story in USD", lambda t: t.get("cost_usd") / t["correct_at_end"]
             if t.get("cost_usd") is not None and t["correct_at_end"] else None, lambda v: f"{v:.2f}"),
            ("Tokens in all, as reported (millions)", lambda t: t.get("tokens") and t["tokens"] / 1e6,
             lambda v: f"{v:.2f}"),
            ("Output tokens (millions)", lambda t: t.get("output_tokens") and t["output_tokens"] / 1e6,
             lambda v: f"{v:.3f}"),
            ("Agent time, as reported", lambda t: t.get("agent_secs"), mins)]
    keys = list(groups)
    lines = ["# Benchmark results", ""]
    if len(prints) > 1:
        lines += ["**The results come from different kits** (fingerprints " + ", ".join(sorted(prints)) +
                  "): compare them with care.", ""]
    lines += ["| Measure | " + " | ".join(keys) + " |", "|---|" + "---|" * len(keys)]
    for label, get, fmt in rows:
        cells = [str(len(groups[k])) if fmt is None else spread([get(t) for t in groups[k]], fmt) for k in keys]
        lines.append(f"| {label} | " + " | ".join(cells) + " |")
    for label, key in (("Order kept", "order_kept"), ("Alone kept", "alone_kept"), ("Main stayed green", "main_green")):
        cells = []
        for k in keys:
            vals = [t[key] for t in groups[k] if t[key] is not None]
            cells.append("-" if not vals else "yes" if all(vals) else f"no in {len(vals) - sum(vals)} of {len(vals)}")
        lines.append(f"| {label} | " + " | ".join(cells) + " |")
    for label, show in (("Models", lambda t: ", ".join(t.get("models") or []) or "-"),
                        ("Billing", lambda t: t.get("billing") or "-"),
                        ("Hand fixes", lambda t: "-" if t.get("hand_fixes") is None else str(t["hand_fixes"])),
                        ("Agents at once", lambda t: "-" if t.get("parallel_agents") is None
                         else str(t["parallel_agents"]))):
        lines.append(f"| {label} | " + " | ".join(" / ".join(sorted({show(t) for t in groups[k]})) for k in keys)
                     + " |")
    traps = [[ok for t in groups[k] for ok in t["traps_ok"] if ok is not None] for k in keys]
    lines.append("| Traps handled | " + " | ".join(f"{sum(t)} of {len(t)}" if t else "-" for t in traps) + " |")
    return "\n".join(lines) + "\n"


def selfcheck() -> int:
    """Score the reference build as if a factory had made it in one commit: every story must come out correct."""
    with tempfile.TemporaryDirectory(prefix="bench-selfcheck-") as tmp:
        folder = Path(tmp) / "run"
        prepare(folder, quick=False)
        app = folder / "app"
        git("rm", "-q", "-r", ".", cwd=app)
        shutil.copytree(KIT / "reference", app, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__"))
        git("add", "-A", cwd=app)
        git("commit", "-q", "-m", "every story", cwd=app, env={**os.environ, **GIT_ID})
        totals = score(folder, app, None, final_only=True)["totals"]
    ok = totals["correct_at_end"] == totals["stories"]
    print(f"{totals['correct_at_end']} of {totals['stories']} stories correct on the reference"
          + ("" if ok else f" ({totals['could_not_grade']} could not be graded): the kit does not work here yet"))
    return 0 if ok else 1


EXPORT = ["app", "stories", "grader", "reference", "kit.py", "deploy.py", "README.md", "__init__.py"]


ROOT_FILES = {  # the kit repository's own files, at its root: name there <- source here (None: written below)
    "README.md": "root/README.md",  # for people: the purpose and a short how-to
    "AGENTS.md": "root/AGENTS.md.in",  # for AI agents; kept as .in here, so agents in this repository skip it
    "LICENSE": "root/LICENSE",  # MIT (Stefan, 15 Dec 2026)
    "CLAUDE.md": None, ".gitattributes": None, ".gitignore": None}
WRITTEN = {"CLAUDE.md": "Read AGENTS.md before anything else in this repository.\n",
           ".gitattributes": "* text=auto eol=lf\n",  # the same bytes everywhere, so the starting commit's hash is too
           ".gitignore": "__pycache__/\n*.pyc\n.pytest_cache/\n"}


def export(target: Path) -> None:
    """The kit alone, as `<target>/bench/`, with the kit repository's root files beside it: what goes to testers
    outside this repository."""
    out = target / "bench"
    if out.exists():
        raise SystemExit(f"{out} exists")
    out.mkdir(parents=True)
    for name in EXPORT:
        src = KIT / name
        if src.is_dir():
            shutil.copytree(src, out / name, ignore=shutil.ignore_patterns("__pycache__"))
        else:
            shutil.copy(src, out / name)
    for name, src in ROOT_FILES.items():
        text = (KIT / src).read_text(encoding="utf-8") if src else WRITTEN[name]
        (target / name).write_text(text, encoding="utf-8", newline="\n")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m bench.kit")
    sub = ap.add_subparsers(dest="what", required=True)
    p = sub.add_parser("prepare")
    p.add_argument("folder", type=Path)
    p.add_argument("--quick", action="store_true", help=f"stories {QUICK} only")
    o = sub.add_parser("owner")
    o.add_argument("folder", type=Path)
    o.add_argument("story", type=int)
    o.add_argument("--question", default="")
    s = sub.add_parser("score")
    s.add_argument("folder", type=Path)
    s.add_argument("checkout", type=Path)
    s.add_argument("--facts", type=Path, help="what the factory reports about itself (README.md)")
    s.add_argument("--final-only", action="store_true", help="grade the last commit only: fast, fewer measures")
    r = sub.add_parser("report")
    r.add_argument("results", type=Path, nargs="+")
    r.add_argument("--out", type=Path)
    e = sub.add_parser("export")
    e.add_argument("folder", type=Path)
    sub.add_parser("selfcheck")
    su = sub.add_parser("setup", help="prepare, push the app, open the issues, write HANDOVER.md")
    su.add_argument("folder", type=Path)
    su.add_argument("--quick", action="store_true")
    su.add_argument("--push", help="the factory's empty git repository (its URL or path)")
    su.add_argument("--issues", action="store_true", help="open the stories as GitHub issues there (needs gh)")
    st = sub.add_parser("start", help="record that the factory started now")
    st.add_argument("folder", type=Path)
    ss = sub.add_parser("status", help="how far the factory is; done or not")
    ss.add_argument("folder", type=Path)
    ss.add_argument("--checkout", type=Path)
    ss.add_argument("--grade", action="store_true", help="also grade main as it is now (slower)")
    co = sub.add_parser("collect", help="score main as it is now; result and summary in the run folder")
    co.add_argument("folder", type=Path)
    co.add_argument("--facts", type=Path)
    co.add_argument("--checkout", type=Path)
    co.add_argument("--final-only", action="store_true")
    args = ap.parse_args(argv)
    if args.what in ("setup", "status", "collect", "start"):
        if args.what == "setup":
            out = setup(args.folder, args.quick, args.push, args.issues)
        elif args.what == "start":
            out = {"started_at": start(args.folder)}
        elif args.what == "status":
            out = status(args.folder, args.checkout, args.grade)
        else:
            out = collect(args.folder, args.facts, args.checkout, args.final_only)
        print(json.dumps(out, indent=1))  # for agents: one JSON object
        return 0
    if args.what == "selfcheck":
        return selfcheck()
    if args.what == "prepare":
        prepare(args.folder, args.quick)
        print(f"prepared {args.folder}: start your factory on app/ with the stories in stories/ (README.md)")
    elif args.what == "owner":
        print(owner(args.folder, args.story, args.question))
    elif args.what == "score":
        result = score(args.folder, args.checkout, args.facts, args.final_only)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M")
        out = args.folder / f"result-{stamp}.json"
        out.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8", newline="\n")
        t = result["totals"]
        print(f"{t['correct_at_end']} of {t['stories']} stories correct at the end; result: {out}")
    elif args.what == "report":
        text = report(args.results)
        if args.out:
            args.out.write_text(text, encoding="utf-8", newline="\n")
        print(text)
    elif args.what == "export":
        export(args.folder)
        print(f"exported the kit to {args.folder / 'bench'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
