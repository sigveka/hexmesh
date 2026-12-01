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
Every validation driver imports (task 0090; the design session's answer
to 0084's follow-up 2): each ``validation/*/run.py`` and
``validation/tools/*.py`` is loaded as a module, not run, so a renamed or
moved hexmesh name fails the ordinary suite.  No OpenFOAM needed.
"""

import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
DRIVERS = sorted([*ROOT.glob("validation/*/run.py"), *ROOT.glob("validation/tools/*.py")])


@pytest.mark.parametrize("path", DRIVERS, ids=lambda p: str(p.relative_to(ROOT / "validation")))
def test_driver_imports(path, monkeypatch):
    name = f"_driver_{path.parent.name}_{path.stem}"
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, name, module)
    spec.loader.exec_module(module)              # __name__ is not "__main__": nothing runs
    assert module.__name__ == name


def test_every_case_has_a_driver():
    cases = {p.parent.name for p in ROOT.glob("validation/*/case.json")}
    assert cases <= {p.parent.name for p in DRIVERS}


# --- the names a driver takes from another (task 0213) ---------------------------
# A driver that loads another case's module by path (``wom = _load(...,
# "validation/womersley/run.py")``) reads its names as attributes, which
# importing doesn't check: task 0213's Womersley port dropped three names
# the pulsatile stenosis took, and only an OpenFOAM run found it.

import ast                                                         # noqa: E402
import re                                                          # noqa: E402

_LOADED = re.compile(r"validation/(\w+)/(\w+)\.py")


def _loads(path: Path) -> dict[str, Path]:
    """alias → the other case's module that *path* loads with ``_load``."""
    out = {}
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if (isinstance(node, ast.Assign) and len(node.targets) == 1
                and isinstance(node.targets[0], ast.Name) and isinstance(node.value, ast.Call)
                and getattr(node.value.func, "id", None) == "_load"):
            text = ast.unparse(node.value)
            m = _LOADED.search(text)
            if m and m.group(1) not in (path.parent.name, "tools"):
                out[node.targets[0].id] = ROOT / "validation" / m.group(1) / f"{m.group(2)}.py"
    return out


def _used(path: Path, alias: str) -> set[str]:
    return {n.attr for n in ast.walk(ast.parse(path.read_text(encoding="utf-8")))
            if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name)
            and n.value.id == alias}


_USES = [(p, alias, other) for p in sorted(ROOT.glob("validation/*/*.py"))
         for alias, other in _loads(p).items()]


@pytest.mark.parametrize("path, alias, other", _USES,
                         ids=[f"{p.parent.name}/{p.name}:{a}" for p, a, _ in _USES])
def test_names_taken_from_another_case_exist(path, alias, other, monkeypatch):
    name = f"_other_{other.parent.name}_{other.stem}"
    spec = importlib.util.spec_from_file_location(name, other)
    module = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, name, module)
    spec.loader.exec_module(module)
    missing = sorted(n for n in _used(path, alias) if not hasattr(module, n))
    assert not missing, f"{path.relative_to(ROOT)} takes {missing} from {other.relative_to(ROOT)}"
