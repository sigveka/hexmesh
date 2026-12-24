# 0256 — A developer's setup in one command, and the check before a push that fails loudly

- **Status:** done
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

- **Step 2 was mostly done already.**  Steps s, l and t have failed,
  not skipped, on a missing ruff or mypy since tasks 0194 and 0209
  (checked 2026-12-23: all three FAIL on the system Python).  What
  remained: the fix text said `pip install -e ".[dev]"`, and a
  Python without ruff couldn't use a venv's.  Now the fix names
  `python3 tools/dev_setup.py`, and ruff and mypy are looked up in this
  Python, then in `.venv` (`local_check.VENV`), then on `PATH`.  So the
  pre-push hook, run by the system `python3`, finds the venv's tools
  without an activated venv.  CI doesn't run `local_check.py`, so no
  `--allow-missing`.
- **Step 3, links:** the checker moved from `test_readme.py` into
  `tools/md_links.py`, which the test and step k share.  It also flags
  elided targets (`…`, URLs too), and inline code that wraps to the next
  line no longer counts as a link.  Before that change, a scan of all
  361 records found 8 false hits, all inside wrapped code.  After it
  found none, so every record's links resolve today.
- **Step 3, derived files:** step v doesn't regenerate in a temporary
  copy.  It runs the suite's own regenerate-and-compare tests: the
  graphs, every sheet, the scorecard and tables, the charts, and the
  agent's validation summary.  On a failure it names the fixing
  command.  It also checks each changed `results.json` against
  `stored.dumps` directly.  The tests already regenerate in memory, so
  a second copy would only repeat them.
- **Step 3, the suite:** a record-only push (`ci_changes.classify` on
  the pushed names, all as modified) runs `ci_changes.RECORD_TESTS`, as
  CI's record tier does; everything else ran the whole fast suite
  until the tier split (*Questions for design*).
  `--no-suite` leaves it out.  Another pytest on the machine fails the
  step and names it (`pgrep -af pytest`, without this process and its
  parent).
- **The hook** runs `--before-push --files-from -` with the pushed
  files; `--if-touched` stays for anyone calling it.  By hand,
  `--before-push` takes what `HEAD` changes since its merge base with
  `origin/next`.
- **`dev_setup.py` in a temporary clone (real pip, 2026-12-23):** the
  first run made the venv, installed `-e ".[dev]"` (gmsh 5.0.0 from
  pip) and set `core.hooksPath`: 41 s, 536 MB.  The second run printed
  "nothing to change".  The system `python3`'s `local_check.py --steps
  slt` then passed with the clone's `.venv` tools.  The shared checkout
  here still has no `core.hooksPath`, which is the user's choice.
- **Step 4, first try:** a `--before-push` run at the default `-n auto`
  (8 workers) was stopped by the session's low-memory guard during the
  suite.  Steps s, l, t, k and v had passed, each under a second.  The
  user chose a rerun at `-n 4` (`PYTEST_ADDOPTS`).
- **Step 4, measured (2026-12-23, nothing else running):** `--before-push`
  on ecc4cc6 plus this task's 13 files, in a scratch clone, system
  `python3` (gmsh 4.12.1) with the clone's `.venv` tools,
  `PYTEST_ADDOPTS="-n 4"`: **3437 s, passed**.  s, l, t, k and v took
  1 s together (mypy from a warm cache; cold, about 26 s); the suite
  took 3435 s (5385 passed, 48 skipped).  CI runs the same suite in
  about 21 min on its 4-core runner, and its record tier in about a
  minute.  So the suite is ~99.9 % of the check, and an hour before every
  push is too long for a hook.
- **Proposed split (for design; built after its answer, see
  *Questions for design*):** pick the tests by tier,
  from the pushed files, as `tools/ci_changes.py` already does for CI:
  - record-only push: the record tests (built: about 10 s);
  - docs push: `ci_changes.DOCS_TESTS` (about 45 s here), the tier CI
    runs for it;
  - full push: the whole suite, but in the hook only when the push
    changes `hexmesh/`, `validation/` or `tests/`; a push of
    workflows, tools or `pyproject.toml` alone runs `tests/project`
    (about 7 min at `-n 4`).
  That keeps the whole suite before every code push, which is what
  caught the three failures of 2026-12-03/04.  A finer split, by
  package to test folder, would miss cross-package failures, so I
  don't propose one.

## Questions for design

- **The hook's suite step (Agent notes, *Proposed split*).**  Design
  answer, the user 2026-12-23: **split by tier, as proposed.**  The
  hook picks tests from the pushed files, as `tools/ci_changes.py` does
  for CI:
  - record-only push: the record tests;
  - docs push: `ci_changes.DOCS_TESTS`;
  - full push changing `hexmesh/`, `validation/` or `tests/`: the whole
    fast suite;
  - full push of workflows, tools or `pyproject.toml` alone:
    `tests/project`.

  No finer split by package.  Build it as a step of this task, before
  0256 is done.  Measure each tier once and put the times here.

  *Built 2026-12-23 (coding session):* `local_check.suite_tests`.  The
  tools tier runs `tests/project` and the 7 docs tests outside it, so a
  push of tools and a page loses no page test.  Times at `-n 4`, gmsh
  4.12.1, nothing else running:
  - record-only: 9 s (49 passed);
  - docs: 59 s (611 passed, 30 skipped);
  - workflows, tools or `pyproject.toml` alone: 441 s (941 passed,
    39 skipped);
  - a push changing `hexmesh/`, `validation/` or `tests/`: the whole
    suite, 3435 s (5385 passed, 48 skipped; *Agent notes*).

## Outcome

- **Files:** `tools/dev_setup.py` (new), `tools/md_links.py` (new; the
  link checker from `test_readme.py`), `tools/local_check.py`
  (`--before-push`, `--files-from`, `--no-suite`; steps k, v, f, with
  f's tests by tier (`suite_tests`); ruff and
  mypy from `.venv`; the fix text), `tools/hooks/pre-push` (runs
  `--before-push`), `.gitignore` (`.venv/`), `CONTRIBUTING.md`
  (*Working on the code*: the setup first, the check before a push),
  `CHANGELOG.md`; tests: `tests/project/test_dev_setup.py` (new, 9),
  `tests/project/test_local_check.py` (+8 before-push tests, the tier
  split among them, and the
  hook's arguments), `tests/project/test_readme.py` (uses
  `md_links`; +1 elision test).
- **Tests:** the new and changed test files pass (655 with the docs
  and record tests, 39 skipped).  The whole fast suite passes on 4.12.1
  inside the measured run: 5385 passed, 48 skipped.  ruff and mypy are
  clean (steps l and t).
- **Measured:** `--before-push` takes 3437 s at `-n 4` for a push of
  code, almost all of it the suite.  The tier split (*Questions for
  design*) makes a record-only push about 10 s, a docs push about a
  minute, and a push of tools alone about 7.5 minutes.  `dev_setup.py`: 41 s and 536 MB for a
  new venv; a second run changes nothing.
- **Surprises:** step 2 was already in place (the steps failed, not
  skipped); what made ruff "missing" was a Python without it, which
  the `.venv` lookup now covers.  The default `-n auto` run was
  stopped by the session's low-memory guard during the suite.
- **Follow-ups:** none.  The tier split is built.  This shared
  checkout keeps no `core.hooksPath` (the user, 2026-12-23: "leave the
  hooks off here").
- **CI:** run 51499915665 on `next` at f4a6e50 green, every job, macOS
  on its third rerun (no runner before); the docs run 51499915629
  green; `main` promoted to f4a6e50 on 2026-12-24.
