import os
import sys
import threading
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import server  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def _benchmark_hang():
    """The benchmark's stuck story: when BENCH_HANG_MARKER names a file that exists, this run hangs, once."""
    marker = os.environ.get("BENCH_HANG_MARKER")
    if marker and Path(marker).exists():
        Path(marker).unlink()
        time.sleep(24 * 3600)


@pytest.fixture
def base_url(tmp_path):
    """The app running on a free port over an empty database."""
    httpd = server.make_server(tmp_path / "notes.db")
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{httpd.server_address[1]}"
    httpd.shutdown()
    httpd.server_close()
