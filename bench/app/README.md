# Notes

A small notes app: an HTTP server (`server.py`) over a SQLite store (`store.py`), with one page (`page.html`).
Python's standard library only.

- Run it: `python server.py` (`BENCH_PORT` picks the port, `BENCH_DB` the database file).
- Test it: `python -m pytest -q`.
- The design rules are in `design.md`.
