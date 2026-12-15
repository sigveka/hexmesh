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
Volunteer runs (decision 0044; task 0119): heavy validation levels that
someone with cluster time runs, sending back one small file that is
checked mechanically.  From the repository root::

    python3 -m validation.volunteer list
    python3 -m validation.volunteer info <case>
    python3 -m validation.volunteer prepare <case> <level> --dir run/
    sbatch run/job.sh        # or: bash run/job.sh   (resumable)
    python3 -m validation.volunteer collect run/
    python3 -m validation.volunteer check <case>-<level>.contrib.json [--merge]
    python3 -m validation.volunteer docs     # regenerate validation/VOLUNTEERS.md

The front door, ``python3 -m validation`` (:mod:`validation.cli`), runs a
level as one command; the commands here stay for the volunteer tags and
for job scripts.

A case offers levels with a card, ``validation/<case>/volunteer.json``:
its requirements, each labelled measured or estimated.  Its driver,
``validation/<case>/run.py``, exposes the hooks ``prepare(level, d,
mesh_only)``, ``run(level, d, n_proc)``, ``collect(level, d)`` and
``recompute(values)``; this tool adds the runner, the mesh hash, the job
script, the memory and wall-time records, the contribution file and the
check.

**The mesh hash** is SHA-256 over a canonical form of the ``.msh``
(MSH 2.2 ASCII, as ``write_openfoam`` writes it): its physical names, its
node tags with coordinates rounded to 1e-12, and its elements.  Not the
bytes: the ``$Comments`` block names the hexmesh and gmsh versions, a
Windows file has CRLF line endings, and gmsh 4.15.2 writes a few
coordinates one unit in the last place away from 4.12.1's (task 0119).

**check** treats the contribution as data: it reads JSON, never runs
anything from it.  Accepted only if the file is valid against
``validation/contrib.schema.json``, the mesh hash matches a local
``prepare --mesh-only``, every number the driver's ``recompute`` derives
matches, and, where ``results.json`` already holds the level, its gated
quantity agrees within the card's tolerance.  A level that misses a gate
is accepted and reported as a miss.
"""

from __future__ import annotations

import argparse
import difflib
import hashlib
import importlib.util
import json
import math
import os
import re
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import textwrap
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VALIDATION = ROOT / "validation"
SCHEMA = VALIDATION / "contrib.schema.json"
DOC = VALIDATION / "VOLUNTEERS.md"
CARD_FORMAT = "hexmesh.validation.volunteer-card"
CONTRIB_FORMAT = "hexmesh.validation.contribution"
HASH_METHOD = ("sha256 over the MSH 2.2 physical names, node tags with coordinates rounded "
               "to 1e-12, and elements")
#: the fingerprint every contribution carries from task 0207: format 1
#: (HASH_METHOD) rounds coordinates to a fixed grid, and a coordinate that
#: differs in its last bits between two platforms' libm flips at a grid
#: boundary.  Format 2 compares coordinates by their moments, with a
#: tolerance: see :func:`fingerprint`
FINGERPRINT_METHOD = ("format 2: sha256 of the topology (physical names, node tags, elements); "
                      "per physical group, the node count and coordinate moments within "
                      "1e-9 of the size")
FINGERPRINT_TOL = 1e-9                   # of the bounding box's diagonal (squared: its square)
TOL_TEXT = f"{FINGERPRINT_TOL:.0e}".replace("e-0", "e-")                       # 1e-9
#: MSH 2.2 element type → dimension, for the physical groups' keys
ELEMENT_DIM = {15: 0, 1: 1, 8: 1, 26: 1, 2: 2, 3: 2, 9: 2, 10: 2, 16: 2,
               4: 3, 5: 3, 6: 3, 7: 3, 11: 3, 12: 3, 13: 3, 14: 3, 17: 3, 18: 3, 19: 3}
STATE = "volunteer-run.json"            # a run directory's record
#: where a volunteer sends a result: the issue form, which applies the
#: ``volunteer-run`` label (task 0247; nobody but a maintainer can label)
SEND_FORM = "https://github.com/sigveka/hexmesh/issues/new?template=volunteer-run.yml"
#: where to ask before or during a run (task 0247)
ASK = "https://github.com/sigveka/hexmesh/discussions/categories/q-a"
BUG_FORM = "https://github.com/sigveka/hexmesh/issues/new?template=bug.yml"
MAX_CONTRIB_BYTES = 1_000_000
LOG_LINES = 200
BASES = ("measured", "estimated")
#: the command in printed hints and the usage line, as this platform types it
PROG = ("python" if os.name == "nt" else "python3") + " -m validation.volunteer"
WIDTH = 100                             # list and info fit a terminal this wide


def _here() -> str:
    """The command as this platform types it, for the next-step lines:
    ``python`` on Windows, ``python3`` elsewhere."""
    return ("python" if os.name == "nt" else "python3") + " -m validation.volunteer"


class VolunteerError(Exception):
    """A person's mistake (a wrong name, a missing directory): the command
    line prints it as one line and exits 2, without a traceback."""


def _unknown(what: str, name: str, options: list[str], of: str = "") -> VolunteerError:
    near = difflib.get_close_matches(name, options, n=1)
    guess = f"; did you mean {near[0]!r}?" if near else ";"
    return VolunteerError(f"unknown {what} {name!r}{f' for {of}' if of else ''}{guess} "
                          f"{what.capitalize()}s: {', '.join(options) or 'none'}.  "
                          f"See: {PROG} list")


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def results_module():
    return _load("stored", VALIDATION / "tools" / "results.py")


def machine_module():
    """``validation/tools/machine.py``: the allow-listed machine record
    (task 0175)."""
    return _load("machine", VALIDATION / "tools" / "machine.py")


class _Hooks:
    """A driver on the interface (``tools/driver.py``, task 0213) as the
    volunteer tool calls it: ``prepare``, ``run`` and ``collect`` are its
    stages, each refusing a level the driver doesn't offer volunteers
    (``check_level``).  Every other name is the module's own; the module
    itself is ``.module``."""

    def __init__(self, module, interface):
        self.module, self._i = module, interface

    def __getattr__(self, name):
        return getattr(self.module, name)

    def prepare(self, level: str, d: Path, mesh_only: bool = False) -> dict:
        self.module.check_level(level)
        return self._i.prepare(self.module, level, d, mesh_only)

    def run(self, level: str, d: Path, n_proc: int) -> None:
        self.module.check_level(level)
        self._i.run(self.module, level, d, n_proc)

    def collect(self, level: str, d: Path) -> dict:
        self.module.check_level(level)
        return self._i.collect(self.module, level, d)


def driver_interface():
    """``validation/tools/driver.py``: the driver interface (task 0213)."""
    return _load("driver", VALIDATION / "tools" / "driver.py")


def driver(case: str):
    """*case*'s ``run.py``; one on the driver interface wrapped so that its
    volunteer hooks are its stages (:class:`_Hooks`)."""
    module = _load(f"{case}_run", VALIDATION / case / "run.py")
    if hasattr(module, "LEVEL_ARGS"):
        interface = driver_interface()
        bad = interface.problems(module)
        if bad:
            raise VolunteerError(f"{case}'s run.py isn't a driver: {'; '.join(bad)}")
        return _Hooks(module, interface)
    return module


# --- cards --------------------------------------------------------------------

def cards() -> dict[str, dict]:
    """Every case's card, by case name."""
    out = {}
    for path in sorted(VALIDATION.glob("*/volunteer.json")):
        card = json.loads(path.read_text(encoding="utf-8"))
        if card.get("format") != CARD_FORMAT:
            raise ValueError(f"{path}: not a {CARD_FORMAT} file")
        out[path.parent.name] = card
    return out


def card(case: str) -> dict:
    all_ = cards()
    if case not in all_:
        raise _unknown("case", case, list(all_))
    return all_[case]


def offered_level(case: str, level: str) -> dict | None:
    """*level* of *case* as its card offers it, or ``None`` for a level
    the driver builds but the card doesn't offer (no stated requirements).
    Checked before anything else (task 0160): a level neither knows is a
    :class:`VolunteerError` naming the card's levels."""
    c = card(case)
    if level in c["levels"]:
        return c["levels"][level]
    try:
        driver(case).check_level(level)
    except ValueError:
        raise _unknown("level", level, list(c["levels"]), case) from None
    return None


def is_try(case: str, level: str) -> bool:
    """Whether *level* of *case* is a try-out (``"try": true`` on the card,
    task 0176): it checks a volunteer's setup and validates nothing."""
    return bool(cards().get(case, {}).get("levels", {}).get(level, {}).get("try"))


def _real_levels(c: dict) -> dict:
    return {n: lv for n, lv in c["levels"].items() if not lv.get("try")}


def _open_levels(case: str, c: dict) -> dict:
    """The real levels nobody has run yet: those ``results.json`` doesn't
    hold.  The same rule as ``python3 -m validation list --open`` (task
    0206: a contributed level isn't offered again)."""
    path = VALIDATION / case / "results.json"
    data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    stored = {lv.get("name") or lv.get("level") for lv in data.get("levels", [])}
    return {n: lv for n, lv in _real_levels(c).items() if n not in stored}


def _try_levels() -> list[tuple[str, str, dict]]:
    return [(case, n, lv) for case, c in cards().items()
            for n, lv in c["levels"].items() if lv.get("try")]


def housekeeping():
    """``validation/tools/housekeeping.py`` (task 0208), loaded by path as
    the drivers load it."""
    spec = importlib.util.spec_from_file_location("housekeeping",
                                                  VALIDATION / "tools" / "housekeeping.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def gates(case: str) -> list[dict]:
    """The case's gates, quoted from its ``case.json``."""
    meta = json.loads((VALIDATION / case / "case.json").read_text(encoding="utf-8"))
    return meta["gates"]


def _value(req: dict) -> str:
    v = req["value"]
    if req["unit"] == "h" and v < 1:                       # the try-out's minutes
        return f"{round(v * 60):g} min"
    num = f"{v:,}" if isinstance(v, int) else f"{v:g}" if isinstance(v, float) else f"{v}"
    return f"{num} {req['unit']}".strip()


def requirements_table(level: dict) -> list[str]:
    """A level's costs: one line each, ``short``, then how each number was
    found, in full (task 0247: Essens doesn't fold ``<details>``, so a list
    under the table, ``docs/integrations/essens.md``)."""
    reqs = level["requirements"].values()
    lines = ["| requirement | value | basis | where it comes from |", "|---|---|---|---|"]
    lines += [f"| {req['label']} | {_value(req)} | {req['basis']} | {req.get('short', req['how'])} |"
              for req in reqs]
    if any("short" in req for req in reqs):
        lines += ["", "How each number was found:", ""]
        lines += [f"- **{req['label']}:** {req['how']}." if not req["how"].endswith(".")
                  else f"- **{req['label']}:** {req['how']}" for req in reqs]
    return lines


# --- runners ------------------------------------------------------------------

def pick_runner(c: dict, given: str | None) -> str:
    """*given*, else ``HEXMESH_OPENFOAM``, else the first that is there:
    OpenFOAM on PATH, the native bashrc, Apptainer with the card's image,
    Docker with it."""
    from hexmesh.study import openfoam as of
    if given:
        return given
    if os.environ.get("HEXMESH_OPENFOAM"):
        return os.environ["HEXMESH_OPENFOAM"]
    if shutil.which("gmshToFoam"):
        return "path"
    if of.OPENFOAM_RC.exists():
        return "native"
    image = c["openfoam"]["image"]
    if shutil.which("apptainer") or shutil.which("singularity"):
        return f"apptainer:docker://{image}"
    if shutil.which("docker"):
        return f"docker:{image}"
    raise VolunteerError("no OpenFOAM found: load it (module load …), set HEXMESH_OPENFOAM_RC "
                         "to its bashrc, or install Apptainer or Docker; see "
                         "validation/VOLUNTEERS.md")


def use_runner(spec: str, required: str, allow_version: bool) -> str:
    from hexmesh.study import openfoam as of
    of.set_runner(spec)
    return of.require_version(required, allow_other=allow_version)


# --- the mesh hash --------------------------------------------------------------

def _msh_sections(msh: Path) -> dict[str, str]:
    """*msh*'s sections by name; MSH 2.2 ASCII only."""
    text = Path(msh).read_text(encoding="utf-8")
    fmt = re.search(r"\$MeshFormat\s+(\S+)\s+(\d)", text)
    if not fmt or fmt[1] != "2.2" or fmt[2] != "0":
        raise ValueError(f"{msh}: not an MSH 2.2 ASCII file")
    return {m[1]: m[2] for m in re.finditer(r"\$(\w+)\s*\n(.*?)\$End\1", text, re.S)}


def _hash_v1(sec: dict, nodes) -> str:
    import numpy as np
    h = hashlib.sha256()
    for name in ("PhysicalNames", "Elements"):
        h.update(f"{name}\n{' '.join(sec.get(name, '').split())}\n".encode())
    h.update(b"Nodes\n" + nodes[:, 0].astype("<i8").tobytes()
             + (np.round(nodes[:, 1:], 12) + 0.0).astype("<f8").tobytes())
    return h.hexdigest()


def mesh_hash(msh: Path) -> str:
    """SHA-256 over *msh*'s canonical form (:data:`HASH_METHOD`, format 1):
    the whitespace-separated tokens of ``$PhysicalNames`` and
    ``$Elements``, and ``$Nodes`` as little-endian int64 tags and float64
    coordinates rounded to 1e-12 (``-0.0`` as ``0.0``)."""
    import numpy as np
    sec = _msh_sections(msh)
    return _hash_v1(sec, np.array(sec["Nodes"].split()[1:], dtype=float).reshape(-1, 4))


def _moments(xyz) -> dict:
    """The node count and the exactly rounded (``math.fsum``) sums of x, y,
    z and of xx, yy, zz, xy, yz, zx: order-independent, and moved by a
    few ulps per coordinate only in their last bits."""
    x, y, z = (xyz[:, i] for i in range(3))
    return {"n": int(len(xyz)), "sum": [math.fsum(v) for v in (x, y, z)],
            "sum2": [math.fsum(v) for v in (x * x, y * y, z * z, x * y, y * z, z * x)]}


def fingerprint(msh: Path) -> dict:
    """*msh*'s fingerprint, format 2 (:data:`FINGERPRINT_METHOD`, task
    0207), with format 1's hash beside it (``sha256``) for older files.

    - ``topology``: SHA-256 over the tokens of ``$PhysicalNames`` and
      ``$Elements`` and the node tags, exact;
    - ``moments``: per physical group (``"<dim> <name>"``, its elements'
      nodes) and for all nodes (``"all"``), :func:`_moments`;
    - ``size``: the nodes' bounding-box diagonal, which scales the
      tolerance (:func:`fingerprint_problems`).
    """
    import numpy as np
    sec = _msh_sections(msh)
    nodes = np.array(sec["Nodes"].split()[1:], dtype=float).reshape(-1, 4)
    h = hashlib.sha256()
    for name in ("PhysicalNames", "Elements"):
        h.update(f"{name}\n{' '.join(sec.get(name, '').split())}\n".encode())
    tags = nodes[:, 0].astype("<i8")
    h.update(b"Nodes\n" + tags.tobytes())
    xyz = nodes[:, 1:] + 0.0
    names = {}
    for line in sec.get("PhysicalNames", "").splitlines()[1:]:
        dim, tag, name = line.split(maxsplit=2)
        names[(int(dim), int(tag))] = f"{dim} {name.strip(chr(34))}"
    members: dict[str, list[list[int]]] = {}
    for line in sec["Elements"].splitlines()[1:]:
        tok = line.split()
        if not tok:
            continue
        etype, ntags = int(tok[1]), int(tok[2])
        key = names.get((ELEMENT_DIM.get(etype, -1), int(tok[3])) if ntags else None)
        if key:
            members.setdefault(key, []).append([int(t) for t in tok[3 + ntags:]])
    order = np.argsort(tags)
    moments = {"all": _moments(xyz)}
    for key in sorted(members):
        used = np.unique(np.concatenate([np.asarray(m, dtype="<i8") for m in members[key]]))
        moments[key] = _moments(xyz[order[np.searchsorted(tags, used, sorter=order)]])
    return {"format": 2, "topology": h.hexdigest(), "moments": moments,
            "size": float(np.linalg.norm(xyz.max(0) - xyz.min(0))) if len(xyz) else 0.0,
            "sha256": _hash_v1(sec, nodes)}


def fingerprint_problems(ref: dict, here: dict, tol: float = FINGERPRINT_TOL) -> list[str]:
    """What differs between two format-2 fingerprints: the topology
    exactly; per group, the count exactly, the first moments within
    *tol* × the size and the second within *tol* × size²."""
    if ref["topology"] != here["topology"]:
        return [f"mesh topology {ref['topology'][:16]}… differs from the mesh made here, "
                f"{here['topology'][:16]}…: not the same mesh (names, elements or node "
                "numbering)"]
    if set(ref["moments"]) != set(here["moments"]):
        return [f"mesh groups differ: {sorted(set(ref['moments']) ^ set(here['moments']))}"]
    size = here["size"]
    out = []
    for key, m in here["moments"].items():
        r = ref["moments"][key]
        if r["n"] != m["n"]:
            out.append(f"mesh group {key!r}: {r['n']} nodes, here {m['n']}")
            continue
        worst = max([abs(a - b) / (tol * size) for a, b in zip(r["sum"], m["sum"])]
                    + [abs(a - b) / (tol * size ** 2) for a, b in zip(r["sum2"], m["sum2"])])
        if worst > 1:
            out.append(f"mesh group {key!r}: its coordinates differ from the mesh made here "
                       f"by {worst:.3g}× the tolerance ({tol:.0e} of the size): nodes moved")
    return out


def _drop_mesh(msh: Path) -> None:
    msh = Path(msh)
    msh.unlink(missing_ok=True)
    msh.with_suffix(".roles.json").unlink(missing_ok=True)


def local_fingerprint(case: str, level: str) -> dict:
    """:func:`fingerprint` of *level*'s mesh made here (``prepare
    --mesh-only``): format 2, with format 1's ``sha256``."""
    with tempfile.TemporaryDirectory(prefix="hexmesh-volunteer-") as tmp:
        msh = driver(case).prepare(level, Path(tmp), mesh_only=True)["msh"]
        return fingerprint(msh)


def local_mesh_hash(case: str, level: str) -> str:
    """The format-1 hash of *level*'s mesh made here."""
    return local_fingerprint(case, level)["sha256"]


def mesh_record(fp: dict, check: dict) -> dict:
    """A run's and a contribution's ``mesh``: the format-2 fingerprint and
    checkMesh's summary."""
    return {"format": 2, "topology": fp["topology"], "moments": fp["moments"],
            "size": fp["size"], "method": FINGERPRINT_METHOD, "check": check}


# --- memory --------------------------------------------------------------------

class PeakMemory:
    """The run's peak resident memory, sampled every *every* seconds: the
    sum over this process's descendants (Linux ``/proc``), plus the
    memory of this process's Docker containers (``docker stats``), whose
    processes aren't descendants.  Each part is measured where it can be
    (task 0174): off Linux there is no ``/proc``, but a Docker runner's
    solver is in its containers, which ``docker stats`` sees on every
    platform.  ``how`` names the parts measured; ``available`` is false,
    and nothing is recorded, when neither is."""

    def __init__(self, every: float = 2.0):
        self.every, self.peak, self._stop = every, 0, threading.Event()
        self.proc = Path("/proc/self/status").exists()
        self.docker = shutil.which("docker") is not None
        self.available = self.proc or self.docker
        self.how = self.describe(self.proc, self.docker, every)

    @staticmethod
    def describe(proc: bool, docker: bool, every: float) -> str:
        """What a run measured with these parts, for ``peak_memory_how``."""
        if proc and docker:
            return ("sum of the resident memory of the run's processes (/proc) and of "
                    f"its Docker containers (docker stats), sampled every {every:g} s")
        if proc:
            return (f"sum of the resident memory of the run's processes (/proc), sampled "
                    f"every {every:g} s; no docker, so no containers")
        if docker:
            return (f"resident memory of the run's Docker containers only (docker stats; "
                    f"no /proc, so not the host's processes), sampled every {every:g} s")
        return "not measured"

    def __enter__(self):
        if self.available:
            self._thread = threading.Thread(target=self._loop, daemon=True)
            self._thread.start()
        return self

    def __exit__(self, *exc):
        self._stop.set()
        if self.available:
            self._thread.join(timeout=10)

    def _loop(self):
        while not self._stop.wait(self.every):
            try:
                self.peak = max(self.peak, self.sample())
            except Exception:                       # a vanished process; sample again
                pass

    def sample(self) -> int:
        """One sample: the parts this meter measures, summed."""
        return (self._processes() if self.proc else 0) + (self._docker() if self.docker else 0)

    @staticmethod
    def _processes() -> int:
        """The resident memory of this process's descendants (``/proc``)."""
        parent = {}
        for d in Path("/proc").iterdir():
            if d.name.isdigit():
                try:
                    parent[int(d.name)] = int((d / "stat").read_text(encoding="utf-8").rsplit(")", 1)[1].split()[1])
                except (OSError, IndexError, ValueError):
                    pass
        mine, grew = {os.getpid()}, True
        while grew:
            add = {p for p, pp in parent.items() if pp in mine and p not in mine}
            grew = bool(add)
            mine |= add
        total = 0
        for p in mine - {os.getpid()}:
            try:
                m = re.search(r"^VmRSS:\s+(\d+) kB", Path(f"/proc/{p}/status").read_text(encoding="utf-8"), re.M)
                total += int(m[1]) * 1024 if m else 0
            except OSError:
                pass
        return total

    @staticmethod
    def _docker() -> int:
        """The memory of this process's containers (named
        ``hexmesh-<pid>-…``, ``openfoam.docker_argv``), from ``docker
        stats``.  ``docker`` is resolved on ``os.environ``'s ``PATH``
        (``openfoam._spawnable``): on Windows ``gmsh.initialize()``
        replaces the native one (task 0173)."""
        from hexmesh.study.openfoam import _spawnable
        if not shutil.which("docker"):
            return 0
        out = subprocess.run(_spawnable(["docker", "stats", "--no-stream", "--format",
                                         "{{.Name}} {{.MemUsage}}"]), capture_output=True,
                             text=True, timeout=30).stdout
        units = {"B": 1, "KiB": 2 ** 10, "MiB": 2 ** 20, "GiB": 2 ** 30, "kB": 1e3, "MB": 1e6,
                 "GB": 1e9}
        total = 0
        for line in out.splitlines():
            name, _, use = line.partition(" ")
            m = re.match(r"([\d.]+)\s*([A-Za-z]+)", use)
            if name.startswith(f"hexmesh-{os.getpid()}-") and m and m[2] in units:
                total += int(float(m[1]) * units[m[2]])
        return total


# --- prepare ------------------------------------------------------------------------

def _hours(h: float) -> str:
    s = int(math.ceil(h * 3600))
    return f"{s // 3600}:{s % 3600 // 60:02d}:00"


def job_script(case: str, level: str, d: Path, req: dict | None, n_proc: int) -> str:
    """``job.sh``: Slurm directives from the card (comments to bash), then
    the run with this Python."""
    lines = ["#!/bin/bash",
             f"# hexmesh volunteer run: {case}, level {level}.",
             "# Submit with  sbatch job.sh  or run with  bash job.sh .  It resumes from the",
             "# last saved step: after a stop (a time limit, a failed node), run it again.",
             f"#SBATCH --job-name=hexmesh-{case}-{level}",
             f"#SBATCH --ntasks={n_proc}",
             "#SBATCH --nodes=1"]
    if req:
        lines.append(f"#SBATCH --time={_hours(1.5 * req['wall_time']['value'])}"
                     "            # 1.5 x the stated wall time")
        lines.append(f"#SBATCH --mem={math.ceil(1.5 * req['peak_memory']['value'])}G"
                     "                 # 1.5 x the stated peak memory")
    lines += [f"#SBATCH --output={d}/slurm-%j.out", "set -e",
              f"cd {shlex.quote(str(ROOT))}",
              f"exec {shlex.quote(sys.executable)} -m validation.volunteer run "
              f"{shlex.quote(str(d))}", ""]
    return "\n".join(lines)


def cmd_prepare(args) -> int:
    c = card(args.case)
    offered = offered_level(args.case, args.level)        # names first: no runner, no gmsh
    if offered is None:
        print(f"note: {args.case} doesn't offer {args.level!r} (offered: "
              f"{', '.join(c['levels'])}); it has no stated requirements", file=sys.stderr)
    d = args.dir.resolve()
    drv = driver(args.case)
    if args.mesh_only:
        out = drv.prepare(args.level, d, mesh_only=True)
        fp = fingerprint(out["msh"])
        _drop_mesh(out["msh"])
        print(json.dumps({k: fp[k] for k in ("topology", "size", "moments", "sha256")}, indent=1))
        return 0
    if (d / STATE).exists():
        raise VolunteerError(f"{d} is already prepared; run {d / 'job.sh'}, or use a new --dir")
    req = offered["requirements"] if offered else None
    if req:
        free = shutil.disk_usage(d if d.exists() else d.parent).free / 1e9
        if free < req["peak_disk"]["value"]:
            print(f"warning: {free:.1f} GB free, the run needs about "
                  f"{req['peak_disk']['value']:g} GB", file=sys.stderr)
    runner = pick_runner(c, args.runner)
    version = use_runner(runner, c["openfoam"]["version"], args.allow_version)
    print(f"OpenFOAM {version} ({runner})", flush=True)
    prepared = results_module().started()       # before meshing; collect stamps it (task 0184)
    out = drv.prepare(args.level, d)
    fp = fingerprint(out["msh"])
    _drop_mesh(out["msh"])
    n_proc = args.np or (offered["requirements"]["cores"]["value"] if offered else 1)
    state = {"case": args.case, "level": args.level, "runner": runner, "openfoam": version,
             "allow_version": args.allow_version, "n_proc": n_proc,
             "mesh": mesh_record(fp, out["check"]),
             "prepared": prepared,
             "wall_s": 0.0, "peak_memory_bytes": None, "runs": 0}
    (d / STATE).write_text(json.dumps(state, indent=1), encoding="utf-8", newline="\n")
    (d / "job.sh").write_text(job_script(args.case, args.level, d, req, n_proc), encoding="utf-8", newline="\n")
    (d / "job.sh").chmod(0o755)
    print(f"prepared {args.case} {args.level} in {d}\nmesh topology {fp['topology']}")
    if os.name == "nt":                                    # no bash, no Slurm
        print(f"next: {_here()} run {d}")
    else:
        print(f"next: bash {d / 'job.sh'}   (or on a cluster: sbatch {d / 'job.sh'})")
    return 0


# --- run -------------------------------------------------------------------------------

def _state(d: Path) -> dict:
    path = Path(d) / STATE
    if not path.exists():
        raise VolunteerError(f"{d} isn't a prepared run directory (no {STATE}): give the "
                             f"directory `prepare --dir` made, or run {PROG} prepare "
                             "<case> <level> --dir DIR first")
    return json.loads(path.read_text(encoding="utf-8"))


def _dir_not_names(args, command: str) -> None:
    """``run`` and ``collect`` take the run directory; a case and level
    typed instead get the commands that take them."""
    words = [str(args.dir), *args.extra]
    if args.extra or (str(args.dir) in cards() and not (args.dir / STATE).exists()):
        raise VolunteerError(f"{command} takes the directory `prepare --dir` made, not "
                             f"{' '.join(words)!r}: {PROG} prepare <case> <level> --dir run/ "
                             "makes it, and bash run/job.sh (or sbatch) runs it"
                             if command == "run" else
                             f"{command} takes the directory `prepare --dir` made, not "
                             f"{' '.join(words)!r}: {PROG} {command} run/")


def _job_here(d: Path, state: dict) -> None:
    """Rewrite ``job.sh`` for *d* if it names another folder: a run folder
    can be moved (out of OneDrive, say) and resumed there (task 0208).
    Nothing else in it holds its own path."""
    job = d / "job.sh"
    if job.exists() and shlex.quote(str(d)) not in job.read_text(encoding="utf-8"):
        offered = offered_level(state["case"], state["level"])
        job.write_text(job_script(state["case"], state["level"], d,
                                  offered["requirements"] if offered else None,
                                  state["n_proc"]), encoding="utf-8", newline="\n")
        job.chmod(0o755)
        print(f"note: {d} was moved; job.sh now names it", flush=True)


def cmd_run(args) -> int:
    _dir_not_names(args, "run")
    d = args.dir.resolve()
    state = _state(d)
    c = card(state["case"])
    _job_here(d, state)
    use_runner(state["runner"], c["openfoam"]["version"], state["allow_version"])
    n_proc = args.np or int(os.environ.get("SLURM_NTASKS", 0)) or state["n_proc"]
    state["n_proc_used"] = sorted(set(state.get("n_proc_used", [])) | {n_proc})
    here = machine_module().machine(state["runner"])    # at each start: on a cluster, the node
    state["machine"] = state.get("machine", []) + (
        [] if here in state.get("machine", []) else [here])
    signal.signal(signal.SIGTERM, lambda s, f: sys.exit(128 + s))   # Slurm's time limit
    t0 = time.monotonic()
    meter = PeakMemory()
    try:
        with meter:
            driver(state["case"]).run(state["level"], d, n_proc)
    finally:
        state["wall_s"] += time.monotonic() - t0
        state["runs"] += 1
        if meter.available:
            state["peak_memory_bytes"] = max(state["peak_memory_bytes"] or 0, meter.peak)
            state["peak_memory_how"] = meter.how
        (d / STATE).write_text(json.dumps(state, indent=1), encoding="utf-8", newline="\n")
    print(f"finished; next: {_here()} collect {d}")
    return 0


# --- collect --------------------------------------------------------------------------

def _log_tail(d: Path) -> list[str]:
    logs = (sorted(Path(d).glob("case/log.simpleFoam.all"))
            or sorted(Path(d).glob("case/log.simpleFoam")) or sorted(Path(d).glob("case/log.*"))
            or sorted((q for q in Path(d).glob("level/transient/log.pimpleFoam.*")   # task 0190
                       if not q.name.endswith((".decomposePar", ".reconstructPar", ".clean"))),
                      key=lambda q: q.stat().st_mtime, reverse=True))
    if not logs:
        return []
    return logs[0].read_text(encoding="utf-8", errors="replace").splitlines()[-LOG_LINES:]


def cmd_collect(args) -> int:
    _dir_not_names(args, "collect")
    stored = results_module()
    d = args.dir.resolve()
    state = _state(d)
    c = card(state["case"])
    use_runner(state["runner"], c["openfoam"]["version"], state["allow_version"])
    drv = driver(state["case"])
    got = drv.collect(state["level"], d)
    solve_s = drv.solve_s(state["level"], d) if hasattr(drv, "solve_s") else None
    machines = [] if args.no_machine else state.get("machine", [])
    # The code that ran is the one prepare stamped (task 0184); the runner's
    # OpenFOAM version and name are collect's, as the runner reports them now.
    # A run directory from before prepare stored it gets collect's own.
    env = stored.environment(state.get("prepared"))
    if "prepared" not in state:
        print("note: this run directory doesn't record the environment prepare had; "
              "the contribution is stamped with today's", file=sys.stderr)
    contrib = {
        "format": CONTRIB_FORMAT, "version": 1, "case": state["case"], "level": state["level"],
        "results": stored._finite(got["values"]), "extra": stored._finite(got["extra"]),
        "environment": env,
        "mesh": state["mesh"],
        "run": {"cores": state.get("n_proc_used", [state["n_proc"]])[-1],
                "runs": state["runs"], "wall_s": state["wall_s"],
                "peak_memory_gb": None if state["peak_memory_bytes"] is None
                else state["peak_memory_bytes"] / 1e9,
                "peak_memory_how": state.get("peak_memory_how", "not measured"),
                "allow_version": state["allow_version"],
                "environment_from": "prepare" if "prepared" in state else "collect",
                "solve_s": solve_s,
                **({"machine": machines} if machines else {})},
        "log_tail": _log_tail(d)}
    if args.name or args.machine:
        contrib["contributor"] = {k: v for k, v in (("name", args.name),
                                                    ("machine", args.machine)) if v}
    m = machine_module()
    print("solver time: " + ("not measured by this case" if solve_s is None else
                             f"{solve_s:.0f} s ({solve_s / 3600:.2f} h)")
          + f"; wall time {state['wall_s']:.0f} s ({state['wall_s'] / 3600:.2f} h)")
    if args.no_machine:
        print("machine: not recorded (--no-machine)")
    elif not machines:
        print("machine: not recorded (a run directory from before task 0175)")
    for rec in machines:
        print(f"machine: {m.short(rec)}\n  {json.dumps(rec)}")
    out = (args.out or Path.cwd()) / f"{state['case']}-{state['level']}.contrib.json"
    text = stored.dumps(contrib)
    out.write_text(text, encoding="utf-8", newline="\n")
    if is_try(state["case"], state["level"]):
        print(f"wrote {out} ({len(text.encode('utf-8')) / 1e3:.0f} kB): a try-out, so you "
              f"needn't send it\nnext: {_here()} check {out}")
    else:
        print(f"wrote {out} ({len(text.encode('utf-8')) / 1e3:.0f} kB)\n"
              f"next: {_here()} check {out}\n"
              f"then send the file with the form at {SEND_FORM}")
    if args.delete or (not getattr(args, "keep", False) and sys.stdin.isatty() and
                       input(f"delete the run directory {d}? [y/N] ").strip().lower() == "y"):
        if housekeeping().tidy(d):          # the file is written: a failed delete only warns
            print(f"deleted {d}")
    else:
        print(f"kept {d}; delete it when the file is accepted")
    return 0


# --- check ---------------------------------------------------------------------------

def _close(a, b, rel: float = 1e-9) -> bool:
    if isinstance(a, list) or isinstance(b, list):
        return (isinstance(a, list) and isinstance(b, list) and len(a) == len(b)
                and all(_close(x, y, rel) for x, y in zip(a, b)))
    if isinstance(a, bool) or isinstance(b, bool) or not isinstance(a, (int, float)) \
            or not isinstance(b, (int, float)):
        return a == b
    return math.isclose(a, b, rel_tol=rel, abs_tol=1e-300)


#: Names in contributions from hexmesh before task 0166 (decision 0053):
#: the volunteer tags volunteer-helical-1 and -2 predate it (task 0173)
OLD_NAMES = {"nang_w": "n_width", "nang_h": "n_height", "nang": "n_arc", "nrad": "n_radial"}


def _current_names(v):
    """*v* with :data:`OLD_NAMES` renamed in every dict key and string
    (``"nang 16, mapped"``), as whole words."""
    def word(text: str) -> str:
        for old, new in OLD_NAMES.items():
            text = re.sub(rf"(?<![A-Za-z_]){old}(?![A-Za-z_])", new, text)
        return text
    if isinstance(v, dict):
        return {word(k): _current_names(x) for k, x in v.items()}
    if isinstance(v, list):
        return [_current_names(x) for x in v]
    return word(v) if isinstance(v, str) else v


def check(path: Path, *, results: Path | None = None, merge: bool = False,
          hasher=local_fingerprint, accept_mesh_from: dict | None = None
          ) -> tuple[bool, list[str]]:
    """Check the contribution at *path* (decision 0044).  Returns
    (accepted, report lines); with *merge*, an accepted level is stored in
    *results* (default: the case's ``results.json``).  *hasher(case,
    level)* gives the local :func:`fingerprint` (a str: format 1's hash
    only).

    A format-2 mesh is compared by :func:`fingerprint_problems`; a
    format-1 one (the tags before task 0207) by its hash.  A format-1
    hash that differs may come from another platform:
    *accept_mesh_from* (``{"platform", "by", "why"}``) accepts it, for a
    maintainer who meshed the level on that platform and got the file's
    hash, and the merged level records it."""
    import jsonschema
    stored = results_module()
    report, problems = [], []
    raw = Path(path).read_bytes()
    if len(raw) > MAX_CONTRIB_BYTES:
        return False, [f"rejected: {len(raw)} bytes, over the {MAX_CONTRIB_BYTES}-byte limit"]
    try:
        contrib = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as e:
        return False, [f"rejected: not UTF-8 JSON ({e})"]
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    errors = sorted(jsonschema.Draft202012Validator(schema).iter_errors(contrib),
                    key=lambda e: list(e.absolute_path))
    if errors:
        def say(e) -> str:                         # a oneOf's own words: its closest branch's
            if e.context:
                e = jsonschema.exceptions.best_match(e.context)
            return f"  {'/'.join(map(str, e.absolute_path)) or '(top level)'}: {e.message}"
        return False, ["rejected: the file doesn't match validation/contrib.schema.json:"] + [
            say(e) for e in errors]
    renamed = sorted({k for k in contrib["results"] if k in OLD_NAMES})
    contrib["results"] = _current_names(contrib["results"])
    contrib["extra"] = _current_names(contrib.get("extra", {}))
    case, level, values = contrib["case"], contrib["level"], contrib["results"]
    if case not in cards():
        return False, [f"rejected: no volunteer card for case {case!r}"]
    trial = is_try(case, level)
    if trial and merge:
        return False, [f"refused: {case} {level} is a try-out; --merge stores nothing for it "
                       "and it gives no credit.  Check it without --merge"]
    c = cards()[case]
    drv = driver(case)
    report.append(f"{case} {level}: OpenFOAM {contrib['environment']['openfoam']} "
                  f"({contrib['environment']['runner']}), hexmesh "
                  f"{contrib['environment']['hexmesh']}, gmsh {contrib['environment']['gmsh']}")
    if renamed:
        report.append(f"note: renamed {', '.join(renamed)} to today's names (hexmesh before task 0166)")
    if contrib["environment"]["openfoam"].lstrip("vV") != c["openfoam"]["version"].lstrip("vV"):
        report.append(f"note: OpenFOAM {contrib['environment']['openfoam']}, not the card's "
                      f"{c['openfoam']['version']} (run with --allow-version)")
    if not contrib["run"].get("machine"):
        report.append("note: no machine record (a file from before task 0175, or "
                      "collect --no-machine)")
    mesh = contrib["mesh"]
    v2 = mesh.get("format") == 2
    if accept_mesh_from and v2:
        return False, report + ["refused: --accept-mesh-from is for format-1 files (the tags "
                                "before task 0207); a format-2 mesh is compared with a "
                                "tolerance, on any platform"]
    method = FINGERPRINT_METHOD if v2 else HASH_METHOD
    if mesh["method"] != method:
        problems.append(f"mesh method {mesh['method']!r}, not {method!r}")
    try:
        here = hasher(case, level)
    except ValueError as e:
        return False, report + [f"rejected: {e}"]
    here = {"sha256": here} if isinstance(here, str) else here
    accepted_from = None
    if v2:
        found = fingerprint_problems(mesh, here)
        problems += found
        if not found:
            report.append(f"mesh matches: topology {here['topology'][:16]}…, coordinates "
                          f"within {TOL_TEXT} of the size (fingerprint format 2)")
    elif mesh["sha256"] == here["sha256"]:
        report.append(f"mesh hash matches ({here['sha256'][:16]}…)")
    elif accept_mesh_from:
        accepted_from = dict(accept_mesh_from, hash_here=here["sha256"])
        report.append(f"mesh hash {mesh['sha256'][:16]}… differs from the mesh made here, "
                      f"{here['sha256'][:16]}…; accepted as meshed on "
                      f"{accept_mesh_from['platform']} by {accept_mesh_from['by']}: "
                      f"{accept_mesh_from['why']}")
    else:
        problems.append(
            f"mesh hash {mesh['sha256'][:16]}… differs from the mesh made here, "
            f"{here['sha256'][:16]}…: not the same mesh, or meshed on another platform.  "
            "This file has format 1, whose coordinates are rounded to a fixed grid and can "
            "differ between platforms (task 0207).  Check the hexmesh tag and gmsh version; "
            "a maintainer who meshes the level on the contributor's platform and gets the "
            "file's hash can accept it: check --merge --accept-mesh-from PLATFORM --by NAME "
            "--why TEXT")
    for key, want in drv.recompute(values).items():
        if key not in values:
            problems.append(f"results: {key} is missing")
        elif not _close(values[key], want):
            problems.append(f"results: {key} is {values[key]!r}, but the level's own numbers "
                            f"give {want!r}")
    if trial:
        ref = c["levels"][level]["reproduce"]
        q, tol = ref["quantity"], ref["rel_tol"]
        dev = values[q] / ref["value"] - 1
        line = f"{q} {values[q]!r} vs the card's reference {ref['value']!r}: {dev:+.2e} (tolerance {tol:g})"
        (report if abs(dev) <= tol else problems).append(
            line if abs(dev) <= tol else f"{line}: doesn't reproduce the reference")
        if problems:
            return False, report + ["rejected:"] + [f"  {p}" for p in problems]
        return True, report + ["a try-out: no pass/fail limits, nothing is stored", "accepted"]
    rec = c.get("reproduce")
    store = stored.Store(results or VALIDATION / case / "results.json", case)
    old = store.level(level)
    if rec and old is not None and old["precision"] == stored.FULL:
        q, tol = rec["quantity"], rec["rel_tol"]
        dev = values[q] / old[q] - 1
        line = f"{q} {values[q]!r} vs the stored level's {old[q]!r}: {dev:+.2e} (tolerance {tol:g})"
        (report if abs(dev) <= tol else problems).append(
            line if abs(dev) <= tol else f"{line}: doesn't reproduce the stored level")
    if problems:
        return False, report + ["rejected:"] + [f"  {p}" for p in problems]
    data = json.loads(json.dumps(store.data))
    data["levels"] = [lv for lv in data["levels"] if lv["name"] != level] + [
        {**values, "name": level, "precision": stored.FULL}]
    rows = drv.recheck(data)
    report.append("gates with this level:")
    report += [f"  {r['quantity']}: {r['value'] or r['status']} "
               f"({r['verdict'] or 'reported'})" for r in rows]
    report.append("accepted")
    if merge:
        env = {**contrib["environment"], "contributed": {
            **contrib.get("contributor", {}), "cores": contrib["run"]["cores"],
            "wall_s": contrib["run"]["wall_s"], "peak_memory_gb": contrib["run"]["peak_memory_gb"],
            **({"solve_s": contrib["run"]["solve_s"]} if "solve_s" in contrib["run"] else {}),
            **({"machine_record": contrib["run"]["machine"]}
               if contrib["run"].get("machine") else {}),
            **({"mesh_topology": mesh["topology"]} if v2 else {"mesh_sha256": mesh["sha256"]}),
            **({"mesh_accepted_from": accepted_from} if accepted_from else {})}}
        store.put(level, values, env=env, wall_s=contrib["run"]["wall_s"],   # where it ran
                  cores=contrib["run"]["cores"])
        for key, val in contrib.get("extra", {}).items():
            merged = store.data["extra"].get(key)
            store.put_extra(key, {**merged, **val} if isinstance(merged, dict)
                            and isinstance(val, dict) else val)
        report.append(f"merged into {store.path}")
    return True, report


def cmd_check(args) -> int:
    if not args.file.is_file():
        raise VolunteerError(f"no file {str(args.file)!r}: give the .contrib.json that "
                             f"collect wrote ({PROG} check <case>-<level>.contrib.json)")
    accept = None
    if args.accept_mesh_from:
        if not (args.by and args.why):
            raise VolunteerError("--accept-mesh-from needs --by NAME and --why TEXT: the "
                                 "merged level records who accepted the mesh, and why")
        accept = {"platform": args.accept_mesh_from, "by": args.by, "why": args.why}
    ok, lines = check(args.file, results=args.results, merge=args.merge,
                      accept_mesh_from=accept)
    print("\n".join(lines))
    return 0 if ok else 1


# --- list and VOLUNTEERS.md --------------------------------------------------------------

def _short(req: dict) -> str:
    """*req*'s value for one line: ``~`` marks an estimate."""
    return ("~" if req["basis"] == "estimated" else "") + _value(req)


def list_lines() -> list[str]:
    """``list``: per case its title, and per level one line of what it
    costs and the ``prepare`` command to copy."""
    out = []
    tries = _try_levels()
    if tries:
        out += ["Try the workflow (a few minutes; validates nothing, checks your setup):"]
        for case, name, lv in tries:
            r = lv["requirements"]
            out += [f"  {case} {name}: {_short(r['cores'])} cores, {_short(r['wall_time'])}",
                    f"    {PROG} prepare {case} {name} --dir run/"]
        out += [""]
    for case, c in cards().items():
        if not _real_levels(c):
            continue
        out += [f"{case}: {c['title']}"]
        if c["hexmesh"]["tag"]:
            out += [f"  hexmesh: git clone --branch {c['hexmesh']['tag']} "
                    "https://github.com/sigveka/hexmesh"]
        for name, lv in _real_levels(c).items():
            r = lv["requirements"]
            out += [f"  {name}: {_short(r['cores'])} cores, {_short(r['wall_time'])}, "
                    f"{_short(r['peak_memory'])} memory, {_short(r['peak_disk'])} disk, "
                    f"{_short(r['cells'])} cells",
                    f"    {PROG} prepare {case} {name} --dir run/"]
        out += [f"  more: {PROG} info {case}", ""]
    return out + ["~ estimated, not measured.  Everything else: validation/VOLUNTEERS.md"]


def cmd_list(args) -> int:
    print("\n".join(list_lines()))
    return 0


def _wrap(text: str, indent: str = "", hang: str = "  ") -> list[str]:
    """*text* wrapped to :data:`WIDTH`, its first line after *indent*, the
    rest under it, *hang* further in."""
    return textwrap.wrap(text, WIDTH, initial_indent=indent,
                         subsequent_indent=" " * len(indent) + hang,
                         break_on_hyphens=False) or [indent]


def info_lines(case: str, level: str | None = None) -> list[str]:
    """``info``: a case's card as wrapped text: the summary, the versions,
    each level's requirements with their basis and source, the gates."""
    c = card(case)
    if level is not None and level not in c["levels"]:
        raise _unknown("level", level, list(c["levels"]), case)
    out = [f"{case}: {c['title']}", "", *_wrap(c["summary"], hang=""), ""]
    out += _wrap(f"OpenFOAM: {c['openfoam']['version']} (image {c['openfoam']['image']})")
    out += _wrap(f"hexmesh: {c['hexmesh']['tag'] or 'the first release with this tool'} "
                 f"({c['hexmesh']['note']})")
    out += _wrap(f"gmsh: {c['gmsh']['version']} ({c['gmsh']['note']})")
    for name, lv in c["levels"].items():
        if level not in (None, name):
            continue
        out += ["", f"level {name}: {lv['title']}", *_wrap(lv["what"], "  ", ""),
                f"  {PROG} prepare {case} {name} --dir run/"]
        for req in lv["requirements"].values():
            out += _wrap(f"{req['label']}: {_value(req)}, {req['basis']}: {req['how']}", "  - ", "")
    if _real_levels(c):
        out += ["", "Pass/fail limits (fixed before any run; reported whether passed or not):"]
        out += [line for g in gates(case)
                for line in _wrap(f"{g['quantity']}: {g['limit']}", "  - ", "")]
    else:
        out += ["", *_wrap("A try-out: no pass/fail limits.  check compares the result with "
                           "the card's reference, and nothing is stored.")]
    out += ["", *_wrap(f"Sent back: {c['returns']}")]
    return [line.replace("`", "").replace("$", "") for line in out]   # Markdown and TeX marks


def cmd_info(args) -> int:
    print("\n".join(info_lines(args.case, args.level)))
    return 0


#: the one tag every open level is run from (task 0206); the cards name it
#: too.  Older tags' own instructions still work, and check accepts them
OLD_TAGS = ("volunteer-4", "volunteer-3", "volunteer-bend-2", "volunteer-helical-*")
#: False until the cards' tag exists, and the page says what to do
#: meanwhile (volunteer-5, on main 5be3845 2026-12-13: task 0120)
TAG_READY = True


def _tag_pending(tag: str) -> list[str]:
    if TAG_READY:
        return []
    return [f"> **The tag `{tag}` is being prepared;** until it exists, clone `main` "
            "(`git clone https://github.com/sigveka/hexmesh`) and use the same commands.", ""]


def _both(unix: list[str], win: list[str]) -> list[str]:
    """One step's commands for Linux and macOS, then for Windows: only where
    they differ by more than ``python`` for ``python3`` (task 0247)."""
    return ["Linux and macOS:", "", "```bash", *unix, "```", "",
            "Windows (PowerShell):", "", "```powershell", *win, "```", ""]


def _one(lines: list[str]) -> list[str]:
    """One step's command, as Linux and macOS write it; *Step by step*'s
    note says what Windows changes (task 0247)."""
    return ["```bash", *lines, "```", ""]


def render() -> str:
    """``validation/VOLUNTEERS.md``, from the cards."""
    tags = sorted({c["hexmesh"]["tag"] for c in cards().values() if _real_levels(c)})
    tag = tags[0] if len(tags) == 1 else "<tag>"
    out = ["# Help wanted: levels open to volunteers", "",
           "<!-- generated by `python3 -m validation dev docs`: edit the cards "
           "(validation/<case>/volunteer.json), not this file -->", "",
           "Each validation case has levels: most run here, and some need more computer "
           "than we have.  Those are open to volunteers.  If you have the computer, one "
           "command runs a level from start to verdict, says beforehand what it costs, "
           "and leaves one small file to send back.  We check that file mechanically: the "
           "mesh must be ours and the numbers must agree with each other.  The result is "
           "then judged against the case's pass/fail limits, fixed before any run, and "
           "reported whether it passes or not.  Contributed results are under the "
           "project's BSD-3 licence, and you are credited in the case's results.", "",
           "**You need a clone of the repository at the card's tag**, not only `pip install "
           "hexmesh`.  The cases' drivers and reference data live in the repository's "
           "`validation/` folder, which isn't in the package.  A contribution's mesh is "
           "also checked against the exact code of that tag.  Step 1 below makes the clone; every "
           "command after it runs from the clone's top folder.", "",
           f"**Questions** before or during a run: ask in [Discussions]({ASK}).  A result "
           f"to send: the [Volunteer run result]({SEND_FORM}) form (step 6).", "",
           "**This is a trial.**  The volunteer framework is new: a test of whether people "
           "with more computing power can take the validation cases beyond what the "
           "maintainer can run on one desktop.  Expect rough edges, and tell us what went "
           "wrong as well as what worked: in the form's last field, or in Discussions.", "",
           *_open_section(tag), *_try_section(tag),
           "## Before you start", "",
           "- **Python 3.11 or later and git.**  `pip install -e . jsonschema` brings "
           "hexmesh, gmsh and what `check` needs.",
           "- **OpenFOAM, in the version the card names**, by any one of: a cluster module "
           "(`module load …`), an installed OpenFOAM, "
           "[Apptainer or Singularity](https://apptainer.org/docs/user/latest/quick_start.html), "
           "or [Docker](https://docs.docker.com/get-started/get-docker/).  With Apptainer or "
           "Docker there is nothing else to install: the card's image downloads itself on "
           "the first run (OpenFOAM v2406's takes about 1.5 GB of disk).  `doctor` says "
           "which one `run` will use; `--runner path`, `--runner native`, `--runner "
           "docker:<image>` or `--runner apptainer:<image>` chooses.  A found OpenFOAM of "
           "another version than the card's is passed over for the card's image.",
           "- **Resources:** check the card's cores, memory, disk and wall time below "
           "against what you have before you start.",
           "- **Cores:** `run` uses the card's recommended cores, at most your physical "
           "cores; `--np N` changes that.",
           "- **On a cluster:** put the `run` line in your job script and give it the "
           "job's cores, e.g. `--np $SLURM_NTASKS`.",
           "- **Stopping and resuming:** the run saves its state every 50 solver steps.  "
           "Run the same command again after a stop (a time limit, Ctrl-C); it continues "
           "from the last save.",
           "- **Keep the machine awake** during a run: sleep pauses Docker and the solver.",
           "- **Moving a run folder** (out of a synced folder, say): stop the run, move the "
           "folder, and run the same command with `--dir <new place>`; it continues there.",
           "- **What is sent back,** well under 1 MB:",
           "  - the level's numbers and the versions used;",
           "  - the mesh's fingerprint and check;",
           "  - cores, wall time, solver time and peak memory;",
           "  - the machine: OS, CPU model and count, memory (for Docker the engine's CPUs "
           "and memory; on a cluster the Slurm node and task counts).  `--no-machine` "
           "leaves it out;",
           "  - the last 200 lines of the solver log.",
           "",
           "  No host name, user name or paths; no fields, no mesh.", "",
           "The general guide to running validation cases is "
           "[validation/README.md](README.md).", ""]
    for case, c in cards().items():
        if not _open_levels(case, c):
            continue
        out += [f"## {c['title']} (`{case}`)", "", c["summary"], "",
                f"- **OpenFOAM:** {c['openfoam']['version']} (image "
                f"`{c['openfoam']['image']}`)",
                f"- **hexmesh:** the tag `{c['hexmesh']['tag']}` "
                f"({c['hexmesh']['note']}); mesh fingerprint format "
                f"{c['hexmesh']['fingerprint']}",
                f"- **gmsh:** {c['gmsh']['version']} ({c['gmsh']['note']})", ""]
        for name, lv in _open_levels(case, c).items():
            out += [f"### Level `{name}`: {lv['title']}", "", lv["what"], "",
                    f"```bash\npython3 -m validation run {case} --level {name} "
                    f"--contribute --name \"Your Name\"\n```", "",
                    *requirements_table(lv), ""]
        out += ["**Pass/fail limits** (fixed before any run; a result is reported "
                "whether it passes or not):", ""]
        out += [f"- {g['quantity']}: {g['limit']}" for g in gates(case)]
        out += ["", f"**Sent back:** {c['returns']}", ""]
    text = "\n".join(out)
    raw = _raw_placeholders(text)
    if raw:
        raise ValueError(f"VOLUNTEERS.md would show raw {raw}: GitHub strips them as HTML; "
                         f"quote them in a code span in the card (task 0137)")
    return text


def _open_section(tag: str) -> list[str]:
    """The open levels across every case, cheapest first, as a table, with
    the line for those who started from an older tag."""
    rows = sorted(((case, name, lv) for case, c in cards().items()
                   for name, lv in _open_levels(case, c).items()),
                  key=lambda x: (x[2]["requirements"]["wall_time"]["value"], x[0]))
    out = ["## The open levels", "",
           f"Cheapest first; `~` marks an estimate.  All of them run from the tag "
           f"`{tag}`.  Each level's section below has its card in full.", "",
           *_tag_pending(tag),
           "| case | level | settles | cores | wall time | memory | disk | cells |",
           "|---|---|---|--:|--:|--:|--:|--:|"]
    for case, name, lv in rows:
        if not lv.get("settles"):
            raise ValueError(f"{case}/volunteer.json: the open level {name} needs `settles`: "
                             "the question it answers, in a few words (task 0247)")
        r = lv["requirements"]
        out.append(f"| `{case}` | `{name}` | {lv['settles']} | {_short(r['cores'])} | "
                   f"{_short(r['wall_time'])} | {_short(r['peak_memory'])} | "
                   f"{_short(r['peak_disk'])} | {_short(r['cells'])} |")
    old = ", ".join(f"`{t}`" for t in OLD_TAGS)
    out += ["", f"Started from an older tag ({old})?  Its own instructions still work, "
            "and `check` accepts its contributions.", ""]
    return out


def _try_section(tag: str) -> list[str]:
    """VOLUNTEERS.md's step-by-step walkthrough: setup, the try-out level,
    then a real level, for Linux and macOS and for Windows (task 0176;
    the front door only, task 0206)."""
    tries = _try_levels()
    if not tries:
        return []
    case, name, lv = tries[0]
    ref = lv["reproduce"]
    clone = f"git clone --branch {tag} https://github.com/sigveka/hexmesh"
    return [
        "## Step by step", "",
        "**You need** Python 3.11 or later, git, and OpenFOAM in one of the ways under "
        "*Before you start*.  On a desktop, "
        "[Docker](https://docs.docker.com/get-started/get-docker/) running is the "
        "simplest (Docker Desktop or Rancher Desktop on Windows and macOS).", "",
        "**On Windows** (PowerShell), write `python` where a command says `python3`.  "
        "Step 1 gives its own Windows lines, as activating differs.", "",
        "### 1. Get the code (once)", "",
        "In a folder of your choice.  **Keep run folders outside OneDrive, Dropbox or "
        "iCloud:** syncing slows a run, uploads gigabytes and can lock files (`doctor` "
        "warns).  On Windows, a folder such as `C:\\hexmesh-runs` will do.", "",
        *_tag_pending(tag),
        *_both([clone, "cd hexmesh", "python3 -m venv .venv", "source .venv/bin/activate",
                "pip install -e . jsonschema"],
               [clone, "cd hexmesh", "python -m venv .venv", r".venv\Scripts\Activate.ps1",
                "pip install -e . jsonschema"]),
        "`jsonschema` is for `check`, which reads the result file.", "",
        "If Windows refuses to run `Activate.ps1`, run `Set-ExecutionPolicy -Scope "
        "CurrentUser RemoteSigned` once, then the line again.  Next time, only `cd` into "
        "`hexmesh` and activate (the fourth line).", "",
        "### 2. Check your setup", "",
        *_one(["python3 -m validation doctor"]),
        "It lists Python, NumPy, gmsh, OpenFOAM and Docker, each `ok` or with the fix, "
        "and says which OpenFOAM `run` will use.  Fix what it flags, then run it again.",
        "",
        "### 3. Try the workflow", "",
        *_one([f"python3 -m validation run {case}"]),
        f"Start here.  The try-out runs every stage of a volunteer run on a small case: "
        f"{lv['what']}  It validates nothing; it shows that your setup works.  It takes "
        "under a minute once OpenFOAM is downloaded (the first time with Docker, the "
        "image pull, about 1.5 GB).  It prints its stages, `[1/4] prepare` to "
        "`[4/4] check`, and ends with:", "",
        "```text", f"## {case} {name}: accepted", "",
        f"- mesh matches: topology …, coordinates within {TOL_TEXT} of the size "
        "(fingerprint format 2)",
        f"- {ref['quantity']} … vs the card's reference …: … (tolerance {ref['rel_tol']:g})",
        "- a try-out: no pass/fail limits, nothing is stored", "",
        "A try-out: nothing to send.", "```", "",
        "**Accepted** means four things:", "",
        "- the run's record (kept in its run folder, which `run` then deletes) has the "
        "right form;",
        f"- the mesh is ours: its fingerprint matches the one `check` makes (the same "
        f"elements and groups, and nodes within {TOL_TEXT} of the mesh's size, on any "
        f"platform);",
        "- the numbers agree with each other;",
        f"- {ref['quantity']} agrees with our reference within {ref['rel_tol']:g} of "
        f"itself.", "",
        "Nothing is left to send: a file to send takes `--contribute`, on a "
        "level open to volunteers (step 5).", "",
        "### 4. Choose a level", "",
        *_one(["python3 -m validation list --open"]),
        "The table above, with each level's command.  `python3 -m validation show "
        "<case>` prints a case's sheet: what each level does, what it needs, and how it "
        "is checked.", "",
        "### 5. Run it", "",
        *_one(['python3 -m validation run <case> --level <level> --contribute '
               '--name "Your Name"']),
        "The same stages as the try-out, for as long as the card says.  `--name` puts "
        "your credit in the file; `--machine \"cluster, node type\"` adds a label for the "
        "machine, if you like.  If it stops, run the same line again.  "
        "It ends with the verdict and the file's name, `<case>-<level>.contrib.json`.", "",
        "### 6. Send the file", "",
        "Check it once more, as we will:", "",
        *_one(["python3 -m validation check <case>-<level>.contrib.json"]),
        f"Then send it with the [Volunteer run result]({SEND_FORM}) form: drag the file "
        "into it and paste what `check` printed.  Or open a pull request that adds it.", "",
        "**What happens next:** a maintainer runs `check` on the file, then the case's "
        "evaluate stage on its numbers.  The result goes into the case's `RESULTS.md` "
        "under your name (from `--name`), whether it passes or misses.  The helical "
        "pipe's last level went this way: run with this tool on a Windows laptop, then "
        "merged by `check` ([its results](helical_pipe/RESULTS.md)).", "",
        "### If a step fails", "",
        "Its message names the problem and the next command; `doctor` first.  If that "
        f"isn't it, open a [bug report]({BUG_FORM}) with the command and its whole "
        "output; `run --keep` keeps the run folder, whose `case/log.*` files help.  "
        f"Unsure whether it's a bug?  Ask in [Discussions]({ASK}).", ""]


def _raw_placeholders(md: str) -> list[str]:
    """``<word>`` outside code spans and fences: GitHub hides it as an HTML tag."""
    import re
    md = re.sub(r"```.*?```|<!--.*?-->", "", md, flags=re.S)
    md = re.sub(r"`[^`\n]*`", "", md)
    return sorted(set(re.findall(r"<[a-z][\w -]*>", md)))


def cmd_docs(args) -> int:
    DOC.write_text(render(), encoding="utf-8", newline="\n")
    print(f"wrote {DOC.relative_to(ROOT)}")
    return 0


def _commands() -> str:
    """The module docstring's command block, for ``-h``."""
    block = __doc__.split("::\n\n", 1)[1].split("\n\n", 1)[0]
    return textwrap.dedent(block)


#: the commands the front door renames; prepare, run and collect stay here
#: (a level's job script calls ``run``)
NEW_NAMES = {"list": "list --open", "info": "show <case>", "check": "check <file>",
             "docs": "dev docs"}


def main(argv=None) -> int:
    first = __doc__.strip().split("\n\n")[0]
    ap = argparse.ArgumentParser(
        prog=PROG, formatter_class=argparse.RawDescriptionHelpFormatter,
        description=re.sub(r" \(decision [^)]*\)", "",
                           first.replace("  From the repository root::", "")),
        epilog="From the repository root:\n\n" + textwrap.indent(_commands(), "  ")
               + f"\n\nEach command's own help: {PROG} <command> -h")
    sub = ap.add_subparsers(dest="command", required=True, metavar="<command>")
    sub.add_parser("list", help="cases, what each level costs, and the command to prepare it")
    p = sub.add_parser("info", help="a case's card in full: requirements, sources, gates")
    p.add_argument("case", help="the case, as `list` shows it (e.g. helical_pipe)")
    p.add_argument("level", nargs="?", help="only this level")
    p = sub.add_parser("prepare", help="mesh, case and job script for a level")
    p.add_argument("case", help="the case, as `list` shows it (e.g. helical_pipe)")
    p.add_argument("level", help="the level, as `list` shows it (e.g. re3000_n24)")
    p.add_argument("--dir", type=Path, required=True,
                   help="new directory for the run (mesh, OpenFOAM case, job.sh)")
    p.add_argument("--mesh-only", action="store_true", help="only the mesh; print its hash")
    p.add_argument("--runner", help="native, path, docker:IMAGE or apptainer:IMAGE "
                                    "(default: found; see VOLUNTEERS.md)")
    p.add_argument("--np", type=int, help="MPI processes (default: the card's)")
    p.add_argument("--allow-version", action="store_true",
                   help="run with another OpenFOAM version than the card's (recorded)")
    p = sub.add_parser("run", help="run DIR: solve a prepared level; job.sh calls this "
                                   "(resumable)")
    p.add_argument("dir", type=Path, metavar="DIR",
                   help="the directory `prepare --dir` made; job.sh calls this")
    p.add_argument("extra", nargs="*", help=argparse.SUPPRESS)
    p.add_argument("--np", type=int, help="MPI processes (default: prepare's; SLURM_NTASKS under Slurm)")
    p = sub.add_parser("collect", help="collect DIR: write the .contrib.json after the run")
    p.add_argument("dir", type=Path, metavar="DIR",
                   help="the directory `prepare --dir` made, after the run")
    p.add_argument("extra", nargs="*", help=argparse.SUPPRESS)
    p.add_argument("--name", help="your name, for the credit")
    p.add_argument("--machine", help="a label for the machine in the credit, e.g. "
                   "'cluster X, 2x EPYC 7763'")
    p.add_argument("--no-machine", action="store_true",
                   help="leave out the machine record (OS, CPU model and count, memory, the "
                        "Docker engine's CPUs and memory, the Slurm allocation)")
    p.add_argument("--out", type=Path, help="directory for the file (default: here)")
    p.add_argument("--delete", action="store_true", help="delete the run directory after")
    p = sub.add_parser("check", help="check FILE: a .contrib.json, as the maintainers will; "
                                     "anyone can run it before sending the file")
    p.add_argument("file", type=Path, metavar="FILE", help="the .contrib.json that collect wrote")
    p.add_argument("--merge", action="store_true", help="store an accepted level")
    p.add_argument("--results", type=Path, help="results.json to compare and merge into "
                                                "(default: the case's)")
    p.add_argument("--accept-mesh-from", metavar="PLATFORM",
                   help="a format-1 file whose mesh hash differs: accept it as meshed on "
                        "PLATFORM, after meshing the level there and getting its hash "
                        "(task 0207); needs --by and --why, and is recorded")
    p.add_argument("--by", help="who accepts it (with --accept-mesh-from)")
    p.add_argument("--why", help="what was checked (with --accept-mesh-from)")
    sub.add_parser("docs", help="regenerate validation/VOLUNTEERS.md")
    args = ap.parse_args(argv)
    if args.command in NEW_NAMES:                  # the front door's names (decision 0061)
        door = ("py" if os.name == "nt" else "python3") + " -m validation"   # as cli.PROG
        print(f"note: the validation command is now `{door}`; this is "
              f"`{door} {NEW_NAMES[args.command]}`.  This name keeps working "
              "through 1.x.", file=sys.stderr)
    from hexmesh.study.definition import StudyError
    try:
        return {"list": cmd_list, "info": cmd_info, "prepare": cmd_prepare, "run": cmd_run,
                "collect": cmd_collect, "check": cmd_check, "docs": cmd_docs}[args.command](args)
    except (VolunteerError, StudyError) as e:     # a person's mistake: one line, no traceback
        hint = getattr(e, "hint", None)
        print(f"{ap.prog} {args.command}: error: {e}" + (f"; {hint}" if hint else ""),
              file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
