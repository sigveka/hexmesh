"""The KTH rectangular-duct DNS (Vinuesa et al.), fetched at run time (task 0180).

    python3 validation/kth_duct/fetch.py            # AR 1 and 3, Re_tau 180, to data/

The data page (https://www.mech.kth.se/~rvinuesa/DuctData/) states no
licence; it asks users to cite the original papers.  So the files are
downloaded into ``validation/kth_duct/data/`` (git-ignored) and checked
against the SHA-256 sums in ``dns_files.json``, which is committed.

**The files** (read 2026-12-08): text, ``%`` comment lines first (Re_b,
Re_tau, Cf, the centreplane's Re_b,c, Re_tau,c and Cf,c), then one
quadrant of the cross-section, symmetrised over the four:
- ``zcoord_<AR>_180``: u_tau/U_b along the wall y = -1 (row 0), then z
  from -AR (the side wall) to 0 (the centreplane); at AR 1 a third row
  repeats it as y;
- ``ycoord_<AR>_180`` (AR > 1): y from -1 (the wall) to 0;
- ``U``, ``V``, ``W``, ``uu`` ... ``vw``: a matrix, one row per y, one
  column per z, scaled with the bulk velocity U_b (stresses with U_b²).
x is streamwise, y wall-normal (half-height h = 1), z spanwise
(half-width AR).  The statistics are interpolated onto a smooth mesh,
not the spectral-element grid.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import urllib.request
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
FILES = json.loads((HERE / "dns_files.json").read_text(encoding="utf-8"))
FIELDS = ("U", "V", "W", "uu", "vv", "ww", "uv", "uw", "vw")


def _ok(path: Path, want: dict) -> bool:
    return (path.is_file() and path.stat().st_size == want["bytes"]
            and hashlib.sha256(path.read_bytes()).hexdigest() == want["sha256"])


def fetch(ars=(1, 3), data: Path = DATA, opener=urllib.request.urlopen) -> list[Path]:
    """Download the files of aspect ratios *ars* (Re_tau 180) not yet in
    *data*, and check every one against its SHA-256.  Raises on a
    mismatch, naming the file; a file that was there and matches is kept."""
    data.mkdir(parents=True, exist_ok=True)
    out = []
    for name, want in FILES["files"].items():
        if int(want["dir"].split("_")[1]) not in ars:
            continue
        path = data / name
        if not _ok(path, want):
            with opener(f"{FILES['base']}{want['dir']}/{name}", timeout=120) as r:
                body = r.read()
            got = hashlib.sha256(body).hexdigest()
            if got != want["sha256"]:
                raise RuntimeError(f"{name}: SHA-256 {got}, not {want['sha256']} "
                                   "(dns_files.json): the published file changed")
            path.write_bytes(body)
        out.append(path)
    return out


def _rows(path: Path) -> tuple[dict, list[np.ndarray]]:
    text = path.read_text(encoding="latin-1")
    head = {m.group(1): float(m.group(2))
            for m in re.finditer(r"^%\s*(Reb,c|Ret,c|Cf,c|Reb|Retau|Cf)=([\d.]+)", text, re.M)}
    rows = [np.array(line.split(), float) for line in text.splitlines()
            if line.strip() and not line.startswith("%")]
    return head, rows


def read(ar: int, data: Path = DATA) -> dict:
    """Aspect ratio *ar*'s quadrant: ``y`` (ny), ``z`` (nz), ``u_tau`` along
    the wall y = -1 (nz, over U_b), each field (ny × nz, over U_b or U_b²),
    and the header's integral values (``re_b``, ``re_tau``, ``cf``,
    ``re_b_c``, ``re_tau_c``, ``cf_c``)."""
    head, zc = _rows(data / f"zcoord_{ar}_180.prof.txt")
    y = zc[2] if ar == 1 else _rows(data / f"ycoord_{ar}_180.prof.txt")[1][0]
    out = {"y": y, "z": zc[1], "u_tau": zc[0], "re_b": head["Reb"], "re_tau": head["Retau"],
           "cf": head["Cf"], "re_b_c": head["Reb,c"], "re_tau_c": head["Ret,c"],
           "cf_c": head["Cf,c"]}
    for f in FIELDS:
        m = np.vstack(_rows(data / f"{f}_{ar}_180.prof.txt")[1])
        if m.shape != (len(y), len(out["z"])):
            raise ValueError(f"{f}_{ar}_180: {m.shape}, not {(len(y), len(out['z']))}")
        out[f] = m
    return out


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.strip().split("\n\n")[0])
    ap.add_argument("--ar", nargs="+", type=int, default=[1, 3], choices=[1, 3])
    args = ap.parse_args(argv)
    for p in fetch(tuple(args.ar)):
        print(f"{p.name}: checked")


if __name__ == "__main__":
    main()
