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
"""The ``hexmesh`` command: the tools for people and agents as one CLI.

    hexmesh                            # the start-here screen
    hexmesh estimate  NETWORK          # the exact cell count, per fitting
    hexmesh preview   NETWORK --out view.png
    hexmesh build     NETWORK --out mesh.msh [--order 2]
    hexmesh check     NETWORK          # (validate: its old name, kept)
    hexmesh describe  NETWORK
    hexmesh advise    NETWORK --inputs inputs.json
    hexmesh apply     NETWORK --table table.json [--out net.json]
    hexmesh doctor                     # is this installation ready?
    hexmesh study     run|status|export study.json
    hexmesh irregular NETWORK          # where the irregular edges are (not promised)
    hexmesh schema | manifest          # for agents: JSON

``hexmesh`` is the console script a ``pip install`` creates;
``python3 -m hexmesh.agent.cli`` is the same command without it.

*NETWORK* is an ``Assembly`` description (``Assembly.save``, ``.json``),
``example`` for the one shipped in the package, or a PCF file (``.pcf``)
with ``--spec SPEC.json``.  *SPEC* is a ``PipeSpec`` description
(``PipeSpec.to_dict``) for every part, or a list of ``{"nominal": metres,
"spec": {...}}``, one per nominal size.  ``--insulation`` adds the PCF
file's insulation where it says, as ``to_assembly(insulation=True)``
does; a description carries its own, so there it is an input error.

Output (decision 0061): Markdown for people (:mod:`.output`), errors on
stderr with their fix.  With ``--json`` or ``HEXMESH_OUTPUT=json``, one
JSON object on stdout, ``{"version", "command", "ok", "result"}`` or
``{…, "ok": false, "error"}``, with sorted keys and ``\\n`` line endings
(decision 0039), so two runs give the same bytes.  ``manifest`` and
``schema`` always print it.  Exit code 0 when ``ok``, 1 for invalid
input, 2 for a failure (an unreachable budget, a mesh that fails).  Only
``build`` needs GMSH; it writes the ``.msh`` with its recipe block
(decision 0038).
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
import traceback
import warnings
from pathlib import Path

from hexmesh import Assembly, HexmeshError, HexmeshWarning, PipeSpec, __version__
from hexmesh.errors import SpecError

from . import output as out
from ._commands import ALIASES, COMMANDS, EXAMPLE, EXIT_FAILURE, EXIT_INVALID, EXIT_OK  # noqa: F401
from ._commands import ADVISE_MINIMAL
from ._commands import HELP
from ._commands import parser as _commands_parser

DOCS = "https://github.com/sigveka/hexmesh"
#: the gmsh versions hexmesh supports (pyproject's gmsh>=4.12,<6; decision 0082)
GMSH_MIN = (4, 12)
GMSH_BELOW = 6
#: pyproject's requires-python
PYTHON_MIN = (3, 11)
#: commands that print JSON for people too: they are for agents
JSON_ONLY = ("manifest", "schema")
#: the start screen's order: a first run's commands first
PEOPLE_ORDER = ("estimate", "preview", "build", "check", "describe", "advise", "apply", "doctor")


class _Failure(Exception):
    """A failure that is not the input's fault: exit code 2."""

    def __init__(self, error: dict):
        super().__init__(error.get("message"))
        self.error = error


def _no_file(path: str | Path, what: str) -> HexmeshError:
    """A file that isn't there, in plain words: where it was looked for
    (task 0248), not Python's ``[Errno 2]``."""
    folder = (Path.cwd() / path).parent
    return HexmeshError(f"{what}: no file `{path}` (looked in `{folder}`)",
                        code="cli_input_unreadable", where={"source": {"file": str(path)}})


def _read_json(path: str | Path, what: str) -> dict:
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        raise _no_file(path, what) from None
    except (OSError, json.JSONDecodeError) as e:
        raise HexmeshError(f"{what} {path}: {e}", code="cli_input_unreadable",
                           where={"source": {"file": str(path)}}) from None


def example_path() -> Path:
    """The example network shipped in the package (``example`` as NETWORK)."""
    return Path(__file__).resolve().parents[1] / "examples" / "networks" / "example.json"


def _network(args) -> Assembly:
    path = example_path() if args.network == EXAMPLE else Path(args.network)
    if not path.exists():
        raise _no_file(args.network, "network")
    if path.suffix.lower() == ".pcf":
        from hexmesh.interchange import read_pcf
        if not args.spec:
            raise HexmeshError(f"{path}: a PCF network needs --spec SPEC.json (a PipeSpec "
                               "description, or one per nominal size)",
                               code="cli_input_unreadable", where={"field": "spec"},
                               hint=f"hexmesh {args.command} {path} --spec SPEC.json")
        return read_pcf(path).to_assembly(_spec(_read_json(args.spec, "spec"), args.spec),
                                          insulation=args.insulation)
    if args.insulation:
        raise HexmeshError(f"{path}: --insulation is for a PCF network; a description "
                           "already says where its insulation is",
                           code="cli_input_unreadable", where={"field": "insulation"},
                           hint="add an insulation shell to the description's PipeSpec, "
                                "or drop --insulation")
    return Assembly.from_dict(_read_json(path, "network"))


def _spec(d, path: str):
    """``--spec``: a ``PipeSpec`` description, or ``[{"nominal", "spec"}, …]``
    as a callable of the nominal bore (metres, to 1e-6 relative)."""
    def read(spec, entry: str) -> PipeSpec:
        try:
            return PipeSpec.from_dict(spec)
        except SpecError as e:           # name the file and the entry (task 0221)
            raise SpecError.wrap(e, f"spec {path}, {entry}: {e}", code="spec_key_invalid",
                                 source={"file": str(path)}, entry=entry) from None

    if isinstance(d, dict):
        return read(d, "the section")
    if not isinstance(d, list):
        raise HexmeshError(f"spec {path}: a PipeSpec description or a list of "
                           f'{{"nominal", "spec"}}', code="cli_input_unreadable",
                           where={"source": {"file": str(path)}})
    sizes = []
    for i, e in enumerate(d):
        if not isinstance(e, dict) or set(e) != {"nominal", "spec"}:
            raise HexmeshError(f"spec {path}, entry {i}: each entry is "
                               f'{{"nominal": metres, "spec": {{…}}}}, '
                               f"got keys {sorted(e) if isinstance(e, dict) else type(e).__name__}",
                               code="cli_input_unreadable",
                               where={"source": {"file": str(path)}, "entry": f"entry {i}"})
        try:
            nominal = float(e["nominal"])
        except (TypeError, ValueError):
            raise HexmeshError(f"spec {path}, entry {i}: nominal {e['nominal']!r} is not a "
                               "number (metres)", code="cli_input_unreadable",
                               where={"source": {"file": str(path)}, "entry": f"entry {i}"},
                               value=e["nominal"]) from None
        sizes.append((nominal, read(e["spec"], f"entry {i} (nominal {nominal:g} m)")))

    def by_bore(bore: float) -> PipeSpec:
        for nominal, spec in sizes:
            if abs(nominal - bore) <= 1e-6 * max(nominal, bore):
                return spec
        raise HexmeshError(f"spec {path} has no entry for nominal size {bore:g} m "
                           f"(it has {', '.join(f'{n:g}' for n, _ in sizes)})",
                           code="cli_spec_size_missing", where={"source": {"file": str(path)}},
                           value=bore, limit=[n for n, _ in sizes],
                           hint=f"add an entry for nominal {bore:g} to {path}")
    return by_bore


def _validate(asm: Assembly) -> dict:
    """``{ok, errors, warnings, complete}``: ``validate()`` stops at its
    first error, so ``complete`` is false when there is one."""
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        try:
            asm.validate()
            errors = []
        except HexmeshError as e:
            errors = [e.to_dict()]
    found = [w.message.to_dict() if isinstance(w.message, HexmeshWarning)
             else {"code": None, "message": str(w.message)} for w in caught]
    return {"ok": not errors, "errors": errors, "warnings": found,
            "notices": [n.to_dict() for n in asm.notices], "complete": not errors}


def _write_blocks(asm: Assembly, path) -> dict:
    """``check --blocks``: every fitting's blocks, before meshing, as VTK
    (task 0272; ``assembly.block_preview``, no gmsh).  ``{path, blocks, worst,
    skipped}``: *worst* the block with the smallest corner scaled
    Jacobian."""
    from hexmesh.assembly import block_preview
    found, skipped = block_preview.blocks(asm)
    block_preview.write_vtk(found, path)
    return {"path": str(path), "blocks": len(found), "worst": block_preview.worst(found),
            "skipped": skipped}


def _run(args) -> tuple[bool, object]:
    from hexmesh import agent
    command = ALIASES.get(args.command, args.command)
    if command == "manifest":
        return True, agent.manifest()
    if command == "schema":
        return True, agent.schema()
    if command == "doctor":
        checks = doctor()
        return all(c["ok"] for c in checks if c["required"]), {
            "ok": all(c["ok"] for c in checks if c["required"]), "checks": checks}
    if command == "check":
        try:
            asm = _network(args)
        except HexmeshError as e:          # the description itself: one error, then stop
            return False, {"ok": False, "errors": [e.to_dict()], "warnings": [],
                           "notices": [], "complete": False}
        result = _validate(asm)
        if getattr(args, "blocks", None):
            result["blocks"] = _write_blocks(asm, args.blocks) if result["ok"] else None
        return result["ok"], result
    asm = _network(args)
    if command == "estimate":
        counts = asm.cell_counts()
        return True, {"cells": sum(counts.values()), "exact": True,
                      "per_fitting": {str(i): n for i, n in sorted(counts.items())}}
    if command == "describe":
        return True, agent.describe(asm)
    if command == "preview":
        if not args.out:
            raise HexmeshError("preview needs --out PATH.png", code="cli_input_unreadable",
                               where={"field": "out"},
                               hint=f"hexmesh preview {_rerun(args)} --out view.png")
        agent.preview(asm, args.out)
        return True, {"path": str(args.out)}
    if command == "advise":
        if not args.inputs:
            raise HexmeshError(f"advise needs --inputs inputs.json, a file such as "
                               f"`{ADVISE_MINIMAL}`; every field: {DOCS}/blob/main/docs/guide/"
                               "cli.md#the-advisors-inputs", code="cli_input_unreadable",
                               where={"field": "inputs"},
                               hint=f"hexmesh advise {_rerun(args)} --inputs inputs.json")
        report = agent.advise(asm, _read_json(args.inputs, "inputs"))
        if report["error"] is not None:
            raise _Failure({**report["error"], "report": report})
        if args.out:
            Path(args.out).write_text(json.dumps(report["table"], indent=1, sort_keys=True)
                                      + "\n", encoding="utf-8", newline="\n")
        return report["ok"], report
    if command == "apply":
        if not args.table:
            raise HexmeshError("apply needs --table table.json", code="cli_input_unreadable",
                               where={"field": "table"},
                               hint=f"hexmesh apply {_rerun(args)} --table table.json")
        result = agent.apply(asm.to_dict(), _read_json(args.table, "table"))
        if args.out:
            Path(args.out).write_text(json.dumps(result, indent=1, sort_keys=True) + "\n",
                                      encoding="utf-8", newline="\n")
        return True, result
    if command == "build":
        if not args.out:
            raise HexmeshError("build needs --out PATH.msh", code="cli_input_unreadable",
                               where={"field": "out"},
                               hint=f"hexmesh build {_rerun(args)} --out mesh.msh")
        from hexmesh import Session
        out.progress(f"meshing {asm.cell_count():,} cells …".replace(",", " "))
        roles = None
        with Session("hexmesh-cli"):
            if args.openfoam:
                asm.write_openfoam(str(args.out), order=args.order)
                out_path = Path(args.out)            # beside it, as write_openfoam names it
                roles = str(out_path.with_name(out_path.stem + ".roles.json"))
            else:
                asm.write(str(args.out), order=args.order)
            if not args.as_json:              # for people only: the envelope stays as it was
                q = asm.check_quality()
                args.quality = {"name": q.quality_name, "worst": q.worst, "bad": q.total_bad,
                                "region": q.worst_region.name if q.worst_region else None,
                                "skewness": asm._checkmesh_skewness}
        return True, {"path": str(args.out), "cells": asm.cell_count(), "order": args.order,
                      "corrections": asm.corrections, "roles": roles}
    raise AssertionError(args.command)                       # pragma: no cover


# --- doctor -----------------------------------------------------------------

def _check(name, ok, detail, fix=None, required=True) -> dict:
    return {"name": name, "ok": bool(ok), "required": required, "detail": detail,
            "fix": None if ok else fix}


def _gmsh_probe() -> tuple[str | None, str | None]:
    """(version, error) of ``import gmsh`` in a child process: importing it
    here would load it into a light command."""
    try:
        p = subprocess.run([sys.executable, "-c", "import gmsh; print(gmsh.__version__)"],
                           capture_output=True, text=True, timeout=120)
    except (OSError, subprocess.TimeoutExpired) as e:
        return None, f"{type(e).__name__}: {e}"
    if p.returncode != 0:
        lines = [l for l in p.stderr.strip().splitlines() if l.strip()]
        return None, lines[-1] if lines else f"exit {p.returncode}"
    return p.stdout.strip(), None


def _version_tuple(text: str) -> tuple[int, ...]:
    parts = []
    for piece in text.split(".")[:3]:
        digits = "".join(ch for ch in piece if ch.isdigit())
        parts.append(int(digits) if digits else 0)
    return tuple(parts)


def _module_found(name: str) -> bool:
    import importlib.util
    try:
        return importlib.util.find_spec(name) is not None
    except (ImportError, ValueError):
        return False


def doctor(gmsh_probe=None) -> list[dict]:
    """Is this installation ready?  Each check: ``{name, ok, required,
    detail, fix}``.  *gmsh_probe* (tests) stands in for :func:`_gmsh_probe`."""
    checks = []
    py = sys.version_info
    floor = ".".join(map(str, PYTHON_MIN))
    checks.append(_check("Python", py[:2] >= PYTHON_MIN, f"{py.major}.{py.minor}.{py.micro}",
                         f"install Python {floor} or newer"))
    checks.append(_check("hexmesh", True, __version__))
    version, error = (gmsh_probe or _gmsh_probe)()
    linux = (" On Linux gmsh also needs libglu1-mesa, libxrender1, libxcursor1, libxft2 "
             "and libxinerama1.") if sys.platform.startswith("linux") else ""
    if version is None:
        checks.append(_check("gmsh", False, f"not importable ({error})",
                             f"`pip install gmsh`.{linux} Only `build` needs gmsh: "
                             "the other commands work without it."))
    else:
        low, top = ".".join(map(str, GMSH_MIN)), GMSH_BELOW - 1
        got = _version_tuple(version)
        checks.append(_check("gmsh", GMSH_MIN <= got[:2] and got[0] < GMSH_BELOW,
                             f"{version} (supported: {low} to {top}.x)",
                             f"`pip install \"gmsh>={low},<{GMSH_BELOW}\"` (hexmesh supports "
                             f"gmsh {low} to {top}.x)"))
    for module, extra, purpose in (("matplotlib", "preview", "`preview` draws with it"),
                                   ("psutil", "study", "`study` checks for other runs with it "
                                                       "off Linux")):
        found = _module_found(module)
        checks.append(_check(module, found, ("found" if found else "not installed")
                             + f": {purpose}", f"`pip install \"hexmesh[{extra}]\"`",
                             required=False))
    foam = shutil.which("gmshToFoam")
    checks.append(_check("OpenFOAM", foam, f"`gmshToFoam` at {foam}" if foam else
                         "`gmshToFoam` not on PATH: needed only to run OpenFOAM on the mesh",
                         "source OpenFOAM's `etc/bashrc`, or convert the .msh where OpenFOAM "
                         "is installed", required=False))
    try:
        with tempfile.NamedTemporaryFile(prefix="hexmesh-doctor-"):
            pass
        checks.append(_check("temp space", True, f"writable ({tempfile.gettempdir()})"))
    except OSError as e:
        checks.append(_check("temp space", False, f"not writable: {e}",
                             "set TMPDIR (TEMP on Windows) to a writable directory"))
    return checks


# --- Markdown for people ----------------------------------------------------

def _start_screen() -> out.Doc:
    doc = out.Doc().h(f"hexmesh {__version__}", 1)
    doc.p("Structured all-hex meshes for pipe networks: describe the pipes, bends and tees, "
          "and hexmesh meshes them in hexahedra only, for CFD (OpenFOAM and others).")
    doc.h("Try it", 2)
    doc.p("hexmesh ships a small network, `example`: a straight pipe, a tee and a bend.")
    doc.table(["step", "command", "does"],
              [[1, out.code("hexmesh estimate example"), "count its cells, exactly"],
               [2, out.code("hexmesh preview example --out view.png"), "draw it"],
               [3, out.code("hexmesh build example --out mesh.msh"), "mesh it"]], align="rll")
    doc.h("Your own network", 2)
    doc.p("Describe it in Python and save it (`asm.save(\"net.json\")`), or bring a PCF "
          "file with `--spec`; then use `net.json` where the steps say `example`.  The "
          f"guide's quick start shows how: {DOCS}/blob/main/docs/guide/first-network.md")
    doc.h("Commands", 2)
    doc.table(["command", "does"],
              [[out.code(c), HELP[c][0]] for c in PEOPLE_ORDER]
              + [[out.code("study"), "Run a parameter study: run, status, export."],
                 [out.code("irregular"), "Mesh it and say where its irregular edges are."]]
              + [[out.code(c), HELP[c][0]] for c in JSON_ONLY])
    doc.p(f"Help on one: `hexmesh <command> --help`.  Agents: `hexmesh manifest`, and pass "
          f"`--json` to any command.  Docs: {DOCS}")
    return doc.next([("hexmesh estimate example", "start here"),
                     ("hexmesh doctor", "check this installation")])


def _fitting_types(asm: Assembly) -> dict[int, str]:
    return {i: e["fitting"]["type"] for i, e in enumerate(asm.to_dict()["edges"])}


def _rerun(args) -> str:
    """The network and the options it needs, for a *Next:* command: a PCF
    file's ``--spec`` and ``--insulation`` (task 0221)."""
    words = [str(args.network)]
    if getattr(args, "spec", None):
        words += ["--spec", str(args.spec)]
    if getattr(args, "insulation", False):
        words.append("--insulation")
    return " ".join(words)


def _fmt_m(x) -> str:
    return f"{x:.4g} m"


def _render(args, result, color) -> out.Doc:
    command = ALIASES.get(args.command, args.command)
    net = args.network if hasattr(args, "network") else None
    run = _rerun(args) if net else None
    doc = out.Doc()
    if command == "estimate":
        types = _fitting_types(_network(args))
        doc.h(f"Cells: {net}", 2)
        rows = [[int(i), types.get(int(i), "?"), n] for i, n in result["per_fitting"].items()]
        rows.append(["", "**total**", result["cells"]])
        doc.table(["fitting", "type", "cells"], rows, align="rlr")
        doc.p("Exact, before meshing.  Doubling every density parameter gives 8× the cells.")
        return doc.next([(f"hexmesh preview {run} --out view.png", "see it"),
                         (f"hexmesh build {run} --out mesh.msh", "mesh it")])
    if command == "check":
        verdict = "passes" if result["ok"] else "fails"
        doc.h(f"Check: {net} {verdict}", 2)
        for title, items in (("Errors", result["errors"]), ("Warnings", result["warnings"])):
            if items:
                doc.h(title, 3)
                doc.bullets(_issue(i) for i in items)
        if result["notices"]:
            doc.h("Notices", 3)
            doc.bullets(n.get("message", "") for n in result["notices"])
        if result.get("blocks"):
            b, w = result["blocks"], result["blocks"]["worst"]
            worst = (f"; the worst is {w['fitting']}'s block {w['block']} ({w['material']}), "
                     f"its smallest corner scaled Jacobian {w['value']:.3f}") if w else ""
            doc.p(f"Blocks: {b['blocks']} written to `{b['path']}`{worst}.  Open it in "
                  "ParaView and colour by `min_sj`.")
        elif "blocks" in result:
            doc.p("Blocks: not written, as the check failed.")
        if not result["complete"]:
            doc.p("Checking stopped at the first error: fix it and check again.")
        elif result["ok"] and not result["warnings"]:
            doc.p("No errors or warnings.")
        if result["ok"]:
            return doc.next([(f"hexmesh estimate {run}", "count its cells"),
                             (f"hexmesh build {run} --out mesh.msh", "mesh it")])
        return doc.next([(f"hexmesh check {run}", "after the fix, check again")])
    if command == "describe":
        t = result["totals"]
        doc.h(f"Network: {net}", 2)
        bb = t["bounding_box"]
        cells = f"{t['cells']:,}".replace(",", " ")
        doc.bullets([f"{t['fittings']} fittings, {t['open_ends']} open ends, {cells} cells",
                     "extent " + " × ".join(f"{hi - lo:.4g}" for lo, hi in zip(bb["min"], bb["max"]))
                     + " m"]
                    + [f"centreline {c['length']:.4g} m of {c['section']}"
                       for c in t["centreline_length"]])
        doc.h("Fittings", 3)
        doc.table(["#", "name", "type", "length (m)", "cells"],
                  [[f["index"], f["label"] or f["name"], f["type"], f["centreline_length"],
                    f["cells"]] for f in result["fittings"]], align="rllrr")
        doc.h("Open ends", 3)
        if result["open_ends"]:
            doc.table(["name", "position (m)", "facing"],
                      [[e["name"], _vec(e["position"]), _vec(e["outward"])]
                       for e in result["open_ends"]])
        else:                           # a closed vessel (decision 0087)
            doc.p("None: the network is closed.")
        if result["junctions"]:
            doc.h("Junctions", 3)
            doc.table(["#", "type", "centre (m)", "angles"],
                      [[j["index"], j["type"], _vec(j["centre"]),
                        ", ".join(f"{a['angle']:g}°" for a in j["angles"])]
                       for j in result["junctions"]], align="rlll")
        if result["warnings"]:
            doc.h("Warnings", 3)
            doc.bullets(_issue(w) for w in result["warnings"])
        return doc.next([(f"hexmesh preview {run} --out view.png", "draw it"),
                         (f"hexmesh estimate {run}", "count its cells")])
    if command == "preview":
        doc.h("Preview written", 2).p(f"`{result['path']}`")
        return doc.next([(f"hexmesh build {run} --out mesh.msh", "mesh it")])
    if command == "advise":
        doc.h(f"Advice: {net} ({result['inputs']['accuracy'] or 'budget'})", 2)
        doc.table(["fitting", "port", "Re", "regime", "first cell (m)", "class"],
                  [[s["name"], s["port"], s["re"], s["regime"], s["first_cell"], s["class"]]
                   for s in result["sections"]], align="lrrlrl")
        d = result["table"]["density"]
        doc.h("Resolution", 3)
        doc.bullets(f"`{k}` = {v:.4g}" if isinstance(v, float) else f"`{k}` = {v}"
                    for k, v in d.items() if v is not None)
        total = (result.get("totals") or {}).get("cells")
        if total is not None:
            doc.p(f"Cells with this resolution: {total:,}.".replace(",", " "))
        if result["notes"]:
            doc.h("Notes", 3).bullets(n if isinstance(n, str) else n.get("message", str(n))
                                      for n in result["notes"])
        if args.out:
            doc.p(f"Wrote the resolution table to `{args.out}`.")
            return doc.next([(f"hexmesh apply {run} --table {args.out} --out net-resolved.json",
                              "write it into the description")])
        return doc.next([(f"hexmesh advise {run} --inputs {args.inputs} --out table.json",
                          "keep the table, for apply")])
    if command == "apply":
        doc.h("Resolution applied", 2)
        if args.out:
            doc.p(f"Wrote `{args.out}`.")
            return doc.next([(f"hexmesh check {args.out}", "check it"),
                             (f"hexmesh estimate {args.out}", "count its cells")])
        doc.code_block(json.dumps(result, indent=1, sort_keys=True), "json")
        return doc.next([(f"hexmesh apply {run} --table {args.table} --out net-resolved.json",
                          "write it to a file")])
    if command == "build":
        doc.h("Mesh written", 2)
        corr = result["corrections"] or {}
        n_corr = sum(len(v) for v in corr.values()) if isinstance(corr, dict) else len(corr)
        doc.bullets([f"file: `{result['path']}`",
                     f"cells: {result['cells']:,} hexahedra".replace(",", " "),
                     f"element order: {result['order']}",
                     f"corrections to gmsh's mesh: {n_corr}" if n_corr else
                     "corrections to gmsh's mesh: none"]
                    + ([f"boundary roles: `{result['roles']}`"] if result.get("roles") else [])
                    + ([_quality_line(args.quality)] if getattr(args, "quality", None) else []))
        q = getattr(args, "quality", None)
        keep = " -keepOrientation" if q and not q["bad"] else ""   # every hex right-handed
        if result.get("roles"):
            steps = [(f"gmshToFoam{keep} {result['path']}",
                      "convert it for OpenFOAM (in the case directory)"),
                     (f"gmsh {result['path']}", "open it")]
        else:
            steps = [(f"gmsh {result['path']}", "open it"),
                     (f"hexmesh build {run} --out {result['path']} --openfoam",
                      "write it for OpenFOAM, with the boundary roles")]
        if net == EXAMPLE:
            steps.append(("hexmesh", "how to mesh your own network"))
        return doc.next(steps)
    if command == "doctor":
        doc.h("hexmesh doctor", 2)
        doc.table(["check", "status", "detail"],
                  [[c["name"], ("ok" if c["ok"] else "FAIL" if c["required"] else "missing"),
                    c["detail"]] for c in result["checks"]])
        fixes = [f"**{c['name']}**: {c['fix']}" for c in result["checks"] if c["fix"]]
        if fixes:
            doc.h("To fix", 3).bullets(fixes)
        if result["ok"]:
            doc.p("Ready." + ("  The missing extras are optional." if fixes else ""))
            return doc.next([("hexmesh estimate example", "start here")])
        return doc.next([("hexmesh doctor", "after the fixes, check again")])
    raise AssertionError(command)                                # pragma: no cover


def _quality_line(q: dict) -> str:
    bad = f", {q['bad']} bad elements" if q["bad"] else ", no bad elements"
    where = f" (worst in {q['region']})" if q["region"] else ""
    s = q.get("skewness")
    skew = ""
    if s:                      # checkMesh's, which fails a mesh past 4 (task 0275)
        kind = "boundary" if s["boundary"] else "interior"
        past = f", {s['faces_past']} faces past 4: checkMesh fails it" if s["faces_past"] else ""
        skew = f"; checkMesh skewness {s['max']:.2f} ({kind} face{past})"
    return f"quality: worst {q['name']} {q['worst']:.3f}{where}{bad}{skew}"


def _vec(v) -> str:
    return "(" + ", ".join(f"{x:.3g}" if abs(x) > 1e-12 else "0" for x in v) + ")"


def _issue(e: dict) -> str:
    text = e.get("message", "")
    if e.get("code"):
        text = f"`{e['code']}`: {text}"
    if e.get("hint"):
        text += f" Fix: {e['hint']}"
    return text


def _error_doc(head: dict, error: dict, debug_text: str | None) -> out.Doc:
    doc = out.Doc().h(f"Error: {error.get('message') or 'failed'}", 2)
    items = []
    if error.get("code"):
        items.append(f"code: `{error['code']}`")
    hint = error.get("hint") or ""
    if hint:
        items.append(f"fix: run `{hint}`" if hint.startswith("hexmesh ") else f"fix: {hint}")
    doc.bullets(items)
    if debug_text:
        doc.code_block(debug_text)
    else:
        doc.p("Add `--debug` for the details.")
    steps = [hint] if hint.startswith("hexmesh ") else []
    if not error.get("code") or error["code"] == "gmsh_unavailable":
        steps.append("hexmesh doctor")         # a missing dependency, most often
    if head["command"]:
        steps.append(f"hexmesh {head['command']} --help")
    return doc.next(steps)


# --- main -------------------------------------------------------------------

def _parser() -> argparse.ArgumentParser:
    ap = _commands_parser(
        "Structured all-hex meshes for pipe networks.\n\n"
        "Start with the example shipped in the package:\n"
        "  hexmesh estimate example\n  hexmesh preview example --out view.png\n"
        "  hexmesh build example --out mesh.msh")
    ap.epilog = (f"Every command prints Markdown for people; --json gives the JSON envelope for "
                 f"agents (or HEXMESH_OUTPUT=json).\nAgents: read `hexmesh manifest` first.  "
                 f"Docs: {DOCS}")
    ap.add_argument("--version", action="version", version=f"hexmesh {__version__}")
    return ap


def _emit(payload: dict) -> None:
    text = json.dumps(payload, indent=1, sort_keys=True, ensure_ascii=False,
                      default=str) + "\n"
    sys.stdout.buffer.write(text.encode("utf-8"))
    sys.stdout.flush()


def _unknown_command(argv: list[str]) -> HexmeshError | None:
    """A first word that names no command: an error with the nearest
    listed one, ``difflib`` on every Python (task 0248)."""
    import difflib
    words = [a for a in argv if not a.startswith("-")]
    if not words or words[0] in COMMANDS or words[0] in EXTRA:
        return None
    listed = [c for c in COMMANDS if c not in ALIASES] + list(EXTRA)
    near = difflib.get_close_matches(words[0], listed, n=1, cutoff=0.6)
    rest = argv[argv.index(words[0]) + 1:]
    return HexmeshError(f"unknown command '{words[0]}'"
                        + (f"; did you mean `{near[0]}`?" if near else ""),
                        code="cli_command_unknown", value=words[0], limit=listed,
                        hint=" ".join(["hexmesh", near[0], *rest]) if near
                        else "hexmesh --help")


#: commands with their own parser, outside the manifest (not promised for 1.0)
EXTRA = ("study", "irregular")


def _irregular(argv: list[str]) -> int:
    """``hexmesh irregular NETWORK [--json]`` (task 0269; not promised for
    1.0): mesh the network in memory and report, per fitting, its
    irregular lines and the worst cell next to each
    (``hexmesh.assembly.irregular``)."""
    ap = argparse.ArgumentParser(
        prog="hexmesh irregular",
        description="Mesh a network in memory and say, per fitting, where its irregular "
                    "edges are (inside not 4 cells round, on the boundary not 2) and the "
                    "worst cell next to each line.  Not promised for 1.0.",
        epilog="example:\n  hexmesh irregular example",
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("network", help="a network description (.json), a PCF file (.pcf, with "
                                    "--spec), or 'example'")
    ap.add_argument("--spec", help="for a .pcf network: a JSON file holding a PipeSpec "
                                   "description")
    ap.add_argument("--insulation", action="store_true",
                    help="for a .pcf network: add the file's insulation")
    ap.add_argument("--json", action="store_true", help="print the JSON envelope")
    args = ap.parse_args(argv)
    args.command = "irregular"
    head = {"version": __version__, "command": "irregular"}
    as_json = out.json_mode(args.json)
    try:
        from hexmesh import Session
        from hexmesh.assembly.irregular import format_markdown, irregular_lines
        with warnings.catch_warnings(), Session("hexmesh-irregular"):
            warnings.simplefilter("ignore")
            asm = _network(args)
            if not as_json:
                out.progress(f"meshing {asm.cell_count():,} cells …".replace(",", " "))
            asm.mesh()
            report = irregular_lines(asm)
    except HexmeshError as e:
        if as_json:
            _emit({**head, "ok": False, "error": e.to_dict()})
        else:
            out.write(_error_doc(head, e.to_dict(), None).render(
                color=out.use_color(sys.stderr)), sys.stderr)
        return EXIT_INVALID
    if as_json:
        _emit({**head, "ok": True, "result": report})
    else:
        net = "example" if args.network == EXAMPLE else args.network
        out.write(f"## Irregular edges: {net}\n\n{format_markdown(report)}")
    return EXIT_OK


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv[:1] == ["study"]:
        from hexmesh.study.cli import main as study_main
        return study_main(argv[1:], prog="hexmesh study")
    if argv[:1] == ["irregular"]:
        return _irregular(argv[1:])
    unknown = _unknown_command(argv)
    if unknown is not None:
        head = {"version": __version__, "command": None}
        if out.json_mode("--json" in argv):
            _emit({**head, "ok": False, "error": unknown.to_dict()})
        else:
            out.write(_error_doc(head, unknown.to_dict(), None)
                      .render(color=out.use_color(sys.stderr)), sys.stderr)
        return EXIT_INVALID
    args = _parser().parse_args(argv)
    as_json = out.json_mode(getattr(args, "json", False) or args.top_json)
    debug = getattr(args, "debug", False) or args.top_debug
    if args.command is None:
        if as_json:
            _emit({"version": __version__, "command": None, "ok": True,
                   "result": {"commands": {c: HELP[c][0] for c in COMMANDS},
                              "example": EXAMPLE, "docs": DOCS}})
        else:
            out.write(_start_screen().render(color=out.use_color()))
        return EXIT_OK
    head = {"version": __version__, "command": args.command}
    as_json = args.as_json = as_json or args.command in JSON_ONLY
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")   # check and advise report them as data
            ok, result = _run(args)
            if not as_json:
                text = _render(args, result, out.use_color()).render(color=out.use_color())
    except (HexmeshError, _Failure, Exception) as e:          # noqa: BLE001
        if isinstance(e, HexmeshError):
            error, code = e.to_dict(), EXIT_INVALID
        elif isinstance(e, _Failure):
            error, code = e.error, EXIT_FAILURE
        else:
            error, code = {"code": None, "message": f"{type(e).__name__}: {e}"}, EXIT_FAILURE
        if as_json:
            _emit({**head, "ok": False, "error": error})
        else:
            out.write(_error_doc(head, error, traceback.format_exc() if debug else None)
                      .render(color=out.use_color(sys.stderr)), sys.stderr)
        return code
    if as_json:
        _emit({**head, "ok": ok, "result": result})
    else:
        out.write(text)
    if ok:
        return EXIT_OK
    return EXIT_INVALID if ALIASES.get(args.command, args.command) == "check" else EXIT_FAILURE


if __name__ == "__main__":
    sys.exit(main())
