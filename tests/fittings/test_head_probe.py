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
The head prototype (task 0270, decision 0086): a vessel head closing a
pipe, built from blocks, all hex and conformal with the straight, its
walls closed and on the profile.  The numbers for every profile, density
and layer count are in ``benchmarks/head_probe.json``.
"""

import math
import warnings

import numpy as np
import pytest

from hexmesh import Assembly, PipeSpec, Session, Straight
from hexmesh.assembly import AssemblyError
from hexmesh.assembly._head_probe import CUBE_HEIGHT, HeadProbe, Profile, measure
from hexmesh.core.shape import RectShape


def _spec(layers=1, n_arc=4):
    s = PipeSpec(n_arc=n_arc).core("fluid", radius=1.0, n_radial=2)
    if layers >= 2:
        s = s.shell("wall", dR=0.1, n_radial=1)
    if layers >= 3:
        s = s.shell("insulation", dR=0.2, n_radial=1)
    return s


def _run(head, layers=1, n_arc=4):
    asm = Assembly(_spec(layers, n_arc))
    end = asm.add(Straight(2.0, n_layers=2))
    assert asm.add(end, head) == ()
    with Session("head-probe"), warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return measure(asm)


@pytest.mark.parametrize("kind, depth", [("hemispherical", 1.0), ("ellipsoidal_2_1", 0.5),
                                         ("torispherical", None)])
def test_profiles_meet_the_pipe_and_close(kind, depth):
    p = Profile(kind, 1.0)
    assert p.height(np.array([1.0]))[0] == pytest.approx(0.0, abs=1e-12)
    if depth is not None:
        assert p.depth == pytest.approx(depth)
    else:                       # ASME F&D: crown D, knuckle 6 % of D, about 0.169 D deep
        assert 0.3 < p.depth < 0.36
    e = np.linspace(0.0, math.pi / 2, 7)
    pts = p.point(e)
    assert np.all(np.diff(pts[:, 0]) <= 1e-12) and np.all(np.diff(pts[:, 1]) >= -1e-12)
    # the unit normal is perpendicular to the meridian (a central difference)
    t = p.point(e + 1e-6) - p.point(e - 1e-6)
    t /= np.linalg.norm(t, axis=1)[:, None]
    assert np.allclose(np.sum(t * p.normal(e), axis=1), 0.0, atol=1e-4)


@pytest.mark.parametrize("kind, inner, floor", [
    ("hemispherical", "squash", 0.577), ("ellipsoidal_2_1", "squash", 0.333),
    ("torispherical", "squash", 0.22), ("ellipsoidal_2_1", "fit", 0.577),
    ("torispherical", "fit", 0.545)])
def test_one_layer_head(kind, inner, floor):
    r = _run(HeadProbe(profile=kind, inner=inner))
    assert r["all_hex"] and r["conformal"] and r["closed"] and r["cells_match"]
    assert r["min"] >= floor - 0.005
    assert r["wall_after"] < 1e-6


@pytest.mark.parametrize("layers", [2, 3])
def test_shells_follow_the_offset_profile(layers):
    r = _run(HeadProbe(profile="torispherical", inner="fit"), layers=layers)
    assert r["all_hex"] and r["conformal"] and r["closed"] and r["cells_match"]
    assert r["wall_after"] < 1e-6
    assert r["min"] >= 0.54


def test_hemisphere_reaches_the_cube_floor():
    """Straight edges and a cube-high inner block: 1/√3, the eighth-sphere
    floor of RESEARCH §14.2."""
    assert CUBE_HEIGHT == pytest.approx(0.6 / math.sqrt(2))
    r = _run(HeadProbe(), n_arc=8)
    assert r["min"] == pytest.approx(1 / math.sqrt(3), abs=2e-3)


def test_cell_count_matches_the_mesh_at_any_height():
    r = _run(HeadProbe(n_height=3, inner_height=0.5))
    assert r["cells_match"]


@pytest.mark.parametrize("field, value", [("top", "domed"), ("inner", "lift")])
def test_bad_options_rejected(field, value):
    asm = Assembly(_spec())
    end = asm.add(Straight(1.0, n_layers=1))
    asm.add(end, HeadProbe(**{field: value}))
    with pytest.raises(AssemblyError, match=f"{field} must be one of"):
        asm.validate()


def test_rectangular_port_rejected():
    spec = PipeSpec(n_arc=4).core("fluid", shape=RectShape(1.0, 1.0, n_width=4, n_height=4),
                                  n_radial=2, layout="oh")
    asm = Assembly(spec)
    end = asm.add(Straight(1.0, n_layers=1))
    asm.add(end, HeadProbe())
    with pytest.raises(AssemblyError, match="O-H circular port"):
        asm.validate()


# -- closing the start: prepend (task 0270 step 7; decision 0087 point 3) ----

@pytest.mark.parametrize("shape", ["drum", "sphere"])
@pytest.mark.parametrize("layers", [1, 2])
def test_closed_drum_and_sphere(shape, layers):
    """Head, straight, head; or two heads on the start interface.  One
    closed wall: no open end is left."""
    asm = Assembly(_spec(layers))
    asm.inlet.name = "start"
    end = asm.inlet if shape == "sphere" else asm.add(Straight(2.0, n_layers=2))
    asm.add(end, HeadProbe(profile="ellipsoidal_2_1", inner="fit"))
    start = asm.prepend(HeadProbe(profile="torispherical", inner="fit"))
    assert start is asm.inlet and start.name == "start" and not start.is_open
    with Session("head-closed"), warnings.catch_warnings():
        warnings.simplefilter("ignore")
        r = measure(asm)
    assert r["all_hex"] and r["conformal"] and r["closed"] and r["cells_match"]
    assert r["open_end_faces"] == 0
    assert r["wall_after"] < 1e-6 and r["min"] >= 0.54


def test_closed_start_takes_nothing_more():
    asm = Assembly(_spec())
    asm.add(Straight(1.0, n_layers=1))
    asm.prepend(HeadProbe())
    with pytest.raises(AssemblyError, match="not an open end"):
        asm.prepend(Straight(1.0, n_layers=1))


def test_prepend_still_rejects_a_fitting_with_outlets():
    from hexmesh.assembly import Bend
    asm = Assembly(_spec())
    asm.add(Straight(1.0, n_layers=1))
    with pytest.raises(AssemblyError, match="a Straight, or a fitting with no outlet"):
        asm.prepend(Bend(90, 2.0, n_layers=2))


def test_height_count_scales_with_the_inner_block():
    spec = _spec(n_arc=8)
    head = HeadProbe()
    assert head.heights(spec) == 4
    assert head.heights(spec, CUBE_HEIGHT / 2) == 2
    assert head.heights(spec, 0.01) == 1
    assert HeadProbe(n_height=3).heights(spec, 0.01) == 3
