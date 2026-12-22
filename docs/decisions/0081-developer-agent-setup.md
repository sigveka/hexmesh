# 0081 — Agent setup for hexmesh developers: CLAUDE.md for the project's rules, the machine's rules local, checks as scripts, five skills

- **Status:** accepted (2026-12-22, the user: "1: claude only, 2:
  machine-specific rules stay local, 3: add push and promote skill, 4:
  only read-only, 5: pre-1.0 should be a part of the how to contribute
  description")
- **Date:** 2026-12-22
- **Tasks:** [0256](../tasks/0256-dev-setup-and-pre-push-check.md),
  [0257](../tasks/0257-claude-md-skills-and-settings.md)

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

**Option B without `AGENTS.md`, with D, before 1.0.**  The proposal of
2026-12-22 recommended B with D.  The user settled its five questions:

1. **Claude Code only.**  No `AGENTS.md`: `CLAUDE.md` stays the file of
   the project's rules for a developer's agent.  Another agent's user
   reads CONTRIBUTING.md and runs the same scripts.
2. **The machine's rules stay local.**  Two sessions at once, never
   kill by name pattern, the disk limit, scratch paths and the one
   slow `gh` watcher move out of the committed `CLAUDE.md` to a
   git-ignored `CLAUDE.local.md` in the maintainer's checkout.  The
   committed file keeps only rules that hold for every developer.
3. **Five skills**, under `.claude/skills/`: `coding-session`,
   `design-session`, `pre-push`, `push-and-promote` and
   `integration-note`.  `push-and-promote` is for those who can push
   to `next` (the maintainer) and says so first.  It asks for the
   user's OK before the push, as CLAUDE.md requires.  An outside
   contributor's route is a pull request.
4. **A read-only allow-list.**  The committed `.claude/settings.json`
   allows only commands that change nothing: `git status`, `log`,
   `diff`, `show`; `gh run list`, `view`; `ls`, `cat`, `grep`; the
   version flags.  No test runs, no writes, no paths, no secrets.
5. **Before 1.0, and part of how to contribute.**  CONTRIBUTING.md's
   *How changes are made* says how to set up an agent session: the
   setup script, the skills, what CLAUDE.md is for.  This joins
   decision 0042's work before the tag; task 0236 part B waits for it.

**Checks as code first.**  The checks before a push extend
`tools/local_check.py`, which already has the syntax, lint and type
steps, rather than a second script.  A missing ruff or mypy fails
loudly instead of being skipped silently.  `tools/dev_setup.py` makes
the venv with the `dev` extra's pins and turns on the hooks.  A skill
runs a script or links a rule; it never restates one.

**The private-memory rules** in the table go to the committed
CLAUDE.md, or into a check (lint, the suite, links in records, derived
files), except the `gh` watcher rule, which concerns the maintainer's
account and goes to `CLAUDE.local.md`.

## Consequences

- **DESIGN.md:** none; this is process, not mesh design.
- **CLAUDE.md:** the machine's rules leave it (point 2).  The push
  rules keep their substance (decisions 0052, 0066, 0071), shortened to
  the rule, with the steps in `push-and-promote`.  The record rules and
  the `n_outer` notes stay.  The private-memory rules join it as short
  lines, or as a pointer to the check that enforces them.
- **`CLAUDE.local.md`:** git-ignored, so it has no history and no
  backup in the repository.  Keeping it is the maintainer's (a note
  in CONTRIBUTING's maintainer part says it exists and what it holds,
  without its machine details).
- **CONTRIBUTING.md:** *How changes are made* gets the agent setup
  (point 5).  *Working on the code* names `tools/dev_setup.py` and the
  check before a push.
- **CI:** `tools/ci_changes.py` classifies `CLAUDE.md` and
  `.claude/**`.  They are read by agents, not the site, so the full
  tier unless a decision says otherwise.  A test checks that every
  skill's commands and links exist, so a renamed tool can't leave a
  dead skill, and that `settings.json` holds only read-only commands.
- **Tasks:** [0256](../tasks/0256-dev-setup-and-pre-push-check.md) (the
  scripts), then [0257](../tasks/0257-claude-md-skills-and-settings.md)
  (CLAUDE.md, `CLAUDE.local.md`, the skills, the settings,
  CONTRIBUTING).  Both before 1.0; task 0236 part B depends on 0257.
- **The maintainer's memory:** once 0257 is done, the memory entries
  for rules now in the repository are deleted or become pointers.
- **Harder:** CLAUDE.md and five skills to keep from restating each
  other.  The test and the rule "a skill runs a script or links a
  rule" carry that.  Claude Code's skill format may change; the
  scripts don't depend on it.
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
- **Assumed, checked in task 0257's first step:**
  - Claude Code reads `CLAUDE.md` and a git-ignored `CLAUDE.local.md`
    beside it, discovers `.claude/skills/<name>/SKILL.md`, and merges
    a committed `.claude/settings.json` with the local one.  This is
    from general knowledge of Claude Code, not checked against the
    installed version's docs.  Record it in
    `docs/integrations/claude-code.md` when checked.
  - That the check before a push finishes in reasonable time.  The
    fast suite was slow on 2026-12-15 (io_formats alone over 10
    minutes), so the check may need the suite split per folder (task
    0256 measures it).
