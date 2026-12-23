#!/usr/bin/env python3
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
A developer's setup in one command (decision 0081 D; task 0256).  From
the repository root::

    python3 tools/dev_setup.py              # the venv, the hooks, a report
    python3 tools/dev_setup.py --dry-run    # what it would change; changes nothing
    python3 tools/dev_setup.py --venv PATH  # another venv than .venv/
    python3 tools/dev_setup.py --no-hooks   # leave core.hooksPath alone

It makes a venv (``.venv/``, git-ignored) with ``pip install -e
".[dev]"``, so ruff and mypy come at the ``dev`` extra's pins, and turns
on the hooks (``git config core.hooksPath tools/hooks``).  Then it reports,
without installing anything: gmsh (its version, or why it doesn't load),
Essens against the version the site build pins, an OpenFOAM runner (as
``tools/local_check.py`` looks for one) and ``gh``.  It writes nothing
outside the venv and ``.git/config``, and run again it changes only what
is missing.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOOKS = "tools/hooks"
VENV = ".venv"

#: run by the venv's Python: what it has installed, as JSON
_PROBE = r"""
import json, sys
from importlib import metadata
out = {"python": sys.version.split()[0], "versions": {}, "hexmesh": None}
for name in sys.argv[1:]:
    try:
        out["versions"][name] = metadata.version(name)
    except metadata.PackageNotFoundError:
        out["versions"][name] = None
try:
    import hexmesh
    out["hexmesh"] = hexmesh.__file__
except Exception:
    pass
print(json.dumps(out))
"""


def pins(root: Path | None = None) -> dict[str, str]:
    """The ``dev`` extra's exact pins (``ruff==0.17.6`` gives ``{"ruff":
    "0.17.6"}``), without environment markers that don't hold here."""
    root = root or ROOT
    spec = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    out = {}
    for req in spec["project"]["optional-dependencies"]["dev"]:
        m = re.match(r"^\s*([A-Za-z0-9_.-]+)==([^;\s]+)\s*(?:;\s*(.+))?$", req)
        if not m:
            continue
        marker = m.group(3)
        if marker:
            floor = re.fullmatch(r"python_version\s*>=\s*'(\d+)\.(\d+)'", marker.strip())
            if not floor or sys.version_info[:2] < (int(floor.group(1)), int(floor.group(2))):
                continue
        out[m.group(1)] = m.group(2)
    return out


def venv_python(venv: Path) -> Path:
    return venv / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def venv_state(venv: Path, names, root: Path | None = None) -> dict:
    """What *venv* holds: ``exists``, each of *names*' installed version
    (``None`` when missing), and ``editable``, whether ``hexmesh`` imports
    from *root*'s checkout."""
    root = root or ROOT
    py = venv_python(venv)
    if not py.exists():
        return {"exists": False, "versions": {n: None for n in names}, "editable": False}
    p = subprocess.run([str(py), "-c", _PROBE, *names], cwd=root, capture_output=True,
                       text=True)
    try:
        got = json.loads(p.stdout)
    except json.JSONDecodeError:
        return {"exists": True, "versions": {n: None for n in names}, "editable": False}
    here = got["hexmesh"]
    return {"exists": True, "versions": got["versions"],
            "editable": bool(here) and Path(here).resolve().is_relative_to(root.resolve())}


def hooks_path(root: Path | None = None) -> str | None:
    root = root or ROOT
    p = subprocess.run(["git", "config", "--get", "core.hooksPath"], cwd=root,
                       capture_output=True, text=True)
    return p.stdout.strip() or None


def _shown(venv: Path) -> str:
    """*venv* relative to the checkout when it's inside it."""
    return venv.relative_to(ROOT).as_posix() if venv.is_relative_to(ROOT) else str(venv)


def actions(state: dict, want: dict[str, str], hooks: str | None, venv: Path,
            with_hooks: bool = True) -> list[tuple[str, list[str]]]:
    """What to change, as ``(what, argv)``: nothing when *venv* already has
    the pins and the checkout, and the hooks are on (or not wanted)."""
    out, shown = [], _shown(venv)
    if not state["exists"]:
        out.append((f"make the venv {shown}", [sys.executable, "-m", "venv", str(venv)]))
    stale = [f"{n} {state['versions'].get(n) or 'missing'} (pinned {v})"
             for n, v in want.items() if state["versions"].get(n) != v]
    if not state["exists"] or stale or not state["editable"]:
        why = "; ".join(stale) if state["exists"] and stale else \
            "hexmesh not installed from this checkout" if state["exists"] else "a new venv"
        out.append((f'pip install -e ".[dev]" ({why})',
                    [str(venv_python(venv)), "-m", "pip", "install", "-q", "-e", ".[dev]"]))
    if with_hooks and hooks != HOOKS:
        out.append((f"turn on the hooks (core.hooksPath {hooks or 'unset'} -> {HOOKS})",
                    ["git", "config", "core.hooksPath", HOOKS]))
    return out


# --- what it reports, installing nothing --------------------------------------------------

def _run(argv: list[str], timeout: float = 60) -> subprocess.CompletedProcess | None:
    try:
        return subprocess.run(argv, cwd=ROOT, capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired):
        return None


def gmsh_line(python: str) -> str:
    """gmsh's version through *python*, or why it doesn't load (often a
    system library: docs/guide/install.md)."""
    p = _run([python, "-c", "import gmsh; print(gmsh.__version__)"])
    if p is not None and p.returncode == 0:
        return f"gmsh {p.stdout.strip()}: loads"
    last = (p.stderr.strip().splitlines() or ["no answer"])[-1] if p else "no answer"
    return f"gmsh: doesn't load ({last}); its system libraries: docs/guide/install.md"


def essens_pinned(root: Path | None = None) -> str | None:
    root = root or ROOT
    text = (root / ".github/workflows/site-build.yml").read_text(encoding="utf-8")
    m = re.search(r'ESSENS_VERSION:\s*"([^"]+)"', text)
    return m.group(1) if m else None


def essens_line(root: Path | None = None) -> str:
    root = root or ROOT
    want = essens_pinned(root)
    if not shutil.which("essens"):
        return f"Essens: not found (the site build pins {want}; only the docs site needs it)"
    p = _run(["essens", "--version"])
    got = re.search(r"\d+\.\d+\.\d+", p.stdout + p.stderr) if p else None
    if not got:
        return "Essens: found, but `essens --version` gave no version"
    same = got.group(0) == want
    return f"Essens {got.group(0)}: " + ("as the site build pins" if same
                                         else f"the site build pins {want}")


def openfoam_line() -> str:
    spec = importlib.util.spec_from_file_location("local_check", ROOT / "tools" / "local_check.py")
    lc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(lc)
    runner = lc.pick_runner()
    return f"OpenFOAM runner: {runner}" if runner else \
        "OpenFOAM runner: none (set HEXMESH_OPENFOAM, or start Docker); " \
        "the local check's OpenFOAM steps skip without one"


def gh_line() -> str:
    if not shutil.which("gh"):
        return "gh: not found (the maintainer's push and promotion use it)"
    p = _run(["gh", "auth", "status"])
    return "gh: logged in" if p is not None and p.returncode == 0 else \
        "gh: not logged in (gh auth login)"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.strip().split("\n\n")[0].strip(),
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--venv", default=VENV, help="the venv (default %(default)s, git-ignored)")
    ap.add_argument("--no-hooks", action="store_true", help="leave core.hooksPath alone")
    ap.add_argument("--dry-run", action="store_true",
                    help="say what would change, and report; change nothing")
    args = ap.parse_args(argv)
    venv = Path(args.venv)
    venv = venv if venv.is_absolute() else ROOT / venv
    want = pins()
    todo = actions(venv_state(venv, list(want)), want, hooks_path(), venv, not args.no_hooks)
    print("setup:" if todo else "setup: nothing to change (the venv has the pins, the hooks are on)")
    for what, cmd in todo:
        if args.dry_run:
            print(f"  would {what}")
            continue
        print(f"  {what} ...", flush=True)
        if subprocess.run(cmd, cwd=ROOT).returncode != 0:
            print(f"  FAILED: {' '.join(cmd)}", file=sys.stderr)
            return 1
    python = str(venv_python(venv)) if venv_python(venv).exists() else sys.executable
    print("\nfound (nothing installed):")
    for line in (gmsh_line(python), essens_line(), openfoam_line(), gh_line()):
        print(f"  {line}")
    rel = _shown(venv)
    activate = f"{rel}\\Scripts\\activate" if os.name == "nt" else f"source {rel}/bin/activate"
    print("\nnext:\n"
          f"  {activate}\n"
          "  python3 -m pytest -q                         # the fast suite\n"
          "  python3 tools/local_check.py --before-push   # before a push (the hook runs it)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
