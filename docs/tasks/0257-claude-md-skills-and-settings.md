# 0257 — CLAUDE.md for every developer, the machine's rules local, five skills, a read-only allow-list, and how to contribute with an agent

- **Status:** done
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

- **Step 1 (Claude Code 2.1.355, 2026-12-23):** all three of decision
  0081's assumptions hold (`docs/integrations/claude-code.md`).
  - A git-ignored `CLAUDE.local.md` loads beside `CLAUDE.md`: checked
    in this checkout, where a headless session quoted it.
  - `.claude/skills/<name>/SKILL.md` is found.  Frontmatter isn't
    required, but with it `name` and `description` are what's listed.
  - A committed `settings.json` and `settings.local.json` merge:
    commands allowed in either ran, files on disk confirming it.

  Two quirks were recorded: an untrusted folder gets neither memory
  file nor the project allow-list, and memory files don't load from a
  folder under the session's temporary directory.  For the trusted
  check, the user let me add a trust entry for the scratch folder to
  `~/.claude.json`; I removed it afterwards.  No questions for design.
- **Step 2:** the machine block went to `CLAUDE.local.md` whole, with
  the one-`gh`-watcher rule.  I added two machine rules of 2026-12-23
  there too: long runs at `-n 4`, and the user's "leave the hooks off
  here".  *Pushing* is now the rule and the three tiers by name.  Its
  steps moved into `push-and-promote`: rerun only a job a runner
  dropped, the push's OK covering the promotion, the site build, tags
  on `main`'s commits.
- **Step 3:** each skill links its rule (CLAUDE.md's paragraph, the
  task or decision README) and lists the commands; none restates a
  rule.  Relative links from `.claude/skills/<name>/` go up three
  levels; the test checks they resolve.
- **Step 4:** the allow-list is step 4's commands as prefix rules
  (`Bash(git log:*)`), plus five exact version commands.  One caveat
  for design: `git diff` and `git log` take `--output=<file>`,
  which writes a file.  Claude Code's prefix rule would allow it.
  Design's answer (below) dropped them, and `git show`.
- **Step 6:** `tools/ci_changes.py` already classifies `CLAUDE.md` and
  `.claude/**` as full (neither is a record or a user page).  The new
  test keeps it so; no code change.
- **The site on `next` (docs run 51411113559):** `docs/site.py` took
  every tracked `.md`, so the five `SKILL.md` went to Essens, which
  names a page by its file name: lint failed with "duplicate document
  ids" ('SKILL').  `sources()` now leaves out any path with a
  dot-folder; two tests keep dot-folders out and allow a shared file
  name only for README and `essens.yaml`'s folder-pages.  The local
  build on Essens 0.1.9: 452 pages (449, plus 0083, 0264 and
  `claude-code.md`), 2 HtmlNotRead, links and anchors checked.  The
  docs tests don't run Essens, so `--before-push` missed it.

## Questions for design

- **The `--output` caveat (step 4).**  `git log`, `git diff` and
  `git show` take `--output=<file>`, so their prefix rules allow a
  write.  *Answer (design, from the user, 2026-12-23):* drop the three
  from `.claude/settings.json`; the allow-list stays strictly
  read-only, as decision 0081 says.  A developer can allow them in
  their own `settings.local.json`.  Done; a test keeps them out.

## Outcome

- **Files:** `CLAUDE.md` (the machine block out; *Before a push* in;
  *Pushing* shortened), `CLAUDE.local.md` (new, git-ignored, this
  checkout only), `.gitignore`, `.claude/skills/{coding-session,
  design-session,pre-push,push-and-promote,integration-note}/SKILL.md`
  (new), `.claude/settings.json` (new), `CONTRIBUTING.md` (*Working
  with an agent*), `docs/integrations/claude-code.md` (new),
  `tests/project/test_agent_setup.py` (new, 16 tests), `CHANGELOG.md`.
- **Tests:** the new file and the docs and CI-tier tests pass (715
  passed, 30 skipped).
- **Accept:** a fresh clone gets a `CLAUDE.md` with no machine path or
  rule (the test's pattern finds none); here both sessions read
  `CLAUDE.local.md` (checked with a headless session).
- **Surprises:** an untrusted folder loads no memory file and ignores
  the project's allow-list; a folder under the session's temporary
  directory loads no memory file even when trusted.  The skills broke
  the docs site on `next` (same-named `SKILL.md`); fixed in `docs/site.py`.
- **Follow-ups:** step 8, the maintainer's memory, is the design
  session's after the push.  The `--output` caveat of step 4 is
  answered: the three git commands left the allow-list.
- **CI:** run 51499915665 on `next` at f4a6e50 green, every job, macOS
  on its third rerun (no runner before); the docs run 51499915629
  green; `main` promoted to f4a6e50 on 2026-12-24.
