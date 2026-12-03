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
API.md's signature headings match the code (decision 0064, task 0214):
``tools/api_headings.py --check`` in a fresh process, so what this one
has imported doesn't change what the packages export.
"""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_api_md_headings_match_the_code():
    run = subprocess.run([sys.executable, str(ROOT / "tools/api_headings.py"), "--check"],
                         capture_output=True, text=True, cwd=ROOT)
    assert run.returncode == 0, (
        "API.md's signature headings differ from the code; run "
        "python3 tools/api_headings.py and commit API.md\n" + run.stdout[-4000:]
        + run.stderr[-2000:])
