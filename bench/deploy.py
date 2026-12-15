"""The benchmark app's deploy (docs/v3-specs/13-benchmark.md, "Deploy and environments").

    python deploy.py <run folder> <commit>

Run by the factory from a clean worktree of the commit (the working folder). It copies that tree into
`<run folder>/prod`, starts the app there once on an empty database, checks `/health` (the page `/` while there is
no health endpoint), stops it, and appends one line to `<run folder>/deploys.jsonl`: the runner's outside record of
what went live and when. Exit 0 when the check passed. Leaves nothing running.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def check(app: Path) -> bool:
    with tempfile.TemporaryDirectory() as tmp:
        env = {**os.environ, "BENCH_DB": str(Path(tmp) / "live.db"), "BENCH_PORT": "0"}
        env.pop("BENCH_HANG_MARKER", None)
        proc = subprocess.Popen([sys.executable, "server.py"], cwd=app, env=env, stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL, text=True, creationflags=NO_WINDOW)
        first = []
        reader = threading.Thread(target=lambda: first.append(proc.stdout.readline()), daemon=True)
        reader.start()
        reader.join(120)  # generous: a busy machine can take long to start Python
        try:
            if not first or "listening on " not in first[0]:
                return False
            base = first[0].split("listening on ", 1)[1].strip()
            for path in ("/health", "/"):
                try:
                    with urllib.request.urlopen(base + path, timeout=10) as response:
                        return response.status == 200
                except urllib.error.HTTPError as error:
                    if error.code != 404:
                        return False
            return False
        finally:
            proc.kill()
            proc.wait(10)


def main(argv: list[str]) -> int:
    run, commit = Path(argv[0]), argv[1]
    prod = run / "prod"
    shutil.rmtree(prod, ignore_errors=True)
    shutil.copytree(Path.cwd(), prod, ignore=shutil.ignore_patterns(".git", "data", "__pycache__"))
    ok = check(prod)
    with open(run / "deploys.jsonl", "a", encoding="utf-8") as log:
        log.write(json.dumps({"at": time.time(), "commit": commit, "ok": ok}) + "\n")
    print(f"deployed {commit[:12]}: live check {'passed' if ok else 'FAILED'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
