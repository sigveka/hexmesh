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
The export drivers (``validation/exports/<consumer>/run.py``) load case
modules by path (``mms = _load("mms_run", "validation/mms/run.py")``) and
use their names.  CI can't run them (no code_saturne, SU2 or FEniCSx), so
a name a case drops breaks them unseen: task 0213's split did, task 0229
found it.  This reads each driver's syntax tree for the attributes it uses
on each loaded module (``mms.CASES``, ``mms.mesh_.centroids``) and checks
they exist, loading the case modules but no solver.
"""

import ast
import importlib.util
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
DRIVERS = sorted((ROOT / "validation" / "exports").glob("*/run.py"))


def loaded(tree: ast.AST) -> dict[str, str]:
    """``{name: path}`` for each ``name = _load("…", "path")`` in the tree
    (module level or in a function)."""
    out = {}
    for node in ast.walk(tree):
        if (isinstance(node, ast.Assign) and len(node.targets) == 1
                and isinstance(node.targets[0], ast.Name) and isinstance(node.value, ast.Call)
                and isinstance(node.value.func, ast.Name) and node.value.func.id == "_load"
                and len(node.value.args) == 2 and isinstance(node.value.args[1], ast.Constant)):
            out[node.targets[0].id] = node.value.args[1].value
    return out


def chains(tree: ast.AST, names: set[str]) -> set[tuple[str, ...]]:
    """Each attribute chain used on a loaded module: ``mms.mesh_.centroids``
    as ``("mms", "mesh_", "centroids")``, with its shorter heads."""
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute):
            parts, n = [], node
            while isinstance(n, ast.Attribute):
                parts.append(n.attr)
                n = n.value
            if isinstance(n, ast.Name) and n.id in names:
                found.add((n.id, *reversed(parts)))
    return found


def _module(name: str, rel: str) -> types.ModuleType:
    spec = importlib.util.spec_from_file_location(f"export_guard_{name}", ROOT / rel)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def missing(driver: Path) -> list[str]:
    """``name.attr…`` chains *driver* uses that don't resolve."""
    tree = ast.parse(driver.read_text(encoding="utf-8"))
    paths = loaded(tree)
    modules = {name: _module(name, rel) for name, rel in paths.items()}
    bad = []
    for chain in sorted(chains(tree, set(paths))):
        obj = modules[chain[0]]
        for i, attr in enumerate(chain[1:], 1):
            if not hasattr(obj, attr):
                bad.append(".".join(chain[:i + 1]))
                break
            obj = getattr(obj, attr)
            if not isinstance(obj, types.ModuleType):
                break                              # a value's own attributes aren't the case's
    return bad


def test_there_are_export_drivers():
    assert {d.parent.name for d in DRIVERS} >= {"code_saturne", "su2", "fenicsx"}


@pytest.mark.parametrize("driver", DRIVERS, ids=[d.parent.name for d in DRIVERS])
def test_every_name_a_driver_uses_from_a_case_exists(driver):
    bad = missing(driver)
    assert not bad, f"{driver.relative_to(ROOT).as_posix()} uses names its case modules lack: {bad}"


def test_the_guard_finds_a_planted_missing_name(tmp_path):
    f = tmp_path / "run.py"
    f.write_text('def _load(a, b): ...\n'
                 'mms = _load("mms_run", "validation/mms/run.py")\n'
                 'x = mms.CASES, mms.mesh_.centroids_gone, mms.no_such_name\n', encoding="utf-8")
    assert missing(f) == ["mms.mesh_.centroids_gone", "mms.no_such_name"]
