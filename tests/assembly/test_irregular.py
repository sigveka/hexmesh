"""Irregular edges and lines, per fitting (task 0269)."""

from __future__ import annotations

import warnings

import numpy as np
import pytest

from hexmesh import Assembly, Bend, PipeSpec, Session, Straight, Tee, Transition, Wye
from hexmesh.assembly import AssemblyError
from hexmesh.assembly.irregular import (chain, format_markdown, irregular_edges,
                                        irregular_lines, signature)
from hexmesh.study.stages import topology_key


def _grid(n=2):
    """An n×n×n block of unit cubes: nodes and gmsh-ordered hexes."""
    idx = lambda i, j, k: (k * (n + 1) + j) * (n + 1) + i
    nodes = np.array([(i, j, k) for k in range(n + 1) for j in range(n + 1)
                      for i in range(n + 1)], float)
    conn = np.array([[idx(i, j, k), idx(i + 1, j, k), idx(i + 1, j + 1, k), idx(i, j + 1, k),
                      idx(i, j, k + 1), idx(i + 1, j, k + 1), idx(i + 1, j + 1, k + 1),
                      idx(i, j + 1, k + 1)]
                     for k in range(n) for j in range(n) for i in range(n)])
    return nodes, conn


def test_a_cartesian_block_has_no_irregular_edge():
    """Inside 4 cells, on a face 2, along a block's edge 1: all regular."""
    _, conn = _grid(2)
    found = irregular_edges(conn)
    assert not found["irregular"].any()
    assert sorted(set(found["cells"].tolist())) == [1, 2, 4]
    assert found["boundary"].sum() == len(found["edges"]) - 6     # 6 inside edges


def test_a_notch_makes_boundary_edges_of_three_cells():
    """Drop one column of a 2×2 block: the edge at the notch's inner corner
    has 3 cells and lies on the boundary, where 2 is regular."""
    nodes, conn = _grid(2)
    keep = [h for h in range(len(conn)) if h % 4 != 3]           # the i = j = 1 column
    found = irregular_edges(conn[keep])
    bad = found["irregular"]
    assert bad.sum() == 2 and (found["cells"][bad] == 3).all() and found["boundary"][bad].all()


def test_chain_joins_through_two_edge_vertices_and_closes_loops():
    edges = np.array([[0, 1], [1, 2], [2, 3], [5, 6], [6, 7], [7, 5]])
    lines = chain(edges, ["a"] * 6)
    assert sorted((len(p), closed) for p, closed in lines) == [(4, False), (4, True)]
    # a change of key breaks a line
    assert len(chain(edges[:3], ["a", "a", "b"])) == 2


def _report(asm):
    with Session("irregular"), warnings.catch_warnings():
        warnings.simplefilter("ignore")
        asm.mesh()
        return irregular_lines(asm)


def test_the_oh_straights_four_inner_corners_are_four_lines_of_three():
    spec = PipeSpec(n_arc=4).core("fluid", radius=0.1, n_radial=2)
    asm = Assembly(spec)
    asm.add(Straight(0.3, n_layers=5))
    r = _report(asm)
    (f,) = r["fittings"]
    assert [(d["where"], d["cells_around"], d["regular"], d["edges"]) for d in f["lines"]] \
        == [("inside", 3, 4, 5)] * 4
    assert all(d["length"] == pytest.approx(0.3) for d in f["lines"])
    assert r["irregular_edges"] == 20


def test_irregular_lines_needs_a_mesh():
    asm = Assembly(PipeSpec(n_arc=4).core("fluid", radius=0.1, n_radial=2))
    asm.add(Straight(0.3, n_layers=2))
    with Session("irregular"), pytest.raises(AssemblyError) as e:
        irregular_lines(asm)
    assert e.value.code == "no_mesh_yet"


def _spec(radius=0.1):
    return PipeSpec(n_arc=4).core("fluid", radius=radius, n_radial=2)


def _straight(r, length):
    asm = Assembly(_spec(r))
    asm.add(Straight(length, n_layers=4))
    return asm


def _bend(r, radius, angle):
    asm = Assembly(_spec(r))
    asm.add(Straight(0.2, n_layers=2))
    asm.add(Bend(radius, angle, n_layers=6))
    return asm


def _tee(r, branch):
    asm = Assembly(_spec(r))
    asm.add(asm.add(Straight(0.2, n_layers=2)),
            Tee(branch_radius=branch, run_length=4 * r, branch_length=4 * r))
    return asm


def _wye(r, angle):
    asm = Assembly(_spec(r))
    asm.add(Straight(0.2, n_layers=2))
    asm.add(Wye(angle=angle, run_length=3 * r, branch_length=4 * r, n_run=3, n_branch=4,
                n_split=3))
    return asm


def _transition(r, half_w, half_h):
    out = PipeSpec(n_width=4, n_height=4).core("fluid", half_w=half_w, half_h=half_h,
                                                n_radial=2, layout="oh")
    asm = Assembly(_spec(r))
    asm.add(Straight(0.2, n_layers=2))
    asm.add(Transition(out, length=0.3, n_layers=4))
    return asm


VARIANTS = {
    "straight": (lambda: _straight(0.1, 0.3), lambda: _straight(0.15, 0.5)),
    "bend": (lambda: _bend(0.1, 0.3, 90), lambda: _bend(0.12, 0.5, 60)),
    "tee": (lambda: _tee(0.1, 0.06), lambda: _tee(0.12, 0.05)),
    "wye": (lambda: _wye(0.1, 60), lambda: _wye(0.12, 80)),
    "transition": (lambda: _transition(0.1, 0.14, 0.07), lambda: _transition(0.12, 0.16, 0.06)),
}


@pytest.mark.parametrize("name", sorted(VARIANTS))
def test_a_fittings_irregular_lines_are_a_topology_fact(name):
    """Two geometries of one topology key: the same lines per fitting
    (count, cells round each, edges along each, inside or boundary)."""
    a, b = (build() for build in VARIANTS[name])
    assert topology_key(a) == topology_key(b)
    ra, rb = _report(a), _report(b)
    assert signature(ra) == signature(rb)
    assert any(f["lines"] for f in ra["fittings"])


def test_the_tee_report_names_the_line_its_worst_cell_touches():
    r = _report(_tee(0.1, 0.06))
    tee = next(f for f in r["fittings"] if f["type"] == "Tee")
    ids = {d["id"] for d in tee["lines"]}
    assert tee["worst"]["touches"] and set(tee["worst"]["touches"]) <= ids
    # the worst cell next to a line it touches is the fitting's worst
    assert any(d["worst"]["sj"] == tee["worst"]["sj"] for d in tee["lines"]
               if d["id"] in tee["worst"]["touches"])
    text = format_markdown(r)
    assert f"touching {', '.join(tee['worst']['touches'])}" in text


def test_the_cli_reports_the_example_and_stays_out_of_the_manifest(capsysbinary):
    import json

    from hexmesh import agent
    from hexmesh.agent.cli import main
    assert main(["irregular", "example", "--json"]) == 0
    env = json.loads(capsysbinary.readouterr().out)
    assert env["ok"] and env["command"] == "irregular"
    tee = next(f for f in env["result"]["fittings"] if f["type"] == "Tee")
    assert tee["worst"]["touches"]
    assert "irregular" not in agent.manifest()["commands"]
