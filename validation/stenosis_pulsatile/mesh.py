"""The pulsatile stenosis's mesh stage (task 0213): the steady stenosis's
mesh (validation/stenosis/mesh.py, task 0032) at ``refined(k)``."""
from __future__ import annotations

import importlib.util
from pathlib import Path

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("stenosis_mesh", HERE.parent / "stenosis/mesh.py")
sten = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sten)

BASE, LEVELS, assembly = sten.BASE, sten.LEVELS, sten.assembly
DEFAULT_LEVELS = ["coarse", "k2", "k3"]           # task 0068, Q3: no k4
MSH = sten.MSH


def meshes():
    """(label, caption, build) per mesh shown in README.md
    (``docs/gallery/build.py --validation``): the steady case's."""
    b = BASE
    return [(name, f"{name}: n_arc {b['n_arc'] * k}, n_radial {b['n_radial'] * k}, "
                   f"{sum(b[n] for n in ('up', 'sten', 'near', 'far')) * k} axial layers",
             lambda k=k: assembly(k))
            for name, k in ((n, LEVELS[n]) for n in DEFAULT_LEVELS)]


def mesh(d: Path, k: int) -> dict:
    """Level *k* into *d*: ``MSH``, its roles and ``mesh.json``."""
    return sten.mesh(d, k)
