# 0265 — The check before a push builds the site when a push can break it

- **Status:** ready
- **Decision:** [0081](../decisions/0081-developer-agent-setup.md)
- **Depends on:** 0257 (on `next` with it), 0264 (both change the push
  steps; do this one after).

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  Task 0257 added five `.claude/skills/*/SKILL.md`.  Every check
before the push passed, and the docs run on `next` failed: Essens lint
read the five as one document id, `SKILL` (docs run 51411113559).  Only
a real build sees that; the links step (`k`) reads each page alone.
The coding session's local build took about a minute (Essens 0.1.9,
452 pages).  That cost is fine on the few pushes that can break the
site, and too much on every push.

**Where.**  `tools/local_check.py` (a new step, `--before-push`),
`docs/site.py` (only if a function to build into a given folder needs
exposing), `tests/project/` (the local check's tests), CONTRIBUTING if
it lists the steps, the pre-push skill if it names them, `CHANGELOG.md`.

**Do.**
1. **When:** the step builds the site if the pushed files (step `f`'s
   list) include `docs/site.py`, `essens.yaml`, anything under
   `docs/site/`, or a Markdown path added or renamed since the merge
   base (a new path can collide with a document id, or break a link to
   it).  An edit to an existing page doesn't trigger it: step `k`
   covers its links.  Read the added and renamed paths from `git diff
   --name-status`, as `branch_files` reads the names; with
   `--files-from`, which gives names only, treat every `.md` in it as
   possibly new and say so in the step's line.
2. **How:** `python3 docs/site.py --out <the check's temporary folder>`,
   so the build leaves nothing in the tree; delete the output with the
   folder (disk is short here).  No `--require-mmdc` or
   `--require-pygments`: those are CI's.
3. **Without Essens:** the step passes with "not run: Essens isn't
   installed (CI builds the site)".  With an Essens older than
   `ESSENS_VERSION`, the same, naming both versions.  A missing Essens
   must never fail the check: a contributor without it can still push.
4. **On failure:** the step fails with the build's first error line
   and the log's path, as step `f` does.
5. **Tests:** which pushes trigger it (`site.py`, a new `.md`, a
   renamed `.md`, an edited `.md`: not), Essens missing, Essens too
   old.  Stub the build; the tests mustn't need Essens.

**Accept.**
- `--before-push` on a branch that adds two `docs/x/SKILL.md` with the
  same name next to an existing one fails at the new step with
  Essens's duplicate-id error (try it on a scratch branch or worktree,
  then delete it), and passes once one is renamed.
- On a branch that only edits existing pages, the step's line says
  "not needed" and the check takes no longer than before.
- The time of one triggered build on this machine, in *Outcome*.

**Out of scope.**  Building the site in the pre-push hook for every
push; diagrams and code colours in the local build (CI keeps those).

## Agent notes

## Questions for design

## Outcome
