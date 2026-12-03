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
Rectangular cores in the assembly (decisions 0009, 0010; task 0028).
Meshing and wall exactness are covered by the kit's duct cases
(tests/assembly/test_fitting_conformance.py); these tests cover the rules.  The
duct is the default H face (0.4.0, task 0087); ``n_radial=`` gives O-H.
"""

import math

import gmsh
import numpy as np
import pytest

from hexmesh.assembly import (
    Assembly, AssemblyError, Bend, Closure, Elbow, MiterBend, Reducer, Straight, Tee, Wye,
)
from hexmesh.assembly.corners import frame_offset
from hexmesh.assembly.interface import Frame, hydraulic_diameter, rotate
from hexmesh.assembly.signature import classify, signature
from hexmesh.core.spec import PipeSpec


def _duct(half_w=0.1, half_h=0.05, n_width=4, n_height=2, n_radial=None, **kw):
    oh = {} if n_radial is None else {"n_radial": n_radial, "layout": "oh"}
    return PipeSpec(n_width=n_width, n_height=n_height, **kw).core(
        "air", half_w=half_w, half_h=half_h, **oh)


def _circle(n_arc=4, n_radial=2):
    return PipeSpec(n_arc=n_arc).core("air", radius=0.1, n_radial=n_radial)


def _square():
    return _duct(0.07, 0.07, 3, 3)


A = Frame.from_vectors([0, 0, 0], [1, 0, 0], [0, 0, 1])


def _rolled(frame, degrees, shift=1.0):
    return Frame(frame.position + shift * frame.normal, frame.normal,
                 rotate(frame.up, frame.normal, math.radians(degrees)))


class TestPeriod:
    def test_geometric_period(self):
        assert _duct().period_deg == pytest.approx(180)
        assert _square().period_deg == pytest.approx(90)
        assert _circle().period_deg == pytest.approx(90)
        # equal sides but unequal counts: the mesh repeats only every π
        assert _duct(0.07, 0.07, 4, 2).period_deg == pytest.approx(180)

    def test_side_counts(self):
        assert _duct().side_counts == (4, 2, 4, 2)
        assert _circle(5).side_counts == (5, 5, 5, 5)

    @pytest.mark.parametrize("roll, offset", [(0, 0), (180, 2), (-180, 2), (40, 0), (-170, 2)])
    def test_duct_offsets_in_half_turns(self, roll, offset):
        assert frame_offset(A, _rolled(A, roll), _duct()) == offset

    @pytest.mark.parametrize("roll", [90, -90])
    def test_duct_quarter_turn_is_ambiguous(self, roll):
        with pytest.raises(ValueError, match="ambiguous"):
            frame_offset(A, _rolled(A, roll), _duct())

    @pytest.mark.parametrize("roll, offset", [(90, 1), (180, 2), (-90, 3)])
    def test_square_offsets_in_quarter_turns(self, roll, offset):
        assert frame_offset(A, _rolled(A, roll), _square()) == offset

    def test_closure_quarter_turn(self):
        """A 90° roll mismatch is half a 2:1 duct's period, so ambiguous; a
        square has it modulo P = 90° (nothing to absorb)."""
        b = _rolled(A, 90, shift=1.0)
        with pytest.raises(ValueError, match="ambiguous which way to twist"):
            Closure(n_layers=4).validate([A, b], _duct())
        Closure(n_layers=4).validate([A, b], _square())
        _, twist = Closure(n_layers=4).stations(A, b, math.radians(_square().period_deg))
        assert abs(twist) < 1e-9

    def test_duct_rolled_outlet_quarter_turn_rejected(self):
        """A Straight's outlet rolled by 90° does not match a 2:1 duct."""
        asm = Assembly(_duct(), direction=[1, 0, 0], up=[0, 0, 1])
        out = asm.add(Straight(0.3, n_layers=2))
        out.frame = _rolled(out.frame, 90, shift=0.0)
        with pytest.raises(AssemblyError, match="does not match"):
            asm.validate()


class TestSignature:
    def test_square_duct_matches_circle(self):
        """Shape is geometry (decision 0009): an O-H square with the
        circle's counts has its signature.  The default H square differs
        in layout, which a Switch bridges (class 1)."""
        assert signature(_duct(0.07, 0.07, 3, 3, n_radial=2)) == signature(_circle(3))
        assert int(classify(signature(_circle(3)), signature(_square()))) == 1

    def test_duct_contents(self):
        sig = signature(_duct())
        assert (sig.n_outer, sig.period, sig.n_width, sig.n_height) == (4, 180.0, 4, 2)
        assert [(l.name, l.kind, l.n_radial) for l in sig.layers] == [("air", "h_core", 0)]
        oh = signature(_duct(n_radial=2))
        assert [(l.name, l.kind, l.n_radial) for l in oh.layers] == [("air", "oh_core", 2)]

    def test_circle_to_flat_duct_is_class_3(self):
        """Unequal counts change the combinatorial period: no sweep bridges it."""
        c = classify(signature(_circle()), signature(_duct()))
        assert int(c) == 3 and {d.field for d in c.differences} == {"period"}

    def test_duct_density_change_is_class_2(self):
        c = classify(signature(_duct()), signature(_duct(n_width=8, n_height=4)))
        assert int(c) == 2
        assert {d.field for d in c.differences} == {"n_width", "n_height"}


class TestSizes:
    @pytest.mark.parametrize("n_radial, per_layer", [(None, 4 * 2),                 # H
                                                 (3, 4 * 2 + 2 * (4 + 2) * 3)])  # O-H
    def test_cell_count_closed_form(self, n_radial, per_layer):
        asm = Assembly(_duct(n_radial=n_radial), direction=[1, 0, 0], up=[0, 0, 1])
        asm.add(Straight(0.3, n_layers=5))
        assert asm.cell_count() == 5 * per_layer

    @pytest.mark.parametrize("roll, ok", [(0, True), (90, False), (180, True), (-90, False)])
    def test_bend_checked_in_its_plane(self, roll, ok):
        """R = 0.08 clears the half-height 0.05 (easy way), not the
        half-width 0.1 (hard way)."""
        asm = Assembly(_duct(), direction=[1, 0, 0], up=[0, 0, 1])
        asm.add(Bend(0.08, 90, n_layers=4, roll=roll))
        if ok:
            asm.validate()
        else:
            with pytest.raises(AssemblyError, match="half-extent in the bend plane 0.1"):
                asm.validate()

    def test_miter_bend_checked_in_its_plane(self):
        asm = Assembly(_duct(), direction=[1, 0, 0], up=[0, 0, 1])
        asm.add(MiterBend(0.08, 90, roll=90))
        with pytest.raises(AssemblyError, match="in the bend plane"):
            asm.validate()

    def test_hydraulic_diameter(self):
        assert hydraulic_diameter(_duct()) == pytest.approx(4 * 0.1 * 0.05 / 0.15)
        assert hydraulic_diameter(_square()) == pytest.approx(0.14)
        assert hydraulic_diameter(_circle()) == pytest.approx(0.2)

    def test_extend_open_ends_in_hydraulic_diameters(self):
        asm = Assembly(_duct(), direction=[1, 0, 0], up=[0, 0, 1])
        asm.add(Straight(0.3, n_layers=2))
        asm.extend_open_ends(upstream=2, downstream=3, cells_per_diameter=2)
        lengths = sorted(e.fitting.length for e in asm.edges)
        dh = 4 * 0.1 * 0.05 / 0.15
        assert lengths == pytest.approx(sorted([0.3, 2 * dh, 3 * dh]))


class TestRejections:
    @pytest.mark.parametrize("fitting, message", [
        (Elbow(90), "use Bend"),
        # sizes may change (decision 0026), shapes may not
        (Reducer(_circle(), length=0.2, n_layers=2), "Transition"),
        (Tee(run_length=0.2, branch_length=0.2, branch_radius=0.03), "needs branch=RectShape"),   # a duct tap takes branch= (task 0070)
        (Wye(angle=60, run_length=0.3, branch_length=0.5), "circular cores only"),
    ])
    def test_unsupported_fittings(self, fitting, message):
        asm = Assembly(_duct(), direction=[1, 0, 0], up=[0, 0, 1])
        # a tee on a duct needs branch=, so it fails in add()
        with pytest.raises((AssemblyError, ValueError), match=message):
            asm.add(fitting)
            asm.validate()
        assert not gmsh.isInitialized()

    def test_first_cell(self):
        """first_cell= grades an H duct's walls; an O-H rectangle's ring
        has no first_cell= (circles only)."""
        assert _duct(n_width=8, n_height=4).layout == "h"
        PipeSpec(n_width=8, n_height=4).core("air", half_w=0.1, half_h=0.05, first_cell=0.002)
        with pytest.raises(TypeError, match="circular cores only"):
            PipeSpec(n_width=4, n_height=2).core("air", half_w=0.1, half_h=0.05, n_radial=3,
                                               layout="oh", first_cell=0.001)

    def test_shells_keep_the_cores_counts(self):
        """Shells around a rectangle (decision 0026) keep its 4 × 2 counts
        (decision 0041, option B)."""
        spec = _duct().shell("wall", dR=0.01, n_radial=2)
        assert [o.counts for o in spec.outlines] == [(4, 2), (4, 2)]


def test_rot_turns_the_duct(gmsh_session):
    """``rot`` rotates the rectangle in its frame: a 2:1 duct at rot = 90°
    stands on its short side, and its outer nodes lie on that rectangle."""
    spec = _duct(rot=90)
    asm = Assembly(spec, direction=[1, 0, 0], up=[0, 0, 1])
    asm.add(Straight(0.3, n_layers=2))
    asm.mesh()
    _, x, _ = gmsh.model.mesh.getNodes()
    x = x.reshape(-1, 3)
    # frame.right is −y here, up is z: the width now runs along z
    assert np.abs(x[:, 1]).max() == pytest.approx(0.05)
    assert np.abs(x[:, 2]).max() == pytest.approx(0.1)


def test_save_load_round_trip(tmp_path):
    asm = Assembly(_duct(), direction=[1, 0, 0], up=[0, 0, 1])
    asm.add(Straight(0.3, n_layers=2))
    asm.add(Bend(0.3, 90, n_layers=4, roll=90))
    path = tmp_path / "duct.json"
    asm.save(path)
    again = Assembly.load(path)
    assert again.to_dict() == asm.to_dict()
    assert again.cell_count() == asm.cell_count()
    assert again.inlet.spec.core_shape == asm.inlet.spec.core_shape


def test_refined_doubles_both_counts():
    asm = Assembly(_duct(), direction=[1, 0, 0], up=[0, 0, 1])
    asm.add(Straight(0.3, n_layers=2))
    fine = asm.refined(2)
    assert fine.inlet.spec.side_counts == (8, 4, 8, 4)
    assert fine.cell_count() == 8 * asm.cell_count()
