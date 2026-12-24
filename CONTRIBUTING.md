# Contributing to hexmesh

Thank you for looking.  hexmesh builds structured all-hex meshes of pipe
and duct networks for CFD.  It is small and opinionated: everything it
does follows the rules in [DESIGN.md](DESIGN.md), and a change to those
rules is written down before it is coded.

This page says how to report a problem, how to ask for something, and
how changes are made here.  Questions go to
[Discussions](https://github.com/sigveka/hexmesh/discussions/categories/q-a).
Everyone here follows the [code of conduct](CODE_OF_CONDUCT.md).

## Where to start reading

Most of the documents here are the project's record, not reading.  These
are the few that matter, in order:

| Read | What it gives you | When |
|---|---|---|
| [README](README.md) | what hexmesh does, and a first network | first |
| [DESIGN.md](DESIGN.md) §§ [1–3](DESIGN.md#1-purpose-and-scope) and [4, the assembly rules](DESIGN.md#4-assembly-rules) | the principles every change follows | first |
| [The user guide](docs/GUIDE.md) | how hexmesh is used, chapter by chapter | first, as far as you need |
| [API.md](API.md) | every public signature | as a reference, not to read through |
| [RESEARCH.md](docs/RESEARCH.md): [bends](docs/RESEARCH.md#2-bends), [tees](docs/RESEARCH.md#3-tee-and-lateral-the-intersection-curve), [wyes](docs/RESEARCH.md#4-y-junctions-and-n-furcations-published-block-topologies) | a fitting's geometry and its sources | when you touch that fitting |
| [gmsh notes](docs/integrations/gmsh.md) | gmsh behaviour found by version, with evidence | when you touch gmsh calls |
| [validation/README.md](validation/README.md), [validation/MAINTAINING.md](validation/MAINTAINING.md), then the case's own `README.md` | running the cases; how a case is built, added and checked; one case's setup and gates | when you touch validation |

**History, read when cited.**  [docs/tasks/](docs/tasks/README.md) and
[docs/decisions/](docs/decisions/README.md) record what was done and why:
open one when a commit or a page names it, not front to back.
RESEARCH.md is reference, by section.  CLAUDE.md is for the AI coding
sessions.

**The code** is six packages in a fixed order ([DESIGN
§3.1](DESIGN.md#31-capabilities)); `tests/test_architecture.py` keeps it:

```mermaid
flowchart LR
  accTitle: The packages, and which may import which
  accDescr: Six capabilities in a row, core, sections, assembly, interchange, study and agent. An arrow points from a package to one that may import it; each imports only those to its left, by their public names, and nothing in hexmesh imports agent. io.writers is a leaf that assembly and study use. errors, version and _gmsh are shared leaves every package may import.
  core --> sections --> assembly --> interchange --> study --> agent
  writers[io.writers] --> assembly
  writers --> study
  shared[errors, version, _gmsh] -.->|every package| core
```

One package per line, with the module to open first:

| Package | Open first | What it holds |
|---|---|---|
| `hexmesh/core` | `spec.py` | `PipeSpec`: a cross-section's layers, topology and density |
| `hexmesh/sections` | `oh.py` | the 5-patch O-H face as data; `h.py` is the one-patch layout; `oh_gmsh.py` builds faces in gmsh |
| `hexmesh/assembly` | `assembler.py` | the `Assembly` pipeline; the fitting contract in `fittings.py` and `sweep.py` |
| `hexmesh/interchange` | `model.py` | the format-neutral network model; `importers/` read files, `_build.py` makes an `Assembly` |
| `hexmesh/study` | `definition.py` | the study file; `stages.py` runs its stages |
| `hexmesh/agent` | `cli.py` | the `hexmesh` command, on the public API only |
| `hexmesh/io` | `writers/openfoam_boundary.py` | the boundary roles: OpenFOAM's patch types from the mesh's groups |

`errors.py` (the coded errors every package shares) and `session.py` (the
gmsh session) sit at the top of the package.  `validation/` is not part
of it.

## Reporting a bug

Open an [issue](https://github.com/sigveka/hexmesh/issues/new/choose):
the *Bug* form asks for the list below, and *My network won't mesh* for
the input that fails.  It needs:

1. **What you ran:** the network, as small as still shows the problem.
   An Assembly description (`asm.save("net.json")`), a PCF file, or the
   Python that builds it.
2. **What happened:** the full error.  hexmesh errors carry a code, a
   location, the offending value and the limit; from the `hexmesh` command,
   paste the whole JSON output.
3. **What you expected.**
4. **Versions:** `hexmesh doctor` prints them all: hexmesh, gmsh,
   Python, your OS, and OpenFOAM's if a case is involved.

An error that says *"this is a bug in hexmesh … please report it"* is an
internal check that should never fire.  Those reports are the most
useful of all.

Agents reporting on a user's behalf: the same list applies.  The output
of `hexmesh describe` and `hexmesh validate` on the network is a good
start.

## Asking for a feature

First check whether it exists or is planned:
- `hexmesh manifest` lists what each fitting supports, the limits and
  what has been validated;
- [DESIGN.md](DESIGN.md) lists the known gaps under
  [Current deviations](DESIGN.md#9-current-deviations);
- [docs/decisions/](docs/decisions/README.md) holds what has been decided
  and what is only proposed.

Then open an issue with the *Feature request* form: the network you
want to mesh (a sketch or a PCF file helps), what the mesh is for, and
what fails today.

Out of scope by design: tetrahedra or pyramids anywhere, junctions
included; meshes that aren't conformal; hanging nodes.  A fitting that
can't be filled with structured hexes at acceptable quality is rejected
with an error, not meshed badly.

## How changes are made

hexmesh is developed by its maintainer with AI coding agents, working to
written rules:
- **[DESIGN.md](DESIGN.md)** holds the principles.  It changes only
  through a **decision record** in [docs/decisions/](docs/decisions/README.md):
  the context, the options, the choice and its consequences, and what was
  measured as opposed to assumed.
- **Tasks** in [docs/tasks/](docs/tasks/README.md) turn a decision into
  work: the steps, what counts as done, and the outcome with its numbers.
- **Validation gates are fixed before the runs.**  A case that misses is
  reported as a miss; nothing is tuned to pass.

How a change reaches `main` (decisions 0052, 0066):

```mermaid
flowchart LR
  accTitle: How a change reaches main
  accDescr: A decision record sets the design; a task turns it into work; its commits are pushed to the next branch. CI runs there, and the docs site is built and checked. When the tests passed gate is green, tools/promote.py moves main to that commit, and the docs site is deployed from main. When it is red, the fix is a new commit and a new push.
  decision[decision record] --> task[task]
  task --> commits[commits]
  commits -->|push| next[next]
  next --> gate{tests passed}
  gate -->|"green: tools/promote.py"| main[main]
  gate -->|"red: fix"| commits
  next --> built[docs site built, checked]
  main --> deploy[docs site deployed]
```

For a contribution, this means:
- **Small fixes** (a bug, a wrong message, a broken link, a docs error):
  a pull request is welcome directly.
- **Anything that changes behaviour, the API or the design:** open an
  issue first, so it can become a decision before code is written.  A
  pull request that changes DESIGN.md's rules without one can't be merged
  as it is, however good the code.

Contributions written with AI tools are welcome on the same terms: you
are responsible for the change, and it must follow the same rules.

**Working with an agent** (decision 0081, task 0257).  Run `python3
tools/dev_setup.py` first.  Claude Code then reads
[CLAUDE.md](CLAUDE.md), the project's rules for an agent, and offers
the skills in `.claude/skills/` by name.  `.claude/settings.json`
allows only commands that change nothing, such as `git status` and
`gh run list`; allow more in your own `.claude/settings.local.json`.

Which skill for which job:
- `coding-session`: work a ready task, from the index to its Outcome;
- `design-session`: answer questions, record decisions, write tasks;
- `pre-push`: the check before a push, and which commits are yours;
- `push-and-promote`: the maintainer's push to `next` and promotion;
- `integration-note`: record a tool's version-specific behaviour.

A maintainer may keep rules about their own machine in a git-ignored
`CLAUDE.local.md`, which Claude Code reads beside `CLAUDE.md`.  With
another agent, follow the same rules and run the same scripts:
`tools/dev_setup.py`, then `tools/local_check.py --before-push`.

## Working on the code

```bash
python3 tools/dev_setup.py  # from a checkout: a .venv with the dev pins, the hooks on, a report
source .venv/bin/activate   # (Windows: .venv\Scripts\activate)
python3 -m pytest -q        # the suite, in parallel; OpenFOAM and slow tests excluded
python3 -m pytest -q -m openfoam   # needs an installed OpenFOAM: most of these skip with Docker only
python3 tools/local_check.py       # what CI doesn't run: OpenFOAM, in about 5 minutes (below)
python3 tools/local_check.py --before-push   # the check before a push (below)
python3 -m pytest -q -m slow       # the package installed into a venv; the README example meshed
```

`tools/dev_setup.py` (task 0256) makes the venv with `pip install -e
".[dev]"`, so ruff and mypy come at the pinned versions, and turns on
the hooks below.  It reports gmsh, Essens, an OpenFOAM runner and `gh`
without installing them.  Run again, it changes only what is missing;
`--dry-run` says what it would change.

The tests live in `tests/` by subject: `core/` (shapes, sections,
specs), `fittings/` (one file per fitting), `assembly/` (the
conformance kit, refinement, groups, quality), `io_formats/` (readers,
writers, OpenFOAM output), `interchange/` (PCF and the interchange
model), `agent/` (the agent interface and CLI), `validation_suite/`
(the `validation/` tooling and drivers) and `project/` (architecture,
API, install, release tools, examples).  `python3 -m pytest -q
tests/fittings` runs one subject.  A new fitting goes into
`tests/assembly/test_fitting_conformance.py`'s `CASES`, which carries it
through every contract check; give it its own file in `fittings/` only
for what is particular to it.

Before a pull request:
- **The check before a push passes:** `python3 tools/local_check.py
  --before-push` runs the syntax, lint and type steps, the links in the
  records and pages you changed, the site's build when a push can
  break it, the files derived from a changed
  `results.json` or `case.json`, and the tests for what you changed
  (below).
- **The suite passes**, including `tests/project/test_architecture.py`, which
  checks the package layers and that every error a user can meet is a
  coded `HexmeshError`.  A new error needs a registered code in
  `hexmesh/errors.py`, and a hint when there is a fix.
- **Meshes don't change by accident.**  If a change isn't meant to move
  nodes, the examples' meshes stay byte-identical: write them before and
  after (`python3 -m hexmesh.examples.<category>.<name>`) and compare.
- **The docs follow the code:** [API.md](API.md) for the public API, and
  an entry under *Unreleased* in [CHANGELOG.md](CHANGELOG.md).
- **Cell counts stay exact:** `Assembly.cell_count()` must equal the
  meshed count for anything you add.
- **The lint passes:** `ruff check hexmesh validation tools tests`
  (pyflakes and bugbear; CI's `lint` job).  Fix a finding, or add a
  `noqa` with its reason on the same line; the ignores in
  `pyproject.toml` only shrink.
- **The type check passes:** `python3 -m mypy` (CI's `typecheck`
  job), with `pyproject.toml`'s `[tool.mypy]`: all of `hexmesh`, at the
  oldest supported Python, untyped functions included.  Its list of
  packages only grows.  Annotate what you add.  When the code knows
  more than mypy can (a field set by `resolve()`, a shape that's a
  rectangle because the check before passed), say so with
  `errors.required(value, "what")`, or `as_rect`, `as_circle` and
  `as_outline` from `core.shape`.  They raise `InternalError` if the
  invariant breaks.  An `Any` or a `# type: ignore[code]` carries its
  reason on the same line.
- **Public annotations are a promise to users** (decision 0064):
  hexmesh ships `py.typed`, so users' type checkers read them.  Every
  parameter and return in the frozen surface (`docs/api-1.0.json`) is
  annotated precisely: no bare `tuple`, `dict`, `list`, `Sequence` or
  `Any`.  Use `hexmesh.types` (`Vec3Like` for a point you accept,
  `Vec3` for one you return, `JSONObject` for JSON data).  Accept what
  the runtime accepts, so no call that runs becomes a type error.
  `tests/project/test_public_types.py` checks this, and lists each exception
  with its reason.
- **API.md's signature headings come from the code:** after changing a
  public signature, run `python3 tools/api_headings.py`.
  `tests/project/test_api_headings.py` fails while a heading differs.

**An optional pre-commit hook** runs `tests/project/test_architecture.py`
(about 10 s here; the three tests that start a fresh Python, marked
`subprocess`, are left to CI) before each commit, so a broken layer rule or platform rule
(a POSIX tool without `posix_only`, a bare path in compared text) shows
up before CI.  Opt in, per clone:

```bash
git config core.hooksPath tools/hooks      # opt in
git commit --no-verify                     # skip it once
git config --unset core.hooksPath          # opt out
```

It needs `python3` (or set `PYTHON=python`), and it tests the working
tree, not only what is staged.

**Both gmsh versions, locally** (task 0159).  CI tests gmsh 4.12.1 (the
reference) and the gmsh `pip` installs; junction meshes differ between
them (task 0145).  Before pushing a change to junction or plate code
(`hexmesh/assembly/tee.py`, `wye.py`, `duct_tap.py`, `cube.py`,
`corners.py`, `junction_quality.py`, the block layout in `blocks.py`) or to the section
surfaces in `hexmesh/core/` and `hexmesh/sections/`, run both:

```bash
uvx nox                                   # gmsh 4.12.1, 5.0.0 and the newest: the junction tests
uvx nox -s tests-gmsh412 -- -k tee        # one session, your pytest arguments
```

Each session keeps its venv under `.nox/` (git-ignored, about 0.5 GB
each).  Without arguments they run `JUNCTIONS` in `noxfile.py`: the tee,
equal-tee, wye, duct-tap, branch-grading, junction-quality, PCF-junction
and unit tests, at `-n 2`.  (`pip install nox` works too, in place of
`uvx`.)

**What CI runs, and what the local check runs.**  CI (`.github/workflows/tests.yml`)
runs the suite on Linux, macOS and Windows, and on Linux with gmsh
4.12.1.  A push that changes only records (decisions, tasks, integration
notes, `docs/RESEARCH.md`, `CHANGELOG.md`) runs lint and one Linux job
with the tests that read them, a few minutes instead of about 45
(decision 0066).  A push that changes only records and user pages (the
README, `CONTRIBUTING.md`, `docs/*.md`, the guide and gallery pages, the
validation READMEs, images under `docs/`) runs lint, one Linux job with
the tests that read a page, and the docs site's build (decision 0071).
Anything else, `docs/site/` included, runs everything.  `python3 tools/ci_changes.py --base origin/main` says which
your branch gets.  One check, `tests passed`, says whether the run is
good.  macOS runs on a full push but outside that check (decision
0083): GitHub's macOS runners were often short.  A macOS failure gets
a task, and a release needs macOS green.  CI doesn't run OpenFOAM (decision 0055).  OpenFOAM runs in the
**local check**, about 5 minutes with Docker (below).

**The weekly newest-gmsh run** (`.github/workflows/gmsh-newest.yml`,
task 0260) tests gmsh's newest release, pre-releases and versions past
the `<6` bound included, every Monday.  It never gates a push.  Its
summary names the gmsh and OCC versions.

A red weekly run means a new gmsh changed something.  Record what
changed in `docs/integrations/gmsh.md` and raise it with design.  It
blocks nothing, and GitHub mails it to whoever last changed the
schedule.  To run it by hand: `gh workflow run gmsh-newest.yml`.

The local check:

```bash
python3 tools/local_check.py              # every step
python3 tools/local_check.py --order      # and the MMS k = 2 levels (an order per fitting)
```

It first checks that every Python file parses at the oldest supported
Python (`requires-python`, with the `dev` extra's ruff): syntax newer than
that fails here rather than in CI's oldest job.  The lint and the type
check follow, as CI runs them.  Then it runs the
OpenFOAM runner and recipe tests; the volunteer try-out
(`prepare`, `run`, `collect`, `check`); every fitting's coarsest MMS
level, compared with its stored values; every volunteer card against
its driver; and each export check's coarsest level, when its image is on
the machine.  It writes nothing to the cases' `results.json`.  The
runner is `HEXMESH_OPENFOAM`, or Docker's OpenFOAM if `docker` answers;
with neither, the OpenFOAM steps say "skipped" (`--require` makes that a
failure).

**When to run it:** before a push that changes `hexmesh/study/`, the
OpenFOAM writer (`hexmesh/assembly/_output.py`) or `validation/`.

**Before every push:** `python3 tools/local_check.py --before-push`
(task 0256), on what your branch changes since `origin/next`.  It runs
the syntax, lint and type steps; a missing ruff or mypy fails and names
`python3 tools/dev_setup.py`.  Then it checks every relative link in
the records and user pages you changed.

If the push changes `docs/site.py`, `essens.yaml` or `docs/site/`, or
adds or renames a Markdown file, it builds the docs site into a
temporary folder (task 0265), about 3 minutes here.  A new file can
take a page's name, and only a real build sees that.  Without Essens,
or with one older than the site needs, the step passes and says CI
builds the site.

If a `results.json` or `case.json` changed, it checks that the file is
as `stored.dumps` writes it.  It also checks that the graphs, sheets
and the agent's validation summary made from it are current, naming
the command that fixes a stale one.

Then it runs the tests for what the push changes.  A record-only push
runs the record tests, about 10 s, and a docs push the docs tests,
about a minute.  A push that changes `hexmesh/`, `validation/` or
`tests/` runs the whole fast suite, about an hour here at `-n 4`.  Any
other push (workflows, tools, `pyproject.toml`) runs `tests/project`,
about 7 minutes.  It stops if another pytest is running.
For a push that changes the paths above, the OpenFOAM steps follow.
`--no-suite` leaves the suite out.

The same `core.hooksPath` as above enables a **pre-push hook** that runs
`--before-push` on the pushed files and stops the push if it fails.
`git push --no-verify` skips it once.

Questions about the code are welcome as issues too.

## The docs site

The Markdown files are the docs: GitHub shows them as they are, and a
website is built from them (decision 0049).  Write plain Markdown; the
site needs nothing else.  To build and preview it you need Essens
0.1.9 or later on your `PATH`: the `essens-v0.1.9-linux-x64.tar.gz`
release archive (the `essens` binary at its root), the version the docs
workflow pins (`.github/workflows/site-build.yml`).  `docs/site.py` stops with
a message if your `essens` reports an older version, and says whether
it is a release or a source build (`0.1.9+dev.<commit>`).  A source
build's behaviour isn't the release's, so build with the archive
([docs/integrations/essens.md](docs/integrations/essens.md)).  The code
blocks are coloured with Pygments (`pip install pygments`; pytest
brings it too); without it they stay plain and the build says so.

```bash
python3 docs/site.py                        # builds build/site/ (about 20 s)
python3 -m http.server -d build/site 8000   # then open http://localhost:8000
```

The build fails on an Essens error and on a broken relative link or
anchor, so run it after moving or renaming a heading or a file.  CI
builds and checks the site on every push to `next` and on pull
requests, and deploys it to <https://sigveka.github.io/hexmesh/> when
`main` moves (the `docs` workflow).  A failed `docs` run doesn't block
`main`, but fix it before the next promotion.  Its *Build and check*
step's log lists each broken link as `page: link`, and each Essens
error as `document:line: kind: message`.  A pull request from a fork
skips the build, with a notice: it can't read the token that fetches
Essens.  Two
things that show in the site but not on GitHub:
- a `<word>` in prose is read as HTML (GitHub hides it): put
  placeholders in a code span, `` `<fitting>` ``, or write *fitting*;
- `[[name]]` is an Essens cross-reference: quote it in a code span.

The page around each document is the layout `docs/site/page.html.layout`.
The look is Essens's stylesheet with hexmesh's profile on top,
`docs/site/hexmesh.css`, and the mark `oh-mark.svg` (decision 0065).  If
you change a colour there, keep `tests/project/test_docs_site.py`
passing: every text colour must reach 4.5:1 on its grounds, in light
and dark.  Equations are MathML, which the browser typesets.
`docs/site.py` holds the sidebar's order.

The gallery's pages, pictures and the README's generated blocks (its
numbers and the validation table) come from `docs/gallery/build.py`
(`--markdown-only` rewrites the text alone).  The README's animated
hero comes from a real run, `docs/gallery/hero_run.py`: a
chtMultiRegionFoam case of about two hours that `build.py --hero-anim`
then renders.

## Run a validation case

[validation/README.md](validation/README.md) is the guide: what to
install (OpenFOAM in Docker is enough), what each case costs, how to
run one, read its verdict and send the results back.  To add a case,
[validation/MAINTAINING.md](validation/MAINTAINING.md#adding-a-case)
describes the driver interface every case implements: a case gives its
levels, its six stages (mesh, setup, run, extract, evaluate, plot) and
its gates, and the shared tools do the rest.

Some validation cases need more computing power than we have: a single
level can take hours on several cores.  If you have access to a cluster,
[validation/VOLUNTEERS.md](validation/VOLUNTEERS.md) lists what's on
offer and what each level costs (cores, memory, disk, wall time).  It
takes five commands, and you send back one small file, which we check
mechanically and merge with your credit.  Contributed results are under
the project's BSD-3 licence.

## Making a release

[docs/RELEASING.md](docs/RELEASING.md) is the checklist: CI, the
version, the CHANGELOG, the quick validation checks, the gallery, then
the tag and the GitHub release, which the maintainer approves.

## Licence

hexmesh is under the [BSD 3-Clause licence](LICENSE).  By contributing,
you agree that your contribution is licensed under it as well.
