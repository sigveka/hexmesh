# Platforms

**Role:** the operating systems the suite and the Docker runner support
(decision 0039): Linux, macOS and Windows.  Native OpenFOAM is Linux
only.

**Versions:** GitHub Actions `ubuntu-latest`, `macos-latest` and
`windows-latest`, Python 3.11 and 3.x (`.github/workflows/tests.yml`;
task 0092, and task 0113 for 3.11).

**Features used:** `pathlib`, `subprocess`, Docker Desktop's `-v`
mounts (`hexmesh.study.openfoam.docker_argv`).

## Known quirks

Found by task 0092's first CI run (GitHub Actions run 41537461766,
2026-11-02).  Linux and macOS were green; both Windows jobs failed.

### Windows: the default text encoding is cp1252 — *verified*
`Path.read_text()` and `open()` without `encoding=` decode with the
locale's code page, cp1252 on the runners (Python 3.10 and 3.15).  A
UTF-8 source with `–` or `≈` then fails: `UnicodeDecodeError: 'charmap'
codec can't decode byte 0x81`.  The architecture test's encoding rule
(`tests/project/test_architecture.py`, `ENCODING_TREES`) covers `hexmesh/`,
`tests/` and `docs/`.

### Windows: `str(path)` uses `\` — *verified*
Text built from `str(relative_path)` differs from Linux's.  It broke
messages that tests match (`0\U: unknown placeholder(s)`) and would have
changed a content digest across systems (`study.stages._tree_digest`).
Use `.as_posix()` wherever a path becomes text that is compared, hashed
or stored.
**Rule:** `tests/project/test_architecture.py::test_no_bare_path_in_compared_text`
(task 0157): an `assert` comparing text with an f-string that holds a
bare `tmp_path` or `*path`/`*dir` name.

### Windows: git checks out text with CRLF — *verified*
Without `.gitattributes`, the runner's git (`core.autocrlf=true`) gave
`docs/ascii-logo.txt` CRLF, so a byte comparison with the shipped logo
failed.  `.gitattributes` sets `* text=auto eol=lf`.

### gmsh on Windows: ASCII `.msh` is CRLF
See [gmsh.md](gmsh.md).

### CI: `setup-python` fails on a 504 from the Python download — *verified*
Two `windows-latest, Python 3.10` jobs failed in `actions/setup-python@v5`
before any test ran (runs 42466812439 and 42468603272, 2026-11-08; task
0113).
- 3.10 wasn't in the runner's tool cache, so the action downloaded
  `python-3.10.11-win32-x64.zip` from `actions/python-versions`
  releases.  It got `Unexpected HTTP response: 504` three times and gave
  up.
- **The version was available**, only the download timed out.  Every
  other job of those runs, macOS and Linux at 3.10 included, set up
  Python and passed.
- A version that isn't cached depends on that download.  Rerunning the
  job is the fix for a one-off 504.  Since task 0113, CI tests 3.11 and
  3.x.

### NumPy 2 is what CI installs; this machine has 1.26 — *verified*
`repr` of a NumPy scalar is `0.0` on NumPy 1 but `np.float64(0.0)` on
NumPy 2.  A test that wrote coordinates with `{x!r}` passed here and
failed on every CI job (runs 42476909094 and 42478255352, 2026-11-08;
fixed in task 0113).  Format `float(x)`, or `x.tolist()` values, in
text that's parsed back.

It came back in OpenFOAM text, where no CI job reads it (task 0196,
2026-11-26).  A volunteer's venv (NumPy 2 from pip) wrote the bend's LDA
probes as `(np.float64(…) …)`; every rank of the first pimpleFoam chunk
stopped with `FOAM FATAL IO ERROR … file: …/functions/lda/probeLocations
… operator>>(Istream&, doubleScalar&)` (v2406).  This machine's `python3`
has NumPy 1.26.4, so no local run, local check or volunteer check here
saw it.  `hexmesh.study.openfoam.num(x)` is now the one way to put a
number into OpenFOAM text (`repr(float(x))`); `_format` uses it too, as
NumPy's `float64` is a `float`.  `tests/validation_suite/test_bend_history.py` checks the
writers with a float that prints as NumPy 2 does, so it bites on NumPy 1
as well.  The local check prints NumPy's version.

### Windows: `subprocess.run(["bash", …])` starts WSL's launcher, not Git's bash — *verified*
`subprocess.run(["bash", "-n", r"C:\…\job.sh"])` exited 1 on both
`windows-latest` jobs (run 43185960002, 2026-11-12, commit c1c7c9f;
`tests/validation_suite/test_volunteer.py`).  Task 0157's CI step (run 43428690797,
2026-11-13, `windows-latest`, Python 3.x) showed why:
- **On the PATH, Git's bash is first:** `where.exe bash` lists
  `C:\Program Files\Git\bin\bash.exe`, then
  `C:\Windows\System32\bash.exe`, then Git's `usr\bin\bash.exe`;
  `shutil.which("bash")` gives Git's.
- **`subprocess` starts System32's:** Windows' process search
  (`CreateProcess`) looks in System32 before the PATH.  WSL's launcher,
  with no distribution installed, exits 1 and prints "Windows Subsystem
  for Linux has no installed distributions." to **stdout**, in UTF-16
  (stderr empty).
So `bash` from Python on a Windows runner never reaches Git's bash
unless its full path is given (`shutil.which("bash")`).  The earlier
inference (WSL's launcher ahead on the PATH) had the launcher right and
the reason wrong.
A test that runs `bash` (or any POSIX tool) is POSIX-only.
**Rule:** `tests/project/test_architecture.py::test_posix_tools_are_marked`
(task 0157): a test running `bash`, `sh`, `timeout` or an OpenFOAM
utility carries `@pytest.mark.posix_only` (or `openfoam`), which
`tests/conftest.py` skips on Windows.  It replaced c7a64b9's inline
skip.

### Windows: `shlex.quote` quotes a Windows path — *verified*
`shlex.quote(str(path))` wraps `C:\Users\…` in single quotes (it holds
`\` and `:`), so text that embeds the quoted path doesn't end with the
plain path (CI on 61894b1, 2026-11-12).  Compare with the
same quoting the code applies.
**Rule:** `test_no_bare_path_in_compared_text` (task 0157), as for
`str(path)` above: the failing assert, `endswith(f"… run {tmp_path}")`,
is one of its planted examples.

### scipy/Qhull: a grid's Delaunay triangulation differs by platform — *verified*
`scipy.interpolate.LinearNDInterpolator` triangulates with Qhull's
Delaunay.  Each cell of a regular grid has four co-circular corners, so
either diagonal is a Delaunay cut, and rounding picks one.  On
`subsea_pipeline`'s survey (161 × 53 at 5 m, scipy 1.11.4, numpy 1.26.4,
Linux) Qhull cut 4149 cells one way and 4171 the other.  The route's
heights then differed on macOS by up to about 2.5e-3 m (CI run
44148935916, 2026-11-17); the two consistent splits differ by up to
3.7e-3 m.  `read_bathymetry` now interpolates a grid bilinearly
(`RegularGridInterpolator`, task 0171); scattered points keep Qhull.
**Rule:** `test_example_builds_the_same_description_on_every_platform`
(`tests/assembly/test_intent.py`) builds every example on every CI job and
compares it with `tests/data/examples_built.json`.

### Syntax newer than the floor: ruff catches it, `ast` doesn't always — *verified*
2026-11-24, task 0194.  CI on ce6de5f failed on its three Python 3.11
jobs: `f'hero{HERO_THEMES[theme]['suffix']}.png'` nested inside an
f-string, the same quote inside (PEP 701, Python 3.12).  Local tests on
3.12 passed.
- **The stdlib's `ast.parse(source, feature_version=(3, 11))` accepts
  it**, on 3.12.3 and on 3.14.3.  It is best effort: on 3.14.3 at (3, 12)
  it does reject 3.13's type-parameter defaults, 3.14's `except A, B` and
  t-strings, and at (3, 11) 3.12's `type` alias.
- **ruff 0.17.6**, `ruff check --isolated --target-version py311
  --select E902`, reports each as `invalid-syntax`: "Cannot reuse outer
  quote character in f-strings on Python 3.11 (syntax was added in Python
  3.12)", and likewise the `type` alias, type-parameter defaults (3.13)
  and unparenthesised `except` (3.14).  At `py312` the f-string passes.
  `--select E902` (a file it can't read) leaves out every lint rule, so
  only syntax is checked; `E999` was removed from ruff and can't be
  selected.  The repository's 258 files take 0.5 s.
- `tools/local_check.py` step s runs it at the floor read from
  `requires-python`.

### Windows: a delete under a synced folder fails with WinError 5 — *observed*
2026-11-29, task 0208.  The user's volunteer run of the bend's level 3
(tag `volunteer-bend-2`, Windows, OpenFOAM in Docker) stopped after its
first chunk: `shutil.rmtree` of an older time directory raised
`PermissionError: [WinError 5] Access is denied` on `os.rmdir` of
`<time>/uniform/functionObjects`.  The run folder was inside a
OneDrive-synced folder.  Task 0173 met the same error in the same
setting (2026-11-18) on an emptied mapped-source folder.
- On Windows a delete fails while another program holds a handle.
  OneDrive syncing, an antivirus scan, and Docker Desktop's file sharing
  just after a container exits each hold new files and folders for a
  while.  A read-only attribute fails the same way, and `rmtree` doesn't
  clear it.  Which one held this folder wasn't established.
- What hexmesh does (`validation/tools/housekeeping.py`):
  - it clears read-only attributes and retries with a back-off;
  - housekeeping (`tidy`) then warns and goes on;
  - a fresh start (`remove`) stops, naming the cause;
  - `doctor` and `run` warn when the run folder is inside OneDrive
    (`OneDrive*` environment variables), Dropbox, Google Drive or iCloud
    Drive (their usual roots under the home folder; on macOS,
    `~/Library/CloudStorage`).

## Open questions

- The gallery's rendering on Windows is untested (task 0092, out of
  scope).
