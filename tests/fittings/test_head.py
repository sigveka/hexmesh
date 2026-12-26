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
``Head`` (decision 0087, task 0273; not promised for 1.0).  The
conformance kit (``test_fitting_conformance``, the ``head-`` cases)
checks all hex, the predicted count, the groups and the exact walls;
here the profiles, the checks, the ends, the closed network and the
saved form.  Numbers per profile are in ``benchmarks/head.json``.
"""

import math
import warnings

import numpy as np
import pytest

from hexmesh import Assembly, PipeSpec, Session, Straight
from hexmesh.assembly import AssemblyError, Head
from hexmesh.assembly.head import CUBE_HEIGHT, HeadWall, Meridian
from hexmesh.core.shape import RectShape


def _spec(layers=1, n_arc=4, radius=1.0):
    s = PipeSpec(n_arc=n_arc).core("fluid", radius=radius, n_radial=2)
    if layers >= 2:
        s = s.shell("steel", dR=0.1 * radius, n_radial=1)
    if layers >= 3:
        s = s.shell("insulation", dR=0.2 * radius, n_radial=1)
    return s


def _tori(R=1.0, crown=2.0, knuckle=0.12):
    return Head("torispherical", crown_radius=crown * R, knuckle_radius=knuckle * R)


def _drum(head, layers=1):
    asm = Assembly(_spec(layers))
    end = asm.add(Straight(2.0, n_layers=2))
    asm.add(end, head)
    asm.prepend(head)
    return asm


# -- the profiles, in closed form -------------------------------------------

@pytest.mark.parametrize("m", [Meridian("hemispherical", 1.0), Meridian("ellipsoidal_2_1", 1.0),
                               Meridian("torispherical", 1.0, 2.0, 0.12)],
                         ids=["hemispherical", "ellipsoidal", "torispherical"])
def test_nearest_point_is_on_the_meridian_and_normal_to_it(m):
    e = np.linspace(0.0, math.pi / 2, 41)
    on = m.point(e)
    assert np.allclose(on[:, 1], m.height(on[:, 0]), atol=1e-12)
    assert on[0, 1] == pytest.approx(0.0, abs=1e-12) and on[-1, 0] == pytest.approx(0, abs=1e-9)
    P, N = m.nearest(on[:, 0], on[:, 1])
    assert np.allclose(P, on, atol=1e-10)
    # off the curve by d along the normal: the nearest point comes back
    off = on + 0.07 * N
    P2, N2 = m.nearest(off[:, 0], off[:, 1])
    assert np.allclose(P2, on, atol=1e-10) and np.allclose(N2, N, atol=1e-10)
    # the normal is perpendicular to the meridian (a central difference)
    t = m.point(e[1:-1] + 1e-6) - m.point(e[1:-1] - 1e-6)
    assert np.allclose((t * N[1:-1]).sum(axis=1) / np.linalg.norm(t, axis=1), 0, atol=1e-5)


def test_offset_wall_projects_onto_itself():
    w = HeadWall(Meridian("ellipsoidal_2_1", 1.0), (0, 0, 0), (1, 0, 0), offset=0.3)
    rng = np.random.default_rng(3)
    p = rng.uniform([0.0, -1.2, -1.2], [0.8, 1.2, 1.2], size=(200, 3))
    q = w(p)
    assert np.allclose(w.distance(q), 0, atol=1e-12)
    assert np.allclose(w(q), q, atol=1e-12)


@pytest.mark.parametrize("kind, depth", [("hemispherical", 1.0), ("ellipsoidal_2_1", 0.5)])
def test_depth(kind, depth):
    assert Head(kind).depth(_spec()) == pytest.approx(depth)
    assert 0.3 < _tori().depth(_spec()) < 0.36      # ASME F&D: about 0.169 D


def test_height_count_scales_with_the_block_and_has_a_floor_of_two():
    spec = _spec(n_arc=8)
    h = Head("hemispherical")
    assert h.heights(spec, CUBE_HEIGHT) == 4
    assert h.heights(spec, CUBE_HEIGHT / 2) == 2
    assert h.heights(spec, 0.01) == 2
    assert Head("hemispherical", n_height=1).heights(spec, 0.01) == 1


# -- the checks --------------------------------------------------------------

@pytest.mark.parametrize("make, code, message", [
    (lambda: Head("conical"), "option_invalid", "profile must be one of"),
    (lambda: Head("torispherical"), "fitting_invalid", "needs crown_radius and knuckle_radius"),
    (lambda: _tori(crown=0.9), "fitting_invalid", "0 < knuckle_radius < R < crown_radius"),
    (lambda: Head("hemispherical", crown_radius=2.0), "fitting_invalid",
     "for torispherical heads only"),
    (lambda: _tori(crown=3.0, knuckle=0.06), "fitting_invalid", "no inner block fits"),
])
def test_rejections(make, code, message):
    """At ``add``, where the head resolves its height count."""
    asm = Assembly(_spec())
    end = asm.add(Straight(1.0, n_layers=1))
    with pytest.raises(AssemblyError, match=message) as info:
        asm.add(end, make())
    assert info.value.code == code


@pytest.mark.parametrize("spec", [
    PipeSpec(n_arc=4).core("fluid", shape=RectShape(1.0, 1.0, n_width=4, n_height=4),
                           n_radial=2, layout="oh"),
    PipeSpec(n_arc=8, n_outer=8).core("fluid", radius=1.0, n_radial=2),
    _spec().shell("box", outer=RectShape(1.5, 1.5, n_width=4, n_height=4), n_radial=1),
], ids=["rectangle", "n_outer-8", "square-shell"])
def test_port_must_be_round_oh_with_four_corners(spec):
    asm = Assembly(spec)
    end = asm.add(Straight(1.0, n_layers=1))
    with pytest.raises(AssemblyError, match="round and O-H with n_outer 4") as info:
        asm.add(end, Head("hemispherical"))
    assert info.value.code == "section_not_supported"


def test_every_shipped_profile_passes_the_quality_tiers():
    """Decision 0087 point 2: the profiles of task 0270's table pass
    decision 0017's tiers (no warning, no error)."""
    for head in (Head("hemispherical"), Head("ellipsoidal_2_1"), _tori()):
        asm = Assembly(_spec(2, n_arc=8))
        end = asm.add(Straight(1.0, n_layers=1))
        asm.add(end, head)
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            asm.validate()
        assert not [w for w in asm.warnings if "scaled Jacobian" in str(w)]


# -- the ends and the closed network -------------------------------------------

def test_prepend_closes_the_inlet_and_keeps_its_name():
    asm = Assembly(_spec())
    asm.inlet.name = "start"
    asm.add(Straight(1.0, n_layers=1))
    start = asm.prepend(Head("hemispherical"))
    assert start is asm.inlet and start.name == "start" and not start.is_open
    with pytest.raises(AssemblyError, match="not an open end"):
        asm.prepend(Straight(1.0, n_layers=1))


def test_a_head_takes_no_outlet():
    asm = Assembly(_spec())
    end = asm.add(Straight(1.0, n_layers=1))
    assert asm.add(end, Head("hemispherical")) == ()


def test_closed_drum_has_no_open_end_group():
    asm = _drum(Head("ellipsoidal_2_1"), layers=2)
    asm.validate()
    predicted = asm.cell_count()
    with Session("head-drum"), warnings.catch_warnings():
        warnings.simplefilter("ignore")
        asm.mesh()
        roles = asm.group_roles()
        from hexmesh._gmsh import gmsh
        n_hex = sum(len(t) for t in gmsh.model.mesh.getElements(3)[1])
        n = len(gmsh.model.mesh.getNodes()[0])
        gmsh.model.mesh.removeDuplicateNodes()
        assert len(gmsh.model.mesh.getNodes()[0]) == n
    assert n_hex == predicted
    assert "open_end" not in roles.values()
    assert sorted(r for r in roles.values()) == ["interface", "volume", "volume", "wall"]


# -- saved and refined ----------------------------------------------------------

def test_round_trip_and_refined():
    asm = _drum(_tori(), layers=2)
    d = asm.to_dict()
    assert [e["fitting"]["type"] for e in d["edges"]] == ["Straight", "Head", "Head"]
    assert d["edges"][2]["prepend"] is True
    back = Assembly.from_dict(d)
    assert back.to_dict() == d and back.cell_count() == asm.cell_count()
    fine = Assembly.from_dict(d).refined(2)
    assert fine.cell_count() == 8 * asm.cell_count()
    pinned = _drum(Head("hemispherical", n_height=3)).refined(2)
    assert pinned.edges[1].fitting.n_height == 6


def test_schema_lists_head_as_not_promised():
    from hexmesh.agent._schema import schema
    d = schema()["$defs"]
    assert d["Head"]["x-promised"] is False
    assert {"$ref": "#/$defs/Head"} in d["Fitting"]["oneOf"]
    import hexmesh
    import hexmesh.assembly
    assert "Head" not in hexmesh.__all__ and "Head" not in hexmesh.assembly.__all__


@pytest.mark.parametrize("profile, rejected", [
    ("hemispherical", False), ("ellipsoidal_2_1", True), ("torispherical", True)])
def test_order_2_takes_a_hemispherical_head_only(profile, rejected):
    """Measured (task 0273): the other profiles' second-order hexes invert,
    so ``mesh(order=2)`` rejects them before meshing, as it does a wye."""
    asm = Assembly(_spec(1, n_arc=8))
    asm.add(asm.add(Straight(1.0, n_layers=4)), _tori() if profile == "torispherical" else Head(profile))
    with Session("o2"), warnings.catch_warnings():
        warnings.simplefilter("ignore")
        if rejected:
            with pytest.raises(AssemblyError, match="order=2 is not supported") as info:
                asm.mesh(order=2)
            assert info.value.code == "second_order_unsupported"
        else:
            asm.mesh(order=2)
            assert asm.mesh_order == 2
