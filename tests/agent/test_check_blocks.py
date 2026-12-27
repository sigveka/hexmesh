"""``hexmesh check --blocks``: every fitting's blocks before meshing, as VTK
(task 0272; ``hexmesh.assembly.block_preview``).  One cell per block, its cell data,
no gmsh, the worst block as ``validate()`` predicts it, and outside the
1.0 promise."""

from __future__ import annotations

import collections
import importlib
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

from hexmesh.agent import cli
from hexmesh.assembly import block_preview as _blocks

ROOT = Path(__file__).resolve().parents[2]
ARRAYS = {"fitting", "part", "block", "fitting_name", "type", "part_type", "material",
          "material_id", "counts", "cells", "min_sj"}


def _asm(name):
    asm = importlib.import_module("hexmesh.examples." + name).build()
    asm.validate()
    return asm


def _save(name, tmp_path):
    path = tmp_path / f"{name.rsplit('.', 1)[-1]}.json"
    path.write_text(json.dumps(_asm(name).to_dict()), encoding="utf-8")
    return path


@pytest.mark.parametrize("name", [
    "fittings.tee", "fittings.wye", "fittings.miter_bend", "fittings.equal_tee",
    "sections.insulated_network", "sections.duct_transition", "sections.duct_switch",
    "applications.hvac_branched", "applications.micromixer", "applications.storage_tank"])
def test_the_blocks_hold_every_cell(name):
    """Each fitting's blocks hold its exact cell count, composites (a tee on
    an H main, a transition with a switch end) included, and none is
    inverted."""
    asm = _asm(name)
    found, skipped = _blocks.blocks(asm)
    assert skipped == []
    per = collections.Counter()
    for b in found:
        per[b["fitting"]] += int(np.prod(b["counts"]))
    assert dict(per) == asm.cell_counts()
    assert min(b["min_sj"] for b in found) > 0


@pytest.mark.parametrize("name, kind", [("fittings.tee", "Tee"), ("fittings.wye", "Wye"),
                                        ("sections.insulated_network", "Wye")])
def test_the_worst_block_is_validates_worst_corner(name, kind):
    asm = _asm(name)
    e = next(x for x in asm._edges if type(x.fitting).__name__ == kind)
    lay = e.fitting.layout(e.frames, e.ports[0].spec)
    sj = lay.corner_jacobians()
    mine = [b for b in _blocks.blocks(asm)[0] if b["fitting"] == e.index]
    worst = min(mine, key=lambda b: b["min_sj"])
    assert worst["block"] == int(np.argmin(sj)) // 8
    assert worst["min_sj"] == pytest.approx(lay.validate()["min_corner_sj"], abs=1e-15)


def test_check_writes_one_cell_per_block_without_gmsh(tmp_path):
    """The hero network: the file, its cells and cell data, and gmsh never
    imported (a child process, so no other test's import counts)."""
    net, out = _save("sections.insulated_network", tmp_path), tmp_path / "blocks.vtk"
    code = ("import sys, json; from hexmesh.agent import cli\n"
            f"rc = cli.main(['check', {str(net)!r}, '--blocks', {str(out)!r}, '--json'])\n"
            "print(json.dumps({'rc': rc, 'gmsh': 'gmsh' in sys.modules}))")
    proc = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                          cwd=ROOT, check=True)
    envelope, tail = proc.stdout.strip().rsplit("\n", 1)
    assert json.loads(tail) == {"rc": 0, "gmsh": False}
    blocks = json.loads(envelope)["result"]["blocks"]
    assert blocks["path"] == str(out) and blocks["blocks"] == 211
    assert blocks["worst"]["fitting"] == "Wye4" and blocks["worst"]["material"] == "fluid"
    assert blocks["worst"]["value"] == pytest.approx(0.2114, abs=1e-4)
    text = out.read_text(encoding="utf-8")
    assert "CELLS 211 1899" in text and "CELL_TYPES 211" in text
    vtk = pytest.importorskip("vtk")
    reader = vtk.vtkUnstructuredGridReader()
    reader.SetFileName(str(out))
    reader.ReadAllFieldsOn()
    reader.Update()
    grid = reader.GetOutput()
    assert grid.GetNumberOfCells() == 211
    assert {grid.GetCellType(i) for i in range(211)} == {12}          # hexahedra
    data = grid.GetCellData()
    names = {data.GetAbstractArray(i).GetName() for i in range(data.GetNumberOfArrays())}
    assert names == ARRAYS
    assert data.GetAbstractArray("material").GetValue(0) == "fluid"
    assert data.GetArray("counts").GetNumberOfComponents() == 3


def test_the_markdown_names_the_worst_block(tmp_path, capsys):
    net, out = _save("fittings.tee", tmp_path), tmp_path / "tee.vtk"
    assert cli.main(["check", str(net), "--blocks", str(out)]) == 0
    text = capsys.readouterr().out
    assert "Blocks: 99 written to" in text and "Tee1's block 15 (fluid)" in text
    assert out.exists()


def test_a_failing_check_writes_no_blocks(tmp_path, capsys):
    asm = _asm("fittings.tee")
    d = asm.to_dict()
    d["edges"][1]["fitting"]["branch_radius"] = 10.0              # wider than the main
    net, out = tmp_path / "bad.json", tmp_path / "bad.vtk"
    net.write_text(json.dumps(d), encoding="utf-8")
    assert cli.main(["check", str(net), "--blocks", str(out), "--json"]) != 0
    result = json.loads(capsys.readouterr().out)["result"]
    assert result["ok"] is False and result["blocks"] is None
    assert not out.exists()


def test_the_option_is_not_promised():
    """The manifest marks it; the 1.0 inventory leaves it out."""
    from hexmesh.agent import manifest
    sys.path.insert(0, str(ROOT / "tools"))
    import api_inventory
    commands = manifest()["commands"]
    for name in ("check", "validate"):
        arg = {a["name"]: a for a in commands[name]["arguments"]}["--blocks"]
        assert arg["promised"] is False
        kept = api_inventory.promised_commands(commands)[name]["arguments"]
        assert "--blocks" not in {a["name"] for a in kept}
