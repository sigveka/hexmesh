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
"""The ``hexmesh`` command's table: its subcommands, their purpose,
arguments, examples and results, and the exit codes.  A leaf: ``cli``
runs the commands and ``_manifest`` reports them, both from here.
"""

from __future__ import annotations

import argparse
from typing import Any

EXIT_OK, EXIT_INVALID, EXIT_FAILURE = 0, 1, 2
#: In the help's order: a first run's commands first, the agents' JSON last.
COMMANDS = ("estimate", "preview", "build", "check", "validate", "describe", "advise", "apply",
            "doctor", "manifest", "schema")
#: old name → the command it runs (kept through 1.x; decision 0061)
ALIASES = {"validate": "check"}
#: Each command's ``result`` (the manifest's ``commands``).
RESULTS = {
    "manifest": "the manifest: commands, workflow, support, limits, errors, advise, "
                "validation, conventions",
    "schema": "the JSON Schema (draft 2020-12) of an Assembly description",
    "check": "{ok, errors, warnings, notices, complete}; complete is false when checking "
             "stopped at its first error; notices are facts, not faults (elements hexmesh "
             "writes, decision 0046)",
    "validate": "the same as check (its old name, kept)",
    "estimate": "{cells, exact, per_fitting}: the exact cell count, per fitting index",
    "describe": "describe(): fittings, ports, materials, bounds, cells",
    "preview": "{path}: the PNG written (--out)",
    "advise": "the advisor's report: {ok, table, error, notes, …}; the table goes to apply",
    "apply": "the description with the resolution table written in",
    "build": "{path, cells, order, corrections, roles}: the .msh written, with its recipe "
             "block; corrections, per fitting, what hexmesh changed in gmsh's mesh (decision "
             "0046); roles, with --openfoam, the boundary-role file written beside it "
             "(null without)",
    "doctor": "{ok, checks}: each check {name, ok, required, detail, fix}; ok when every "
              "required check passes",
}
NEEDS_GMSH = ("build",)
#: options that run but aren't promised for 1.x: the manifest marks them
#: ``"promised": false``, and ``docs/api-1.0.json`` leaves them out
UNPROMISED = {"check": ("--blocks",), "validate": ("--blocks",)}
#: The example network shipped with hexmesh: ``example`` as NETWORK.
EXAMPLE = "example"

#: command → (its purpose, examples).  No task or decision numbers here:
#: this is the help people read (decision 0061).
HELP = {
    "manifest": ("Everything an agent needs to drive hexmesh, as JSON: read it first.",
                 ["hexmesh manifest"]),
    "schema": ("The JSON Schema of a network description.", ["hexmesh schema"]),
    "check": ("Check a network description: errors, each with its code and fix, then warnings.",
              ["hexmesh check example", "hexmesh check net.json"]),
    "validate": ("Check a network description (the old name of check).",
                 ["hexmesh validate net.json"]),
    "estimate": ("Count the cells exactly, per fitting, before meshing.",
                 ["hexmesh estimate example"]),
    "describe": ("What a network is: its fittings, open ends, junctions and size.",
                 ["hexmesh describe example"]),
    "preview": ("Draw a network's centrelines and sections to a PNG.",
                ["hexmesh preview example --out view.png"]),
    "advise": ("Choose the mesh resolution for a flow: an accuracy class or a cell budget.",
               ["hexmesh advise net.json --inputs inputs.json",
                "hexmesh advise net.json --inputs inputs.json --out table.json"]),
    "apply": ("Write an advised resolution into the description.",
              ["hexmesh apply net.json --table table.json --out net-resolved.json"]),
    "build": ("Mesh a network to a .msh file (needs gmsh).",
              ["hexmesh build example --out mesh.msh",
               "hexmesh build net.json --out mesh.msh --order 2",
               "hexmesh build net.json --out mesh.msh --openfoam"]),
    "doctor": ("Check this installation: Python, gmsh, the optional extras, temp space.",
               ["hexmesh doctor"]),
}
NETWORK_HELP = ("a network description (.json), a PCF file (.pcf, with --spec), "
                "or 'example' for the one shipped with hexmesh")
#: the smallest inputs file ``advise`` takes (docs/guide/cli.md, task 0248)
ADVISE_MINIMAL = '{"fluid": "water", "flow": {"velocity": 0.005}}'



def _common(prefix: str = "") -> argparse.ArgumentParser:
    """The options every command takes (decision 0061 rule 6).  Before the
    command they get their own names (*prefix*): a subcommand's defaults
    would overwrite them."""
    p = argparse.ArgumentParser(add_help=False)
    p.add_argument("--json", action="store_true", dest=f"{prefix}json",
                   help="print the JSON envelope for agents and scripts "
                        "(also HEXMESH_OUTPUT=json)")
    p.add_argument("--debug", action="store_true", dest=f"{prefix}debug",
                   help="show the traceback of an error")
    return p


def parser(description: str = "") -> argparse.ArgumentParser:
    """The ``hexmesh`` argument parser: one subcommand per :data:`COMMANDS`,
    and ``study`` (the parameter-study tool, its own arguments)."""
    ap = argparse.ArgumentParser(prog="hexmesh", description=description,
                                 formatter_class=argparse.RawDescriptionHelpFormatter,
                                 parents=[_common("top_")])
    sub = ap.add_subparsers(dest="command", metavar="COMMAND", title="commands")
    for name in COMMANDS:
        purpose, examples = HELP[name]
        # an old name runs, but isn't listed: no help= leaves it out (task 0248)
        listed: dict[str, Any] = {} if name in ALIASES else {"help": purpose}
        p = sub.add_parser(name, description=purpose, parents=[_common()],
                           formatter_class=argparse.RawDescriptionHelpFormatter,
                           epilog="examples:\n" + "\n".join(f"  {e}" for e in examples)
                           + ("\n\nFor the validation cases, see `python3 -m validation` in a "
                              "checkout." if name in ("check", "validate") else "")
                           + (f"\n\ninputs.json, the smallest: {ADVISE_MINIMAL}\nEvery field: "
                              "docs/guide/cli.md, The advisor's inputs."
                              if name == "advise" else ""), **listed)
        if name in ("manifest", "schema", "doctor"):
            continue
        p.add_argument("network", help=NETWORK_HELP)
        p.add_argument("--spec", help="for a .pcf network: a JSON file holding a PipeSpec "
                                      'description, or a list of {"nominal", "spec"}, '
                                      "one per nominal size")
        p.add_argument("--insulation", action="store_true",
                       help="for a .pcf network: add the file's insulation where it says "
                            "(to_assembly(insulation=True))")
        if name in ("check", "validate"):
            p.add_argument("--blocks", metavar="OUT.vtk",
                           help="also write every fitting's blocks, before meshing, as a VTK "
                                "file for ParaView: one cell per block, coloured by its worst "
                                "corner (a preview: not promised for 1.x)")
        if name == "advise":
            p.add_argument("--inputs", help="a JSON file: fluid and flow, and optionally "
                                            "accuracy, budget, wall and length_unit")
        if name == "apply":
            p.add_argument("--table", help="a resolution table from advise (JSON)")
        if name in ("preview", "build", "apply", "advise"):
            p.add_argument("--out", help={
                "preview": "the PNG to write", "build": "the .msh to write",
                "apply": "the description to write (without it, it is printed)",
                "advise": "write the resolution table here, for apply --table"}[name])
        if name == "build":
            p.add_argument("--order", type=int, default=1, choices=(1, 2),
                           help="element order: 1 (linear, the default) or 2")
            p.add_argument("--openfoam", action="store_true",
                           help="write for OpenFOAM's gmshToFoam: MSH 2.2, linear, and "
                                "the boundary roles beside it (NAME.roles.json)")
    st = sub.add_parser("study", help="Run a parameter study: run, status, export "
                                      "(hexmesh study --help).", add_help=False)
    st.add_argument("rest", nargs=argparse.REMAINDER)
    return ap
