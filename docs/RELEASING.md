# Releasing hexmesh

The steps of a release, in order.  Written from the 0.5.0 release (task
0115) and the 0.6.0 one (task 0146).  A release is a task: record each
step's result under its *Outcome*.

A tag and a GitHub release are permanent and public.  **The user approves
each one before it runs**, with the exact commands in front of them.  The
same goes for every push.

## 1. CI green on the release commit

Every job of the `tests` workflow passes on the commit to be tagged:
Linux, macOS and Windows on the gmsh `pip` installs, and Linux on gmsh
4.12.1, the reference version.  The commit reaches `main` only that way
(decision 0052): push it to `next`, where CI runs, then promote it.

```sh
git push origin HEAD:next                # CI runs on next
gh run watch                             # pick the run; wait for it
python3 tools/promote.py <sha> --release # main moves to <sha>, if green, macOS included
```

**macOS, for a release only** (decision 0083; task 0264).  The macOS
jobs run on every full push but outside the `tests passed` gate, and a
plain `promote.py` doesn't count them.  The commit to be tagged needs
them green: `--release` refuses a run whose macOS job failed, was
cancelled or hasn't finished.  When GitHub had no macOS runner, rerun
the macOS jobs (`gh run rerun <id> --failed`) until they get one, then
`promote.py <sha> --release` again.

`tools/promote.py` refuses, saying why, unless the newest `tests` run on
the commit has every job green, macOS aside, and the commit is a
fast-forward of `origin/main`; `--dry-run` checks only.  It prints each
macOS job that didn't succeed: a failure gets a task.  A record-only
push (only decisions, tasks, integration notes, RESEARCH, CHANGELOG;
decision 0066) runs lint and one Linux job and skips the rest; a docs
push (records and user pages; decision 0071) runs lint, one Linux job
and the site build.  Skipped jobs count only when the run's `tests
passed` gate succeeded, and `promote.py` says which kind of run it
promoted.  Then tag the
promoted commit (step 7).

### Branch protection on `main` (the maintainer; once)

Set on 2026-12-04 with the seven test jobs as checks.  Since then
`tests.yml` doesn't run on pushes to `main` (task 0161): the run on
`next` is the one.  Since task 0215 (decision 0066) the required check is
the one gate job, `tests passed`, which passes a full, record-only or
docs run (decision 0071) with the right jobs skipped.  On a record-only
or docs push the seven matrix jobs don't run, so requiring them would
keep `main` waiting.

Protection makes the rule GitHub's, not only a habit.  An admin sets it:
Settings → Branches → the rule for `main`:
- **Require status checks to pass**, with one check: `tests passed`
  (source: GitHub Actions).  It needs every other job of
  `.github/workflows/tests.yml` and fails if any failed or ran when it
  shouldn't have, so it stands for them all.  OpenFOAM isn't one: it
  runs in the local check, `python3 tools/local_check.py` (decision
  0055);
- **Do not allow bypassing the above settings** (include
  administrators): the maintainer and the agents push with admin rights;
- no force pushes, no deletion.

Or, with `gh` as an admin:

```sh
gh api -X PUT repos/sigveka/hexmesh/branches/main/protection --input - <<'JSON'
{"required_status_checks": {"strict": false, "checks": [
   {"context": "tests passed", "app_id": 15368}]},
 "enforce_admins": true, "required_pull_request_reviews": null,
 "restrictions": null, "allow_force_pushes": false, "allow_deletions": false}
JSON
gh api repos/sigveka/hexmesh/branches/main/protection \
  --jq '.required_status_checks.contexts, .enforce_admins.enabled'   # ["tests passed"], true
```

`app_id` 15368 is GitHub Actions.  If the gate job is renamed in
`tests.yml` (and `GATE` in `tools/promote.py`, which a test compares), it
must be renamed here too, or `main` waits for a check that never comes.
What GitHub does with a direct push under this rule is recorded in
`docs/integrations/github.md`.

## 2. The version

One version, in six places.  `tests/project/test_readme.py`
(`test_the_version_agrees_everywhere`) fails until they agree:
- `pyproject.toml`: `version` (`hexmesh.__version__` reads it);
- `CITATION.cff`: `version` and `date-released`;
- the badges: `python3 tools/badges.py` rewrites `docs/badges/` from
  `pyproject.toml` (`test_every_badge_file_is_current` fails until it
  runs);
- `README.md`: the version badge's alt text (`version X.Y.Z`) and the
  install lines (in *Get started*
  and *Use hexmesh*): the wheel's URL
  (`pip install https://github.com/sigveka/hexmesh/releases/download/vX.Y.Z/hexmesh-X.Y.Z-py3-none-any.whl`),
  then git (`pip install "hexmesh @ git+https://github.com/sigveka/hexmesh@vX.Y.Z"`);
- `docs/notebooks/try-hexmesh.ipynb`: its install cell's wheel URL, the
  README's (`tests/project/test_notebook.py` checks they agree), and
  the version in the sentence above it;
- `CHANGELOG.md`: the newest release heading (next step).

## 3. The CHANGELOG

- *Unreleased* becomes `## X.Y.0 (YYYY-MM-DD)`, with a short summary on
  top: what the release is for, in five or six lines, then
  **Breaking:** if anything is.  A new, empty `## Unreleased` goes above
  it.
- **Mark every breaking entry** since the last release with
  **Breaking:**.  To find them, compare with the last tag: retired
  error codes (`hexmesh.errors.CODES`), removed public names (every
  module's `__all__`), parameters that moved or went (not ones added at
  the end with a default), and the saved description's `VERSION`
  (`hexmesh/assembly/intent.py`).  Check out the tag in a worktree
  (`git worktree add <dir> vX.Y.Z`), never with `git stash`.
- Changed meshes aren't breaking, but each entry that moves nodes says by
  how much.
- **Every task done since the last tag has a line** in *Unreleased*, by
  its number, or `CHANGELOG: none` in its file if it changed records
  only.  `tests/project/test_changelog_tasks.py` checks it on every CI
  run (task 0242), so this is a reading, not a search.

## 4. The quick validation checks

Decision 0050: a release runs the validation, at least the cheap cases.
The cheap cases are those of the quick checks:

```sh
pgrep -af pytest          # another session's run: wait for it
free -h                   # the checks need a few GB
python3 -m pytest -m openfoam tests/validation_suite/test_validation.py
```

They need OpenFOAM: native, or `HEXMESH_OPENFOAM`
(`docs/integrations/openfoam.md`).  The drivers they call, with their
options, are listed once, in `validation/tools/quick_checks.py`; CI
can't run OpenFOAM, but `tests/validation_suite/test_quick_checks.py`
checks on every run that each driver still accepts its check's options
(task 0242).  All 21 take about an hour on 2 workers, longer than one
foreground call: run them detached, with `-v -rfE` to a log.  Record each check's pass or fail in
the release task.  A check that can't run is reported, not skipped
silently.

## 5. gmsh releases since the last tag

Read gmsh's changelog for every gmsh release since the last hexmesh tag
(PyPI's release history for `gmsh`; the changelog ships in the wheel,
`share/doc/gmsh/CHANGELOG.txt`).  Record the reading in the release
task's *Outcome*, even when it finds nothing ("gmsh 5.1: nothing for
hexmesh").
- **Breaking changes** to anything hexmesh calls: the weekly
  newest-gmsh run (task 0260) has usually shown them already.  Each
  goes to `docs/integrations/gmsh.md`.
- **New capabilities**: hex or hex-dominant meshing, junctions,
  automatic transfinite or extruded meshes, or the OCC surfaces hexmesh
  fills.  If one could reach a junction, rerun task 0263's cases (a
  bend, layers, an equal and a reducing tee) on that gmsh.  Update
  `docs/WHY.md` if its claims change, and add the result to the table
  in `docs/integrations/gmsh.md`.
- **A new major** beyond the `gmsh<6` bound: decision 0082 point 5 (a
  tested major is added in a minor release).

## 6. The gallery

Rebuild the gallery from a clean tree: commit every change of the
release but the gallery's pages first, then

```sh
python3 docs/gallery/build.py            # every example, the hero, the pages
```

and commit what it writes with the release.  Its footer names the
commit it measured: the one just before the release commit, which can't
name itself.  `build.py` refuses a tree with uncommitted changes
(`--allow-dirty` is for local trial builds only), so the footer never
says "uncommitted changes" (task 0244).  The Validation page has its own
footer: it is rewritten from the cases' files on every build, and gives
the newest run it shows.

Between releases, `--only <name> …` regenerates single examples, one at a
time so the timings compare.

## 7. The tag and the GitHub release

After the release commit is promoted to `main` (step 1).  **The user
approves both commands first.**

```sh
git tag -a vX.Y.Z -m "hexmesh X.Y.Z" <commit>
git push origin vX.Y.Z
gh release create vX.Y.Z --title "hexmesh X.Y.Z" --notes-file <notes.md> --verify-tag
```

The notes are the CHANGELOG's `X.Y.0` section, with relative links
made absolute at the tag
(`https://github.com/sigveka/hexmesh/blob/vX.Y.Z/API.md`).  Check the
release with `gh release view vX.Y.Z`.

Images in the notes use the tag's raw URL, so an old release never
shows a newer picture:
`https://raw.githubusercontent.com/sigveka/hexmesh/vX.Y.Z/docs/gallery/img/hero.webp`.
For a major release (1.0 and on), open the notes with the animated hero
(task 0192) and its caption.  **Copy the README's whole `<picture>`
block, not a bare image link**, with each `srcset` made absolute at the
tag.  The WebPs have a transparent background (task 0193), so the light
version's dark clock and labels vanish on a dark page.  The `<picture>`
sends dark-theme readers `hero-dark.webp`.  Anywhere a `<picture>` isn't
allowed, use `hero.png`, which is opaque.

**The social preview** (the maintainer, in the repository's Settings →
General → Social preview).  At a major release, or when the hero
changes, upload a still of the hero at 1280×640: the mid-front frame,
centred on white.  GitHub shows it wherever the repository's link is
shared.  `docs/gallery/build.py --social` writes it to a path you give
(task 0193); it isn't committed.

Publishing the release starts the `release` workflow
(`.github/workflows/release.yml`, task 0149):
- it builds the wheel and the sdist at the tag, and checks them
  (`twine check`; `tools/check_dist.py`: the tag's version, no tests or
  docs, the package data);
- it attaches both to the release;
- it installs the wheel by its URL in a clean venv on Linux, macOS and
  Windows, then runs `hexmesh --version` and the README's example.

Wait for it (`gh run watch`), then check that both files are on the
release (`gh release view vX.Y.Z`).  If the workflow fails, the release
stands without files.  Fix the cause on a new commit; the files can't
come from a commit other than the tag's.  If only an install job failed
on a runner's network, rerun that job.  To attach the files to an
existing release by hand: Actions → release → Run workflow, with its
tag.  That works only for tags whose commit has the workflow, so not
for 0.6.0 or earlier.

## 8. After the tag: the install line

The workflow checked the wheel's URL (step 7).  Check the git line by
hand, in a fresh venv with no system packages, outside the checkout:

```sh
python3 -m venv <tmp>/venv
<tmp>/venv/bin/pip install "hexmesh @ git+https://github.com/sigveka/hexmesh@vX.Y.Z"
<tmp>/venv/bin/python -c "import hexmesh; print(hexmesh.__version__, hexmesh.__file__)"
<tmp>/venv/bin/hexmesh estimate <pcf_line.SAMPLE> --spec sizes.json --insulation
```

The version is X.Y.Z, imported from the venv, and the estimate is the
sample's cell count.  Record it, then delete the venv (about 330 MB).

PyPI is a later step.

## Traffic numbers

GitHub keeps a repository's traffic for 14 days.  The `traffic`
workflow (decision 0088) keeps it longer, on the `traffic` branch:
- `series.csv`: per day, views, unique visitors, clones and unique
  cloners;
- `raw/YYYY-MM-DD.json`: each day's four responses, with the top 10
  paths and referrers.

```bash
git fetch origin traffic
git show origin/traffic:series.csv
```

- **Reading it:** put the views against the dates of the posts.  A
  post's effect is the rise in views and unique visitors over the days
  after it.  The day's referrers show where visitors came from; they
  are 14-day top 10s, in the raw file of a day soon after the post.
- **What it doesn't show:** the documentation site's own pages (no
  counter there, decision 0088), and anyone reading a copy.  Unique
  counts are per day: they don't add up across days.
- **The token:** the secret `TRAFFIC_TOKEN`, a fine-grained token for
  this repository only, with "Administration" read
  (`docs/integrations/github.md`).  When it expires, the runs end with a
  notice and the series stops: renew it within 14 days to lose nothing.
- **The branch** holds data only and never merges.  Its commits come
  from the workflow, not the maintainer.

## Before 1.0: the last release before it

Removals promised before 1.0, each by a decision.  Do them in the last
release before 1.0 (a breaking change belongs there, not after), and
tick them here:

- [x] **`write_openfoam_case` removed** (0.9.0, task 0236) (decision 0068, task 0220 step
  4): the function and its helpers in `hexmesh/io/writers/openfoam.py`,
  its re-exports in `hexmesh/io/__init__.py` and
  `hexmesh/io/writers/__init__.py`, and its deprecation test in
  `tests/io_formats/test_openfoam_output.py`.  The CHANGELOG notes it
  under **Breaking**: write the case as *Your first simulation* shows.
  Then `grep -rn write_openfoam_case hexmesh tests` finds nothing.
