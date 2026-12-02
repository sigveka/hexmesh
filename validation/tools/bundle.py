"""A case's bundle for another solver (decision 0060 point 4, task 0200).

``python3 -m validation bundle <case> [--level L]`` writes, for one level:

- ``mesh/``: the level's mesh as our runs read it (``mesh.msh``, MSH
  2.2), and in each other format gmsh writes here with the group names
  (MSH 4.1, ``.unv``, ``.su2``, ``.cgns`` when the gmsh build has CGNS),
  and ``mesh.json`` (cells, groups, quality), which ``evaluate`` reads;
- ``problem.json``: the problem in physical terms;
- ``reference.csv``: the reference, when the case gives one as a table;
- ``samples/``: an example of each samples file, from our own run of the
  level, when the case keeps one (``example_samples/<level>/``);
- ``README.md``: what to run, the boundary conditions in OpenFOAM,
  code_saturne, SU2 and Fluent terms, the samples to write and how
  ``compare`` judges them.

The mesh comes from the case's own mesh stage, so it is the mesh our
levels ran on; the other formats are gmsh's writers on that file.
"""
from __future__ import annotations

import csv
import io
import json
import shutil
from pathlib import Path

PROG = "python3 -m validation"

#: the formats written, (file, gmsh's MshFileVersion or None, what it is)
FORMATS = (
    ("mesh.msh", 2.2, "gmsh MSH 2.2 ASCII, the file our runs read (OpenFOAM's gmshToFoam)"),
    ("mesh41.msh", 4.1, "gmsh MSH 4.1"),
    ("mesh.unv", None, "I-DEAS universal: code_saturne reads its groups by name"),
    ("mesh.su2", None, "SU2's native format, the groups as markers"),
    ("mesh.cgns", None, "CGNS, the groups as families (only from a gmsh built with CGNS)"),
)

#: each boundary condition of ``problem.json`` in four codes' terms.  The
#: OpenFOAM column is what our runs use; code_saturne's and SU2's are what
#: their export checks (validation/exports) set for Poiseuille, unless
#: marked untried; Fluent's are from ANSYS's documentation only (decision
#: 0056), never run here.
TERMS = {
    ("velocity", "uniform"): {
        "openfoam": "`U` fixedValue; `p` zeroGradient",
        "code_saturne": "`CS_INLET`, the velocity imposed face by face",
        "su2": "`MARKER_INLET`, `INC_INLET_TYPE= VELOCITY_INLET`",
        "fluent": "velocity-inlet"},
    ("velocity", "developed"): {
        "openfoam": "`U` (and `k`, `ω`) fixedValue, face by face, from a developed-pipe "
                    "(precursor) run",
        "code_saturne": "`CS_INLET` with a face-by-face profile (untried)",
        "su2": "`MARKER_INLET` with `SPECIFIED_INLET_PROFILE= YES` (untried)",
        "fluent": "velocity-inlet with a profile file"},
    ("pressure", None): {
        "openfoam": "`p` fixedValue; `U` zeroGradient (inletOutlet where it may flow back)",
        "code_saturne": "`CS_OUTLET`",
        "su2": "`MARKER_OUTLET`, `INC_OUTLET_TYPE= PRESSURE_OUTLET`",
        "fluent": "pressure-outlet"},
    ("no-slip", None): {
        "openfoam": "`U` noSlip; `p` zeroGradient",
        "code_saturne": "`CS_SMOOTHWALL`",
        "su2": "`MARKER_HEATFLUX= (group, 0.0)`: a no-slip, adiabatic wall",
        "fluent": "wall, stationary, no slip"},
}
CODES = (("openfoam", "OpenFOAM"), ("code_saturne", "code_saturne"), ("su2", "SU2"),
         ("fluent", "Fluent (from its documentation)"))


def terms(bc: dict) -> dict:
    """*bc*'s row of :data:`TERMS`; KeyError for a condition with none."""
    key = (bc["type"], bc.get("profile")) if bc["type"] == "velocity" else (bc["type"], None)
    return TERMS[key]


def _condition(bc: dict) -> str:
    """A boundary condition of ``problem.json`` in words."""
    t = bc["type"]
    if t == "velocity":
        how = bc.get("profile", "uniform")
        val = bc.get("value", bc.get("with"))
        return f"velocity, {how}" + (f": {json.dumps(val)}" if val is not None else "")
    if t == "pressure":
        return f"pressure {bc.get('value', 0)}"
    return t


def write_meshes(msh: Path, out: Path) -> list[tuple[str, str]]:
    """*msh* (MSH 2.2) in each of :data:`FORMATS` into *out*: the files
    written, with what each is; a format this gmsh can't write is left out
    and said."""
    import gmsh
    out.mkdir(parents=True, exist_ok=True)
    done = []
    was = gmsh.isInitialized()
    if not was:
        gmsh.initialize(["-noenv"], readConfigFiles=False)
    try:
        gmsh.option.setNumber("General.Terminal", 0)
        gmsh.open(str(msh))
        for name, version, what in FORMATS:
            if name == "mesh.msh":                  # ours as it is: the file our runs read
                shutil.copyfile(msh, out / name)
                done.append((name, what))
                continue
            if version is not None:
                gmsh.option.setNumber("Mesh.MshFileVersion", version)
                gmsh.option.setNumber("Mesh.Binary", 0)
            try:
                gmsh.write(str(out / name))
            except Exception as e:                       # noqa: BLE001 (gmsh raises Exception)
                (out / name).unlink(missing_ok=True)
                done.append((name, f"not written: {str(e).splitlines()[-1][:120]}"))
                continue
            done.append((name, what))
    finally:
        gmsh.clear()
        if not was:
            gmsh.finalize()
    return done


def _table(rows: list[list[str]]) -> str:
    """A Markdown table; a ``|`` in a cell is escaped."""
    def row(cells):
        return "| " + " | ".join(str(c).replace("|", "\\|") for c in cells) + " |"
    head, *body = rows
    return "\n".join([row(head), "|" + "---|" * len(head)] + [row(r) for r in body])


def _flow(flow: dict) -> list[str]:
    """The README's paragraph on the intended flow and what the gates use
    (decision 0063)."""
    re_ = (f"Your run's Re must be within {flow['reynolds_limit']:.0%} of the stated one on "
           "the gated levels: the reference depends on it." if flow.get("reynolds_limit")
           else "Re is reported, not gated: the gated quantities don't depend on it.")
    return ["## What the gates judge", "",
            f"The intended flow is {flow['rate']:.6g} m³/s: bulk velocity "
            f"{flow['bulk_velocity']:g} m/s, Re {flow['reynolds']:g}.  The boundary "
            "conditions below are how our runs impose it.", "",
            "The gates compare your values with the reference at the flow your run "
            "realised, measured from your samples, on the case's specified geometry.  "
            "The same words on an inlet carry different flows in different codes: in a "
            "vertex-based code the inlet's rim nodes belong to the no-slip wall, so a "
            "uniform inlet velocity carries less than in a cell-centred one.  Judging at "
            "the realised flow tests whether your run solved the problem it carried; the "
            "realised flow and its error against the intended one are reported for every "
            f"level.  {re_}", ""]


def readme(case: str, level: str, meta: dict, problem: dict, meshes: list, mesh: dict,
           drv, has_reference: bool, has_example: bool) -> str:
    """The bundle's README.md."""
    reads = drv.FILES["evaluate"][0]
    sets = [Path(r).stem for r in reads if r.startswith("samples/")]
    p = [f"# {meta.get('title', case)}: level {level}, for your solver", ""]
    if meta.get("headline"):
        p += [f"Our verdict: {meta['headline']}.", ""]
    p += ["This bundle holds what you need to run the case in another solver and have",
          "it judged as ours is: the mesh our level ran on, the problem in physical",
          "terms (`problem.json`), the reference, and the samples to write.", "",
          "## What to run", "",
          "1. Read the mesh (`mesh/`, below), and set up the problem as `problem.json`",
          "   states it: the fluid, each group's boundary condition (table below), the",
          "   initial state and the stop rule.",
          "2. Solve it, then write the samples (`samples/`, below), one file per set.",
          "3. From a clone of hexmesh, with the samples in a directory:", "",
          "   ```bash",
          f"   {PROG} compare {case} <your samples directory> --level {level}",
          "   ```", "",
          "   It evaluates your samples with our code, compares the values with our",
          "   stored level, and gives the gates' verdict with your level in place of",
          "   ours.", "",
          *([drv.COMPARE_NOTE, ""] if hasattr(drv, "COMPARE_NOTE") else []),
          *([f"This level is `problem.json`'s variant `{problem['variant']}`: "
             f"{problem['variants'][problem['variant']].get('note', '')}.  The conditions, "
             "initial state and time below are the variant's.", ""]
            if problem.get("variant") else []),
          *(_flow(problem["flow"]) if problem.get("flow") else []),
          "## The mesh", "",
          f"{mesh.get('cells', '?')} hexahedra.  Its groups, by name in every file (gmsh "
          "physical groups; OpenFOAM patches and cell zones, code_saturne groups, SU2 "
          "markers, CGNS families): " + ", ".join(f"`{g}`" for g in mesh.get("groups", []))
          + ".", ""]
    p += [_table([["file", "what it is"]] + [[f"`mesh/{n}`", w] for n, w in meshes]), "",
          f"Units: {problem.get('units', 'SI')}.", "",
          "## Boundary conditions", "",
          "Each group's condition, and what it is in four codes.  OpenFOAM's is what our",
          "runs use; code_saturne's and SU2's are what their export checks set for",
          "Poiseuille, unless marked untried; Fluent's are from its documentation only.", ""]
    rows = [["group", "condition"] + [label for _, label in CODES]]
    for g, bc in problem["boundaries"].items():
        try:
            t = terms(bc)
        except KeyError:
            t = {k: "" for k, _ in CODES}
        rows.append([f"`{g}`", _condition(bc)] + [t[k] for k, _ in CODES])
    p += [_table(rows), ""]
    notes = [(g, bc["note"]) for g, bc in problem["boundaries"].items() if bc.get("note")]
    if notes:
        p += [f"- `{g}`: {n}" for g, n in notes] + [""]
    fluid = problem.get("fluid", {})
    if fluid:
        p += ["The fluid: " + ", ".join(f"{k.replace('_', ' ')} {v}" for k, v in fluid.items())
              + ".", ""]
    turb = problem.get("turbulence")
    p += [("Turbulence: " + "; ".join(f"{k} {v}" for k, v in turb.items()) + ".") if turb
          else "Laminar flow: no turbulence model.", ""]
    init = problem.get("initial")
    if init:
        p += ["The initial state: " + "; ".join(f"{k} {json.dumps(v, ensure_ascii=False)}"
                                                 for k, v in init.items()) + ".", ""]
    t = problem.get("time", {})
    if t:
        p += [f"Time: {t.get('kind', '')}.  Averaging: {t.get('averaging', 'none')}.", ""]
        if t.get("stop"):
            p += [f"Our stop rule: `{json.dumps(t['stop'], ensure_ascii=False)}`.", ""]
    p += ["## The samples", "",
          "Each file starts with the line `# hexmesh.validation.samples 1`, then a CSV",
          "header row with the columns named below, then one row per sample point (or",
          "face, or cell, as *where* says)." + (
              "  `samples/` has an example of each, from our run of this level." if has_example
              else ""), ""]
    rows = [["file", "columns", "where"]]
    for s in sets:
        spec = problem["samples"].get(s, {})
        rows.append([f"`{s}.csv`", ", ".join(f"`{c}`" for c in spec.get("columns", [])),
                     spec.get("at", spec.get("kind", ""))])
    p += [_table(rows), ""]
    q = problem.get("quantities", {})
    if q:
        p += ["`compare` computes from them:", "",
              _table([["quantity", "unit", "how"]] + [
                  [f"`{k}`", v.get("unit", ""), v.get("formula", "")] for k, v in q.items()]),
              ""]
    if has_reference:
        p += ["## The reference", "", "`reference.csv`; `problem.json`'s `references` says "
              "where it comes from.", ""]
    gates = meta.get("gates") or []
    if gates:
        p += ["## The gates", "", "Fixed before any of our runs:", "",
              _table([["quantity", "limit"]] + [[g.get("quantity", ""), g.get("limit", "")]
                                                for g in gates]), ""]
    return "\n".join(p)


def make(drv, case_dir: Path, level: str, out: Path, mesh_dir: Path) -> dict:
    """The bundle of *level* into *out*, from the mesh stage's files in
    *mesh_dir*.  Returns what was written."""
    out = Path(out)
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    meshes = write_meshes(mesh_dir / drv.MSH, out / "mesh")
    variant = drv.LEVEL_ARGS[level].get("variant")
    shutil.copyfile(mesh_dir / "mesh.json", out / "mesh" / "mesh.json")
    meshes.append(("mesh.json", "cells, groups and quality; `compare` reads it"))
    shutil.copyfile(case_dir / "problem.json", out / "problem.json")
    problem = json.loads((case_dir / "problem.json").read_text(encoding="utf-8"))
    if variant:                          # the level's variant: its conditions, start, time
        v = problem["variants"][variant]
        problem = {**problem, "boundaries": {**problem["boundaries"], **v["boundaries"]},
                   **{k: v[k] for k in ("initial", "time") if k in v}, "variant": variant}
    meta = json.loads((case_dir / "case.json").read_text(encoding="utf-8")) \
        if (case_dir / "case.json").exists() else {}
    has_reference = hasattr(drv, "reference")
    if has_reference:
        columns, rows = drv.reference(drv.LEVEL_ARGS[level])
        buf = io.StringIO()
        w = csv.writer(buf, lineterminator="\n")
        w.writerow(columns)
        w.writerows(rows)
        (out / "reference.csv").write_text(buf.getvalue(), encoding="utf-8", newline="\n")
    example = case_dir / "example_samples" / level
    has_example = example.is_dir()
    if has_example:
        shutil.copytree(example, out / "samples")
    mesh = json.loads((mesh_dir / "mesh.json").read_text(encoding="utf-8"))
    (out / "README.md").write_text(
        readme(drv.CASE, level, meta, problem, meshes, mesh, drv, has_reference, has_example),
        encoding="utf-8", newline="\n")
    return {"dir": str(out), "meshes": meshes, "reference": has_reference,
            "example": has_example}
