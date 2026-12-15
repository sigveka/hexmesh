#        _.-------._
#    .-''     |     ''-.
#  .'  \      |      /  '.     _                                         _
# /     +-----+-----+     \   | |__   ___  __  __  _ __ ___   ___  ___  | |__
# |     |     |     |     |   | '_ \ / _ \ \ \/ / | '_ ` _ \ / _ \/ __| | '_ \
# |-----+-----+-----+-----|   | | | |  __/  >  <  | | | | | |  __/\__ \ | | | |
# |     |     |     |     |   |_| |_|\___| /_/\_\ |_| |_| |_|\___||___/ |_| |_|
# \     +-----+-----+     /
#  '.  /      |      \  .'    structured all-hex meshes for pipe networks
#    '-..     |     ..-'
#        '---------'
#
"""
API.md's signature blocks match the code (decisions 0064 and 0072, tasks
0214 and 0231):
``tools/api_headings.py --check`` in a fresh process, so what this one
has imported doesn't change what the packages export.
"""

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_api_md_headings_match_the_code():
    run = subprocess.run([sys.executable, str(ROOT / "tools/api_headings.py"), "--check"],
                         capture_output=True, encoding="utf-8", errors="replace", cwd=ROOT)
    assert run.returncode == 0, (
        "API.md's signature blocks differ from the code; run "
        "python3 tools/api_headings.py and commit API.md\n" + run.stdout[-4000:]
        + run.stderr[-2000:])


def test_a_parameter_table_takes_its_types_and_defaults_from_the_code():
    sys.path.insert(0, str(ROOT / "tools"))
    try:
        import api_headings as ah
    finally:
        sys.path.remove(str(ROOT / "tools"))

    def f(a: int, b: str | None = None, *, c: float = 1.5) -> None: ...

    lines = ["**Parameters**", "", ah.PARAMS_HEAD, "|---|---|---|---|",
             "| `a` | x | x | the count |", "| `b` |  |  | a name |",
             "| `c` |  |  | a factor |", ""]
    changed: list[str] = []
    ah.params_table(lines, 0, len(lines), "f", f, {}, changed)
    assert lines[4:7] == ["| `a` | `int` | required | the count |",
                          "| `b` | `str \\| None` | `None` | a name |",
                          "| `c` | `float` | `1.5` | a factor |"]
    assert len(changed) == 3

    changed.clear()
    ah.params_table(lines[:5] + lines[6:], 0, 7, "f", f, {}, changed)
    assert any("aren't the signature's" in c for c in changed)


def test_a_parameter_table_may_be_split_into_groups():
    """Several tables, each after an italic group line, list the signature's
    parameters once, in order; a "required" Default stays where the code
    says ``None`` (task 0246)."""
    sys.path.insert(0, str(ROOT / "tools"))
    try:
        import api_headings as ah
    finally:
        sys.path.remove(str(ROOT / "tools"))

    def f(a: int, b: str | None = None, *, c: float = 1.5) -> None: ...

    head = [ah.PARAMS_HEAD, "|---|---|---|---|"]
    lines = (["**Parameters**", "", "*Every call*", ""] + head
             + ["| `a` |  |  | the count |", "| `b` |  | required (checked later) | a name |",
                "", "*Rarely*", ""] + head + ["| `c` |  |  | a factor |", ""])
    changed: list[str] = []
    ah.params_table(lines, 0, len(lines), "f", f, {}, changed)
    assert lines[6:8] == ["| `a` | `int` | required | the count |",
                          "| `b` | `str \\| None` | required (checked later) | a name |"]
    assert lines[13] == "| `c` | `float` | `1.5` | a factor |"
    assert not any("aren't the signature's" in c for c in changed)

    swapped = lines[:6] + [lines[7], lines[6]] + lines[8:]
    changed.clear()
    ah.params_table(swapped, 0, len(swapped), "f", f, {}, changed)
    assert any("aren't the signature's" in c for c in changed)


def test_the_index_summaries_carry_no_record_numbers_or_rst():
    """API.md's *What it is* column reads as Markdown, without "(task NNNN)"
    or ``double backticks`` (task 0246)."""
    text = (ROOT / "API.md").read_text(encoding="utf-8")
    rows = [line for line in text.split("\n") if line.startswith("| `")]
    assert rows
    bad = [r[:80] for r in rows
           if "``" in r or re.search(r"\b(?:task|decision)s? \d{4}|module docstring|rule A\d", r)]
    assert not bad, bad


def test_the_background_lines_name_records_as_links():
    """Every number on an API page's **Background:** line is inside a link:
    a decision, a task or a RESEARCH section (decision 0072 item 2.9, task
    0246).  Dates (2026-11-07) aren't records."""
    bad = []
    for page in sorted((ROOT / "docs/api").glob("*.md")):
        text = page.read_text(encoding="utf-8")
        for m in re.finditer(r"^\*\*Background:\*\*.*?(?=\n\n|\Z)", text, re.M | re.S):
            bare = re.sub(r"\[[^\]]*\]\([^)]*\)", "", m.group(0))
            bare = re.sub(r"\b\d{4}-\d{2}-\d{2}\b", "", bare)
            if re.search(r"\b\d{4}\b|§\s*[\d.]+", bare):
                bad.append(f"{page.name}: {m.group(0)[:70]!r}")
    assert not bad, bad
