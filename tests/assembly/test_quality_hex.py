"""
Unit tests for hexmesh/quality_hex.py.

Tests are pure-numpy (no GMSH session needed) and verify that every metric
returns the expected ideal value on a unit cube, and degrades correctly on
distorted elements.
"""
import numpy as np
import pytest

from hexmesh.quality_hex import (
    # Jacobian-based
    mean_ratio_min,
    mean_ratio_avg,
    shape_regularity_ratio,
    shape_regularity_knupp,
    # Face-aggregated
    hex_warping,
    hex_aspect_ratio,
    hex_skewness,
    hex_taper,
    hex_interpolation_quality,
    # Convenience
    all_metrics,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def unit_cube():
    """GMSH hex-type-5 vertex ordering for the unit cube [0,1]³."""
    return np.array([
        [0, 0, 0],  # v0
        [1, 0, 0],  # v1
        [1, 1, 0],  # v2
        [0, 1, 0],  # v3
        [0, 0, 1],  # v4
        [1, 0, 1],  # v5
        [1, 1, 1],  # v6
        [0, 1, 1],  # v7
    ], dtype=float)


@pytest.fixture
def elongated_hex():
    """Hex stretched 3× in x — aspect ratio = 3, other metrics degrade."""
    v = np.array([
        [0, 0, 0], [3, 0, 0], [3, 1, 0], [0, 1, 0],
        [0, 0, 1], [3, 0, 1], [3, 1, 1], [0, 1, 1],
    ], dtype=float)
    return v


@pytest.fixture
def warped_hex():
    """Hex with one vertex lifted — creates non-planar faces."""
    v = np.array([
        [0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0],
        [0, 0, 1], [1, 0, 1], [1, 1, 1], [0, 1, 1],
    ], dtype=float)
    v[6, 2] = 1.4   # lift one top corner — warps 3 faces
    return v


@pytest.fixture
def skewed_hex():
    """Parallelogram-prism: bottom face sheared in x."""
    v = np.array([
        [0,   0, 0], [1, 0, 0], [1.5, 1, 0], [0.5, 1, 0],
        [0,   0, 1], [1, 0, 1], [1.5, 1, 1], [0.5, 1, 1],
    ], dtype=float)
    return v


# ===========================================================================
# Jacobian-based metrics — unit cube
# ===========================================================================

class TestUnitCubeJacobianMetrics:
    def test_mean_ratio_min(self, unit_cube):
        assert mean_ratio_min(unit_cube) == pytest.approx(1.0, rel=1e-10)

    def test_mean_ratio_avg(self, unit_cube):
        assert mean_ratio_avg(unit_cube) == pytest.approx(1.0, rel=1e-10)

    def test_shape_regularity_ratio(self, unit_cube):
        assert shape_regularity_ratio(unit_cube) == pytest.approx(1.0, rel=1e-10)

    def test_shape_regularity_knupp(self, unit_cube):
        assert shape_regularity_knupp(unit_cube) == pytest.approx(1.0, rel=1e-10)


# ===========================================================================
# Face-aggregated metrics — unit cube
# ===========================================================================

class TestUnitCubeFaceMetrics:
    def test_warping_zero(self, unit_cube):
        assert hex_warping(unit_cube) == pytest.approx(0.0, abs=1e-12)

    def test_aspect_ratio_one(self, unit_cube):
        assert hex_aspect_ratio(unit_cube) == pytest.approx(1.0, rel=1e-10)

    def test_skewness_zero(self, unit_cube):
        assert hex_skewness(unit_cube) == pytest.approx(0.0, abs=1e-12)

    def test_taper_zero(self, unit_cube):
        assert hex_taper(unit_cube) == pytest.approx(0.0, abs=1e-12)

    def test_interp_quality_min_one(self, unit_cube):
        assert hex_interpolation_quality(unit_cube, variant="min") == pytest.approx(
            1.0, rel=1e-10
        )

    def test_interp_quality_avg_one(self, unit_cube):
        assert hex_interpolation_quality(unit_cube, variant="avg") == pytest.approx(
            1.0, rel=1e-10
        )


# ===========================================================================
# Distorted elements — metrics degrade in the expected direction
# ===========================================================================

class TestDistortedElements:
    def test_elongated_aspect_ratio_worse(self, unit_cube, elongated_hex):
        assert hex_aspect_ratio(elongated_hex) > hex_aspect_ratio(unit_cube)

    def test_elongated_aspect_ratio_value(self, elongated_hex):
        # 3× stretch → max(||x1||/||x2||, ||x2||/||x1||) = 3 on worst face
        ar = hex_aspect_ratio(elongated_hex)
        assert ar == pytest.approx(3.0, rel=1e-8)

    def test_warped_hex_nonzero_warping(self, unit_cube, warped_hex):
        assert hex_warping(warped_hex) > hex_warping(unit_cube)

    def test_skewed_hex_nonzero_skewness(self, unit_cube, skewed_hex):
        assert hex_skewness(skewed_hex) > hex_skewness(unit_cube)

    def test_mean_ratio_min_degrades_when_elongated(self, unit_cube, elongated_hex):
        assert mean_ratio_min(elongated_hex) < mean_ratio_min(unit_cube)

    def test_shape_regularity_ratio_uniform_for_uniform_stretch(self, elongated_hex):
        # Uniformly stretched hex still has all Jacobians equal → ratio = 1
        assert shape_regularity_ratio(elongated_hex) == pytest.approx(1.0, rel=1e-10)


# ===========================================================================
# all_metrics convenience function
# ===========================================================================

class TestAllMetrics:
    def test_returns_all_keys(self, unit_cube):
        m = all_metrics(unit_cube)
        expected_keys = {
            "warping", "aspect_ratio", "skewness", "taper",
            "interp_quality_min", "interp_quality_avg",
            "mean_ratio_min", "mean_ratio_avg",
            "shape_regularity_ratio", "shape_regularity_knupp",
            "scaled_jacobian", "nes",
        }
        assert set(m.keys()) == expected_keys

    def test_unit_cube_ideal_values(self, unit_cube):
        m = all_metrics(unit_cube)
        assert m["warping"]                == pytest.approx(0.0, abs=1e-12)
        assert m["aspect_ratio"]           == pytest.approx(1.0, rel=1e-10)
        assert m["skewness"]               == pytest.approx(0.0, abs=1e-12)
        assert m["taper"]                  == pytest.approx(0.0, abs=1e-12)
        assert m["interp_quality_min"]     == pytest.approx(1.0, rel=1e-10)
        assert m["interp_quality_avg"]     == pytest.approx(1.0, rel=1e-10)
        assert m["mean_ratio_min"]         == pytest.approx(1.0, rel=1e-10)
        assert m["mean_ratio_avg"]         == pytest.approx(1.0, rel=1e-10)
        assert m["shape_regularity_ratio"] == pytest.approx(1.0, rel=1e-10)
        assert m["shape_regularity_knupp"] == pytest.approx(1.0, rel=1e-10)

    def test_all_floats(self, unit_cube):
        m = all_metrics(unit_cube)
        for key, val in m.items():
            assert isinstance(val, float), f"{key} is not float: {type(val)}"


# ---------------------------------------------------------------------------
# checkMesh's face skewness (task 0275), on hexes built in numpy
# ---------------------------------------------------------------------------

def _box(z0, shift0, shift1):
    """A unit hex from z0 to z0 + 1, its bottom face moved by shift0 along
    x and its top by shift1: a parallelepiped, whose centre is exact."""
    sq = np.array([[0, 0], [1, 0], [1, 1], [0, 1]], dtype=float)
    bottom = np.column_stack([sq[:, 0] + shift0, sq[:, 1], np.full(4, z0)])
    top = np.column_stack([sq[:, 0] + shift1, sq[:, 1], np.full(4, z0 + 1.0)])
    return np.vstack([bottom, top])


@pytest.mark.parametrize("s", [0.0, 0.3, 5.0])
def test_checkmesh_skewness_of_a_sheared_hex_is_its_shear(s):
    """A hex whose top is shifted by s: the bottom face's centre is s/2
    sideways of the cell centre, over the face's half-width 0.5 (more than
    0.4 × the normal distance 0.5), so its boundary skewness is s."""
    from hexmesh.quality_hex import CHECKMESH_SKEWNESS_MAX, checkmesh_skewness
    verts = _box(0.0, 0.0, s)[None]
    skew, boundary, owner, neighbour = checkmesh_skewness(verts, np.arange(8)[None])
    assert len(skew) == 6 and boundary.all()
    assert (owner == 0).all() and (neighbour == -1).all()
    bottom = 0                 # the faces in _HEX_FACES order: one hex, none shared
    assert skew.max() == pytest.approx(s, abs=1e-12)
    assert skew[bottom] == pytest.approx(s, abs=1e-12)
    assert (skew.max() > CHECKMESH_SKEWNESS_MAX) == (s > 4)


def test_checkmesh_skewness_of_a_shared_face():
    """A sheared hex under an unsheared one on its shifted top face: the
    centre line crosses the face s/4 from its centre, over the face's
    half-width 0.5, so the interior skewness is s/2."""
    from hexmesh.quality_hex import checkmesh_skewness
    s = 0.4
    verts = np.stack([_box(0.0, 0.0, s), _box(1.0, s, s)])
    conn = np.array([np.arange(8), np.r_[4:8, 8:12]])
    skew, boundary, owner, neighbour = checkmesh_skewness(verts, conn)
    assert len(skew) == 11 and np.count_nonzero(~boundary) == 1
    shared = np.flatnonzero(~boundary)[0]
    assert skew[shared] == pytest.approx(s / 2, abs=1e-12)
    assert {owner[shared], neighbour[shared]} == {0, 1}
    assert (neighbour[boundary] == -1).all()
