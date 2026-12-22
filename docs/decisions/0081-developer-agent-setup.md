# 0081 — Agent setup for hexmesh developers: shared rules, procedures as scripts and skills

- **Status:** proposed
- **Date:** 2026-12-22
- **Tasks:** none

## Context

hexmesh is developed with AI coding agents ([CONTRIBUTING.md](../../CONTRIBUTING.md),
*How changes are made*), and contributions written with AI tools are
welcome.  The user asked (2026-12-22) whether hexmesh has an agents file
and skills that make it easy to set up a session for a hexmesh developer.
It doesn't.

**What a developer's agent gets today** (checked with `git ls-files`,
2026-12-22):
- `CLAUDE.md` (157 lines), read by Claude Code only.  It holds three
  kinds of rule, mixed together:
  - **project rules:** read DESIGN.md first, the design ↔ coding loop,
    the decision and task records, the integration notes, the
    `n_outer` topology notes;
  - **the maintainer's machine:** two sessions at once, never kill
    processes by name pattern, limited disk space, scratch paths;
  - **the maintainer's push rights:** push to `next`, promote with
    `tools/promote.py`, both with the user's OK.  An outside
    contributor opens a pull request instead.
- `CONTRIBUTING.md` (358 lines) for people: the reading map, the lint
  and type checks, nox, the docs site, validation.
- `tools/hooks/` (opt-in, `git config core.hooksPath tools/hooks`):
  architecture tests before a commit, `tools/local_check.py` before a
  push.
- No `AGENTS.md`, no `.claude/settings.json`, nothing under
  `.claude/skills/` or `.claude/agents/`.
  `.claude/settings.local.json` is git-ignored and holds absolute
  paths.

**Rules only in the maintainer's private agent memory.**  Every one was
learnt from a failed CI run or lost work, and a new developer's session
doesn't have it:

| Rule | Learnt from |
|---|---|
| Run ruff and mypy at the `dev` extra's pins (a scratch venv) before every push; the pre-push hook skips them silently when they aren't installed | task 0212's lint failure after a push (2026-11-30) |
| Run the whole fast suite before a push, not the test files that look related | three failed pushes in a row (2026-12-03/04) |
| After editing a case's `results.json` or `case.json`: `dumps`, plots, summary, sheet, the meta tests | all 7 CI jobs failed on a hand-written `json.dump` (2026-12-02) |
| Check every link target in a new record; the record-only gate misses broken links, and `main`'s deploy then fails | decision 0073 (2026-12-12), task 0243 (2026-12-14) |
| Never `git stash`; stage only your own hunks in shared files such as `docs/tasks/README.md` | the other session's edits swept into a commit (2026-12-14) |
| One slow `gh` watcher at a time | the shared API limit exhausted; the 403s looked like CI failures |
| No local paths, cloud-folder names or employer in files | the repository is public |
| `python3`, never `python` | the system Python |

These belong to the project, not to one person's memory.

**Things a developer does repeatedly**, each a sequence of steps that
sessions re-derive from CLAUDE.md:
1. start a coding session: pick a `ready` task, mark it in progress
   in the task and the index, finish with *Outcome*;
2. start a design session: read `blocked` and newly `done` tasks, move
   measurements to RESEARCH, answer questions;
3. check before a push: lint, types, the fast suite, links in records,
   derived files;
4. push to `next` and promote: list the unpushed commits, ask, push,
   watch one run, `promote.py`, rerun only a job a runner dropped;
5. record a tool finding in `docs/integrations/<tool>.md`.

**Constraints:**
- The repository is public, so shared agent files must hold no
  secrets, local paths or personal details.
- Contributors may use agents other than Claude Code.  The rules
  shouldn't depend on one vendor; the procedures should still run by
  hand.
- CLAUDE.md, DESIGN.md and the records stay the sources of truth: no
  rule written twice in two files that can drift.
- Decision 0019 (agent SDK) and decision 0040 are about *users'*
  agents driving hexmesh (`hexmesh/agent/`, [docs/api/agent.md](../api/agent.md)).
  This decision is about *developers'* agents working on hexmesh, a
  different audience; the two shouldn't be mixed.

## Options

### A. CLAUDE.md only, extended
Move the private-memory rules into CLAUDE.md and leave the rest as it
is.  It's the cheapest option, and nothing new has to be maintained.
But CLAUDE.md grows (it is loaded into every session, so every line
costs context).  Other agents don't read it.  The procedures stay prose
that each session re-derives.  The maintainer-only push rules still
read as if they applied to everyone.

### B. AGENTS.md for the rules, scripts for the checks, thin Claude Code skills for the procedures
- **`AGENTS.md`** (tool-neutral) holds the project rules for any
  agent: read DESIGN.md first, the record workflow, the checks before
  a push, the public-repository rule, `python3`.  It links to
  CONTRIBUTING.md and doesn't copy it.
- **`CLAUDE.md`** imports `AGENTS.md` and keeps what is Claude Code's
  or the maintainer's own: the shared machine, the push and promote
  rights (marked *maintainer*), the `n_outer` notes, or a link to them.
- **Checks as scripts first:** the check before a push (ruff and mypy
  at the pins, the fast suite, links in changed records, derived
  files) becomes one command, for example `tools/pre_push_check.py`,
  and `tools/hooks/pre-push` calls it.  The pins are read from
  `pyproject.toml`, and it says so when a tool is missing instead of
  skipping.  Any person or agent can run it.
- **Skills** under `.claude/skills/`, each a short `SKILL.md` that
  runs the script or points to the rule, never restating it:
  `coding-session`, `design-session`, `pre-push`, `push-and-promote`
  (maintainer), `integration-note`.
- **`.claude/settings.json`** (shared): an allow-list of read-only
  commands (`git status`, `git log`, `gh run view`, the fast suite,
  `python3 -m hexmesh …`), no paths, no secrets.

It costs more files to keep in step, and Claude Code's skill and
settings formats may change.  But a new session gets the hard-won rules
on its first turn, other agents get the same project rules, and the
procedures become runnable.

### C. B without skills
`AGENTS.md`, the scripts and the shared settings, with the procedures
as short numbered sections in `AGENTS.md`.  It's less to maintain and
nothing is vendor-specific.  But procedures are prose again, and a
session has to find and follow them; a skill is offered by name when
it fits.

### D. A setup script
`tools/dev_setup.py` makes the venv with the dev pins, turns on the
hooks, and checks gmsh, Essens and OpenFOAM.  This is not an
alternative to A–C but goes with any of them.  It replaces the
"install the dev pins in a scratch venv" step that every session
re-learns.

## Decision

**Recommended: B with D**, in this order:
1. the scripts (`tools/pre_push_check.py`, `tools/dev_setup.py`), so
   each rule is code before it is text;
2. `AGENTS.md` and a shorter CLAUDE.md that imports it, with the
   maintainer's rules marked as such;
3. the skills, each a few lines over a script or a rule;
4. the shared `.claude/settings.json`.

**To settle first (the user):**
1. **AGENTS.md or not.**  Is serving agents other than Claude Code
   worth a second file?  Without it, B becomes "CLAUDE.md, scripts,
   skills".
2. **The maintainer's machine in the repository.**  Should the
   shared-machine and disk-space rules stay in the committed
   CLAUDE.md (as now), or move to a git-ignored `CLAUDE.local.md`?
   They don't apply to an outside contributor.
3. **Which skills.**  Are the five above right?  Is
   `push-and-promote` wanted as a skill, given that it needs the
   user's OK at every step?
4. **The shared allow-list.**  Is committing a permissions file
   acceptable, and how far may it go?  Read-only only, or the fast
   suite too?
5. **When.**  It isn't a 1.0 criterion (decision 0042), so before the
   1.0 posts (task 0241) or after the tag?

## Consequences

- **DESIGN.md:** none; this is process, not mesh design.
- **CLAUDE.md:** shorter.  Its project rules move to `AGENTS.md`,
  which it imports.  Decision 0066's push rules, and this file's rules
  on records, keep their substance and only move.
- **CONTRIBUTING.md:** a short *Working with an AI agent* section
  pointing to `AGENTS.md`, `tools/dev_setup.py` and the skills.
- **CI:** `tools/ci_changes.py` must classify `AGENTS.md` and
  `.claude/**` (docs tier for AGENTS.md, full for scripts).  A test
  checks that every skill's script and every link exists, so a
  renamed tool doesn't leave a dead skill.
- **The maintainer's memory:** the rules in the table are then in the
  repository, and the memory entries become pointers or are deleted.
- **Harder:** three places (AGENTS.md, CLAUDE.md, skills) to keep from
  restating each other.  The test above and the rule "a skill runs a
  script or links a rule, never restates it" carry that.
- **Future expansions:** none affected.  0018, 0021, 0030 and 0035 are
  mesh and study design.  0019/0040 (agents for users) stays separate:
  `hexmesh/agent/` serves users' agents, and these files serve
  developers'.  Nothing here is imported by the package or shipped in
  the wheel.

## Verified vs. assumed

- **Verified (2026-12-22):** the file inventory (`git ls-files`, the
  `.gitignore` line for `settings.local.json`); CLAUDE.md's and
  CONTRIBUTING.md's sections and lengths; `tools/hooks/` and
  `tools/local_check.py` as described; the table's rules and their
  causes, from the maintainer's agent memory, which cites the commits
  and dates.
- **Assumed, to check before tasks:**
  - Claude Code reads `CLAUDE.md`, follows an `@AGENTS.md` import,
    discovers `.claude/skills/<name>/SKILL.md`, merges a committed
    `.claude/settings.json` with the local one, and reads a
    git-ignored `CLAUDE.local.md`.  This is from general knowledge of
    Claude Code, not checked against the installed version's docs.
    Record it in `docs/integrations/claude-code.md` when checked.
  - That other agent tools read `AGENTS.md` at the repository root.
    It's a convention several tools follow; which ones hexmesh's
    contributors use is unknown.
  - That a single pre-push script finishes in reasonable time.  The
    fast suite was slow on 2026-12-15 (io_formats alone over 10
    minutes), so the script may need the suite split per folder.
