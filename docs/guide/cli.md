# The `hexmesh` command

The `hexmesh` command: its start screen, each command, Markdown or `--json` output, and the old names that still work.

## The loop

An agent, or a person, chains them: check, count, advise a resolution,
write it in, check again, build.

```mermaid
flowchart LR
  accTitle: The hexmesh command's loop
  accDescr: check a network description, estimate its cells, advise a resolution from inputs.json into table.json, apply the table into net-resolved.json, check that again, then build the mesh.
  check[check net.json] --> estimate[estimate]
  estimate --> advise[advise --inputs inputs.json]
  advise -->|table.json| apply[apply --table]
  apply -->|net-resolved.json| check2[check net-resolved.json]
  check2 -->|errors: fix| apply
  check2 --> build[build --out mesh.msh]
```

## The commands

Installing hexmesh gives you the `hexmesh` command
(`python3 -m hexmesh.agent.cli` in a checkout that isn't installed).
With no arguments it says what it does and what to try first.  A
network is a saved description (`Assembly.save`, `.json`), a PCF file
with `--spec`, or `example`, the small network shipped in the package:

```bash
hexmesh estimate example                 # the exact cell count, per fitting
hexmesh preview example --out view.png   # a drawing (needs matplotlib)
hexmesh check net.json                   # errors and warnings, each with its fix
hexmesh describe net.json                # fittings, open ends, junctions, size
hexmesh advise net.json --inputs inputs.json --out table.json
hexmesh apply net.json --table table.json --out net-resolved.json
hexmesh build net.json --out mesh.msh    # the only command that runs gmsh
hexmesh build net.json --out mesh.msh --openfoam   # MSH 2.2 and mesh.roles.json, for gmshToFoam
hexmesh doctor                           # Python, gmsh, the extras, temp space
hexmesh study run study.json             # a parameter study (studies.md)
```

Each prints Markdown: tables and lists that read in a terminal and
paste into an editor, an issue or an email as they are; `> out.md`
writes a clean file.  Colour appears only on a terminal, and never with
`NO_COLOR` set.  Progress and errors go to stderr.  Each command ends
with a **Next:** block, the commands that follow from its result.  An
error says what went wrong and how to fix it; `--debug` adds the
traceback.  `hexmesh <command> --help` gives a command's arguments and
examples.

For scripts and agents, `--json` (or `HEXMESH_OUTPUT=json` for a whole
session) prints one JSON envelope instead, `{command, ok, result,
version}`; `hexmesh manifest` describes every command's result.
`hexmesh validate` is the old name of `check`, and `hexmesh-study` of
`hexmesh study`; both keep working.  The commands, their results and
exit codes are listed in [API.md](../../API.md#resolution-advice-hexmeshagentadvise-apply-and-the-hexmesh-cli).

The validation cases aren't part of the command: in a checkout, see
`python3 -m validation`.

**A PCF file** needs `--spec` (each nominal size's section) on every
command, and `--insulation` for the file's insulation:
[From an isometric, without code](pcf-without-code.md).  A spec file is
read strictly: a key that isn't known, or a required one missing, is an
error (`spec_key_invalid`) naming the entry, the key and the keys
allowed there.

---

**Next:** [From our validation: what to watch](what-to-watch.md) · [Back to the guide](../GUIDE.md)
