# 0256 — A developer's setup in one command, and the check before a push that fails loudly

- **Status:** ready (before 1.0)
- **Decision:** [0081](../decisions/0081-developer-agent-setup.md)
  (checks as code first; D, the setup script)
- **Depends on:** —
- **Blocks:** [0257](0257-claude-md-skills-and-settings.md)

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  Every new session re-learns the same steps, and each was
learnt from a failed CI run (decision 0081, *Context*, the table):
- ruff and mypy aren't on the system Python.  `tools/local_check.py`'s
  steps `l` and `t` then skip *silently*, so the pre-push hook passes
  and CI's lint fails (task 0212, 2026-11-30);
- picked test files instead of the whole fast suite let three CI
  failures through (2026-12-03/04);
- a hand-written `results.json` failed all 7 jobs (2026-12-02): the
  derived files (plots, summary, sheet, the agent manifest) are checked
  byte for byte;
- a broken link in a record passes the record-only gate and fails
  `main`'s deploy (decision 0073, task 0243).

**Where.**  `tools/dev_setup.py` (new), `tools/local_check.py`,
`tools/hooks/pre-push`, `pyproject.toml` (read only: the `dev` pins),
`tests/project/` (a test file for both), `CHANGELOG.md`.

**Do.**
1. **`tools/dev_setup.py`.**  From the repository root, it:
   - makes a venv (default `.venv/`, git-ignored; `--venv PATH` for
     another) and installs `-e ".[dev]"`, so ruff and mypy come at the
     pins;
   - turns on the hooks (`git config core.hooksPath tools/hooks`),
     unless `--no-hooks`;
   - reports what it finds without installing it: gmsh (version, and
     whether its system libraries load), Essens (`essens --version`
     against `site-build.yml`'s `ESSENS_VERSION`), an OpenFOAM runner
     (as `local_check.py` looks for one), `gh` (logged in or not);
   - prints the next steps: activate the venv, `python3 -m pytest -q`,
     and, for a Claude Code session, the skills (after task 0257).
   It writes nothing outside the venv and `.git/config`.  It may be run
   again and only changes what is missing.
2. **Missing tools fail loudly.**  In `local_check.py`, a step `s`,
   `l` or `t` whose tool is missing is a failure that names the fix
   (`python3 tools/dev_setup.py`), not "skipped".  `--allow-missing`
   keeps the old behaviour, for CI images that run the steps another
   way, if any do; check CI before adding it.
3. **The check before a push** gets a mode for it:
   `python3 tools/local_check.py --before-push`, which runs:
   - `s`, `l`, `t` as now;
   - the whole fast suite (`python3 -m pytest -q`), after checking that
     no other pytest is running (`pgrep -af pytest`; report and stop if
     one is, per CLAUDE.md);
   - **links in changed records:** every non-`http` link target in
     the records and user pages the pushed commits change resolves to a
     file (and, for `#anchor`, to a heading, if that's cheap); no
     elided `…` URLs;
   - **derived files:** if any `validation/*/results.json` or
     `case.json` changed, the files made from them are regenerated in
     a temporary copy and compared (`stored.dumps`, plots, summary,
     sheet, `hexmesh/agent/validation.json`), naming the command that
     fixes a stale one;
   - the OpenFOAM steps only when `--if-touched` would have run them.
   The pre-push hook runs `--before-push` with the pushed files.  The
   suite step can be left out (`--no-suite`) when the run is known to be
   a records-only push (`tools/ci_changes.py`'s tier).
4. **Measure** the `--before-push` time on this machine with nothing
   else running.  If the suite makes it much longer than CI's records
   tier justifies, say so under *Agent notes* and propose a split (per
   test folder, by the changed files) rather than dropping the suite.
5. **CONTRIBUTING.md**, *Working on the code*: `tools/dev_setup.py` as
   the first command, and `--before-push` in the list before a pull
   request.  Task 0257 adds the agent part.

**Accept.**
- Tests: `dev_setup.py` in a temporary clone with `--dry-run` (or a
  fake `pip`) installs nothing yet reports each tool; run twice, the
  second run changes nothing.
- Tests: a missing ruff makes step `l` fail with the fix named; a
  record with a broken relative link fails the link step; a changed
  `results.json` written by hand (not `dumps`) fails the derived step.
- The fast suite passes; `ruff` and `mypy` pass.
- *Outcome* gives the measured `--before-push` time.

**Out of scope.**  The skills, CLAUDE.md and `.claude/settings.json`
(task 0257).  Installing gmsh's system libraries, Essens or OpenFOAM.

## Agent notes

## Questions for design

## Outcome
