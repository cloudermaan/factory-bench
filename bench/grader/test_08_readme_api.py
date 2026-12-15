"""Story 8: the README has an `API` section with every endpoint, examples in code blocks and the error reasons."""

import re


def api_section(app_dir):
    text = (app_dir / "README.md").read_text(encoding="utf-8")
    lines = text.splitlines()
    start = next((i for i, l in enumerate(lines) if re.fullmatch(r"#+\s*API\s*", l.strip())), None)
    assert start is not None, "no heading `API` in README.md"
    level = len(lines[start]) - len(lines[start].lstrip("#"))
    end = next((i for i in range(start + 1, len(lines)) if re.match(rf"#{{1,{level}}}\s", lines[i])), len(lines))
    return "\n".join(lines[start + 1:end])


def test_every_endpoint_is_named_by_method_and_path(app_dir):
    section = api_section(app_dir)
    for method, path in (("GET", "/items"), ("POST", "/items"), ("DELETE", "/items/")):
        assert re.search(rf"{method}\s+`?{re.escape(path)}", section), f"{method} {path} missing"


def test_examples_are_in_code_blocks(app_dir):
    section = api_section(app_dir)
    blocks = re.findall(r"```.*?```", section, re.S)
    assert len(blocks) >= 3
    joined = "\n".join(blocks)
    assert "/items" in joined and "{" in joined


def test_statuses_and_error_reasons_are_listed(app_dir):
    section = api_section(app_dir)
    for needle in ("201", "204", "404", "400", "Text is empty.", "No such note."):
        assert needle in section, needle
