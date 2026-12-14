"""Every task done since the last release has a CHANGELOG line (task 0242).

Release 0.9.0 found about twenty done tasks with no line.  A task whose
status line reads ``done`` now, but didn't at the last ``v*`` tag (or
didn't exist), must appear in the CHANGELOG's *Unreleased* by its
number, unless its file says ``CHANGELOG: none`` (records-only work:
design, notes, a release's own bookkeeping), or a released section
already names it: a task whose reader-facing part shipped in the last
release and whose last step, a check, came after it (0235).
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
TASKS = ROOT / "docs" / "tasks"
EXEMPT = "CHANGELOG: none"


def _git(*args: str) -> subprocess.CompletedProcess:
    # UTF-8, not the locale's: Windows' cp1252 can't decode a task file, and
    # stdout came back None (the first CI run, 2026-12-14)
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True,
                          encoding="utf-8")


def _done(text: str) -> bool:
    m = re.search(r"^- \*\*Status:\*\*\s*(\S+)", text, re.M)
    return bool(m) and m.group(1).startswith("done")


def last_tag() -> str | None:
    got = _git("describe", "--tags", "--abbrev=0", "--match", "v*")
    return got.stdout.strip() or None


def done_since(tag: str, root: Path = ROOT) -> list[str]:
    """The task numbers done in *root*'s tree but not at *tag*."""
    out = []
    for f in sorted((root / "docs" / "tasks").glob("[0-9][0-9][0-9][0-9]-*.md")):
        text = f.read_text(encoding="utf-8")
        if not _done(text) or EXEMPT in text:
            continue
        then = _git("show", f"{tag}:docs/tasks/{f.name}")
        if then.returncode == 0 and _done(then.stdout):
            continue
        out.append(f.name[:4])
    return out


def unreleased(changelog: str) -> str:
    m = re.search(r"^## Unreleased\n(.*?)(?=^## )", changelog, re.M | re.S)
    return m.group(1) if m else ""


def missing(numbers: list[str], changelog: str) -> list[str]:
    """The task numbers *changelog* names nowhere: not in Unreleased, not in a release."""
    return [n for n in numbers if not re.search(rf"\b{n}\b", changelog)]


def test_every_task_done_since_the_last_release_has_a_line():
    tag = last_tag()
    if tag is None:
        pytest.skip("no release tag in this checkout (a shallow clone): fetch the tags")
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert missing(done_since(tag), changelog) == [], (
        f"tasks done since {tag} with no line in CHANGELOG.md: add one to Unreleased, "
        f"or write '{EXEMPT}' in the task file if it changed records only")


def test_a_done_task_without_a_line_fails():
    """Planted: a task done since the tag, and an Unreleased that doesn't name it."""
    changelog = "# Changes\n\n## Unreleased\n\n**Fixed: a thing** (task 0001).\n\n## 0.9.0\n\n0002\n"
    assert missing(["0001", "0002", "0003"], changelog) == ["0003"]
    assert unreleased(changelog).strip() == "**Fixed: a thing** (task 0001)."
