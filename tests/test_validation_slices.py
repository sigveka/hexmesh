"""validation/tools/slices.py: a plane slice kept and drawn (task 0199 step 4)."""
from __future__ import annotations

import base64
import importlib.util
import struct
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("slices", ROOT / "validation/tools/slices.py")
sl = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sl)


def _openfoam_array(name, a, typ, k=1):
    """As OpenFOAM v2406 writes it: inline base64, a UInt64 byte count first."""
    raw = a.tobytes()
    text = base64.b64encode(struct.pack("<Q", len(raw)) + raw).decode()
    return (f"<DataArray type='{typ}' Name='{name}' NumberOfComponents='{k}' "
            f"format='binary'>\n{text}\n</DataArray>")


def _two_squares(path: Path) -> Path:
    pts = np.array([[0, 0, 0], [1, 0, 0], [2, 0, 0], [0, 1, 0], [1, 1, 0], [2, 1, 0]], "<f4")
    conn = np.array([0, 1, 4, 3, 1, 2, 5, 4], "<i4")
    offs = np.array([4, 8], "<i4")
    u = np.array([[1, 0, 0], [0, 2, 0]], "<f4")
    path.write_text(
        "<?xml version='1.0'?>\n<VTKFile type='PolyData' version='0.1' "
        "byte_order='LittleEndian' header_type='UInt64'>\n<PolyData>\n"
        "<Piece NumberOfPoints='6' NumberOfPolys='2'>\n<Points>"
        + _openfoam_array("Points", pts, "Float32", 3) + "</Points>\n<Polys>"
        + _openfoam_array("connectivity", conn, "Int32")
        + _openfoam_array("offsets", offs, "Int32") + "</Polys>\n<CellData>"
        + _openfoam_array("U", u, "Float32", 3) + _openfoam_array("p", np.array([3, 4], "<f4"),
                                                                  "Float32")
        + "</CellData>\n</Piece>\n</PolyData>\n</VTKFile>\n", encoding="ascii")
    return path


def test_openfoams_slice_reads_and_survives_compression(tmp_path):
    s = sl.read(_two_squares(tmp_path / "of.vtp"))
    assert s["points"].shape == (6, 3) and list(s["offsets"]) == [4, 8]
    assert np.allclose(s["cells"]["U"], [[1, 0, 0], [0, 2, 0]]) and list(s["cells"]["p"]) == [3, 4]
    t = sl.read(sl.write(tmp_path / "z.vtp", s, ("U",)))
    assert set(t["cells"]) == {"U"} and np.allclose(t["cells"]["U"], s["cells"]["U"])
    assert (t["connectivity"] == s["connectivity"]).all() and np.allclose(t["points"], s["points"])


def test_store_keeps_a_small_slice_and_draws_it(tmp_path):
    got = sl.store(tmp_path, "k1", _two_squares(tmp_path / "of.vtp"), u_b=1.0)
    assert got["slice"] == "slices/k1.vtp" and (tmp_path / got["slice"]).exists()
    assert (tmp_path / "img/flow_k1.png").stat().st_size > 1000 and got["cells"] == 2


def test_store_keeps_only_the_picture_of_a_large_slice(tmp_path, monkeypatch):
    monkeypatch.setattr(sl, "LIMIT", 10)
    got = sl.store(tmp_path, "k1", _two_squares(tmp_path / "of.vtp"))
    assert got["slice"] is None and not (tmp_path / "slices").exists()
    assert (tmp_path / "img/flow_k1.png").exists()
