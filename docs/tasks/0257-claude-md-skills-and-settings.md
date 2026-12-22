# 0257 — CLAUDE.md for every developer, the machine's rules local, five skills, a read-only allow-list, and how to contribute with an agent

- **Status:** ready (before 1.0, after 0256)
- **Decision:** [0081](../decisions/0081-developer-agent-setup.md)
- **Depends on:** [0256](0256-dev-setup-and-pre-push-check.md) (the
  scripts the skills run)
- **Blocks:** [0236](0236-releases-0-9-and-1-0.md) part B

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  A developer's Claude Code session gets only `CLAUDE.md`,
which mixes the project's rules with the maintainer's machine and push
rights; eight hard-won rules live only in the maintainer's private
agent memory; and the repeated procedures are prose each session
re-derives (decision 0081, *Context*).  The user settled the shape on
2026-12-22: Claude Code only, the machine's rules local, five skills
including push and promote, a read-only allow-list, before 1.0 and part
of how to contribute.

**Where.**  `CLAUDE.md`, `CLAUDE.local.md` (new, git-ignored),
`.gitignore`, `.claude/skills/*/SKILL.md` (new), `.claude/settings.json`
(new), `CONTRIBUTING.md`, `tools/ci_changes.py`,
`tests/project/` (a test file), `docs/integrations/claude-code.md`
(new), `CHANGELOG.md`.

**Do.**
1. **Check Claude Code's behaviour first** on the installed version:
   that it loads a git-ignored `CLAUDE.local.md` beside `CLAUDE.md`,
   discovers `.claude/skills/<name>/SKILL.md` (and the frontmatter it
   needs), and merges a committed `.claude/settings.json` with
   `settings.local.json`.  Record version, evidence and date in
   `docs/integrations/claude-code.md`.  If any differs from decision
   0081's assumptions, write it under *Questions for design* and stop.
2. **Split CLAUDE.md.**
   - To `CLAUDE.local.md` (add it to `.gitignore`): "Both sessions,
     shared machine" (process killing, `pgrep` before long runs,
     scratch paths, the disk limit) and the one-slow-`gh`-watcher rule.
     The design session and the coding session on this machine both
     read it.
   - Stays: the project overview, *Design ↔ coding workflow*, the
     record rules, the integration notes rule, the `n_outer` notes.
   - **Pushing** shortens to the rule (only the maintainer pushes, to
     `next`, with the user's OK; `main` only moves to a commit CI
     passed; the three tiers by name) and points to the
     `push-and-promote` skill for the steps.  Outside contributors:
     a pull request.
   - Adds, as one short list *Before a push*: `python3 tools/local_check.py
     --before-push` (task 0256), and the rules no check enforces:
     never `git stash` (another session's edits share the tree), stage
     only your own hunks in shared files such as `docs/tasks/README.md`,
     no local paths, cloud-folder names or employer in files (the
     repository is public), `python3`, never `python`.
   - Nothing about this machine stays in the committed file.
3. **Five skills**, each a `SKILL.md` of a few lines that runs a
   script or links a rule, never restating it:
   - `coding-session`: pick the first `ready` task by the index's
     *Order*, set it `in progress` in the task and the index, work it,
     finish with *Outcome*; questions for design → `blocked`;
   - `design-session`: read `blocked` and newly `done` tasks, move
     measurements to RESEARCH, answer questions, decisions then tasks,
     the future-expansion check;
   - `pre-push`: run `--before-push`, then list `git log
     origin/next..HEAD` and say which commits are another session's;
   - `push-and-promote`: says first that it's for the maintainer;
     lists the unpushed commits, asks for the user's OK, `git push
     origin HEAD:next`, watches one run slowly (`gh run watch -i 120`),
     promotes with `tools/promote.py` when the gate is green, reruns
     only a job a runner dropped, and treats a fix as a new push that
     needs a new OK;
   - `integration-note`: add a finding to `docs/integrations/<tool>.md`
     with version, evidence and date.
4. **`.claude/settings.json`**, read-only only (decision 0081 point 4):
   `git status`, `git log`, `git diff`, `git show`, `gh run list`,
   `gh run view`, `ls`, `cat`, `grep`, and version flags.  No test
   runs, no writes, no absolute paths, no secrets.
5. **CONTRIBUTING.md, *How changes are made*:** a short *Working with
   an agent* part: run `tools/dev_setup.py`; Claude Code reads
   `CLAUDE.md` and offers the skills by name; which skill fits which
   job; a maintainer may keep machine rules in a git-ignored
   `CLAUDE.local.md` (say it exists, not what this machine's says).
   Contributions written with other tools: the same rules, run the same
   scripts.
6. **CI:** `tools/ci_changes.py` classifies `CLAUDE.md` and
   `.claude/**` as full (decision 0081, *Consequences*), and its test
   stays complete.
7. **A test** (`tests/project/`): every skill has the frontmatter
   Claude Code needs; every `tools/…` command and every link a skill
   or `CLAUDE.md` names exists; `settings.json`'s allow-list holds
   only the read-only commands of step 4; `CLAUDE.md` holds no
   absolute path.
8. **The maintainer's memory** (design session, after the push): the
   memory entries whose rules are now in the repository become
   pointers or are deleted.  Not the coding session's to do.

**Accept.**
- `docs/integrations/claude-code.md` records step 1's checks.
- A fresh clone (no `CLAUDE.local.md`) gets a `CLAUDE.md` that holds no
  rule about this machine.  On this machine, both sessions see the
  machine's rules through `CLAUDE.local.md`.
- The test of step 7 passes; the fast suite passes.
- CONTRIBUTING.md's agent part is short enough that the docs form test
  passes.

**Out of scope.**  `AGENTS.md` and other agent tools (decision 0081
point 1).  A permissions file allowing writes or test runs.

## Agent notes

## Questions for design

## Outcome
