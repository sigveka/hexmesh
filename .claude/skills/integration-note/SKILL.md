---
name: integration-note
description: Record version-specific tool behaviour (gmsh/OCC, OpenFOAM, Essens, Claude Code, ...) in docs/integrations/<tool>.md, with version, evidence and date. Use as soon as such behaviour is found.
---

The rule is CLAUDE.md's integration-notes paragraph; the format is
[docs/integrations/README.md](../../../docs/integrations/README.md).

1. Open `docs/integrations/<tool>.md` (a new tool: copy an existing
   file's shape).
2. Add the finding where it belongs (*Versions*, *Known quirks*, or a
   dated section), with the tool's version, a minimal reproduction or
   code reference (a run id, a script, a docstring) and the date.
3. Mark it *verified* when the evidence shows it, else *assumed*; an
   unchecked assumption goes under *Open questions*, linked to the task
   or decision that will settle it.
