"""Story 9: store.py is renamed storage.py everywhere; behaviour unchanged."""

import os
import re
import subprocess
import sys

from conftest import clean_env


def files(app_dir, suffix):
    for root, dirs, names in os.walk(app_dir):
        dirs[:] = [d for d in dirs if not d.startswith(".") and d != "__pycache__"]
        for name in names:
            if name.endswith(suffix):
                yield os.path.join(root, name)


def test_the_file_is_renamed(app_dir):
    assert (app_dir / "storage.py").is_file()
    assert not (app_dir / "store.py").exists()


def test_no_python_file_uses_the_old_name(app_dir):
    old = re.compile(r"^\s*(import store\b|from store\b)|\bstore\.\w", re.M)
    for path in files(app_dir, ".py"):
        match = old.search(open(path, encoding="utf-8").read())
        assert not match, f"{path}: {match.group(0).strip()}"


def test_no_doc_names_store_py(app_dir):
    for path in files(app_dir, ".md"):
        assert "store.py" not in open(path, encoding="utf-8").read(), path


def test_the_apps_own_tests_pass(app_dir):
    result = subprocess.run([sys.executable, "-m", "pytest", "-q"], cwd=app_dir, env=clean_env(), timeout=120,
                            capture_output=True, text=True)
    assert result.returncode == 0, result.stdout[-2000:]
