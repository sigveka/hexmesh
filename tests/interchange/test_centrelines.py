"""
Centreline graphs (task 0267, decision 0085): ``read_centrelines`` turns
a graph of nodes and edges into a network model, choosing a tee or a wye
at each junction; ``write_centrelines`` writes an assembly's graph.

The round trip is idempotent, not exact (0267, Q1): the format carries
geometry only and the reader chooses its own lengths, so the first build
differs from a hand-built assembly; the graph comes back the same and
the topology key is equal from the second build on.
"""

import json
import re
import math
import warnings
from collections import Counter
from pathlib import Path

import numpy as np
import pytest

from hexmesh import PipeSpec
from hexmesh.errors import HexmeshError
from hexmesh.interchange import build
from hexmesh.interchange.importers import centrelines as cl
from hexmesh.interchange.importers.centrelines import read_centrelines, write_centrelines
from hexmesh.study.stages import topology_key


def spec(section):
    return PipeSpec(n_arc=4).core("fluid", radius=section.diameter / 2, n_radial=2)


def graph(nodes, edges, unit="m"):
    """A graph document: *nodes* as (id, position, radius[, extra]) and
    *edges* as (a, b[, points])."""
    doc = {"format": cl.FORMAT, "version": 1,
           "nodes": [dict(id=n[0], position=list(map(float, n[1])), radius=n[2],
                          **(n[3] if len(n) > 3 else {})) for n in nodes],
           "edges": [dict(nodes=[e[0], e[1]], **({"points": e[2]} if len(e) > 2 else {}))
                     for e in edges]}
    if unit is not None:
        doc["unit"] = unit
    return doc


def built(doc, axial_cell=0.3, **kw):
    """(the reader's report, the assembly)."""
    model = read_centrelines(doc, **kw)
    report = model.report["centrelines"]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return report, build(model, spec, axial_cell=axial_cell, kinks="spline")


def types(asm, junctions_only=False):
    return [type(e.fitting).__name__ for e in asm.edges
            if not junctions_only or len(e.ports) > 2]


H = math.radians(35)                       # a 70° wye's half-angle


def wye_graph(tilt=0.0, length=8.0):
    """A 70° wye at w (stem from a), its left daughter turned *tilt*
    degrees out of the plane about its own projection."""
    t = math.radians(tilt)
    left = [-length * math.sin(H), length * math.sin(t) * math.cos(H),
            6 + length * math.cos(H)]
    right = [length * math.sin(H), 0, 6 + length * math.cos(H)]
    return graph([("a", [0, 0, 0], 1.0, {"inlet": True}), ("w", [0, 0, 6], 1.0),
                  ("l", left, 0.7, {"name": "left"}), ("r", right, 0.7, {"name": "right"})],
                 [("a", "w"), ("w", "l"), ("w", "r")])


class TestGraphsBuild:
    def test_a_single_bend(self):
        doc = graph([("a", [0, 0, 0], 0.5, {"inlet": True}), ("b", [5, 0, 5], 0.5, {"name": "out"})],
                    [("a", "b", [{"position": [0, 0, 5]}])])
        _, asm = built(doc)
        assert types(asm) == ["Straight", "SplinePipe"]
        assert sorted(asm.patch_name(i) for i in asm.open_interfaces()) == ["end1", "out"]

    def test_a_tee(self):
        doc = graph([("a", [0, 0, 0], 1.0), ("t", [6, 0, 0], 1.0), ("b", [12, 0, 0], 1.0),
                     ("c", [6, 6, 0], 0.5)], [("a", "t"), ("t", "b"), ("t", "c")])
        report, asm = built(doc)
        assert report["junctions"] == {"t": {"form": "tee", "angle": 90.0}}
        assert types(asm, junctions_only=True) == ["Tee"]
        assert report["inlet_chosen"] == "the end of largest radius"

    def test_a_wye_with_narrower_daughters(self):
        report, asm = built(wye_graph())
        assert report["junctions"]["w"]["form"] == "wye"
        assert report["junctions"]["w"]["angle"] == pytest.approx(70.0)
        assert Counter(types(asm))["Reducer"] == 2      # the daughters keep the stem's size
        assert [s["at"] for s in report["steps"]] == ["w", "w"]

    def test_a_non_coplanar_wye_within_the_limits_builds(self):
        report, asm = built(wye_graph(tilt=40))
        w = report["junctions"]["w"]
        assert 0 < w["out_of_plane"] <= cl.PLANE_TOL
        assert types(asm, junctions_only=True) == ["Wye"]

    def test_one_beyond_them_fails_naming_the_node_and_the_angle(self):
        with pytest.raises(HexmeshError) as e:
            read_centrelines(wye_graph(tilt=60))
        assert e.value.code == "ypiece_asymmetric"
        assert "node w" in str(e.value) and "out of the junction's plane" in str(e.value)
        assert e.value.value > cl.PLANE_TOL


CROSS = graph([("a", [0, 0, 0], 1.0), ("x", [8, 0, 0], 1.0), ("b", [16, 0, 0], 1.0),
               ("c", [8, 8, 0], 0.5), ("d", [8, -8, 0], 0.5)],
              [("a", "x"), ("x", "b"), ("x", "c"), ("x", "d")])


class TestHighValence:
    def test_a_degree_4_node_fails_by_default(self):
        with pytest.raises(HexmeshError) as e:
            read_centrelines(CROSS)
        assert e.value.code == "cross_unsupported"
        assert "node x joins 4 edges" in str(e.value)
        assert e.value.where["nodes"] == ["x"]

    def test_it_builds_with_split_junctions(self):
        report, asm = built(CROSS, split_junctions=True)
        assert types(asm, junctions_only=True) == ["Tee", "Tee"]
        (split,) = report["splits"]
        assert split["node"] == "x" and split["segment_length"] > 0


def test_an_edge_too_short_between_two_junctions_names_both_nodes():
    dl = np.array([-math.sin(H), 0, math.cos(H)])
    dr = np.array([math.sin(H), 0, math.cos(H)])
    w1 = np.array([0.0, 0, 6])
    w2 = w1 + 1.0 * dr                     # 1 m on: far less than two balls

    def daughter(c, axis, side):
        n = np.array([axis[2], 0, -axis[0]])
        return c + 8 * (math.cos(H) * axis + side * math.sin(H) * n)

    doc = graph([("a", [0, 0, 0], 1.0), ("w1", w1, 1.0), ("w2", w2, 1.0),
                 ("l", w1 + 8 * dl, 1.0), ("r1", daughter(w2, dr, 1), 1.0),
                 ("r2", daughter(w2, dr, -1), 1.0)],
                [("a", "w1"), ("w1", "l"), ("w1", "w2"), ("w2", "r1"), ("w2", "r2")])
    with pytest.raises(HexmeshError) as e:
        read_centrelines(doc)
    assert e.value.code == "run_length_too_short"
    assert "edge w1–w2" in str(e.value) and "m more" in str(e.value)
    assert e.value.where["nodes"] == ["w1", "w2"]


class TestUnits:
    TWO = [("a", [0, 0, 0], 1), ("b", [0, 0, 5], 1)]

    def test_a_missing_unit_fails(self):
        with pytest.raises(HexmeshError) as e:
            read_centrelines(graph(self.TWO, [("a", "b")], unit=None))
        assert e.value.code == "reader_format_invalid" and e.value.where["field"] == "unit"

    def test_units_supplies_it(self):
        model = read_centrelines(graph(self.TWO, [("a", "b")], unit=None), units="cm")
        (line,) = [p for p in model.parts.values() if type(p).__name__ == "Polyline"]
        assert model.ports[line.ports[-1]].position[2] == pytest.approx(0.05)

    def test_a_file_unit_that_disagrees_with_units_fails(self):
        with pytest.raises(HexmeshError, match="the file's unit is 'mm'"):
            read_centrelines(graph(self.TWO, [("a", "b")], unit="mm"), units="cm")


@pytest.mark.parametrize("change, match", [
    (lambda d: d.update(format="other"), "format must be"),
    (lambda d: d.update(version=2), "version 2 is not supported"),
    (lambda d: d["nodes"][0].update(radius=-1), "radius must be a positive number"),
    (lambda d: d["nodes"].append(dict(d["nodes"][0])), "two nodes have the id"),
    (lambda d: d["edges"][0].update(colour="red"), "unknown key"),
    (lambda d: d["edges"].append({"nodes": ["a", "b"]}), "a loop"),
])
def test_a_malformed_graph_names_what_is_wrong(change, match):
    doc = graph(TestUnits.TWO, [("a", "b")])
    change(doc)
    with pytest.raises(HexmeshError, match=match):
        read_centrelines(doc)


def test_the_example_files_follow_the_schema(tmp_path):
    jsonschema = pytest.importorskip("jsonschema")
    v = jsonschema.Draft202012Validator(cl.SCHEMA)
    for doc in (wye_graph(), CROSS):
        assert list(v.iter_errors(doc)) == []
    p = tmp_path / "g.json"
    p.write_text(json.dumps(wye_graph()), encoding="utf-8")
    assert read_centrelines(p).report["centrelines"]["junction_forms"] == {"tee": 0, "wye": 1}


def test_errors_name_the_graphs_parts():
    """The builder's own refusals name the edge or node, by the reader's
    formatter: here a reducer on a curve."""
    doc = graph([("a", [0, 0, 0], 1.0), ("b", [0, 0, 10], 1.0)],
                [("a", "b", [{"position": [0, 0, 5], "radius": 1.0},
                             {"position": [3, 0, 6], "radius": 0.6}])])
    with pytest.raises(HexmeshError, match=r"edge a–b"):
        built(doc)


# --- the round trip (Q1, option B) -------------------------------------------------

def _nodes(doc):
    """The graph's nodes as comparable facts: (position, radius, degree,
    name, inlet), in metres, sorted by position."""
    scale = cl.UNITS[doc["unit"]]
    degree = Counter(n for e in doc["edges"] for n in e["nodes"])
    return sorted((tuple(np.round(np.array(n["position"]) * scale, 7)), n["radius"] * scale,
                   degree[n["id"]], n.get("name"), n.get("inlet", False))
                  for n in doc["nodes"])


def _same_graph(d1, d2, tol):
    n1, n2 = _nodes(d1), _nodes(d2)
    assert len(n1) == len(n2)
    for a, b in zip(n1, n2):
        assert np.linalg.norm(np.subtract(a[0], b[0])) <= tol
        assert a[1] == pytest.approx(b[1], rel=1e-9)
        assert a[2:] == b[2:]                          # degree, name, inlet


def test_the_bronchial_tree_round_trips():
    """Write → read → build gives the same graph, the same junction
    fittings (31 wyes) and the same 32 named outlets; the topology key is
    equal from the second build on."""
    from hexmesh.examples.applications import bronchial_tree as ex
    a0 = ex.build()
    d1 = write_centrelines(a0, unit="mm")
    r1, a1 = built(d1, axial_cell=0.004)
    d2 = write_centrelines(a1, unit="mm")
    r2, a2 = built(d2, axial_cell=0.004)
    _, a3 = built(write_centrelines(a2, unit="mm"), axial_cell=0.004)

    _same_graph(d1, d2, tol=1e-9)
    assert Counter(f["form"] for f in r1["junctions"].values()) == {"wye": 31}
    assert types(a1, junctions_only=True) == types(a0, junctions_only=True) == ["Wye"] * 31
    assert sorted(a1.patch_name(i) for i in a1.open_interfaces()) == \
        sorted(a0.patch_name(i) for i in a0.open_interfaces())
    assert a1.patch_name(a1.inlet) == "trachea"
    assert topology_key(a2) == topology_key(a3)


def test_the_writer_refuses_what_the_format_cannot_hold():
    from hexmesh.examples.sections import duct_switch as ex
    with pytest.raises(HexmeshError, match="write_centrelines"):
        write_centrelines(ex.build())


def test_the_writer_writes_a_file(tmp_path):
    from hexmesh.examples.applications import district_heating as ex
    p = tmp_path / "network.json"
    doc = write_centrelines(ex.build(), p, unit="mm")
    assert json.loads(p.read_text(encoding="utf-8")) == doc
    assert [n.get("inlet", False) for n in doc["nodes"]].count(True) == 1


def test_the_writer_names_a_head():
    """Task 0278: a head closes an end, and the format's ends are open
    (the pot still's inlet is closed by one since then)."""
    from hexmesh.examples.applications import pot_still as ex
    with pytest.raises(HexmeshError, match="bottom: a Head can't be written"):
        write_centrelines(ex.build())


# --- the guide's examples (docs/guide/centrelines.md) -----------------------------

GUIDE = Path(__file__).resolve().parents[2] / "docs" / "guide" / "centrelines.md"


def _blocks(lang):
    return re.findall(rf"```{lang}\n(.*?)```", GUIDE.read_text(encoding="utf-8"), flags=re.S)


def test_the_guides_example_builds_as_it_says():
    doc = json.loads(_blocks("json")[0])
    report, asm = built(doc, axial_cell=0.02)
    assert {n: j["form"] for n, j in report["junctions"].items()} == {"t": "tee", "w": "wye"}
    assert report["junctions"]["w"]["angle"] == pytest.approx(60, abs=0.1)
    assert sorted(asm.patch_name(i) for i in asm.open_interfaces()) == \
        ["branch", "inlet", "lower", "upper"]


def test_the_guides_vmtk_conversion_reads(tmp_path, monkeypatch):
    """The VMTK snippet, on a hand-made branch-split centreline: three
    lines meeting at one point, the radius in the point array VMTK
    writes."""
    vtk = pytest.importorskip("vtk")
    from vtk.util.numpy_support import numpy_to_vtk
    lines = [[(0, 0, z) for z in np.linspace(0, 60, 7)]]
    for side in (-1, 1):
        lines.append([(side * t * math.sin(H), 0, 60 + t * math.cos(H))
                      for t in np.linspace(0, 80, 9)])
    points, cells, radii = vtk.vtkPoints(), vtk.vtkCellArray(), []
    for k, line in enumerate(lines):
        ids = []
        for p in line:
            ids.append(points.InsertNextPoint(*p))
            radii.append(10.0 if k == 0 else 7.0)
        cells.InsertNextCell(len(ids), ids)
    data = vtk.vtkPolyData()
    data.SetPoints(points)
    data.SetLines(cells)
    arr = numpy_to_vtk(np.array(radii))
    arr.SetName("MaximumInscribedSphereRadius")
    data.GetPointData().AddArray(arr)
    writer = vtk.vtkXMLPolyDataWriter()
    writer.SetFileName(str(tmp_path / "centerlines.vtp"))
    writer.SetInputData(data)
    writer.Write()
    monkeypatch.chdir(tmp_path)
    exec(compile(_blocks("python")[-1], str(GUIDE), "exec"), {})
    report = read_centrelines(tmp_path / "graph.json").report["centrelines"]
    assert report["junction_forms"] == {"tee": 0, "wye": 1}
