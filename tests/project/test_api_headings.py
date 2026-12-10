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
