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
*Your first simulation* (``docs/guide/first-simulation.md``; task 0218,
decision 0067): the page is the test's input, so they can't drift.  The
seven case files the test writes are the page's own text, its Python
blocks run as shown, and its quoted outputs are what they print.  The
OpenFOAM run itself is opt-in (``-m openfoam``, v2406 in Docker).
"""

import contextlib
import io
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
PAGE = ROOT / "docs" / "guide" / "first-simulation.md"
#: the files the page shows, in its order
FILES = ["system/controlDict", "system/fvSchemes", "system/fvSolution",
         "constant/transportProperties", "constant/turbulenceProperties", "0/U", "0/p"]


def case_files() -> dict[str, str]:
    """Each ``**`elbow/<path>`**`` on the page → the ``cpp`` block after it."""
    text = PAGE.read_text(encoding="utf-8")
    found = re.findall(r"^\*\*`elbow/([\w/]+)`\*\*.*?^```cpp\n(.*?)^```", text, re.M | re.S)
    return dict(found)


def python_blocks() -> list[str]:
    return re.findall(r"^```python\n(.*?)^```", PAGE.read_text(encoding="utf-8"), re.M | re.S)


def write_case(where: Path) -> None:
    for rel, text in case_files().items():
        (where / "elbow" / rel).parent.mkdir(parents=True, exist_ok=True)
        (where / "elbow" / rel).write_text(text, encoding="utf-8", newline="\n")


def run_block(code: str, where: Path, monkeypatch) -> str:
    """*code* run in *where*, as a reader would; what it printed."""
    monkeypatch.chdir(where)
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        exec(compile(code, str(PAGE), "exec"), {"__name__": "__page__"})
    return out.getvalue()


#: the same seven files, to copy (task 0243)
CASE_DIR = ROOT / "docs" / "guide" / "first-simulation" / "elbow"


def test_the_case_folder_is_the_pages_files_byte_for_byte():
    """Each file in the folder equals the page's block (the fence
    stripped), and the folder holds those seven and nothing else."""
    held = sorted(p.relative_to(CASE_DIR).as_posix() for p in CASE_DIR.rglob("*") if p.is_file())
    assert held == sorted(FILES)
    for rel, text in case_files().items():
        assert (CASE_DIR / rel).read_bytes() == text.encode("utf-8"), \
            f"{rel}: the folder's file differs from the page's block"


def test_the_fetch_loop_names_the_seven_files():
    loop = re.search(r"^for f in (.*?); do$", PAGE.read_text(encoding="utf-8"), re.M | re.S)
    assert loop and loop.group(1).replace("\\\n", " ").split() == FILES


def test_the_page_shows_the_seven_files_in_order():
    assert list(case_files()) == FILES


@pytest.mark.parametrize("rel", FILES)
def test_each_file_is_a_whole_dictionary(rel):
    text = case_files()[rel]
    header = re.match(r"FoamFile \{ version 2\.0; format ascii; class (\w+); object (\w+); \}\n", text)
    assert header and header.group(2) == rel.rsplit("/", 1)[1]
    assert text.count("{") == text.count("}") and text.count("(") == text.count(")")
    body = text.split("\n", 1)[1]
    while re.search(r"\{[^{}]*\}", body):                      # nested blocks out
        body = re.sub(r"\{[^{}]*\}", "", body)
    for line in filter(str.strip, body.splitlines()):
        assert line.rstrip().endswith(";") or re.fullmatch(r"\s*\w+\s*", line), line


def test_the_mesh_block_prints_what_the_page_says(tmp_path, monkeypatch):
    mesh, _ = python_blocks()
    printed = run_block(mesh, tmp_path, monkeypatch).split()
    assert printed[0] == "4992" and "# 4992" in mesh
    assert round(float(printed[1]), 2) == 0.79 and "# 0.79" in mesh
    roles = json.loads((tmp_path / "elbow.roles.json").read_text(encoding="utf-8"))
    groups = {g for g in roles["groups"] if not g.startswith("fluid") or "_" in g}
    assert groups == {"fluid_inlet", "fluid_outlet", "fluid_wall"}
    for field in ("0/U", "0/p"):
        named = set(re.findall(r"^    (\w+)\s+\{", case_files()[field], re.M))
        assert named == groups, field


def _have_image() -> bool:
    if shutil.which("docker") is None:
        return False
    return subprocess.run(["docker", "image", "inspect", "opencfd/openfoam-default:2406"],
                          capture_output=True).returncode == 0


@pytest.fixture
def restore_runner():
    from hexmesh.study import openfoam as of
    before = of.runner()
    yield
    of.set_runner(before)


@pytest.mark.openfoam
@pytest.mark.skipif(not _have_image(), reason="no opencfd/openfoam-default:2406 image")
def test_the_page_runs_to_a_converged_elbow(tmp_path, monkeypatch, restore_runner):
    """Every step as the page shows it: the mesh, the seven files, the
    conversion, checkMesh and simpleFoam, to the convergence it quotes."""
    mesh, run = python_blocks()
    run_block(mesh, tmp_path, monkeypatch)
    write_case(tmp_path)
    printed = run_block(run, tmp_path, monkeypatch)
    page = PAGE.read_text(encoding="utf-8")
    said = re.search(r"`(SIMPLE solution converged in (\d+) iterations)`", page)
    assert "True" in printed and said.group(1) in printed
    assert (tmp_path / "elbow" / said.group(2) / "U").is_file()
    boundary = (tmp_path / "elbow/constant/polyMesh/boundary").read_text(encoding="utf-8")
    assert re.search(r"fluid_wall\s*\{\s*type\s+wall;", boundary)
