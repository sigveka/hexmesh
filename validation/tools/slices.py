"""A case's flow picture from a plane slice (task 0199 step 4).

OpenFOAM's ``surfaces`` function object (``cuttingPlane``, ``surfaceFormat
vtk``) writes the slice as VTK XML PolyData, inline base64 with UInt64
headers.  ``store`` keeps it in ``validation/<case>/slices/<level>.vtp``,
zlib-compressed in float32, when that is at most :data:`LIMIT` bytes (the
design session, 2026-11-29), and renders ``validation/<case>/img/
flow_<level>.png``: |U| over the bulk velocity on the plane, each cell
its own polygon.  A larger slice keeps only its picture.

Rendering is matplotlib, as every figure here: a plane slice is a 2-D
plot, so no 3-D renderer, container or hexmesh dependency is needed
(the task's pyvista/ParaView container, refined: see its agent notes).

    python3 -m validation.tools.slices <case> <level> <slice.vtp> [--u-b U] [--title T]
"""
from __future__ import annotations

import argparse
import base64
import struct
import sys
import xml.etree.ElementTree as ET
import zlib
from pathlib import Path

import numpy as np
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.collections import PolyCollection
from matplotlib.figure import Figure

ROOT = Path(__file__).resolve().parents[2]
LIMIT = 2_000_000                                   # bytes: commit the slice at most this
_DTYPES = {"Float32": "<f4", "Float64": "<f8", "Int32": "<i4", "Int64": "<i8",
           "UInt32": "<u4", "UInt64": "<u8", "UInt8": "<u1"}
_BLOCK = 1 << 16


def _decode(el: ET.Element, header: str, compressed: bool) -> np.ndarray:
    dt = np.dtype(_DTYPES[el.get("type")])
    text = (el.text or "").strip()
    if el.get("format") == "ascii":
        return np.array(text.split(), dtype=dt)
    hw = 8 if header == "UInt64" else 4
    hf = "<Q" if hw == 8 else "<I"
    if not compressed:
        raw = base64.b64decode(text)
        (n,) = struct.unpack(hf, raw[:hw])
        return np.frombuffer(raw[hw:hw + n], dtype=dt).copy()
    # the compressed header is base64 on its own, then the blocks
    first = base64.b64decode(text[:((3 * hw + 2) // 3) * 4])
    nb = struct.unpack(hf, first[:hw])[0]
    hlen = (3 + nb) * hw
    hb64 = ((hlen + 2) // 3) * 4
    head = struct.unpack(f"<{3 + nb}{hf[1]}", base64.b64decode(text[:hb64])[:hlen])
    data = base64.b64decode(text[hb64:])
    out, at = [], 0
    for size in head[3:]:
        out.append(zlib.decompress(data[at:at + size]))
        at += size
    return np.frombuffer(b"".join(out), dtype=dt).copy()


def read(path: Path) -> dict:
    """``points`` (N, 3), ``offsets`` and ``connectivity`` of the polygons,
    and ``cells``: each cell array by name, shape (n_polys,) or (n_polys, k)."""
    root = ET.parse(path).getroot()
    header = root.get("header_type", "UInt32")
    compressed = root.get("compressor") is not None
    piece = root.find("PolyData/Piece")

    def arr(el):
        a = _decode(el, header, compressed)
        k = int(el.get("NumberOfComponents", "1"))
        return a.reshape(-1, k) if k > 1 else a

    polys = {el.get("Name"): arr(el) for el in piece.find("Polys")}
    cd = piece.find("CellData")
    cells = {el.get("Name"): arr(el) for el in (cd if cd is not None else [])}
    return {"points": arr(piece.find("Points/DataArray")).reshape(-1, 3),
            "offsets": polys["offsets"].astype(np.int64),
            "connectivity": polys["connectivity"].astype(np.int64), "cells": cells}


def _encode(a: np.ndarray) -> str:
    raw = a.tobytes()
    blocks = [raw[i:i + _BLOCK] for i in range(0, len(raw), _BLOCK)] or [b""]
    comp = [zlib.compress(b, 9) for b in blocks]
    last = len(blocks[-1]) if raw else 0
    head = struct.pack(f"<{3 + len(comp)}I", len(comp), _BLOCK, last, *map(len, comp))
    return base64.b64encode(head).decode() + base64.b64encode(b"".join(comp)).decode()


def write(path: Path, s: dict, fields: tuple[str, ...] | None = None) -> Path:
    """*s* as compressed VTK XML PolyData (float32 values), the cell arrays
    *fields* only (all when None)."""
    def da(name, a, kind):
        a = np.ascontiguousarray(a, dtype={"f": "<f4", "i": "<i4"}[kind])
        k = a.shape[1] if a.ndim > 1 else 1
        typ = "Float32" if kind == "f" else "Int32"
        return (f'<DataArray type="{typ}" Name="{name}" NumberOfComponents="{k}" '
                f'format="binary">{_encode(a)}</DataArray>')
    cells = {k: v for k, v in s["cells"].items() if fields is None or k in fields}
    body = "".join(da(k, v, "f") for k, v in cells.items())
    xml = ('<?xml version="1.0"?>\n<VTKFile type="PolyData" version="0.1" '
           'byte_order="LittleEndian" header_type="UInt32" '
           'compressor="vtkZLibDataCompressor"><PolyData>'
           f'<Piece NumberOfPoints="{len(s["points"])}" NumberOfPolys="{len(s["offsets"])}">'
           f'<Points>{da("Points", s["points"], "f")}</Points>'
           f'<Polys>{da("connectivity", s["connectivity"], "i")}'
           f'{da("offsets", s["offsets"], "i")}</Polys>'
           f'<CellData>{body}</CellData></Piece></PolyData></VTKFile>\n')
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(xml, encoding="ascii", newline="\n")
    return path


def _plane(points: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Origin and two in-plane axes: the longer extent across the page."""
    o = points.mean(axis=0)
    _, _, vt = np.linalg.svd(points - o, full_matrices=False)
    e1, e2 = vt[0], vt[1]
    k = int(np.argmax(np.abs(e1)))
    if e1[k] < 0:                                    # along +x (or its main axis)
        e1 = -e1
    k = int(np.argmax(np.abs(e2)))
    if e2[k] < 0:
        e2 = -e2
    return o, e1, e2


def render(s: dict, out: Path, *, u_b: float | None = None, title: str = "",
           note: str = "", field: str = "U", origin=None, axes=None, window=None) -> Path:
    """|*field*| on the slice (over *u_b* when given), each cell its polygon.
    *origin* and *axes* (two 3-vectors: across, up the page) fix the view
    (default: fitted to the points); *window* ``((u0, u1), (v0, v1))``
    crops it, in those coordinates."""
    o, e1, e2 = _plane(s["points"])
    if origin is not None:
        o = np.asarray(origin, float)
    if axes is not None:
        e1, e2 = (np.asarray(a, float) for a in axes)
    xy = np.column_stack([(s["points"] - o) @ e1, (s["points"] - o) @ e2])
    starts = np.concatenate([[0], s["offsets"][:-1]])
    polys = [xy[s["connectivity"][a:b]] for a, b in zip(starts, s["offsets"])]
    v = s["cells"][field]
    mag = np.linalg.norm(v, axis=1) if v.ndim > 1 else np.abs(v)
    if u_b:
        mag = mag / u_b
    (u0, u1), (v0, v1) = window or ((xy[:, 0].min(), xy[:, 0].max()),
                                    (xy[:, 1].min(), xy[:, 1].max()))
    w, h = (u1 - u0) or 1.0, (v1 - v0) or 1.0
    fig = Figure(figsize=(7.0, max(1.6, min(5.0, 6.2 * h / w + 0.9))), dpi=100,
                 facecolor="white")
    FigureCanvasAgg(fig)
    ax = fig.subplots()
    pc = PolyCollection(polys, array=mag, cmap="viridis", linewidths=0,
                        antialiaseds=False)                  # no seams between cells
    ax.add_collection(pc)
    ax.set_xlim(u0, u1)
    ax.set_ylim(v0, v1)
    ax.set_aspect("equal")
    ax.axis("off")
    cb = fig.colorbar(pc, ax=ax, fraction=0.035, pad=0.02)
    cb.set_label(f"|{field}| / U_b" if u_b else f"|{field}| (m/s)", fontsize=7)
    cb.ax.tick_params(labelsize=6.5)
    if title:
        ax.set_title(title, fontsize=8, loc="left")
    if note:
        fig.text(0.01, 0.01, note, fontsize=6.5, color="0.35", va="bottom")
    fig.tight_layout()
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=130, metadata={"Software": None})
    _themes().dark_png(out)                      # its dark twin (task 0240)
    return out


def _themes():
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "themes", Path(__file__).resolve().parent / "themes.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def store(case_dir: Path, level: str, src: Path, *, u_b: float | None = None,
          title: str = "", note: str = "", fields: tuple[str, ...] = ("U", "p", "pMean"),
          **view) -> dict:
    """Keep *src* as ``slices/<level>.vtp`` when compressed it is at most
    :data:`LIMIT` bytes (else delete it) and render ``img/flow_<level>.png``.
    Returns what was kept, for the case's record."""
    s = read(src)
    png = render(s, case_dir / "img" / f"flow_{level}.png", u_b=u_b, title=title, note=note,
                 **view)
    vtp = write(case_dir / "slices" / f"{level}.vtp", s, fields)
    size = vtp.stat().st_size
    kept = size <= LIMIT
    if not kept:
        vtp.unlink()
        try:
            vtp.parent.rmdir()
        except OSError:
            pass
    return {"picture": png.relative_to(case_dir).as_posix(),
            "slice": vtp.relative_to(case_dir).as_posix() if kept else None,
            "slice_bytes": size, "cells": int(len(s["offsets"]))}


_DICT = """FoamFile {{ version 2.0; format ascii; class dictionary; object slice; }}
functions
{{
    slice
    {{
        type            surfaces;
        libs            (sampling);
        surfaceFormat   vtk;
        fields          ({fields});
        interpolate     false;
        surfaces
        {{
            plane
            {{
                type        cuttingPlane;
                point       ({p[0]:.9g} {p[1]:.9g} {p[2]:.9g});
                normal      ({n[0]:.9g} {n[1]:.9g} {n[2]:.9g});
                interpolate false;
            }}
        }}
    }}
}}
"""


def cut(case: Path, point, normal, fields: tuple[str, ...] = ("U", "p"),
        runner: str = "docker:opencfd/openfoam-default:2406") -> Path:
    """The plane through *point* with *normal* in the OpenFOAM *case* at
    its latest time, as VTK; returns the ``.vtp`` path.  ``-fields`` is
    needed: ``postProcess -dict`` loads no field by itself (the slice
    would be geometry only; docs/integrations/openfoam.md)."""
    sys.path.insert(0, str(ROOT))
    from hexmesh.study import openfoam as of
    of.set_runner(runner)
    (case / "system/sliceHexmesh").write_text(
        _DICT.format(fields=" ".join(fields), p=point, n=normal), encoding="utf-8", newline="\n")
    names = " ".join(fields)
    of.foam(f"postProcess -latestTime -fields '({names})' -dict system/sliceHexmesh", case,
            log="log.sliceHexmesh")
    got = sorted((case / "postProcessing/slice").glob("*/plane.vtp"),
                 key=lambda q: float(q.parent.name))
    if not got:
        raise SystemExit(f"{case}: no slice written; see log.sliceHexmesh")
    return got[-1]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Keep a plane slice and draw its flow picture.")
    ap.add_argument("case", help="the case, e.g. stenosis")
    ap.add_argument("level", help="the level the slice is from, e.g. k2")
    ap.add_argument("slice", type=Path, help="the .vtp OpenFOAM's cuttingPlane wrote")
    ap.add_argument("--u-b", type=float, default=None, help="bulk velocity, to scale |U|")
    ap.add_argument("--title", default="", help="the picture's title")
    ap.add_argument("--note", default="", help="a line under the picture")
    a = ap.parse_args(argv)
    sys.path.insert(0, str(ROOT))
    import importlib.util
    spec = importlib.util.spec_from_file_location("cases", ROOT / "validation/tools/cases.py")
    where = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(where)
    got = store(where.path(a.case, ROOT), a.level, a.slice, u_b=a.u_b, title=a.title,
                note=a.note)
    print(got)
    return 0


if __name__ == "__main__":
    sys.exit(main())
