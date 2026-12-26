"""OpenFOAM ``checkMesh``'s face skewness on meshed fittings (task 0275,
decision 0089): the reference values ``checkMesh`` printed (RESEARCH
§7.21; ``docs/integrations/openfoam.md``), and the warning past 4.

The function's own tests, on hexes built in numpy, are in
``test_quality_hex.py``."""

import warnings

import numpy as np
import pytest

from hexmesh import Assembly, PipeSpec, Session, Straight, Tee, Wye
from hexmesh._gmsh import gmsh
from hexmesh.quality_hex import checkmesh_skewness

MM = 1e-3


def _spec():
    """RESEARCH §7.21's: R 20 mm, n_arc 8, n_radial 4, 1 mm steel, 3 mm wrap."""
    return (PipeSpec(n_arc=8).core("gas", radius=20 * MM, n_radial=4)
            .shell("steel", dR=1 * MM, n_radial=1).shell("wrap", dR=3 * MM, n_radial=1))


def _network(fitting):
    """40 mm of straight, then *fitting*."""
    asm = Assembly(_spec())
    asm.add(asm.add(Straight(40 * MM, n_layers=8)), fitting)
    return asm


def _wye(angle):
    return _network(Wye(angle=angle, run_length=40 * MM, branch_length=110 * MM))


def _skewness():
    tags, x, _ = gmsh.model.mesh.getNodes()
    pos = np.full(int(tags.max()) + 1, -1)
    pos[tags.astype(int)] = np.arange(len(tags))
    conn = np.vstack([pos[n.reshape(-1, 8).astype(int)] for _, v in gmsh.model.getEntities(3)
                      for t, _, n in zip(*gmsh.model.mesh.getElements(3, v)) if t == 5])
    return checkmesh_skewness(x.reshape(-1, 3)[conn], conn)


def _mesh(asm):
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        asm.mesh()
    return [w.message for w in caught
            if getattr(w.message, "code", None) == "fitting_quality_warning"
            and "checkMesh" in str(w.message)]


@pytest.mark.parametrize("build, value, kind, past", [
    (lambda: _wye(40), 4.37494, "boundary", 12),
    (lambda: _network(Tee(run_length=40 * MM, branch_length=110 * MM, branch_radius=20 * MM)),
     2.40837, "interior", 0),
], ids=["wye-40", "equal-tee"])
def test_skewness_matches_checkmesh(build, value, kind, past):
    """checkMesh (v1912 and v2406) printed 4.37494 on 12 faces of the
    40° wye's crotch wall, and 2.40837 inside the equal tee."""
    asm = build()
    with Session("skew"):
        _mesh(asm)
        skew, boundary, _, _ = _skewness()
    i = int(np.argmax(skew))
    assert skew[i] == pytest.approx(value, abs=5e-6)
    assert ("boundary" if boundary[i] else "interior") == kind
    assert np.count_nonzero(skew > 4) == past
    assert asm._checkmesh_skewness == {"max": pytest.approx(value, abs=5e-6),
                                       "boundary": kind == "boundary", "faces_past": past}


@pytest.mark.parametrize("angle, warns", [(40, True), (45, False)])
def test_a_wye_past_4_warns(angle, warns):
    """The 40° wye fails checkMesh at n_arc 8 and the 45° one passes
    (3.65): a fitting_quality_warning naming the wye, with the wye's hint."""
    asm = _wye(angle)
    with Session("skew"):
        found = _mesh(asm)
    assert bool(found) == warns
    if warns:
        (w,) = found
        text = str(w)
        assert text.startswith("Wye1") and "4.37 on a boundary face" in text
        assert "on 12 faces" in text and "OpenFOAM's checkMesh fails a mesh past 4" in text
        assert w.hint and "a wider angle" in w.hint
        assert w.value == pytest.approx(4.37494, abs=5e-6) and w.limit == 4.0
        assert text in asm.warnings
