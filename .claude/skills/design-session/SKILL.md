---
name: design-session
description: Run a hexmesh design session - read blocked and newly done tasks, answer questions, record decisions, then write tasks. Use when asked to work as the design session.
---

The rules are CLAUDE.md's *Design session* paragraph and
[docs/decisions/README.md](../../../docs/decisions/README.md) (process,
template, the future expansions).

1. Read the tasks that are `blocked` or newly `done` in
   [docs/tasks/README.md](../../../docs/tasks/README.md).
2. Move their measurements into [docs/RESEARCH.md](../../../docs/RESEARCH.md);
   answer their *Questions for design*.
3. A settled question becomes a decision record, then tasks.  An
   unsettled one stays `proposed`, with no tasks.
4. Check every new decision against the future expansions listed in
   `docs/decisions/README.md`.
5. DESIGN.md changes only through a decision.
