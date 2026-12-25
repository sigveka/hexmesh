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
Study stages (decision 0025, task 0042): preflight and mesh.

**preflight** builds every variant in this process, without GMSH:
``validate()`` (with ``max_cells_variant``), ``cell_count()``, the
topology key, and the total budget.  Failures name the variant, its
parameters and the error (whose text names the fitting).

**mesh** runs one subprocess per variant (one GMSH session each), at most
``jobs`` at once.  The worker rebuilds the variant from its
``network.json`` and writes the mesh and ``result.json``.  A variant whose
mesh and result exist, and whose ``network.json`` is unchanged, is
skipped.  A crash is recorded in the variant's row, not raised.
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
import os
import subprocess
import sys
import time
import traceback
import warnings
from typing import TYPE_CHECKING, Any
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from ..errors import HexmeshWarning, required
from ..types import JSONObject
from .definition import Study, StudyError, StudyTypeError, canonical, variant_hash
from .sampling import variants

if TYPE_CHECKING:
    from ..assembly import Assembly

STATUS = ("checked", "preflight_failed", "meshed", "mesh_failed", "case_ready", "case_failed",
          "done", "run_failed")


# --- topology key ------------------------------------------------------------

def _spec_key(spec) -> list:
    """A spec's connectivity: its port signature without the grading floats
    (``radial_grading``, ``arc_bump``), which move nodes but don't renumber them."""
    from ..assembly.signature import signature
    sig = signature(spec)
    return [sig.n_outer, sig.n_width, sig.n_height,
            [[layer.name, layer.kind, layer.n_radial] for layer in sig.layers]]


def _counts(fitting) -> dict:
    """A fitting's integer-typed fields (``n_layers``, ``n_cuts``, a tee's
    ``n_run`` …), as resolved, and its stack changes' cells and specs."""
    out = {}
    if dataclasses.is_dataclass(fitting):
        for f in dataclasses.fields(fitting):
            # an int or int | None field, by its annotation as written
            kind = {w.strip() for w in str(f.type).split("|")} - {"None"}
            if kind == {"int"}:
                out[f.name] = getattr(fitting, f.name)
    for i, spec in getattr(fitting, "stack_changes", None) or ():
        out.setdefault("stack_changes", []).append([int(i), _spec_key(spec)])
    return out


def topology_key(asm: Assembly, length: int = 12) -> str:
    """Hash over every interface's connectivity and every fitting's type,
    ports and counts, in creation order.  Variants with equal keys are
    node-aligned: the same node tags and hex connectivity (decision 0025,
    item 4)."""
    data = {
        "interfaces": [_spec_key(i.spec) for i in asm.interfaces],
        "fittings": [[type(e.fitting).__name__, e.kind, [p.index for p in e.ports],
                      _counts(e.fitting)] for e in asm.edges],
    }
    text = json.dumps(canonical(data), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(text.encode()).hexdigest()[:length]


# --- preflight ---------------------------------------------------------------

def preflight(study: Study) -> list[JSONObject]:
    """One row per variant: ``hash``, ``params``, ``status`` ("checked" or
    "preflight_failed"), ``cells``, ``topology``, ``warnings``, ``error``,
    ``preflight_time``, and ``network`` (the variant's ``to_dict``)."""
    from ..assembly import AssemblyError
    params_list = variants(study)
    names = set().union(*(p.keys() for p in params_list))
    study.check_placeholders(names)
    build = study.builder()
    rows: list[dict[str, Any]] = []
    seen: dict[str, int] = {}
    for params in params_list:
        h = variant_hash(params)
        if h in seen:
            raise StudyError(f"variants {seen[h]} and {len(rows)} have the same "
                             f"parameters {params}", code="variants_duplicate", value=params)
        seen[h] = len(rows)
        row: dict[str, Any] = {"hash": h, "params": params, "status": "checked", "cells": None,
               "topology": None, "warnings": [], "error": None, "network": None}
        t0 = time.perf_counter()
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", UserWarning)    # recorded below
                asm = build(dict(params))
                asm.validate(max_cells=study.budget.get("max_cells_variant"))
            row["cells"] = asm.cell_count()
            row["topology"] = topology_key(asm)
            row["warnings"] = list(getattr(asm, "warnings", []))
            row["network"] = asm.to_dict()
        except (AssemblyError, StudyError, ValueError, TypeError, KeyError,
                NotImplementedError) as e:
            row["status"] = "preflight_failed"
            row["error"] = f"{type(e).__name__}: {e}"
        row["preflight_time"] = time.perf_counter() - t0
        rows.append(row)
    total = study.budget.get("max_cells_total")
    cells = sum(r["cells"] or 0 for r in rows)
    if total is not None and cells > total:
        raise StudyError(f"the study has {cells} cells, over max_cells_total {total}",
                         code="cell_budget_exceeded", where={"field": "budget.max_cells_total"},
                         value=cells, limit=total)
    # from raw: Study's fields and members are promised for 1.0, layout isn't
    if study.raw.get("layout") == "fixed":
        check_layout(rows)
    return rows


def topology_groups(rows: list[JSONObject]) -> int:
    """How many topology keys the checked variants have."""
    return len({r["topology"] for r in rows if r["topology"] is not None})


def check_layout(rows: list[JSONObject]) -> None:
    """``"layout": "fixed"`` (task 0266): every checked variant has the
    first one's topology key, or a :class:`StudyError` names the first
    that doesn't and the parameters whose values differ between them."""
    checked = [r for r in rows if r["topology"] is not None]
    if not checked:
        return
    first = checked[0]
    other = next((r for r in checked if r["topology"] != first["topology"]), None)
    if other is None:
        return
    a, b = first["params"], other["params"]
    names = sorted(k for k in set(a) | set(b) if canonical(a.get(k)) != canonical(b.get(k)))
    diff = ", ".join(f"{k} {json.dumps(canonical(a.get(k)))} → {json.dumps(canonical(b.get(k)))}"
                     for k in names)
    raise StudyError(
        f'"layout": "fixed", but variant {other["hash"]} has topology key {other["topology"]}, '
        f'not the first variant\'s ({first["hash"]}, {first["topology"]}); nothing meshed.  '
        f"Their parameters differ in: {diff}",
        code="topology_key_mismatch", where={"field": "layout"}, value=names,
        limit=first["topology"],
        hint="a count, n_outer, layout or layer stack changes the mesh layout; geometry "
             "(lengths, radii, angles) doesn't, unless n_layers=None resolves it from a length")


def failure_table(rows: list[JSONObject]) -> str:
    failed = [r for r in rows if r["status"] == "preflight_failed"]
    if not failed:
        return ""
    lines = ["| variant | parameters | error |", "|---|---|---|"]
    lines += [f"| {r['hash']} | {json.dumps(canonical(r['params']), sort_keys=True)} "
              f"| {r['error']} |" for r in failed]
    return "\n".join(lines)


# --- mesh --------------------------------------------------------------------

def variant_dir(study: Study, h: str) -> Path:
    return study.output / "variants" / h


def _network_text(network: dict) -> str:
    return json.dumps(network, indent=1, sort_keys=True)


def up_to_date(study: Study, row: dict) -> bool:
    d = variant_dir(study, row["hash"])
    try:
        result = json.loads((d / "result.json").read_text(encoding="utf-8"))
        same = (d / "network.json").read_text(encoding="utf-8") == _network_text(row["network"])
    except (OSError, json.JSONDecodeError):
        return False
    return same and result.get("status") == "meshed" and (d / study.mesh_name).exists()


def mesh(study: Study, rows: list[JSONObject], *, jobs: int | None = None) -> list[str]:
    """Mesh every "checked" row that isn't up to date; fills each row's
    mesh fields from its ``result.json``.  Returns the hashes meshed."""
    jobs = jobs or study.jobs
    todo = [r for r in rows if r["status"] == "checked" and not up_to_date(study, r)]
    for r in todo:
        d = variant_dir(study, r["hash"])
        d.mkdir(parents=True, exist_ok=True)
        (d / "result.json").unlink(missing_ok=True)
        (d / "network.json").write_text(_network_text(r["network"]), encoding="utf-8", newline="\n")
        (d / "params.json").write_text(json.dumps(canonical(r["params"]), indent=1), encoding="utf-8", newline="\n")

    def run(row):
        d = variant_dir(study, row["hash"])
        cmd = [sys.executable, "-m", "hexmesh.study", "_mesh", str(d), study.format,
               "1" if study.walls_by_fitting else "0"]
        env = dict(os.environ)
        root = str(Path(__file__).resolve().parents[2])
        env["PYTHONPATH"] = root + os.pathsep + env.get("PYTHONPATH", "")
        proc = subprocess.run(cmd, capture_output=True, text=True, env=env)
        if not (d / "result.json").exists():
            (d / "result.json").write_text(json.dumps({
                "status": "mesh_failed",
                "error": f"worker exited {proc.returncode}: "
                         + (proc.stderr.strip().splitlines() or ["(no output)"])[-1]}), encoding="utf-8", newline="\n")

    with ThreadPoolExecutor(max_workers=jobs) as pool:
        list(pool.map(run, todo))
    load_results(study, rows)
    return [r["hash"] for r in todo]


def load_results(study: Study, rows: list[JSONObject]) -> None:
    """Fill each "checked" row from its ``result.json``, if that result is
    for the variant's current ``network.json``."""
    for r in rows:
        if r["status"] != "checked":
            continue
        d = variant_dir(study, r["hash"])
        try:
            if (d / "network.json").read_text(encoding="utf-8") != _network_text(r["network"]):
                continue
            result = json.loads((d / "result.json").read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue                       # not meshed yet
        r.update({k: v for k, v in result.items() if k not in ("status", "traceback")})
        r["status"] = result["status"]


def mesh_worker(d: Path, fmt: str, walls_by_fitting: bool) -> int:
    """Run in the subprocess: mesh the variant in *d*, write result.json."""
    from .. import Assembly, Session
    out: dict[str, Any] = {"status": "mesh_failed"}
    t0 = time.perf_counter()
    try:
        import gmsh
        with Session(f"study-{d.name}"):
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", UserWarning)
                asm = Assembly.load(d / "network.json")
            out["cells"] = asm.cell_count()
            path = d / "mesh.msh"
            if fmt == "openfoam":
                asm.write_openfoam(str(path), walls_by_fitting=walls_by_fitting)
            else:
                asm.write(str(path), walls_by_fitting=walls_by_fitting)
            types, tags, _ = gmsh.model.mesh.getElements(3)
            out["cells_meshed"] = int(sum(len(t) for t in tags))
            out["all_hex"] = all(int(t) == 5 for t in types)
            out["min_sicn"] = asm.check_quality().min_quality
            sj = asm.check_quality("scaled_jacobian", by="fitting")
            worst = min(sj.regions, key=lambda r: r.min_quality)
            out["min_sj"], out["min_sj_fitting"] = worst.min_quality, worst.name
            out["group_roles"] = asm.group_roles()
        out["status"] = "meshed"
    except Exception as e:                                   # recorded, not raised
        out["error"] = f"{type(e).__name__}: {e}"
        out["traceback"] = traceback.format_exc()[-4000:]
    out["mesh_time"] = time.perf_counter() - t0
    (d / "result.json").write_text(json.dumps(out, indent=1), encoding="utf-8", newline="\n")
    return 0 if out["status"] == "meshed" else 1


# --- case and run (task 0043) --------------------------------------------------

def _digest(*parts) -> str:
    h = hashlib.sha256()
    for part in parts:
        h.update(part if isinstance(part, bytes) else str(part).encode())
        h.update(b"\0")
    return h.hexdigest()[:16]


def _tree_digest(root: Path) -> str:
    files = sorted(p for p in root.rglob("*") if p.is_file())
    return _digest(*[x for p in files for x in (p.relative_to(root).as_posix(), p.read_bytes())])


def _case(study: Study) -> dict:
    """The study's ``case`` block: run() refuses the stage without one."""
    return required(study.case, "the study's case block")


def _run(study: Study) -> dict:
    """The study's ``run`` block: run() refuses the stage without one."""
    return required(study.run, "the study's run block")


def case_fingerprint(study: Study, row: dict) -> str:
    return _digest(_network_text(row["network"]), _tree_digest(study.resolve(_case(study)["template"])),
                   json.dumps(canonical(row["params"]), sort_keys=True),
                   bool(_case(study).get("split_regions")))


def run_fingerprint(study: Study, row: dict) -> str:
    return _digest(case_fingerprint(study, row), _run(study)["command"], _run(study).get("post"))


def _read_json(path: Path) -> dict | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def load_case_run(study: Study, rows: list[JSONObject]) -> None:
    """Fill meshed rows from ``case.json`` and ``run.json`` when they are
    for the variant's current mesh, case template and command."""
    for r in rows:
        d = variant_dir(study, r["hash"])
        if study.case and r["status"] == "meshed":
            c = _read_json(d / "case.json")
            if c and c.get("fingerprint") == case_fingerprint(study, r):
                r.update({k: v for k, v in c.items() if k != "fingerprint"})
        if study.run and r["status"] == "case_ready":
            c = _read_json(d / "run.json")
            if c and c.get("fingerprint") == run_fingerprint(study, r):
                r.update({k: v for k, v in c.items() if k != "fingerprint"})


def keep_orientation(row: dict) -> bool:
    """Whether to convert the variant with ``-keepOrientation``: when its
    mesh's worst scaled Jacobian is positive, every hex is right-handed and
    gmshToFoam's orientation test, which flips valid warped hexes, is only
    a risk (task 0108).  Otherwise the mesh has an inverted corner, a
    defect the flag can't fix: convert with the test on, and warn."""
    sj = row.get("min_sj")
    if sj is not None and sj > 0:
        return True
    warnings.warn(HexmeshWarning(
        f"variant {row['hash']}: worst scaled Jacobian {sj} in {row.get('min_sj_fitting')}: "
        "the mesh has an inverted hex corner; converted with gmshToFoam's orientation test on",
        code="mesh_sj_not_positive", where={"fitting": row.get("min_sj_fitting")}, value=sj,
        limit={"min_exclusive": 0}, hint="check the fitting's mesh (Assembly.check_quality)"),
        stacklevel=2)
    return False


def case_stage(study: Study, rows: list[JSONObject], *, jobs: int | None = None) -> list[str]:
    """Make the OpenFOAM case of every meshed variant whose case is missing
    or out of date.  Returns the hashes done (ready or failed)."""
    import shutil
    from .openfoam import convert, substitute_case
    load_case_run(study, rows)
    todo = [r for r in rows if r["status"] == "meshed"]
    template = study.resolve(_case(study)["template"])
    if todo and not template.is_dir():
        raise StudyError(f"case template {template} is not a directory",
                         code="case_template_not_directory", where={"field": "case.template"},
                         value=str(template))

    def make(row):
        d = variant_dir(study, row["hash"])
        case = d / "case"
        (d / "run.json").unlink(missing_ok=True)
        out: dict[str, Any] = {"fingerprint": case_fingerprint(study, row), "case": str(case)}
        try:
            if case.exists():
                shutil.rmtree(case)
            shutil.copytree(template, case)
            out["substituted"] = substitute_case(case, row["params"])
            out["keep_orientation"] = keep_orientation(row)
            out["retyped"] = convert(case, d / study.mesh_name,
                                     split_regions=bool(_case(study).get("split_regions")),
                                     keep_orientation=out["keep_orientation"])
            out["status"] = "case_ready"
        except Exception as e:                               # recorded, not raised
            out["status"], out["error"] = "case_failed", f"{type(e).__name__}: {e}"
        (d / "case.json").write_text(json.dumps(out, indent=1), encoding="utf-8", newline="\n")
        row.update({k: v for k, v in out.items() if k != "fingerprint"})

    with ThreadPoolExecutor(max_workers=jobs or study.jobs) as pool:
        list(pool.map(make, todo))
    return [r["hash"] for r in todo]


def _is_run(cmd: str) -> bool:
    words = cmd.split()
    if not words:
        return False
    exe = Path(words[0]).name
    return "pytest" in cmd or exe.endswith("Foam") or exe in ("mpirun", "mpiexec")


def _other_runs_psutil(psutil) -> list[str]:
    me = psutil.Process()
    mine = {me.pid, *(p.pid for p in me.parents())}
    found = []
    for p in psutil.process_iter(["pid", "ppid", "cmdline"]):
        pid, ppid, words = p.info["pid"], p.info["ppid"], p.info["cmdline"] or []
        if pid in mine or ppid == me.pid:                # this process, its ancestors, its children
            continue
        cmd = " ".join(words).strip()
        if _is_run(cmd):
            found.append(f"{pid}: {cmd[:120]}")
    return found


#: the process table read without psutil (Linux)
PROC = Path("/proc")


def _other_runs_proc() -> list[str]:
    mine = {os.getpid()}
    pid = os.getpid()
    while pid > 1:                                   # ancestors
        try:
            stat = (PROC / str(pid) / "stat").read_text(encoding="utf-8")
        except OSError:
            break
        pid = int(stat.rsplit(")", 1)[1].split()[1])
        mine.add(pid)
    found = []
    for p in PROC.iterdir():
        if not p.name.isdigit() or int(p.name) in mine:
            continue
        try:
            cmd = (p / "cmdline").read_bytes().replace(b"\0", b" ").decode().strip()
            parent = int((p / "stat").read_text(encoding="utf-8").rsplit(")", 1)[1].split()[1])
        except (OSError, ValueError, IndexError):
            continue
        if parent == os.getpid():
            continue                                 # our own children
        if _is_run(cmd):
            found.append(f"{p.name}: {cmd[:120]}")
    return found


_warned_unavailable = False


def other_runs() -> list[str]:
    """Command lines of pytest, OpenFOAM solver or mpirun processes that
    aren't this process, its ancestors or its children (CLAUDE.md:
    another session's runs on a shared machine).

    Uses ``psutil`` when installed (the ``study`` extra), else ``/proc``
    (Linux).  Elsewhere, or if the check fails, it returns nothing and
    warns once that the check is unavailable; it never raises (decision
    0039)."""
    global _warned_unavailable
    try:
        import psutil
    except ImportError:
        psutil = None
    try:
        if psutil is not None:
            return _other_runs_psutil(psutil)
        if (PROC / "self" / "stat").exists():
            return _other_runs_proc()
        reason = "no psutil and no /proc (pip install 'hexmesh[study]')"
    except Exception as e:                           # never raises
        reason = f"{type(e).__name__}: {e}"
    if not _warned_unavailable:
        _warned_unavailable = True
        warnings.warn(HexmeshWarning(f"can't check for other pytest or OpenFOAM runs: {reason}",
                                     code="other_runs_unchecked", hint=reason),
                      stacklevel=2)
    return []


def run_stage(study: Study, rows: list[JSONObject], *, jobs: int | None = None,
              force: bool = False) -> list[str]:
    """Run the command in every ready case whose run is missing or out of
    date, then the post-processing function.  Returns the hashes run."""
    from .openfoam import OPENFOAM_RC
    load_case_run(study, rows)
    todo = [r for r in rows if r["status"] == "case_ready"]
    if not todo:
        return []
    jobs = jobs or study.jobs
    cores = _run(study).get("cores_per_job", 1)
    if jobs * cores > (os.cpu_count() or 1):
        raise StudyError(f"jobs × cores_per_job = {jobs} × {cores} exceeds the "
                         f"{os.cpu_count()} cores of this machine",
                         code="cores_exceeded", where={"field": "run.cores_per_job"},
                         value=jobs * cores, limit={"max": os.cpu_count()})
    if not force:
        busy = other_runs()
        if busy:
            raise StudyError("other pytest or OpenFOAM runs are active (shared machine; "
                             "--force runs anyway):\n" + "\n".join(busy),
                             code="other_runs_active", value=list(busy),
                             hint="--force runs anyway")
    post = study.function(_run(study)["post"], "run.post") if _run(study).get("post") else None
    timeout = _run(study).get("timeout")

    def execute(row, start_from=None):
        d = variant_dir(study, row["hash"])
        case = d / "case"
        log = case / "log.run"
        out: dict[str, Any] = {"fingerprint": run_fingerprint(study, row), "run_log": str(log)}
        if start_from is not None:
            out.update(_warm(study, start_from, row))
        t0 = time.perf_counter()
        try:
            with open(log, "w", encoding="utf-8", newline="\n") as f:
                proc = subprocess.run(
                    ["bash", "-c", f"source {OPENFOAM_RC} >/dev/null 2>&1; {_run(study)['command']}"],
                    cwd=case, stdout=f, stderr=subprocess.STDOUT, timeout=timeout)
            out["run_exit"] = proc.returncode
        except subprocess.TimeoutExpired:
            out["run_exit"] = None
            out["error"] = f"timed out after {timeout} s"
        out["run_time"] = time.perf_counter() - t0
        if out["run_exit"] == 0:
            try:
                result = post(case, dict(row["params"])) if post else {}
                if not isinstance(result, dict):
                    raise StudyTypeError(f"post-processing returned {type(result).__name__}, "
                                         f"not a dict",
                                         code="post_result_not_dict", where={"field": "run.post"})
                out["result"], out["status"] = canonical(result), "done"
            except Exception as e:                           # recorded, not raised
                out["status"], out["error"] = "run_failed", f"post: {type(e).__name__}: {e}"
        else:
            out["status"] = "run_failed"
            out.setdefault("error", f"command exited {out['run_exit']} (see {log})")
        (d / "run.json").write_text(json.dumps(out, indent=1), encoding="utf-8", newline="\n")
        row.update({k: v for k, v in out.items() if k != "fingerprint"})

    if not _run(study).get("warm_start"):
        with ThreadPoolExecutor(max_workers=jobs) as pool:
            list(pool.map(execute, todo))
        return [r["hash"] for r in todo]

    def chain(group):
        """One topology key's variants in the study's order, each from the
        last one done before it (task 0266)."""
        last = None
        for row in group:
            if row in todo:
                execute(row, last)
            if row.get("status") == "done":
                last = row

    groups: dict[str, list] = {}
    for r in rows:
        if r.get("topology") is not None:
            groups.setdefault(r["topology"], []).append(r)
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        list(pool.map(chain, [g for g in groups.values() if any(r in todo for r in g)]))
    return [r["hash"] for r in todo]


def _warm(study: Study, source: JSONObject, target: JSONObject) -> JSONObject:
    """Warm-start *target*'s case from *source*'s, for ``run.json``: the
    source's hash and the fields copied, or the reason it wasn't done (the
    run then starts from the case's own initial fields)."""
    from .openfoam import warm_start as copy_fields
    try:
        fields = copy_fields(variant_dir(study, source["hash"]) / "case",
                             variant_dir(study, target["hash"]) / "case")
        return {"warm_start_from": source["hash"], "warm_start_fields": fields}
    except StudyError as e:                                  # recorded, not raised
        return {"warm_start_from": None, "warm_start_error": str(e)}


def warm_start(study: Study, source: str, target: str) -> list[str]:
    """``hexmesh study warm-start`` (task 0266): copy variant *source*'s
    latest fields into variant *target*'s initial time.  Each is a hash
    from the manifest, or a unique prefix of one.  Refuses when their
    topology keys differ, before reading either case, then as
    ``hexmesh.study.openfoam.warm_start`` refuses.  Returns the fields
    copied.  Not promised for 1.0 (decision 0084)."""
    from .manifest import read_manifest
    from .openfoam import warm_start as copy_fields
    rows = read_manifest(study)["variants"]

    def find(prefix: str, what: str) -> JSONObject:
        hits = [r for r in rows if r["hash"].startswith(prefix)]
        if len(hits) != 1:
            raise StudyError(f"{what} {prefix!r} matches {len(hits)} variants of the manifest",
                             code="option_invalid", where={"field": what}, value=prefix,
                             limit=[r["hash"] for r in rows][:20])
        return hits[0]

    a, b = find(source, "source"), find(target, "target")
    if a["topology"] is None or a["topology"] != b["topology"]:
        raise StudyError(f"warm start: variants {a['hash']} and {b['hash']} have topology keys "
                         f"{a['topology']} and {b['topology']}; their cells don't line up",
                         code="topology_key_mismatch", where={"field": "target"},
                         value=b["topology"], limit=a["topology"])
    return copy_fields(variant_dir(study, a["hash"]) / "case",
                       variant_dir(study, b["hash"]) / "case")
