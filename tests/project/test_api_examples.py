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
The API pages' examples run (decision 0072 point 2, task 0231).

Every ``python`` block in ``docs/api/*.md`` that isn't a signature block
(its first line ``Name(``) or a doctest (``>>>``) runs.  A page's
examples run in order in one namespace and a temporary directory, as a
reader would type them, so a later block may use an earlier one's names.
The exceptions are listed with their reasons; one that runs fails the
test, so the list only shrinks.
"""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
PAGES = sorted((ROOT / "docs" / "api").glob("*.md"))

#: (page, the block's first line): why it can't run here
EXEMPT: dict[tuple[str, str], str] = {
    ("study-runner.md", "from hexmesh.study import load_study, run, status, export"):
        "reads a study file and its template module, which the page describes but doesn't give",
    ("interchange.md", 'm = ix.read_pcf("line.pcf").to_model()'):
        "reads a PCF file the page doesn't give",
}


def examples() -> list[tuple[str, int, str]]:
    """(page, line, code) of every example block."""
    out = []
    for page in PAGES:
        text = page.read_text(encoding="utf-8")
        for m in re.finditer(r"^```python\n(.*?)^```", text, re.S | re.M):
            code = m.group(1)
            first = code.split("\n", 1)[0]
            if re.match(r"^[A-Za-z_][\w.]*\(", first) or first.startswith(">>>"):
                continue
            out.append((page.name, text[:m.start()].count("\n") + 1, code))
    return out


@pytest.mark.parametrize("page", sorted({p for p, _, _ in examples()}))
def test_the_page_examples_run(page, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    space: dict = {"__name__": "__example__"}
    for name, line, code in examples():
        if name != page:
            continue
        run = compile(code, f"docs/api/{page}:{line}", "exec")
        if (page, code.split("\n", 1)[0]) in EXEMPT:
            with pytest.raises(Exception):         # noqa: B017  (any failure: still exempt)
                exec(run, space)
        else:
            exec(run, space)


def test_every_exemption_is_an_example():
    have = {(p, c.split("\n", 1)[0]) for p, _, c in examples()}
    assert not set(EXEMPT) - have, "an exemption for a block that is gone"
