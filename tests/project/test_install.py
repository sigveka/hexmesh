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
The package as installed (task 0080): what the sdist and wheel hold, and a
wheel installed into a fresh venv imports, meshes an example and runs the
console command.  Opt-in: ``-m slow``; CI doesn't run it.

Validation needs a checkout (decision 0054, task 0170): the wheel holds no
``validation`` and gives none, and the documented workflow (a clone,
``pip install -e .`` in a venv, the commands from its top folder) works.

The build uses the installed setuptools (``setuptools.build_meta``, no
isolated environment), so it needs no network.  The venv reuses the
system's site packages for the dependencies (gmsh, numpy, scipy) and
installs only the wheel, with ``--no-index``; its own ``hexmesh`` comes from
the wheel alone (the test runs outside the checkout).
"""

import json
import re
import shutil
import subprocess
import sys
import tarfile
import zipfile
from pathlib import Path

import pytest

import hexmesh

ROOT = Path(__file__).resolve().parents[2]

pytestmark = pytest.mark.slow


def _pyproject_version() -> str:
    return re.search(r'^version\s*=\s*"([^"]+)"', (ROOT / "pyproject.toml").read_text(encoding="utf-8"),
                     re.M).group(1)


def test_versions_agree():
    """``hexmesh.__version__`` = pyproject's = CITATION.cff's."""
    cff = re.search(r"^version:\s*(\S+)", (ROOT / "CITATION.cff").read_text(encoding="utf-8"), re.M).group(1)
    assert hexmesh.__version__ == _pyproject_version() == cff


def copy_checkout(dst: Path) -> Path:
    """The checkout's files (tracked, and untracked but not ignored) in
    *dst*: what a clone of this commit would hold, plus work in progress."""
    tracked = subprocess.run(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
                             cwd=ROOT, capture_output=True,
                             check=True).stdout.decode().split("\0")
    for rel in filter(None, tracked):
        f = ROOT / rel
        if f.is_file():
            (dst / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, dst / rel)
    return dst


def fresh_venv(where: Path) -> Path:
    """A venv reusing the system's site packages (gmsh, numpy, scipy), so
    nothing is downloaded; its interpreter."""
    import venv as _venv                                   # noqa: F401  (skip without it)
    made = subprocess.run([sys.executable, "-m", "venv", "--system-site-packages", str(where)],
                          capture_output=True, text=True)
    if made.returncode != 0:
        pytest.skip(f"no venv: {made.stderr.strip()[-200:]}")
    return where / "bin" / "python"


@pytest.fixture(scope="module")
def dists(tmp_path_factory):
    """(sdist, wheel) built from a copy of the checkout, so the build
    leaves nothing in the working tree."""
    pytest.importorskip("setuptools")
    src = copy_checkout(tmp_path_factory.mktemp("src"))
    out = tmp_path_factory.mktemp("dist")
    built = []
    for what in ("sdist", "wheel"):                 # one process each
        code = (f"import sys; from setuptools import build_meta as b; "
                f"print('BUILT', b.build_{what}(sys.argv[1]))")
        run = subprocess.run([sys.executable, "-c", code, str(out)], cwd=src,
                             capture_output=True, text=True)
        assert run.returncode == 0, run.stderr[-3000:]
        built.append(next(l for l in run.stdout.splitlines() if l.startswith("BUILT")).split()[1])
    sdist, wheel = built
    return out / sdist, out / wheel


def test_wheel_holds_every_subpackage(dists):
    _, wheel = dists
    names = zipfile.ZipFile(wheel).namelist()
    found = {str(Path(n).parent).replace("/", ".") for n in names
             if n.endswith("__init__.py")}
    expected = {str(p.parent.relative_to(ROOT)).replace("/", ".")
                for p in (ROOT / "hexmesh").rglob("__init__.py")}
    assert expected <= found
    assert "hexmesh.examples.applications" in found
    assert any(n.endswith("hexmesh/examples/applications/hvac_branched.py") for n in names)
    entry = next(n for n in names if n.endswith(".dist-info/entry_points.txt"))
    assert "hexmesh-study = hexmesh.study.__main__:main" in \
        zipfile.ZipFile(wheel).read(entry).decode()


def test_sdist_contents(dists):
    sdist, _ = dists
    names = [n.split("/", 1)[1] for n in tarfile.open(sdist).getnames() if "/" in n]
    for f in ("LICENSE", "README.md", "CITATION.cff", "pyproject.toml"):
        assert f in names, f
    assert not [n for n in names if n.startswith(("docs/papers", "validation/"))
                or n.endswith((".msh", ".pdf"))]


@pytest.fixture(scope="module")
def venv(dists, tmp_path_factory):
    _, wheel = dists
    env = tmp_path_factory.mktemp("venv")
    py = fresh_venv(env)
    run = subprocess.run([str(py), "-m", "pip", "install", "--no-index", "--no-deps",
                          str(wheel)], capture_output=True, text=True)
    assert run.returncode == 0, run.stdout[-2000:] + run.stderr[-2000:]
    check = subprocess.run([str(py), "-m", "pip", "check"], capture_output=True, text=True)
    assert "hexmesh" not in check.stdout, check.stdout       # its dependencies are met
    return env


def test_installed_package_meshes_an_example(venv, tmp_path):
    code = ("import json, hexmesh; from hexmesh.examples.fittings import tee; "
            "r = tee.main(); print(json.dumps({'file': hexmesh.__file__, "
            "'version': hexmesh.__version__, 'predicted': r.predicted, 'meshed': r.meshed}))")
    run = subprocess.run([str(venv / "bin" / "python"), "-c", code], cwd=tmp_path,
                         capture_output=True, text=True)
    assert run.returncode == 0, run.stderr[-3000:]
    r = json.loads(run.stdout.strip().splitlines()[-1])
    assert str(venv) in r["file"]                          # the installed copy, not the checkout
    assert r["version"] == _pyproject_version()
    assert r["meshed"] == r["predicted"] > 0
    assert (tmp_path / "tee.msh").stat().st_size > 0


def test_console_command(venv, tmp_path):
    run = subprocess.run([str(venv / "bin" / "hexmesh-study"), "--help"], cwd=tmp_path,
                         capture_output=True, text=True)
    assert run.returncode == 0, run.stderr
    assert run.stdout.startswith("usage: hexmesh-study")


def test_the_hexmesh_command_starts_from_the_shipped_example(venv, tmp_path):
    """The start screen's first step works from an installed wheel: the
    example network is package data (task 0204)."""
    exe = str(venv / "bin" / "hexmesh")
    start = subprocess.run([exe], cwd=tmp_path, capture_output=True, text=True)
    assert start.returncode == 0 and "`hexmesh estimate example`" in start.stdout, start.stderr
    run = subprocess.run([exe, "estimate", "example", "--json"], cwd=tmp_path,
                         capture_output=True, text=True)
    assert run.returncode == 0, run.stderr
    assert json.loads(run.stdout)["result"]["cells"] == 2448


# --- validation needs a checkout (decision 0054, task 0170) ---------------------------

def test_validation_is_not_in_the_wheel_nor_importable_from_it(dists, venv, tmp_path):
    """The package boundary, and the docs' claim that the wheel isn't
    enough: no ``validation/`` in the wheel, and outside the repository
    the installed hexmesh gives no ``validation``."""
    _, wheel = dists
    assert not [n for n in zipfile.ZipFile(wheel).namelist() if n.startswith("validation/")]
    run = subprocess.run([str(venv / "bin" / "python"), "-c", "import validation"],
                         cwd=tmp_path, capture_output=True, text=True)
    assert run.returncode != 0
    assert "ModuleNotFoundError: No module named 'validation'" in run.stderr, run.stderr[-2000:]


def test_the_documented_checkout_workflow(tmp_path):
    """README *Validate or volunteer*: a clone, ``pip install -e .`` in a
    venv, then the commands from the clone's top folder.  The copy stands
    in for the clone; the venv's interpreter runs everything, so the
    repository's own path can't leak in."""
    pytest.importorskip("setuptools")
    clone = copy_checkout(tmp_path / "hexmesh")
    py = fresh_venv(tmp_path / "venv")
    run = subprocess.run([str(py), "-m", "pip", "install", "--no-index", "--no-deps",
                          "--no-build-isolation", "-e", "."], cwd=clone,
                         capture_output=True, text=True)
    assert run.returncode == 0, run.stdout[-2000:] + run.stderr[-2000:]
    where = subprocess.run([str(py), "-c", "import hexmesh, validation; "
                            "print(hexmesh.__file__); print(*validation.__path__)"],
                           cwd=clone, capture_output=True, text=True)
    assert where.returncode == 0, where.stderr[-2000:]
    found = where.stdout.split()
    assert len(found) == 2 and all(Path(f).resolve().is_relative_to(clone.resolve())
                                   for f in found), where.stdout
    cases = sorted(p.parent.name for p in (clone / "validation").glob("*/volunteer.json"))
    listed = subprocess.run([str(py), "-m", "validation.volunteer", "list"], cwd=clone,
                            capture_output=True, text=True)
    assert listed.returncode == 0, listed.stderr[-2000:]
    assert cases and any(c in listed.stdout for c in cases), listed.stdout[-2000:]
    door = subprocess.run([str(py), "-m", "validation", "list"], cwd=clone,
                          capture_output=True, text=True)
    assert door.returncode == 0, door.stderr[-2000:]
    assert "poiseuille" in door.stdout
