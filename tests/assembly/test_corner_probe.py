"""Task 0271's corner probe (``hexmesh.assembly._corner_probe``): pure,
no gmsh.  Only free corners move, the objective's minimum never falls, and
one input gives one output."""

import numpy as np
import pytest

from hexmesh.assembly import Assembly, Straight, Wye
from hexmesh.assembly import _corner_probe as cp
from hexmesh.core.shape import CircleShape
from hexmesh.core.spec import PipeSpec


def _wye_layout(angle=60.0):
    spec = PipeSpec(n_arc=4).core("fluid", shape=CircleShape(radius=1.0, n_arc=4), n_radial=2)
    asm = Assembly(spec, axial_cell=0.25)
    end = asm.add(Straight(1.0))
    asm.add(end, Wye(angle=angle, run_length=1.0, branch_length=4.0))
    asm.validate()
    e = next(x for x in asm._edges if isinstance(x.fitting, Wye))
    return e.fitting.layout(e.frames, e.ports[0].spec)


def test_free_corners_are_off_ports_and_walls():
    lay = _wye_layout()
    roles = cp.corners(lay)
    free = cp.free_corners(lay)
    assert len(free) == 16
    port = {v for k in lay.port_faces for v in k}
    assert not port & set(free)
    assert {v[0] for v in free} == {"F", "Sa", "SL", "SR"}
    assert all(roles[v] == "free" for v in free)


@pytest.mark.parametrize("objective", ["corners", "cells"])
def test_one_corner_moves_within_reach_and_never_lowers(objective):
    lay = _wye_layout()
    corner = ("F", 0, 0)
    first = cp.optimise(lay, free=[corner], reach=0.25, objective=objective, sweeps=1)
    again = cp.optimise(lay, free=[corner], reach=0.25, objective=objective, sweeps=1)
    assert np.array_equal(first["coords"][corner], again["coords"][corner])
    assert first["after"] >= first["before"] - 1e-12
    assert set(first["coords"]) == {corner}
    moved = cp.moved_layout(lay, first["coords"])
    assert np.allclose(moved.coords[corner], first["coords"][corner])
    assert all(np.array_equal(moved.coords[v], lay.coords[v]) for v in lay.coords if v != corner)
    shortest = min(np.linalg.norm(lay.coords[a] - lay.coords[b])
                   for k in lay.edges if corner in k for a, b in [tuple(k)])
    assert first["moved"][corner] <= 0.25 * shortest + 1e-9
