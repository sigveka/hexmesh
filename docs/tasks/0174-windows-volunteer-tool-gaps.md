# 0174 — Volunteer tool off Linux: peak memory measured, generated files written with LF

- **Status:** done
- **Decision:** [0039 — Platform support](../decisions/0039-platform-support.md);
  [0044](../decisions/0044-volunteer-runs.md) (what a contribution records)
- **Depends on:** none.
- **Blocks:** none.  It isn't needed for 1.0, but it should land before
  the next volunteer tag.

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  Two follow-ups from task 0173's volunteer run on Windows
(2026-11-18):
1. **Peak memory wasn't measured** (`peak_memory_how: "not measured"`).
   The cause, from the code (the design session): `PeakMemory.available`
   is `Path("/proc/self/status").exists()`.  So on Windows *and macOS*
   the meter doesn't start at all, and the `docker stats` part is
   skipped too.  With the Docker runner, the solver's memory is
   in the containers, and `docker stats` sees it on every platform.
2. **`validation.tools.plots` wrote RESULTS.md with CRLF on Windows.**
   `path.write_text(text, encoding="utf-8")` uses text mode, which
   writes `os.linesep`.  About 60 `write_text` calls under `validation/`
   and `docs/gallery/build.py` have no `newline=`.  Any of them that
   writes a tracked file makes a whole-file diff on Windows.

**Do.**
1. **Peak memory:**
   - sample `docker stats` whenever `docker` is found, with or without
     `/proc`;
   - sum the descendants through `/proc` where it exists, and skip that
     part elsewhere (no new dependency: `psutil` is not in the
     requirements);
   - say which parts were measured in `how` (e.g. "Docker containers
     only (docker stats)"), so a contribution doesn't claim the host
     processes when it didn't measure them;
   - "not measured" only when neither part is available;
   - the `docker stats` call goes through the same `PATH`-safe start as
     `openfoam.py` (task 0173's `_spawnable`) or relies on
     `_gmsh.initialize()`.  Say which.
2. **LF everywhere:** every write of a tracked text file under
   `validation/`, `docs/gallery/`, `tools/` and `hexmesh/` (generated
   JSON, Markdown, `.msh` comments excepted where 0039's rule already
   says what to do) passes `newline="\n"` (`write_text` takes it from
   Python 3.10, and hexmesh needs 3.11).  List the files changed in *Agent notes*.
3. **A test** in task 0157's architecture tests: a text check that
   `write_text(` and `open(…, "w"…)` calls in those directories pass
   `newline=`, with an allow-list for the deliberate exceptions.
   Test `PeakMemory` with `/proc` faked absent and a fake `docker stats`
   output: the peak and `how` are as above.
4. **Why `test_posix_tools_are_marked` missed `true`** (task 0173,
   follow-up 2).  The design session read it (2026-11-18):
   `posix_tool_violations` looks only at direct
   `subprocess.run/Popen/…` calls whose first argument is a list
   literal.  `test_only_docker_names_containers` never calls
   `subprocess`.  It monkeypatches `of._argv` with a lambda that
   returns `["true"]`, and hexmesh's own `foam()` starts it.  So the argv
   reaches `Popen` through library code, which the scanner can't see.
   - Widen the scan: in a test function (or a module-level helper in
     `tests/`), any list or tuple literal whose first item is a
     `POSIX_TOOLS` or `OPENFOAM_TOOLS` name counts, not only one passed
     straight to `subprocess`.  Strings that are commands for a runner
     (`foam("true", …)`, `"bash -c …"` text) stay out: the rule is
     about argv lists.
   - Run it and handle every new hit.  Mark the test `posix_only`, use
     `[sys.executable, "-c", "pass"]` so it runs everywhere (the fix
     `c7a64b9` used, and the one 0173's follow-up 2 proposed in place
     of its `posix_only`), or put it on `POSIX_ALLOWED` with the reason.  Record the
     count of hits under *Agent notes*.
   - A test of the scanner itself: the monkeypatched-`_argv` shape is
     flagged.
5. CHANGELOG *Unreleased* (or the release in preparation).

**Accept.**
- On a host without `/proc` (a test, and the macOS CI job), a run with
  the Docker runner records a non-zero peak and an honest `how`.
- The architecture test passes; regenerating the gallery and plots on
  Windows leaves `git status` clean (the user's Windows session can
  confirm, or say it wasn't checked).

**Out of scope.**  Holding the machine awake during `volunteer run`,
and OneDrive's delete failures.  Both are handled as docs notes in task
0170 (step 4).  Measuring native (non-Docker) runs on Windows.

## Agent notes

**Peak memory (step 1).**  `PeakMemory` detects its two parts
separately: `/proc` (the run's descendants) and `docker` on the `PATH`
(the run's containers, `hexmesh-<pid>-…`).  It runs when either is
there; `how` names what it measured: both (the text unchanged from
before), processes only ("no docker, so no containers"), or "the run's
Docker containers only (docker stats; no /proc, so not the host's
processes)".  "not measured" only with neither, and then nothing is
recorded, as before.  The `docker stats` call goes through
`hexmesh.study.openfoam._spawnable` (resolved on `os.environ`'s `PATH`,
so it survives `gmsh.initialize()` on Windows), not
`_gmsh.initialize()`.

**LF everywhere (step 2).**  130 text writes without `newline=` in 33
files, all given `newline="\n"` (one mechanical edit, at each call's
closing parenthesis): `docs/gallery/build.py`, `docs/gallery/hero_run.py`;
`hexmesh/agent/cli.py`, `hexmesh/assembly/assembler.py`
(`Assembly.save`), `hexmesh/study/manifest.py`, `hexmesh/study/openfoam.py`,
`hexmesh/study/stages.py`; `tools/local_check.py`;
`validation/volunteer.py`, `validation/tools/{plots, duct_shoe,
orientation_audit, straight_twist, tee_offset, wye_redesign}.py`,
`validation/exports/{code_saturne, fenicsx (run, solve), su2}`, and
every case's `run.py` (heated_pipe, heated_rod, helical_pipe,
junction_loss, layered_conduction, mms, poiseuille, rect_duct,
square_bend, stenosis, stenosis_pulsatile, turbulent_bend,
turbulent_pipe, womersley).  No exceptions were needed: the `.msh`
post-processing that keeps a file's own endings already passes
`newline=""` or writes bytes.  `Assembly.save`'s JSON is now LF on
Windows too.

**The rule (step 3)** is `newline_violations` in
`tests/test_architecture.py`: `write_text` and text `open(…, "w"/"a"/"x")`
under `hexmesh`, `validation`, `tools`, `docs/gallery` without
`newline=`; `NEWLINE_ALLOWED` (empty) for deliberate exceptions, with
its stale-entry test, and eight planted cases.

**The POSIX-tool scan (step 4).**  Two causes, not one: the scan looked
only at argv passed straight to `subprocess`, *and* `true` wasn't in
`POSIX_TOOLS`.  Now any list or tuple literal starting with a tool
counts, and `true` and `false` are tools.  Two new hits, both
comparisons of a runner's argv that nothing runs
(`test_native_command_line`, `test_path_runner_runs_the_command_as_it_is`):
on `POSIX_ALLOWED` with that reason.  Planted: the monkeypatched-`_argv`
shape (flagged), a bare `('false',)` (flagged), `foam('true', …)` (a
command string, not flagged).

## Questions for design

## Outcome

- **Status:** done.
- **Files:** `validation/volunteer.py` (`PeakMemory`), the 33 files of
  step 2, `tests/test_architecture.py` (the newline rule, the widened
  scan), `tests/test_volunteer.py` (three meter tests), CHANGELOG.
- **Tests:** architecture 118 passed; volunteer, validation, study,
  OpenFOAM and `local_check` files 371 passed, 9 skipped; ruff and mypy
  clean.
- **Accept:** a host without `/proc` is tested (fake `/proc`, fake
  `docker stats`: the containers' sum, an honest `how`).  The macOS CI
  job has no Docker, so it records "not measured", as it should; a real
  Docker run on macOS or Windows is unchecked.  Regenerating the gallery
  and plots on Windows: not checked (no Windows session here).
- **Follow-up:** a volunteer run on Windows with Docker Desktop, to see a
  real peak in a contribution.
