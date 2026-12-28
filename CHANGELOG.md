# Changes

## Unreleased

## 1.0.0 (2026-12-28)

The first stable release (task 0236): from here, nothing promised
breaks until 2.0 ([Stability](docs/STABILITY.md)).  Since 0.9.0:
vessel heads and closed vessels, gmsh 5 supported, networks read from a
centreline graph, `checkMesh`'s skewness reported by `mesh()`, a wye
refused when its meshed cells fall below 0.1, four application
examples, and the docs finished for 1.0.  New names outside the promise
are marked so.

Nothing breaks.  Saved descriptions are still version 4.  The surface
changed by two error codes added and clearer help texts.  The meshes of
the examples are unchanged but for two changed on purpose:
`junction_walls`' wye (45°, was 30°) and the pot still, which gains its
pot.  `mesh()` now refuses a wye it built before, when its meshed cells
fall below 0.1 (*Fix*, task 0281).

**Example: the pot still gains its pot** (task 0278).  It now starts
at a 1.6 m copper pot: a 2:1 ellipsoidal `Head` below, a 0.8 m body,
and a shoulder of four cone `Reducer`s rising into the swan neck.  The
outer cone is the flattest the quality limits allow (70° off the axis:
non-orthogonality 69.9°).  One open port, `spirit`, where there were
two: the `neck` inlet is gone.  The parts are labelled `bottom`, `pot`,
`shoulder_1` to `shoulder_4` and `neck`.  99 328 cells (92 352 before);
`checkMesh`: Mesh OK.  The gallery's cut-away shows the pot.  It no
longer meshes at `order=2`: a `Head` refuses it (task 0273).

**Fix: `write_centrelines` names a `Head`** (task 0278).  A network
closed by a head raised a `KeyError`; it now raises `ReaderError`
naming the head, as for the other fittings the format can't hold.

**Measured: optimised block corners in the junctions** (task 0271;
nothing changes).  Moving each junction's free block corners before
gmsh, deterministically, with ports and walls fixed, lifts the reducing
tees' worst cell at every density (r/R 0.5: 0.258 → 0.396) and the
equal tee's a little.  The wyes gain at `n_arc` 4 and 8 but not at 16,
where the moved 120° wye folds.  Raising the block corners' own scaled
Jacobian lowers the meshed minimum on every wye.  At 40–350 s per
junction it is no option for `mesh()`; the reducing tee's moves suggest
a placement rule.  `benchmarks/corner_probe.py`; RESEARCH §4.10.

**Internal: GitHub's traffic numbers kept** (task 0274, decision 0088).
A daily workflow, `traffic.yml`, commits the repository's views, clones,
top paths and referrers to a `traffic` branch, with a per-day
`series.csv` (`tools/traffic.py`), so they outlast GitHub's 14 days.  It
needs the secret `TRAFFIC_TOKEN`; without it, it ends with a notice.
`docs/RELEASING.md` says how to read it.

**New: `hexmesh check --blocks out.vtk`** (task 0272).  It writes every
fitting's blocks, before meshing, as a VTK file for ParaView: one cell
per block, with its fitting, type, material, cell counts and worst
corner scaled Jacobian.  The check names the worst block.  gmsh doesn't
run.  A junction's blocks are its layout; a sweep's, its section patches
between stations.  Not promised for 1.0: the manifest marks the option
`"promised": false`.  *What to watch* shows how to read it.

**Fix: `mesh()` refuses a wye whose meshed cells fall below 0.1**
(task 0281, decision 0090).  A wye that meshed in 0.9 may now be
refused, with `meshed_sj_below_minimum`, the fitting, its angle, the
value and a hint.  Why: the wye's predicted quality comes from its
block corners and misses the meshed cells by up to 7×.  A 120° wye
with many radial cells reached a worst scaled Jacobian of 0.06 at
`n_arc` 12, and 0.004 at 32, with no warning; finer, its wall
projection folds.  What to change: fewer radial cells against `n_arc`
(at 120°, single layer: at most 10 at `n_arc` 8, 6 at 16, 4 at 32), a
smaller `n_arc`, or for a wye under 45° a wider angle (a 30° wye stays
near 0.065 at any density).  There is no warning tier for the wye's
meshed cells: every gallery wye is at 0.13–0.2, its layout's ceiling
until the redesign.  The check costs about 1 % of `mesh()`.

**Example: `junction_walls` with a 45° wye** (task 0280).  Its wye was
30°, and OpenFOAM `checkMesh` failed the example on the crotch's wall
cells (skewness 4.53).  At 45° it passes: skewness 3.27, `mesh()` gives
no skewness warning, and the worst cell's scaled Jacobian rises from
0.065 to 0.133.  18 656 cells (16 576 before); the tee is unchanged.

**Docs: a least-squares gradient on junction cells** (task 0277,
decision 0089).  *What to watch* gains "Junction cells want a
least-squares gradient": OpenFOAM's `Gauss linear` gradient loses order
on a fitting's skewed cells, and hexmesh's manufactured solutions
measured `pointCellsLeastSquares` recovering it (the miter from 1.14 to
1.67, the tee with shells from 1.07 to 1.51), but not the sloped wall's
error.  *Your first simulation* points to it.  The validation cases keep
`Gauss linear`.

**Measured: why the wye's crotch fails `checkMesh`, and the widest wye
at density** (task 0276; nothing changes).  At the crease, each layer's
crease lies further downstream than the one inside it, so the wall cells
there shear by cot(angle/2).  As `n_arc` rises, `checkMesh`'s skewness
climbs to 2.5 cot(angle/2) and stops there.  So a shelled wye of 64° or
wider passes at any density; a narrower one fails once refined (70°
bare).  None of `n_split`, the crotch's corner placement or its edge
grading passes 45° at `n_arc` 8, 12 and 16, shelled and bare.  And
`Wye(angle=120)` loses quality as its wall cells shrink: below 0.1 past
`n_arc` 10 in one layer at `n_radial` = `n_arc` / 2, then the wall
projection folds and `mesh()` raises.  Nothing warns before that.
`benchmarks/wye_crotch.py`; RESEARCH §7.21b.

**Quality: checkMesh's skewness** (task 0275, decision 0089).
`mesh()` measures OpenFOAM `checkMesh`'s face skewness on every face,
interior and boundary.  Past 4, where `checkMesh` fails a mesh, it warns
(`fitting_quality_warning`) and names the fitting, with a hint for a
wye.  `hexmesh build` shows the largest beside its quality line.  The
shipped `junction_walls` example now warns: its 30° wye gives 4.53, and
`checkMesh` fails it.  The cell centres in the non-orthogonality
measure now use OpenFOAM's estimate (the mean of the face centres, not
of the vertices): the angles move in the fifth digit or beyond.

**Fittings: vessel heads, and closed vessels in the gallery** (task 0273,
decision 0087; not promised for 1.0).  `Head("hemispherical" |
"ellipsoidal_2_1" | "torispherical")` closes a pipe:
`asm.add(outlet, Head(…))` closes an outlet, and
`asm.prepend(Head(…))` the inlet.  Every layer continues as a shell of
constant thickness, on the exact offset surface.  A network may now be
closed, with no open end.  Only a hemispherical head meshes at order 2.  The gallery gains two insulated storage
vessels: a 4 m sphere (two heads) and a tank with 2:1 heads.  *Building
networks* has a section on heads.

**Measured: a vessel head on the pipe's own face** (task 0270, a
prototype; not public).  Six blocks per layer close a pipe on its O-H
face: all hex, conformal with the pipe, the walls on the exact
hemispherical, 2:1 ellipsoidal or torispherical surface.  With the inner
block fitted to the profile, the worst cell is 0.577 (0.554 for the
torispherical head).  `Assembly.prepend` now also takes a fitting with
no outlet, which closes the start: a drum is head, straight, head, and
two heads on the start interface make a sphere.
RESEARCH §14.4 has the table.

**Quality: where the irregular edges are** (task 0269; not promised for
1.0).  `hexmesh irregular NETWORK` meshes a network in memory and lists,
per fitting, the lines where more or fewer cells meet round an edge than
a grid's 4 (2 on the boundary).  It gives the worst cell next to each
line, and the lines the fitting's worst cell touches; `--json` for
agents.  In Python: `hexmesh.assembly.irregular.irregular_lines(asm)`.
*What to watch* shows the example tee's lines.

**Measured: the wye and tee against a published table** (task 0268).
`benchmarks/junction_moola.py` scores hexmesh's wyes and equal tee on
the corner scaled Jacobian at Moola et al.'s (2026) bifurcation angles.
The tee matches theirs (0.58 against 0.60); the wyes' worst cells are
four to five times lower (0.16 against 0.63–0.74), at the hub's
irregular edges.  The table is in RESEARCH §4.5.

**Interchange: networks from a centreline graph** (task 0267, decision
0085; not promised for 1.0).  `hexmesh.interchange.read_centrelines`
reads a graph of nodes with radii and edges (JSON, the length unit
stated) into a network model.  It chooses a `Tee` or a `Wye` at each
junction by its angles, a `Reducer` where the radius changes, and
splines where an edge turns.  `split_junctions=True` splits a node of
four legs or more.  `write_centrelines(asm)` writes an assembly's graph,
and the round trip is stable.  The guide's *Reading centreline graphs*
shows a VMTK conversion.

**Studies: one mesh layout, many shapes** (task 0266, decision 0084;
not promised for 1.0).  `"layout": "fixed"` in a study file makes
preflight refuse, before meshing, a sweep whose variants don't share one
topology key, naming the parameters that differ.  `hexmesh study
warm-start` starts one variant's OpenFOAM case from another's solution,
cell for cell, and `"warm_start": true` in the `run` block chains it
through each key's variants.  Preflight reports the number of topology
groups.

**Docs: a `Switch` in the gallery** (task 0254).
`sections.duct_switch`: an H duct switches to O-H for a row of close
duct taps, then back to a graded H duct, so every fitting on the
Fittings page has a picture; the `Switch` entry says when to add one.
Fixed on the way: `hexmesh.agent`'s `describe` and `preview` failed on
a network with a standalone `Switch` (`AttributeError: run_length`); a
switch is now drawn as the straight run it is.

**Docs: a whisky pot still in the gallery** (task 0253).
`applications.pot_still`: a spirit still's swan neck, lyne arm and a
four-turn helical copper worm, with vapour and copper regions, at
illustrative dimensions.

**Docs: an idealised bronchial tree in the gallery** (task 0252).
`applications.bronchial_tree`: Weibel's symmetric airway model, from
the trachea through five generations of splits to 32 outlets, each
split a wye then a reducer, built in one loop over generations.

**Docs: a race engine's two ends in the gallery** (task 0251).  Two
applications for an illustrative inline four: `exhaust_header`, a 4-2-1
header with four equal-length primaries, a megaphone, and fluid, steel
and heat-wrap regions; `intake_plenum`, a rectangular plenum fed by a
round throttle body, with four round runners leaving through duct taps.

**Writing into a missing folder is one clear error** (task 0233).
`write` and `write_openfoam` into a folder that doesn't exist raise an
`AssemblyError` (code `write_folder_missing`) naming the folder, before
any meshing.  Before, `write_openfoam` failed on a temporary file and
`write` with gmsh's "Unable to open file".

**gmsh 5 supported** (task 0258, decision 0082).  hexmesh runs on gmsh
4.12 to 5.x, and the dependency is now `gmsh>=4.12,<6`.  The whole test
suite passes on 4.12.1 and on 5.0.0.  `write()` writes MSH 4.1 on every
gmsh: gmsh 5.0 made 4.2 its default.  An older revision you set in
`Mesh.MshFileVersion` (2.2, say) is kept.  `hexmesh doctor` says
"supported: 4.12 to 5.x".  Meshes from gmsh 5.0.0 equal 4.15.2's to
rounding.  Against 4.12.1 the nodes move as they already did on 4.15.2:
- up to 0.4 % of the pipe radius at tees, wyes and plates;
- 7.5 % at the duct taps of `hvac_branched`.

hexmesh 0.9.0 runs on gmsh 5.0 too, but its `write()` gives MSH 4.2
there.  Install `gmsh<5` beside 0.9.0 if a reader needs 4.1.

**Docs: why hexmesh, next to gmsh 5** (task 0263).  gmsh 5 sweeps
pipes and bends as hexes by itself, layers included.  A tee's junction
still gets tetrahedra and pyramids.  *Why hexmesh?* now says both, with
the quality numbers.  The table is in `docs/integrations/gmsh.md`.

**Development: the check before a push builds the site when a push can
break it** (task 0265).  `local_check.py --before-push` has a new step,
w.  It builds the docs site into a temporary folder when a push changes
`docs/site.py`, `essens.yaml` or `docs/site/`, or adds or renames a
Markdown file.  Two new files with the same name failed the site build
on `next` while every local check passed.  Without Essens the step
passes and says CI builds the site.

**Development: macOS no longer holds up `main`** (task 0264, decision
0083).  macOS still runs on every full push, but in its own job outside
the `tests passed` gate: GitHub's macOS runners were short for days,
and a job that never got one failed every gate.  `tools/promote.py`
leaves macOS out, prints each macOS job that failed or got no runner,
and says to open a task for a failure.  `promote.py --release` needs
macOS green, for the commit to be tagged (docs/RELEASING.md).

**Development: working with an agent** (task 0257, decision 0081).
`CLAUDE.md` now holds only rules for every developer.  A maintainer's
machine rules go in a git-ignored `CLAUDE.local.md`.  Five Claude Code
skills under `.claude/skills/` run the scripts for the common jobs:
coding, design, the check before a push, pushing and promoting, and
recording tool behaviour.  `.claude/settings.json` allows only commands
that change nothing.  CONTRIBUTING says how to set up an agent session.

**Development: setup in one command, and a check before every push**
(task 0256, decision 0081).  `python3 tools/dev_setup.py` makes a
`.venv` with the `dev` extra's pins, turns on the hooks, and reports
gmsh, Essens, an OpenFOAM runner and `gh`.  `python3
tools/local_check.py --before-push`, which the pre-push hook now runs,
adds three checks to the syntax, lint and type steps:
- the links in changed records and pages;
- the files derived from a changed `results.json` or `case.json`;
- the tests for what the push changes: the whole fast suite when it
  changes `hexmesh/`, `validation/` or `tests/`, fewer for records,
  pages or tools alone.

A missing ruff or mypy now names the setup script, and `.venv`'s are
used when the running Python has none.

**Development: the docs site on Essens 0.1.9** (task 0262).  The site
build, `docs/site.py` and CONTRIBUTING pin Essens 0.1.9, so a local build
and CI's use the same release.  The site is unchanged: 449 pages, every
anchor as before.

**Development: a weekly run on gmsh's newest release** (task 0260).  A
scheduled workflow, `gmsh-newest.yml`, runs the fast suite every Monday
on the newest gmsh, pre-releases and versions past `<6` included.  It
doesn't gate pushes.  A new gmsh shows up in the week it appears, not at
the next red push.

**Docs: every validation case in the cases table** (task 0255).  The
table in `validation/README.md` lists all 16 cases and all 4 export checks.
It is generated from each `case.json`, by the command that writes the
scorecard; before, it was written by hand and listed 12 cases and 1 check.
`case.json` takes an optional `subject` and `run_time`, and the sheets
read their quick time from it.

**Docs: try it without installing** (task 0239).  An *Open in Colab*
badge in the README, the guide and *Installation* opens
`docs/notebooks/try-hexmesh.ipynb`.  The notebook meshes the README's
insulated tee in a browser, in about a minute, and shows the predicted
count, the equal meshed count, the quality report and a picture.  A
test runs its code with the repository's hexmesh.

**Docs site: Essens marks the section being read** (task 0232).  The
site builds on Essens 0.1.7, which marks the current entry in *On this
page* itself.  hexmesh's marking script is gone.  A short script keeps
the marked entry in sight in a long TOC, until Essens does that too.
Old `API.md` and guide anchors land on the site.

**Docs: pictures in dark mode** (task 0240, decision 0077).  Every
generated picture has a dark twin beside it, `name-dark.png` (or
`.svg`), and the pages show the two as a `<picture>`, so a reader in dark
mode sees no white panels, on GitHub and on the site.  The twins are:
- the gallery's renders, the validation meshes, the guide's figures and
  the PCF preview;
- each case's graphs, gate charts, sketches and flow pictures.
The light pictures are unchanged.  The dark set adds 17.3 MB, against
22.8 MB for the light.

**Docs: the README as a front page** (task 0250, decision 0080).  It
says who hexmesh is for and opens its validation table with the counts.
Each result is at most 15 words, from a new optional `headline_short` in
`case.json`.  Install, validation, development and the stability policy
are short sections linking their pages.  The policy moved, word for
word, to its own page, [Stability](docs/STABILITY.md).  The script's
heading is now *A short script, one checked mesh*.

**Docs: the site before 1.0** (task 0249, decision 0080).  A search box
in the header finds pages and headings, the API's entries among them,
without leaving the site.  Each page has a description and link-preview
tags, so a shared link shows its summary and picture.  The home page's
title is `hexmesh`.  A wrong address gets the site's own page with links
back, and the site has a sitemap.  The README's feature table is a list,
and links name what they open, not a file.

**Behaviour: the `hexmesh` command's errors and its example** (task
0248).  A mistyped command names the nearest one: `hexmesh estimat`
says "did you mean `estimate`?" (new code `cli_command_unknown`).
`validate` still runs but isn't listed.  A missing network file says
where it was looked for, not Python's `[Errno 2]`.  `advise` without
`--inputs` prints the smallest inputs file.  The shipped `example`'s
outlets are named `main_end` and `branch_end` (were `port4`, `port5`),
so its patches and groups have those names.  The help of `--spec` and
`advise --inputs` says each takes a JSON file, and what it holds.

**Docs: the `hexmesh` command's chapter before 1.0** (task 0248).  It
opens with real output, and *The advisor's inputs* lists every field
with its unit, default and allowed values.  The agents' material
comes after.

**Docs: the volunteer page before 1.0** (task 0247, decision 0080).  A
*Volunteer run result* issue form takes a `.contrib.json` and applies
the `volunteer-run` label; the page, `run` and `collect` point to it
(before, they asked volunteers to label an issue, which only a
maintainer can).  The page names Discussions for questions, gives one
command per step, says what each open level settles, and keeps each
cost to one line, with how it was found listed below.

**Docs: the API reference before 1.0** (task 0246, decision 0080).  The
Tee's and `PipeSpec`'s parameters are grouped by use; required
parameters say so; the duct tap's `margin`, `dome` and `sheet` and the
wye's counts say what they shape.  The index's summaries say what each
name is for, without record numbers, and every *Background* line links
its records.

**Docs: the validation pages before 1.0** (task 0245, decision 0080).
Each case's sheet gives the command for its quickest level and shows its
flow before the charts, then marks where the maintainers' notes begin.
Verdicts and gates are in words, with no record numbers.  The scorecard
has a *Result* column and names each tightest gate in words (an optional
`gate_labels` in `case.json`).  The maintainers' sections moved to
`validation/MAINTAINING.md`.

**Docs: the gallery before 1.0** (task 0244, decision 0080).  Each
Validation entry says what the case found (its headline) and shows its
flow first, where it has one; every picture there has alt text.  Each
example links its source on GitHub.  The tee's note says which quantity
passes and which misses.  The footer names a clean commit: `build.py`
refuses a dirty tree unless given `--allow-dirty`.

**Docs: the user guide before 1.0** (task 0243, decision 0080).  The
guide opens with what hexmesh saves and one learning path, with measured
times; each path page ends with where to ask; *Your first simulation*'s
seven case files are a folder to copy (`docs/guide/first-simulation/elbow/`);
the glossary has *Material interface*.

**Docs: the API reference after review** (task 0233).  The wye's figure
is a true top view (it was mirrored), and the figures name the outlets
as the API does (`run`/`branch`, `left`/`right`), looking downstream.
Signature blocks write a keyword-only `*` on a parameter's line, not
alone.  The *Fittings* page opens with a table of the fittings and their
gallery pictures.  Every public name has an entry or a table row of its
own, and every index row a description.

**Export: second-order meshes in Nek5000** (task 0189, decisions 0057
and 0058).  A new export check, `validation/exports/nek/`: hexmesh's
Hex27 mesh, written as gmsh MSH 2.2, reaches Nek5000 v19.0 through Nek's
`gmsh2nek` with its boundaries, a periodic pair and its curved edges.
Nek then solves the start-up of Poiseuille flow at polynomial orders 3
to 9, against the exact series.  A pinned Dockerfile builds Nek;
`docs/integrations/nek.md` records the build fixes and what `gmsh2nek`
needs.  A CI test checks the MSH 2.2 Hex27 file.

**Docs: the tee's fixed-wall level in *What to watch*** (task 0188).
The wall-cell lesson now cites the tee's first level built with the wall
cell held (y⁺ 23.5, friction +1.9 %), as the agent file's lessons do.

**Validation: the tee in your own solver** (task 0200, decisions 0063
and 0075).  `python3 -m validation bundle junction_loss --level
fixed_div_a_q0.6_k1` builds the tee's bundle with example samples, and
`compare` judges another solver's tee.  The tee reports the flow each
run realised (a new `flux` column in its `ports` samples) and gates its
Re within 1 % on the gated level.

**Validation: the tee's flow picture** (task 0199, decision 0075).  The
tee's sheet shows the flow on the plane of its branches, from a steady
level-1 run, beside the other four flow pictures.  Every case now has
its sheet, plots and, where planned, a flow picture.

**Project: issue forms and a code of conduct** (task 0237).  New issues
start from a form: *Bug*, *My network won't mesh* (the input that fails,
and `hexmesh doctor`) or *Feature request*; questions go to Discussions.
`CODE_OF_CONDUCT.md` adopts the Contributor Covenant 2.1.

**Development: two release guards** (task 0242).  A test checks, without
OpenFOAM, that each quick validation check's driver still accepts the
options the check passes (`validation/tools/quick_checks.py` lists
them); another, that every task done since the last release has a line
here.  CI's test jobs fetch the tags for it.

**Validation: the Taylor bubble is recorded *missed*** (task 0079,
decision 0073).  At k = 2 the film thickness passes and the rise speed
misses its 5 % gate in both gated cases (−9.7 %, −8.1 %), moving away
under refinement.  The measurement (Nogueira et al. 2006, Table 1)
gives one U_B for every viscosity up to 0.111 Pa s, with no
uncertainty; against Viana's correlation U_B is −0.9 % and −3.7 %.  No
k = 3 is offered.

## 0.9.0 (2026-12-13)

The last release before 1.0 (task 0236).  It removes what decision 0068
promised to remove, and from here to 1.0 the public surface changes by
fixes only.  Since 0.8.0: the `hexmesh` command prints Markdown for
people, the public API is typed, five OpenFOAM helpers are promised,
the user docs are rewritten visual first and published as a website,
and the validation has a front door, a sheet per case and a new case,
the Vattenfall T-junction.

**Breaking:** `hexmesh.io.write_openfoam_case` is removed; the CLI
prints Markdown unless given `--json` (or `HEXMESH_OUTPUT=json`); spec
files are read strictly, so an unknown key is an error; `convert`'s
`split_regions` and `keep_orientation` and `foam`'s `log` and `mounts`
are keyword-only.  Saved descriptions are still version 4.  Meshes are
unchanged except in two cases: a route over a gridded seabed (up to
2.0e-3 m in `subsea_pipeline`), and a core given `first_cell` in a spec
file, which is now graded where it was ignored.

**Breaking: `hexmesh.io.write_openfoam_case` is removed** (decision
0068, task 0236).  It was deprecated in this release cycle (below): it
wrote a case skeleton no solver runs.  Write the case as *Your first
simulation* shows (`docs/guide/first-simulation.md`);
`Assembly.write_openfoam` and `hexmesh.study.openfoam.convert` are
unchanged.

**Validation: the Vattenfall T-junction** (task 0120, decisions 0074
and 0075).  A new case, in progress: hot and cold water mixing in a
tee, as a large-eddy simulation on OpenFOAM v2406, against the
OECD/NEA–Vattenfall benchmark's measured velocity and wall temperature.
k1 (0.29 M cells, about 14 h on 4 cores) is stored and reported: the
wall temperature's mean and RMS pass their gates, the mean velocity
1.6 D after the tee misses.  The gates are judged at k2, open to
volunteers.

**Validation: results since 0.8.0.**
- The tee's loss coefficients (`junction_loss`, task 0162): *missed*.
  ξ_MGb passes, ξ_PG misses (0.605 against 0.500 ± 0.030), with the
  mesh converged (order 1.9, GCI 0.012).
- The turbulent 90° bend (`turbulent_bend`, task 0050): reported with
  two levels; all twelve gates pass at level 2.

**Volunteers: more levels open, one new tag** (tasks 0190, 0197, 0120).
The turbulent bend's level 3, the steady stenosis's k5 and k6, the
pulsatile stenosis's k4 and the Vattenfall tee's k2.  Every card runs
from the tag `volunteer-5`; contributions from `volunteer-4` and older
tags are still accepted.

**Fixed: a level stored by `python3 -m validation run --store` got a
wall time of about 0 s** (task 0120).  The store was made after the
stages; it now records the stages' own time.  No level stored before
was affected.  Also: the case summary read a "≥ 80 %" gate from the
value's smallest number, so a share of "100% of 18" showed as 4.4 × the
band.

**Fixed: the code_saturne export check runs again** (task 0229).  The
MMS case's split (task 0213) had moved what it used.  Likewise the
stenosis's quick check: `validation/stenosis/run.py --end-time` is back
(task 0236).

**Docs: the API reference, readable at a glance** (task 0231, decision
0072).  `API.md` is an index with a figure; each part has its page
under `docs/api/`.  Entries are headed by their names, with the typed
signature below and one parameter table shape.

**Docs: visual first** (task 0225, decision 0070).  A *Concepts* page,
the sidebar by reader, a figure or table in every chapter, and no
paragraph over 60 words on the user pages.  The README is shorter, and
has no *Contents* list (task 0234).

**Docs: the website** (tasks 0223, 0224, 0226, 0228, 0230, 0234,
0235).  Badges as local files, so no request leaves the site; Essens
0.1.6 with one shared `assets/`; the animated hero; code blocks coloured
at build time; *On this page* marks the section being read; a GitHub
link in the header; every reader page fits a phone.

**Development** (tasks 0195, 0210, 0212, 0227).  CONTRIBUTING opens
with a reading map; the six longest geometry functions are split into
named steps (every mesh fingerprint unchanged); a *docs* tier in CI
gated on the site build; the local check leaves no empty temporary
directory.

**Docs: diagrams, and an annotated cross-section** (task 0219, decision 0067).
- Five diagrams in the guide: which page to start with, the pipeline, a
  network as a graph, mesh to simulation, and the command's loop.
  GitHub draws them; the docs site draws each as SVG in its own light
  and dark colours.
- *Cross-sections* opens with the insulated tee's section, its counts
  labelled: the H square, the O ring, each shell's `n_radial`, one arc's
  `n_arc` cells, the four corners.

**Docs: paths to first use, and a glossary** (task 0217, decision 0067).
- The README has *Get started*: the install line, a first command, and
  each kind of reader's first page.  The guide opens with the same table.
- *Installation* starts from the wheel, shows what `hexmesh doctor`
  prints, and keeps `pip install -e .` for a clone.
- *Your first network* is shorter.  Its process pools, mesh corrections
  and second order moved to *Running studies*, *Cross-sections* (*How
  hexmesh meshes*) and *Into a solver*.
- A user glossary of 19 terms, linked with hover text at each term's
  first use in a chapter.

**Added: `hexmesh build --openfoam`** (task 0221, decision 0069).  It
writes what `Assembly.write_openfoam` writes: MSH 2.2 and
`NAME.roles.json` beside it.  The result names both files (`roles`).
Without the option `build` is unchanged.  The PCF page uses it.

**Breaking: spec files are read strictly** (task 0221).
`PipeSpec.from_dict`, and so `--spec`, takes every keyword of `core()`
and `shell()`: `first_cell` in a core used to be dropped without a word,
and now grades it.  A key that isn't known, or a required one missing,
is an error with the new code `spec_key_invalid`.  It names the key,
where it is (`core.first_cel`) and the keys allowed there; `--spec` adds
the file and the entry (`entry 2 (nominal 0.05 m)`).  A misspelt key in
a saved description now fails where it was ignored.

**Fixed: the CLI's *Next:* steps and the fitting in messages** (task
0221).
- *Next:* commands and error hints keep `--spec` and `--insulation` for
  a PCF file; before, they failed as written.
- A message names a fitting by its label, else `#n Type` (`fitting
  TEE_1 (#1 Tee), line.pcf:19`), instead of the fitting's whole repr.

**Added: five OpenFOAM helpers promised for 1.0** (task 0222, decision
0069).  `hexmesh.study.openfoam` now has an `__all__`: `set_runner`,
`convert`, `check_mesh`, `foam` and `would_invert`, the five the guide
teaches.  They are in `docs/api-1.0.json`; the rest of the module stays
unpromised.  Before freezing them:
- **Breaking:** `convert`'s `split_regions` and `keep_orientation`, and
  `foam`'s `log` and `mounts`, are keyword-only now: `foam(cmd, case,
  log="log.x")`.  Pass them by name.  Decision 0053 allows two
  positional arguments.
- Paths may be strings.

**Behaviour: `convert(split_regions=True)` keeps material names** (task
0222).  It runs `splitMeshRegions -cellZonesOnly`.  `-cellZones` made
each piece of a material in pieces its own region, `domain2`,
`domain3`…: for example insulation stopped either side of a bare valve.
The walls of such a region weren't retyped.  The guide shows
`-cellZonesOnly` too.  No validation case's regions change.

**Deprecated: `hexmesh.io.write_openfoam_case`** (task 0220, decision
0068).  It writes a case skeleton no OpenFOAM solver runs: no `0/`
fields, no `constant/` properties, and the walls aren't retyped.  It
now raises a `DeprecationWarning`, is no longer in `hexmesh.io.__all__`
or the 1.0 promise (`docs/api-1.0.json`), and will be removed before
1.0.  Write the case yourself, as the guide's *Your first simulation*
shows; `write_openfoam` and the boundary roles stay.

**Docs: your first simulation, and a PCF file without code** (task
0218, decision 0067).  Two new guide pages.
- *Your first simulation* takes the quick start's elbow to a converged
  OpenFOAM run and a picture in ParaView, with all seven case files
  shown in full.
- *From an isometric, without code* takes a PCF file to a mesh and a
  converted case with `hexmesh` commands only.  It shows the spec file
  in full, what each command prints, and how to read an error.
Both are tested from their own text.  For a material in pieces, such as
insulation stopped at a bare valve, the conversion uses
`splitMeshRegions -cellZonesOnly`: `-cellZones` would name each piece
its own region.

**Development: a fast CI run for record-only pushes** (task 0215,
decision 0066).  A push that changes only records (decisions, tasks,
integration notes, `docs/RESEARCH.md`, `CHANGELOG.md`) runs lint and one
Linux job with the tests that read them, instead of the full matrix.
Anything else, the README and the guide included, runs everything.
`tools/ci_changes.py` decides; one gate job, `tests passed`, checks that
the right jobs ran and passed, and is now the check `main` requires.
`tools/promote.py` accepts skipped jobs only behind a green gate.

**Docs: the website is live** (tasks 0216 and 0137, decision 0066).
The docs are now also a website at <https://sigveka.github.io/hexmesh/>,
linked from the README.  CI builds and checks it on every push to `next`
and on pull requests, and deploys it when `main` moves, so the site is
always what `main` holds.

**Docs: the site on Essens 0.1.5, with hexmesh's look** (task 0172,
decision 0065).  The docs site is built with the Essens 0.1.5 release.
Its look is Essens's stylesheet with hexmesh's material colours: links
in fluid blue, rules and marks in steel orange, quotes in insulation
green, on the hero image's white (and its dark ground in dark mode).
Text is in the reader's system faces.  The header carries the O-H
cross-section as hexmesh's mark, also the favicon.  Equations are MathML,
typeset by the browser, so the vendored KaTeX (and simple.css) are gone,
577 kB less in the repository.  Code blocks and equations get Copy
buttons, and headings link to themselves.  A test keeps every text
colour at 4.5:1 or better on its grounds, in light and dark.
`docs/site.py` needs Essens 0.1.5 or later and says so with an older one.

**Validation: the tee runs as stages** (task 0213).  The last case
moves to the driver interface: `junction_loss`'s `run.py` (1755 lines) is
split into `mesh.py`, `openfoam.py` and `quantities.py`, with a
`problem.json`, and its levels run as the six stages, as every other
case's do.  `python3 -m validation run junction_loss --level <level>`
runs one beside the stored one, `--stage` runs one stage, and `bundle`
gives the case to another solver.  The time-accurate levels (task 0186)
resume from their last chunk through the shared chunked run, and keep
`--max-hours`.  The steady levels run as the stored ones did, 8000
iterations averaged over the last 2400, so the driver's `--end-time`,
`--window` and `--samples` are gone.  The CLI's path for a case on its own
driver is removed.

**Validation: the contribution file only with `--contribute`** (task
0213, decision 0061).  `python3 -m validation run` on a level open to
volunteers still checks its result as the maintainers will.  Without
`--contribute`, it checks a record inside the run folder, which goes with
the folder, so nothing is left in the working folder to send.
`--contribute` writes `<case>-<level>.contrib.json` there as before.  It
is refused on a level that isn't open to volunteers, with a pointer to
`list --open`.

**Development: CI runs once per commit** (task 0161, decision 0052).
`main` is protected: it takes only a commit whose seven test jobs have
passed, admins included.  So `tests.yml` no longer runs on pushes to
`main`, only on `next` and on pull requests, which saves a second run of
about 40 runner-minutes at each promotion.

**Docs: validation needs a clone, said first** (task 0170, decision
0054).  Every page with a `validation` command says, before its first
one, that it runs from a clone of the repository: a `pip install` of
hexmesh has no `validation`.  That covers validation/README.md,
VOLUNTEERS.md, every case's sheet and the export checks' READMEs.
validation/README.md gains a Windows note (`py`, `Activate.ps1`,
`$env:HEXMESH_OPENFOAM`, `run` for `job.sh`, OneDrive, sleep), and
VOLUNTEERS.md a note to keep the machine awake.  The volunteer CLI's
hints say `python` on Windows.  A text test keeps the pages in order,
and two slow tests check that the wheel gives no `validation` and that
the documented clone workflow runs.

**Docs: the gallery in step with the cases** (task 0191).  The gallery
and README.md now list all 14 cases and 3 export checks (they showed
13 and 1, with the turbulent bend still planned).  Their API links
follow API.md's typed signatures again, and the tee, SU2 and
code_saturne READMEs show their meshes.  A test fails when the pages'
cases, statuses or counts disagree with `case.json`.  `build.py
--validation` prints an export check's README path where it writes it,
and places a new Mesh section a paragraph apart.

**The test suite in folders, and the conformance kit meshes each case
twice, not five times.**  `tests/` is grouped by subject (`core/`,
`fittings/`, `assembly/`, `io_formats/`, `interchange/`, `agent/`,
`validation_suite/`, `project/`; CONTRIBUTING.md says what goes where),
so `python3 -m pytest tests/fittings` runs one subject.  The kit's
realisation, wall-group, wall-surface and order checks shared their
meshes: they now run as one forward pass with per-fitting wall groups
and one reversed pass with the default groups, every assertion kept
(4 689 tests, from 5 214).

**The public API typed precisely** (task 0214, decision 0064).  hexmesh
ships type information, and every parameter and return of the public API
now has a precise annotation, so `mypy`, Pyright and editors check a
script's calls before it meshes.  `hexmesh.types` gives the aliases
(`Vec3`, `Vec3Like`, `JSONObject`, `JSONValue`); `hexmesh.Fitting` is
the union of the fitting classes; `Assembly.add` is overloaded, so
`run, branch = asm.add(tee)` type-checks as `TeeOutlets`.  Inputs accept
what they accepted before (a list, a tuple or an array for a point): no
call that ran becomes a type error.  API.md's signature headings are
generated from the code (`tools/api_headings.py`) and show the types.
Three had drifted: `Straight` lacked `twist`, `Bend` `stack_changes`,
`Tee` `n_radial` and `radial_grading`.  `tests/test_public_types.py` and
`tests/test_api_headings.py` keep both in step.

**Validation: a sheet for every case, a glossary and a scorecard**
(task 0199).  Each case's README opens with its sheet: the question it
asks, the conditions in plain words, the reference, the gates with the
stored results against them, and the verdict, generated from
`case.json` and the stored results (`python3 -m validation sheet
<case>`; `show` reads the same).  Terms link to the new
`validation/GLOSSARY.md` (gate, miss, V1–V4, level, observed order,
Richardson extrapolation, GCI, y⁺, flow-through and more), with their
explanation as hover text.  `validation/README.md` gains a scorecard:
every case's verdict and how close its tightest gate is to its limit.
A newcomer's reading of three sheets led to three changes.  A sheet now
shows the case's caveat under its verdict: the bend's K isn't
mesh-converged yet, and the tee's ξ_MGb passes only at the finest level.
The glossary gains *realised flow* and *precursor*.  Flow pictures are
shown for the stenosis, both bends and the helical pipe.

**Validation: gates judged at the flow a run realised; `compare` over a
series** (task 0200, decision 0063).  A gated quantity is compared with
the reference at the flow the run actually carried, measured from its
samples, for every solver, ours included: a solver whose inlet carries
less than the stated velocity (a vertex-based code's rim nodes are the
wall's) is judged on the problem it solved.  Poiseuille's gates all
still pass (extrapolated Δp +0.049 %, observed order 1.81); the bend's
realised Re is gated within 1 % (−0.16 % at its gated level).
`python3 -m validation compare <case> --level L DIR …` takes a series
of your levels and judges the gates on your levels alone, or says
"incomplete" with what's missing.

**Development: every validation case on one driver interface** (task
0213, decision 0062).  13 of the 14 cases now run as the six stages
Poiseuille introduced; the tee (`junction_loss`) follows once its
current run is stored.  Each case folder splits into `mesh.py`,
`problem.json`, `openfoam.py` and `quantities.py`, and its `run.py`
declares the levels, the stages' files and the gates
(`validation/tools/driver.py`).  `python3 -m validation run <case>
--level L [--stage S]` works for every converted case.  One shared
chunked run (`validation/tools/march.py`) resumes a stopped run and
writes each chunk's record before deleting old times, in every
transient case.  Results, `recheck` and the mesh fingerprints are
unchanged, and volunteers' tags run as before.  `validation/README.md`
now explains how to add a case.

**Volunteers: one tag and one command** (task 0206).  Every level open
to volunteers now runs from one tag, `volunteer-3`, and
`validation/VOLUNTEERS.md` teaches only `python3 -m validation`:
`doctor`, the try-out (`run poiseuille`), `list --open`, `run <case>
--level <level> --contribute`, `check`, for Linux, macOS and Windows.
The older tags (`volunteer-bend-2`, `volunteer-helical-*`) keep their
own instructions, and `check` still accepts their contributions.

**Fixed: a failed clean-up no longer stops a validation run** (task
0208).  On Windows, a run folder inside OneDrive (or under an antivirus
scan) can refuse a delete for a while (`[WinError 5] Access is denied`).
Housekeeping now retries, clears read-only attributes, and if it still
can't delete, warns and goes on.  The bend's and the tee's chunk records
are written before their old time directories are tidied, so a chunk's
time is never lost.  `python3 -m validation doctor` and `run` warn when
the run folder is inside OneDrive, Dropbox, Google Drive or iCloud
Drive.  A run folder can be moved and resumed with `run --dir <new
place>`, which also rewrites its `job.sh`.

**Development: validation cases as stages** (task 0198, decision 0060).
A validation case can now run as six stages: `mesh`, `setup`, `run`,
`extract`, `evaluate` and `plot`.  Each stage reads the files the ones
before it wrote, and is skipped while its inputs (code, `problem.json`,
arguments, files) are unchanged.  Poiseuille is the first:
`validation/poiseuille/` now has `mesh.py`, `problem.json` (the problem
in physical terms), `openfoam.py` and `quantities.py`.  Only `setup`,
`run` and `extract` know OpenFOAM, so samples written by hand or by
another solver give the same verdict.  `python3 -m validation run
poiseuille --level coarse [--stage S | --from S --to S]` runs a level, or
part of one, compares it with the stored level and prints the gates'
verdict; `--store` writes it to `results.json`.  The volunteer try-out
runs on the same stages, and its result is unchanged.

**Volunteer runs record the machine and the solver time** (task 0175).
`run` records the machine at each start (a resumed run on another node
adds one): the OS, CPU model and count, and memory; for a Docker runner
the engine's CPUs, memory, name and version; on Slurm the node and task
counts.  Nothing else is recorded: no host name, user name or paths, and
the contribution schema rejects any other field.  `collect` prints the
record before writing it, with `solve_s`, the solver's own time (the
helical pipe and the Poiseuille try-out; `null` elsewhere), beside the
unchanged `wall_s`.  `--no-machine` leaves the record out; `--machine`
is still the credit's label.  Older files pass `check` with a note.

**Volunteers off Linux: peak memory measured, files written with LF**
(task 0174).  On Windows and macOS, a volunteer run recorded its peak
memory as "not measured": the meter needed Linux's `/proc` and so never
started.  It now samples the run's Docker containers (`docker stats`)
on every platform, adds the host processes where `/proc` exists, and
says in `peak_memory_how` which parts it measured.  Generated files
(results, Markdown, JSON, job scripts, the gallery's) are now written
with LF line endings on every platform, so regenerating them on Windows
no longer rewrites whole tracked files; a new architecture test keeps
every text write naming its line ending.  The test that marks tests
running POSIX tools now also sees an argv a test hands to library code.

**Development: a lint with a ratchet** (task 0209, decision 0062).
ruff's pyflakes (`F`) and bugbear (`B`) rules now run on `hexmesh`,
`validation`, `tools` and `tests`: in CI's new `lint` job, in the local
check's step `l`, and in the suite.  The first sweep found 317 findings
and fixed 93.  The other 224 come from two rules, listed in
`pyproject.toml` with their reasons: B905, and B023 in nine files.  It
found one real bug: an
interchange file whose bend has a bad corner point raised `NameError`
instead of `bend_geometry_invalid`.  Nothing else changes for users.

**Type annotations, checked; `py.typed`** (task 0211, decision 0062).
All of `hexmesh` now passes mypy with `check_untyped_defs`, at Python
3.11, in CI's new `typecheck` job and the local check's step `t`.  The
package ships `py.typed`, so your type checker reads hexmesh's
annotations.  `SplinePipe(points=…)` and `Drum(nozzles=…)` now say
they take any sequence, as they always did (they used to say `tuple`).  The sweep took 590 errors to zero (438 of them in `core`,
`sections` and `assembly`).  It found three bugs, now fixed with tests:

- a network model with an unplaced port (`add_port(None)`) on a pipe,
  fitting or junction failed in `build()`, `build_pieces()` and the
  model operations with numpy's `ValueError`.  It now raises
  `AssemblyError` with the new code `part_position_missing`, naming the
  part;
- a tee junction without a centre point failed in `build()` with a
  `TypeError`.  It now raises `junction_points_missing`, as set-ons and
  Y pieces did;
- `advise`'s calibration (`agent._calibrate`) failed with a `TypeError`
  when a quantity's error changed sign between the finest levels.  It
  now reports that level out of range, with no extrapolation.

The OpenFOAM readers in `hexmesh.study` (`check_mesh`, `read_zone`,
`read_patch_faces`, `read_patch_values` and the list reader) raise
`ReaderError` with the new code `openfoam_output_unparsable` for a log
or file they can't parse.  They used to raise `AttributeError` on
`None`.

**Development: a mesh fingerprint that holds across platforms** (task
0207).  A volunteer's contribution now carries fingerprint format 2: the
topology hashed exactly (physical names, node tags, elements), and per
physical group the node count and the sums of x, y, z, x², y², z², xy,
yz, zx, compared within 1e-9 of the mesh's size.  Format 1 rounded
coordinates to a 1e-12 grid, so a coordinate that differs in its last
bits between two platforms could flip.  `check` still reads format 1
(the tags before `volunteer-3`); when its hash differs, a maintainer who
meshed the level on the contributor's platform can accept it with
`python3 -m validation.volunteer check --merge --accept-mesh-from
PLATFORM --by NAME --why TEXT`, which the merged level records.

**Documentation: the user guide is split into chapters** (task 0205).
`docs/GUIDE.md` is now a one-screen entry with a learning path and an
"I want to…" index; the content lives in `docs/guide/` (install, first
network, networks, sections, solvers, plant data, studies, the command,
what to watch, examples, limitations), in that order on the docs site.
Old links to `GUIDE.md#…` land on a "moved sections" table.  The
chapters are tightened (8 791 → 8 134 words): reference detail lives in
`API.md`, with links, and facts only the guide held moved there.

**The validation cases have one front door: `python3 -m validation`**
(`py -m validation` on Windows; task 0203, decision 0061).  In a
checkout:
- `python3 -m validation` shows where to start;
- `doctor` checks Python, NumPy (a warning on NumPy 1, since pip gives
  volunteers NumPy 2), gmsh, the OpenFOAM runner, free disk and cores,
  each problem with its fix.  It tells a stopped Docker from a missing
  one, and an OpenFOAM of the wrong version from none;
- `list` shows every case, its verdict and where each level runs (here,
  try-out, open to volunteers, contributed by whom); `list --open` shows
  the levels open to volunteers, cheapest first;
- `show <case>` shows a case's sheet: verdict, gates, levels, the command
  for each;
- `run <case>` runs the cheapest level (`--level`, `--np`, `--contribute`)
  as stages, resumes when rerun, and ends with the verdict.  When the
  OpenFOAM it finds is the wrong version, it uses Docker with the
  card's image;
- `check <file>` checks a contribution; `dev` holds the maintainers'
  tools (`docs`, `recheck`, `plots`, `summary`, `local-check`).

Output is Markdown with a **Next:** block, as for `hexmesh`; `--json`
gives the envelope.  `python3 -m validation.volunteer …` keeps working,
and its `list`, `info`, `check` and `docs` name the new command.
`VOLUNTEERS.md` opens with the help-wanted table of open levels.  Its
step-by-step guide keeps the tagged release's commands, which work in a
clone of that tag.

**Breaking: the CLI prints Markdown for people by default; pass `--json`
(or `HEXMESH_OUTPUT=json`) for the envelope** (task 0204, decision
0061).  Scripts and agents that read `hexmesh`'s stdout as JSON must add
`--json`; with it, every command prints the envelope exactly as before.
`manifest` and `schema` still print JSON, and the manifest's
`invocation` says to pass `--json`.  For people the `hexmesh` command
is rebuilt:
- `hexmesh` alone shows a start-here screen: what it does, three
  commands to try on `example`, a small network shipped in the package,
  and the docs link;
- every command's help has its purpose, its arguments in plain words
  and examples;
- every command prints Markdown (tables, lists, `code`) that pastes
  into an editor, an issue or an email, with colour only on a terminal
  (never with `NO_COLOR`), and ends with a **Next:** block;
- errors go to stderr as the cause, the fix and the command to run;
  `--debug` adds the traceback;
- **`hexmesh check`** is the new name of `validate`, which keeps working;
- **`hexmesh doctor`** checks Python, gmsh (importable, version 4.12 or
  newer), the optional extras and temp space, each problem with its fix;
- **`hexmesh study`** runs parameter studies; `hexmesh-study` keeps
  working and says the new name;
- `advise --out table.json` writes the resolution table for `apply
  --table`, and `apply --out` writes the description;
- `build` reports the mesh quality (worst minSICN) for people.

**Fixed: under NumPy 2, numbers went into OpenFOAM text as
`np.float64(…)`** (task 0196).  The bend's volunteer run stopped after
its steady start: its probes were unreadable, so the first pimpleFoam
chunk wrote no rows, and reading those (a 1-D empty array) crashed with
`IndexError: too many indices`.  `hexmesh.study.openfoam.num(x)` now
writes every number the drivers and case templates put into OpenFOAM
text; a chunk that writes no rows stops with the log to read; a run
directory left by the crash resumes, keeping its steady start.  The
bend's card moves to the tag `volunteer-bend-2`.

**Development: syntax at the Python floor** (task 0194).  The local check
and its pre-push hook first parse every Python file at the oldest
supported Python (`requires-python`), with ruff's version-aware syntax
errors (`ruff==0.17.6` in `dev`).  It catches the nested same-quote
f-string that broke CI's 3.11 jobs on ce6de5f, which the stdlib's
`ast.parse(feature_version=(3, 11))` accepts.

**CI no longer runs OpenFOAM; a local check does** (task 0178).
`python3 tools/local_check.py` runs the OpenFOAM tests, the volunteer
try-out, every fitting's coarsest MMS level and each export check's
coarsest level, comparing each with its stored values, in about 3-5
minutes with Docker.  An opt-in pre-push hook runs it for pushes that
change `hexmesh/study/`, the OpenFOAM writer or `validation/`.
Its first run found stored levels that today's meshes no longer
reproduce; they are rerun: the MMS tee, tee_shells and duct taps (the
tees' fitting orders 1.03, 1.04 → 1.06, 1.07), FEniCSx's tee (errors
in the third digit) and SU2's levels (now 2000 iterations; values
within 3e-7).

**A try-out for volunteers** (task 0176).  `python3 -m validation.volunteer
prepare poiseuille try_np2` runs the whole volunteer workflow on the
coarse laminar pipe, on 2 MPI processes, in well under a minute: `list`
shows it first, `check` compares it with a stored reference, and
`--merge` refuses it.  VOLUNTEERS.md starts with a step-by-step guide built on
it, every command for Linux, macOS and Windows with what it prints, and each
command prints the next one as your system types it.

**Behaviour: a gridded seabed is interpolated bilinearly** (task 0171).
`read_bathymetry` interpolated every surface on Qhull's Delaunay
triangulation, which cuts a grid's cells along either diagonal as
rounding decides, so a route's heights differed by platform (by up to
about 2.5e-3 m on macOS in `subsea_pipeline`).  A surface whose points
are every x with every y (GeoTIFF without rotation, NetCDF, a gridded
XYZ file) is now bilinear in each cell, the same everywhere.  Routes
over such surfaces move: in `subsea_pipeline` by up to 2.0e-3 m in a
point and 2.6e-3° in a fitting's roll.  Scattered points, and a rotated
grid, keep the triangulation.  A new test builds every example on every
CI job and compares it with a stored copy, so a platform difference
fails by name.

**Fixed: a run is stamped with the code it started on** (task 0184).  A
validation level, a volunteer contribution and a study's `study.json`
recorded the hexmesh commit (and `+local`) when they were written, at
the end of a run, so a commit made while a long level ran stamped it.
They now record it at the start: the driver's start, `prepare`, and
`run`'s start.

**Validation levels record how long their run took** (task 0185).  A
level a driver stores now carries `wall_s` (seconds from its start to its
write), `cores` where the driver states them, and `solve_s` (OpenFOAM's
`ClockTime`) where it reads the log.  A volunteer's level keeps the time
measured where it ran.  `results.json` stays version 1.

**Docs: validation and export checks, apart** (task 0182, decision 0057).
An export check asks whether a mesh arrives intact in another code; it
passes or fails, with no V-category.  `fenicsx_second_order` moved to
`validation/exports/fenicsx/` as the first one.  The README, the gallery
and `hexmesh manifest`'s `validation.exports` list the checks
apart from the validation cases.  CI parses the written `.msh` 4.1 for
its groups, cell types and counts.

**Docs: `.unv`, `.su2` and `.cgns` are experimental, and checked**
(tasks 0181, 0183).  `write()` already wrote gmsh's other formats; the
README, API.md and the GUIDE now say which, and what is checked.  CI
parses `.unv` and `.su2` for their group names, hex cells and counts
(`.cgns` too where gmsh has CGNS: the pip wheel 4.15 does, the 4.12.1
build here doesn't).  Locally, code_saturne 9.2.0 reads the `.unv` and
SU2 v8.6.0 the `.su2`, and each solves laminar Poiseuille on it
(`validation/exports/code_saturne/`, `validation/exports/su2/`).  Not
checked in Fluent or STAR-CCM+.

**Docs: what our validation found, as hints** (task 0188, decision
0058).  A GUIDE section, "From our validation: what to watch":
`refined(k)` splits the wall cell (with wall functions y⁺ falls as 1/k;
fix `first_cell=` instead), OpenFOAM's first-order wall gradient by
sloped walls, the wyes' unrefined split, and two OpenFOAM starts.  The
same in `refined()`'s and `first_cell`'s docstrings, and as `lessons`
per case in `hexmesh/agent/validation.json`.

**Docs: an animated hero** (task 0192).  The README's hero opens on the
mesh, with its materials labelled, and fades into a hot front through it:
`chtMultiRegionFoam`, laminar water at Re 300, 100 minutes of simulated
time; an illustration, not a validation case (`docs/gallery/img/hero.webp`,
1.3 MB; `docs/gallery/hero_run.py`, then `build.py --hero-anim CASE`).
`hero.png` stays as the fallback.

**Docs: the hero, polished** (task 0193).  A dark-theme version
(`hero-dark.webp`, `hero-dark.png`), and stills for reduced motion; the
still is the animation's opening frame, with its material legend.  The
WebP's background is transparent, so lossy coding leaves no residue
on it (checked per frame).  `build.py --social OUT` writes the
1280×640 social-preview image.

## 0.8.0 (2026-11-18)

The API review before the 1.0 freeze (decisions 0042 and 0053): the
public surface is listed in `docs/api-1.0.json` and checked by a test,
and from here to 1.0 only fixes go in.  Before the freeze, the calls were
made readable: keyword-only arguments, plain names in place of mesh
jargon, profiles as values, named outlets, and meshing without a
`Session` (`Assembly.to_mesh()`).  Also: `scale=` on the writers, per-arc
counts on a circle, an assembly written twice in one session, fixes for
volunteer runs on Windows, a wheel and an sdist on each GitHub release,
and a volunteer command line for people.  There is no 0.7.0.

**Breaking:** arguments after the first one or two are keyword-only;
`PipeSpec.core()` and `.shell()` return a new spec; `nang`, `nrad`,
`mprg` and `mbmp` are renamed (`n_arc`, `n_radial`, `radial_grading`,
`arc_bump`) and `lc` is removed, with the error codes that named them;
`Reducer(profile=…)` takes a `Profile`; the tee's run port is `run`.
`python3 -m hexmesh.agent.schema` is gone (run `hexmesh schema`); the
modules `hexmesh.agent.advise` and `hexmesh.interchange.build` are
private (the functions of those names are unchanged);
`hexmesh.io.readers` is removed.  Saved descriptions are version 4;
older ones still load.  Meshes are unchanged.

**Calls that stay readable after 1.0** (task 0164, decision 0053).
- **Breaking: keyword-only arguments.**  A public callable keeps at most
  two positional arguments, the ones a reader understands without their
  name; the rest are keyword-only.  `Straight(length, *, …)`,
  `Bend(radius, angle, *, …)`, `MiterBend(radius, angle, *, …)`,
  `Elbow(angle, schedule, *, …)`, `Reducer(outlet, *, length, …)`,
  `Transition(outlet, *, length, …)`; `Tee`, `Wye`, `Switch`, `Closure`
  and `SplinePipe` take keywords only.  `PipeSpec(*, …)`,
  `.core(name, *, …)`, `.shell(name, *, …)`, `CircleShape(radius, *, …)`,
  `RectShape(half_w, half_h, *, n_width, n_height)`; `Assembly(spec, *, …)`,
  `add(source, fitting, *, …)`, `close(source, target, fitting, *, …)`,
  `write(path, *, dim, …)`, `check_quality(quality_name, *, …)`;
  `Drum(name, *, …)`, `Nozzle(name, *, spec, location)`, `OnHead`,
  `OnShell`; `read_pcf(path, *, …)`, `read_bathymetry(surface_path,
  route, *, …)`, `build(model, spec, *, selection, …)`; the interchange
  parts after their id; `Study(path, *, …)` and the study functions.
  `Reducer(outlet, 0.2)` becomes `Reducer(outlet, length=0.2)`.  A test
  keeps every public callable to two, apart from a listed few (the
  fitting protocol's methods, `Frame`, results users only read).
- **Breaking: `PipeSpec` is copy-on-write.**  `core()` and `shell()`
  return a new spec and leave the one they were called on unchanged, so
  a spec is safe to share: `ins = base.shell("insulation", …)` no longer
  insulates `base` too.  Code that called `spec.shell(…)` without keeping
  the result must write `spec = spec.shell(…)`.
- **Named outlets.**  `add` returns a named tuple for a fitting with
  several outlets: `TeeOutlets(run, branch)`, `WyeOutlets(left, right)`.
  It unpacks as before; `ports.branch` reads by name.  **Breaking:** the
  tee's run port is called `run`, not `main`, in `add(…, names={…})`.
- **Limits** (README *Stability*): a limit's value and level may change
  in 1.x as measurements justify; tightening one is noted under
  *Behaviour*.

**Names a reader understands** (task 0166, decision 0053).
- **Breaking: the mesh-jargon names are renamed**, with no aliases:
  `nang` → `n_arc`, `nang_w`/`nang_h` → `n_width`/`n_height`, `nrad` →
  `n_radial`, `mprg` → `radial_grading`, `mbmp` → `arc_bump`, wherever
  they appear: arguments, properties, the description's fields, the
  schema, error fields and messages, the command line's JSON.  Names
  built on them follow (`branch_mprg` → `branch_radial_grading`,
  `insulation_nrad` → `insulation_n_radial`).
- **Breaking: `lc` is removed** from `Assembly`, `Assembly.from_nozzle`,
  `build`, `NetworkSpec.to_assembly` and `to_assemblies`.  It was gmsh's
  characteristic length, which a structured mesh doesn't use: meshes are
  unchanged.
- **Breaking: error codes renamed:** `arcs_with_nang` →
  `arcs_with_n_arc`, `nang_missing` → `n_arc_missing`,
  `nang_not_divisible` → `n_arc_not_divisible`, `nrad_on_h_core` →
  `n_radial_on_h_core`, `shell_nrad_missing` → `shell_n_radial_missing`.
- Saved descriptions are version 3.  Older files still load: their
  fields are renamed and `lc` is dropped (a test loads every example as
  0.6 saved it).

**Profiles as values; a section kind** (task 0165, decision 0053).
- **Breaking: `Reducer(profile=…)` takes a `Profile`**, exported from
  `hexmesh`: `Profile.cosine(s0)`, `Profile.venturi(beta, divergent=15)`
  and `Profile.table([(s, r), …])`.  The tuple forms (`("cosine", s0)`,
  `("venturi", beta, divergent)` and the bare list of pairs) are gone: a
  tuple is a `profile_type_invalid` error whose hint gives the call.  The
  constructors check the parameters, with the codes the tuples had, plus
  `profile_fields_invalid` for a kind given the wrong fields.  A profile
  saves as `{"kind": "cosine", "s0": 0.25}`.
- Every saved `PipeSpec` carries `"kind": "concentric"` (`PipeSpec.KIND`).
  A spec without one loads as concentric; any other kind is a
  `section_kind_unsupported` error, until decision 0035 stage B adds
  pipe-in-pipe and multi-core sections.
- Saved descriptions are version 4.  Version 3 files load: their profile
  tuples become objects.

**Meshing without a Session: `Assembly.to_mesh()`** (task 0167,
decision 0053).
- `asm.to_mesh(dim=3, order=1, incomplete=False)` meshes a copy of the
  assembly in a gmsh model of its own and returns a `Mesh`, exported from
  `hexmesh`: `nodes`, `cells` and `groups` as read-only arrays (element
  types named by `hexmesh.ELEMENT_TYPES`), `cell_count`,
  `check_quality()`, `description`, and `write` / `write_openfoam`,
  which give the bytes a `Session` gives.  The assembly stays unmeshed,
  so it meshes again with other options without a new `Session`.
- gmsh starts on first use and stops when the last `Mesh` closes
  (`close()`, a `with` block, or when it's collected).  In a `Session`
  it shares that gmsh; the caller's model and gmsh's options are left
  as they were.  Not thread-safe: the GUIDE builds in a process pool.
  A `Mesh` can't be pickled (`mesh_not_picklable`); a closed one raises
  `mesh_closed`.
- `write` and `write_openfoam` outside a `Session` no longer raise
  `no_gmsh_session`: they write through `to_mesh()`, the same bytes.
  `mesh()`, `check_quality()` and the pipeline steps still need a
  `Session`; the error's hint names `to_mesh()`.
- A `Session` opened while a `Mesh` is open shares its gmsh: at its end
  it removes its own model and closes the meshes made in it, instead of
  finalizing gmsh.

**Fixed: writing an assembly twice** (task 0163).
- A second `write` or `write_openfoam` in the same session failed on a
  tee ("Surface 1 is transfinite but has 8 corners"): `mesh()` meshed
  again.  `mesh()` now runs once per option set: the same `dim`, `order`
  and `incomplete` again do nothing, and another `walls_by_fitting`
  rewrites only the physical groups.  Other options raise
  `remesh_with_other_options`: build the assembly in a new `Session`.

**Fixed: gmsh the caller started first** (task 0177).  `import gmsh;
gmsh.initialize()` before hexmesh had loaded gmsh, then `assembly.mesh()`,
raised `no_gmsh_session`; that gmsh now counts as the caller's.

**Windows: OpenFOAM commands run after meshing** (decision 0039; task
0173).  `gmsh.initialize()` (gmsh 4.15.2) replaces the process's native
`PATH` on Windows.  Every `docker` command after meshing then failed
with `FileNotFoundError: [WinError 2]`, e.g. `gmshToFoam` in the
volunteer tool's `prepare`.  hexmesh's start of gmsh (`Session`,
`to_mesh`) now puts `PATH` back, and the OpenFOAM helpers look the
program up on `os.environ`'s `PATH`.

**Windows: parallel solves run in Docker** (task 0173).  A Windows
host's container runs as root, and `mpirun` refused root.  The Docker
runner now sets Open MPI's opt-in (`OMPI_ALLOW_RUN_AS_ROOT`) when it
passes no `--user`.  `run_solver` removes the processor directories
inside the runner: their Linux symlinks can't be opened by Windows,
so `shutil.rmtree` failed after the first parallel chunk.

**Volunteer contributions with the old names merge** (task 0173).  The
volunteer tags predate the renames of task 0166, so their files say
`nang`/`nrad`; `volunteer check` failed on them (`KeyError: 'n_arc'`).
It now renames them on reading and says so in its report.

**A runner that can't run says why** (task 0173).  A stopped Docker
engine was reported as "has no OpenFOAM".  `require_version` now gives
the runner's own error ("could not run (failed to connect to the docker
API …)") and a hint to start the engine.  The error code is unchanged.

**`scale=` on the writers** (task 0150, decision 0047).
- `Assembly.write(..., scale=1.0)` and `write_openfoam(..., scale=1.0)`
  multiply the written node coordinates, once.  The assembly, its cell
  count and its checks keep the built size; the `.msh` recipe block
  records `scale=`.  Build a small part at a reference size and scale it
  at output: the nodes are the full-size mesh × the scale to 1e-15,
  where building it small moves junction nodes by up to 0.6 % below
  about 1:30.  A scale that isn't positive and finite raises
  `value_not_positive`.

**The API review before the 1.0 freeze** (task 0150, decision 0042).
- **Breaking:** `python3 -m hexmesh.agent.schema` is gone; run
  `hexmesh schema` (the schema is the envelope's `result`), or call
  `hexmesh.agent.dumps()`.  Its module shared the name of the
  `hexmesh.agent.schema` function, and importing it replaced the
  function for the rest of the process.
- **Breaking:** the modules `hexmesh.agent.advise` and
  `hexmesh.interchange.build` are private (`_advise`, `_build`), for the
  same reason.  The functions `hexmesh.agent.advise` and
  `hexmesh.interchange.build` are unchanged; import them from the
  packages.  A test now keeps any package from exporting a name that is
  also one of its submodules.
- `hexmesh.sections` is importable but no longer promised: it has no
  `__all__`.  Choose a layout with `PipeSpec.core(layout=…)`.
- **Breaking:** `hexmesh.io.readers` is removed (task 0148 deprecated
  it during this cycle; no release carried the warning).  Import `read_pcf` and `read_bathymetry` from
  `hexmesh.interchange`, and the modules from
  `hexmesh.interchange.importers`.
- One promised path per name: `hexmesh.io` (not `hexmesh.io.writers`)
  for `write_openfoam_case` and `read_recipe`; `hexmesh` or
  `hexmesh.assembly` (not `hexmesh.assembly.fittings`) for the fittings.
  The other paths still import, but aren't promised.
- **Degrees in every public member** (decision 0047).  New
  `PipeSpec.period_deg`, the section's symmetry period in degrees.
  **Deprecated:** `PipeSpec.period` (radians; use `period_deg`) and
  `PipeSpec.rot_rad` (use `math.radians(spec.rot)`); both warn.  The
  shapes' outline methods (`corner`, `ring_corner`, `corners_from`,
  `side`, `side_count`, `extent`, `max_extent`, `distance`, `grown`,
  `lerp`, `period`), which the face builders use in radians, are not
  promised.
- `hexmesh.interchange` exports `NetworkSpec` (what `read_pcf` returns),
  `Cut` and `Selection` (what `NetworkModel.cut` and `.select` return).
  The junctions' block-layout methods (`layout`, `skeleton`, `wall`) and
  the constructors of `Interface` and `FillResult` (users get these back
  but never build them) are not promised.
- `Tee(branch_shells=None)` is reserved: a branch with shells of its own
  is planned for 1.x (decision 0051).  Any other value raises
  `branch_shells_reserved`.

**Per-arc counts on a circle** (task 0147, decision 0041).
- `CircleShape(radius, arcs=[a, b, a, b])`: each quadrant arc its own
  count, instead of `n_arc`.  Such a circle meets a duct with
  `n_width = a`, `n_height = b`, in a stack or through a `Transition`.
- `Straight`, `Bend`, `Reducer` and `Transition` take it; every other
  fitting raises `arcs_unsupported`, naming itself.  Opposite arcs must
  be equal (`arc_counts_not_opposite`), on `n_outer = 4`.
- The arcs are density, like a duct's `n_width`/`n_height`: `refined(k)`
  multiplies every arc, and the signature is that of an O-H rectangle
  with the same counts.
- Saved as `"arcs": [a, b, a, b]` in place of `"n_arc"`.  Descriptions
  without it load and save unchanged.

**The volunteer command line, for people** (task 0160).
- A wrong case or level name is caught first, before OpenFOAM or gmsh
  is looked for: one line naming the card's levels, with a suggestion
  (`did you mean 're3000_n24'?`), exit 2.  So are `run`/`collect` given a
  case instead of the run directory, a missing `check` file and a
  runner's error: no tracebacks for a person's mistake.
- `list` prints one line per level (cores, wall time, memory, disk,
  cells; `~` marks an estimate) and the `prepare` command to copy.  New
  `info <case> [<level>]` prints the card in full as wrapped text.
- `-h` lists the commands.  The card and `VOLUNTEERS.md` give one way to
  get the version: `git clone --branch <tag>`.

**Validation: an equal tee's loss coefficients** (task 0162).
- A new V3 case, `validation/junction_loss`, against Štigler, Klas &
  Šperka (2014): an equal 90° tee, k-ω SST, Div a at q = 0.6 at three
  levels (65 k to 1.8 M cells).  ξ_MGb passes its gate; ξ_PG, 0.605
  against a measured 0.50, misses it.  The levels converge (GCI 0.012),
  so the gap is the model and set-up's, not the mesh's.
- A case's status may be **missed** (decision 0012's note): run to the
  end, at least one gate missed, the miss explained in its RESULTS.md.
  It replaces the unused `rejected`.

**Validation: Re 3000 at n_arc 24 in the helical pipe** (task 0173), the
last missing level: f +0.53 % from Ito; convergence over n_arc 12, 16, 24
of order 1.84, GCI 1.44 %.  Every gate of the case now passes; its
verdict is task 0075's.

**A wheel and an sdist on each GitHub release** (task 0149).
- From the next release on, each GitHub release carries
  `hexmesh-X.Y.Z-py3-none-any.whl` and `hexmesh-X.Y.Z.tar.gz`.
  `pip install <the wheel's URL>` needs no git and no PyPI.  A
  workflow (`.github/workflows/release.yml`) builds and checks them,
  attaches them, and installs the wheel by its URL on Linux, macOS and
  Windows.
- `hexmesh --version` prints `hexmesh X.Y.Z`.

## 0.6.0 (2026-11-12)

Junction completeness.
- **Junctions:** equal tees and equal laterals; tees offset off the main
  axis; angled PCF tees; shoe taps on ducts; twisted straights, and
  junctions at any roll.  Every junction predicts its non-orthogonality
  before meshing.  Tee meshes are the same with gmsh 4.12.1 and with
  the gmsh `pip` installs (4.15.2) to 1.1e-4 of the size; CI runs both.
- **From plant data:** the snap tolerance is each model's own, set by
  its reader and documented; `merge` warns when two differ.
- **Sections:** `n_outer = 8`, the 4-corner face cut along its grid
  lines.
- **Units and scale:** `hexmesh.units`; plate tolerances relative to
  each face, so a tee builds down to 1:1000.
- **Docs:** the gallery as three pages by family; four application
  examples; validation documented for people; hints on equipment and
  study errors.
- **Breaking:** 15 error codes retired and `sections.build_oh_circle8`
  removed (each marked below); `Tee`'s `offset` is a new parameter
  before `branch`, so pass `branch=` and later ones by keyword.  Junction
  meshes move (by how much: each entry below).

**A tee's circle reads go through `sections.circle_radius`** (decision
0051; task 0151).  Its backstop error is a new code,
`shape_not_circular`.  A pipe tee's circular shells, and its branch
copying the main's, are stated 1.0 limits.  Meshes unchanged.

**Fixed:** a tee's branch keeps its shells' given `dR` exactly (task
0155).  A stack change on the branch line (insulation starting there)
was rejected, `steel` radius 0.0015000000000000013 vs 0.0015.  Two
examples move by at most 1.6e-13 of their size.

**`merge` warns when the two models' snap tolerances differ** (task
0143): `snap_tolerance_mismatch`, naming both values, their sources and
the one kept (still the larger).  The merge report records them.

**Four application examples** (tasks 0140, 0152, 0153, 0154).
- `rocket_injector_manifold`: a liquid-oxygen ring closed on itself,
  eight injector legs, and an insulated feed line through a cavitating
  venturi; sized from NASA SP-125's worked example.
- `micromixer`: the T-mixer engulfment benchmark's T (Bothe et al. 2006),
  in micrometres, then a mixing channel twisted one full turn.
- `subsea_pipeline`: an insulated flowline read from a generated seabed
  survey of sand waves (`read_bathymetry`), turning up into a riser.
- `district_heating`: a buried pre-insulated pipe with a square of near
  soil and a rectangle of far soil, both graded outward.
- **Gallery:** an example may set `GALLERY_COLOURS` (material colours
  that mean something), and a cut-away may colour its faces by material
  (`"by_material": True`).

**Fixed:** `read_bathymetry`, subdividing a route, called `float()` on a
one-element array, deprecated in NumPy (task 0153).

**Tee meshes move: interior faces are Stretch fillings** (task 0145).
- **Why:** with gmsh 4.15.2 (what `pip install` gives, built with OCC
  7.8.1) the tee's interior plate faces were different surfaces than
  with 4.12.1 (OCC 7.6.3): up to 1.5 % of the size.  The junction's
  quality moved with them, and three tests failed in CI.
- **Change:** a tee's interior faces are now Stretch B-spline fillings,
  as a wye's.  Its wall faces are unchanged.
- **Effect:** every tee and lateral mesh moves, by up to 3.3e-3 of the
  network's size (gmsh 4.12.1).  Min scaled Jacobian is unchanged, and
  max non-orthogonality is equal or up to 3.4° better.  The two gmsh
  versions now agree to 1.1e-4 of the size.  The prediction's known
  optimism is now 3.7° (was 3.4°).
- **CI:** tests run on gmsh 4.12.1 as well as on the version `pip`
  installs.  Duct taps still use free plates: their meshes differ
  between the two versions by up to 8e-3 of the size.

**Junction plates' tolerances are relative to the face** (task 0139).
- Every plate filling hexmesh makes passes `tol3d` and `tol2d` as a
  fraction of the face's extent (`tol3d` 1e-3, walls 1e-6; `tol2d` 1e-4)
  instead of gmsh's absolute defaults.  `tol2d`, documented as
  parametric, turned out to act as a length.
- **Junction meshes move slightly**: interior nodes of 11 of the 31
  examples by up to 5.2e-5 of the network's size; cell counts and
  minimum quality unchanged.  Gallery regenerated.
- A network scaled down keeps its cells and quality: the README tee
  builds down to 1:1000 (0.1 mm main radius; it failed below 1:33), and
  its nodes match the full-size mesh exactly at 1:2 and 1:4.  Below about
  1:30 OCC's own fixed tolerance still moves junction nodes, by up to
  0.6 % of the size.

**Validation documentation for people** (task 0144).
- `validation/README.md` is now a guide: what to install (OpenFOAM v2406
  by Docker, Apptainer or an installed copy), what each case costs, how
  to run one, how to read `recheck`'s verdicts, and how to send results
  back.
- Every validation driver takes `--openfoam RUNNER`, and
  `HEXMESH_OPENFOAM` now reaches all of them.  Eight of them ignored the
  variable before.  Without it, each driver's default is unchanged.
- Every option of the drivers and of `python3 -m validation.volunteer`
  has help text.  The volunteer page gains *Before you start*, and
  volunteers can run `check` on their own file before sending it.
- CONTRIBUTING: most `-m openfoam` tests need an installed OpenFOAM;
  with Docker only they skip.

**The snap tolerance is the model's, set by its reader** (task 0138).
- `NetworkModel.snap_tolerance` (metres) and `snap_source`: ends closer
  than it are one point when the model is built (or 1e-4 of the model's
  size, if larger).  `read_pcf(snap_tolerance=…)` sets it (default 0.11",
  as before), and the import log keeps it for `replay` and `undo`;
  `read_bathymetry` sets the default; `merge` keeps the larger.
- The build report says where the tolerance came from: `tol_source`
  (`"given"`, `"relative"`, `"reader pcf"`, `"default"`).
  `describe(model)` shows it.
- GUIDE: *How ends are connected: the snap tolerance*: what it does
  and doesn't do, where 0.11" comes from, and when and how to change it.
- Meshes unchanged: the default is the same.

**The gallery is three pages, by family** (decision 0050; task 0142).
- `docs/GALLERY.md` is now a short landing page.  `docs/gallery/FEATURES.md`
  groups the feature examples by family (bends, reducers and profiles,
  junctions, sections and transitions, layers, grading and resolution,
  building networks), each with links to its API sections and the
  validation cases that cover it, with their status and last run (date
  and hexmesh commit).  `docs/gallery/APPLICATIONS.md` lists each
  application with the fittings it uses, linked to their family.
  `docs/gallery/VALIDATION.md` holds the validation cases and the
  coverage matrix.
- `hexmesh.examples.FAMILIES` holds the families.  The module paths
  (`hexmesh.examples.fittings.…`) are unchanged.
- Validation feature tags gain `reducer`, `elbow`, `closure` and `switch`
  (no case covers them yet; the coverage matrix says so).

**A junction face OCC refuses is retried** (task 0141).
- A tee at direction `[-1, 0, -1.2246e-16]` (−sin π, from trigonometry)
  failed to fill: OCC's plate filling refuses one face at a rounding-level
  change of its input.  The plate is now retried at a tolerance relative
  to the face (1e-6, then 1e-3 of its size).  Faces that built before
  are unchanged, so no mesh changes.

**`n_outer = 8` is the 4-corner mesh, cut** (decision 0005; task 0088).
- The face is the `n_outer = 4` face cut along its middle grid lines:
  four core blocks around the centre, two per ring patch.  Its nodes and
  cells are the 4-corner mesh's (1e-10 R in faces and one-layer sweeps;
  see the task for multi-layer slabs and second order).  Every sweep
  takes it, with circular and O-H rectangular layers; junctions and the
  H layout still need 4.  `n_outer = 12` is rejected
  (`section_not_supported`).
- **Breaking:** `build_oh_circle8` (one 8-sided centre patch, never meshable) is gone;
  `sections.build_oh_split` builds the face.
- `Assembly.corrections` has a `sub_partition` entry: the nodes set to
  the 4-corner mesh's (gmsh's own fill of a sub-patch misses it by up to
  ~1e-4 R).
- The section period is 90° for a circle at every `n_outer` (decision
  0010), in `PipeSpec.period` and the signature; `first_cell=` and
  rectangle stacks take `n_outer = 8`.
- `n_outer = 4` meshes are unchanged (every example, byte for byte).

**A tee branch with its own wall cell** (decision 0028; task 0131).
- `Tee(branch_first_cell=…)` or `branch_mprg=`: the branch port's core
  grading, blended from the main's along the branch run.  Stored as
  `branch_mprg`; `refined(k)` nests it.  Pipe tees with a smaller branch
  only (`branch_grading_unsupported` otherwise).  Without it, meshes are
  unchanged.
- `Tee.strategies` is per port pair: the branch pair also allows
  grading-only class 2.
- GUIDE: the grading-only `Reducer` after a branch, and the fittings
  table's `Reducer` row (grading may change, since task 0027).

**Two errors say where and what to do** (decision 0042; task 0129).
- A `SplinePipe` that bends tighter than the pipe names the place: arc
  length, point, and the segment `points[i]`–`points[i+1]`; `where` is
  `{"field": "points", "index": i}` (was `{"field": "radius"}`, which a
  spline doesn't have), or `end_tangent` when that causes it.  The hint
  names the point to move.  Bends keep their wording.
- `toward_off_allowed`: the hint gives a working straight,
  `Straight(L, n_layers=n)`, instead of `Straight(…, twist=X)`.

**Length units** (decision 0047; task 0128).
- `hexmesh.units`: `m`, `cm`, `mm`, `um`, `inch`, `ft`, plain floats in
  metres (`radius=13.25 * mm`).  Not re-exported from `hexmesh`.  The
  PCF reader, the interchange tolerance floor and the agent's advice take
  their constants from it; meshes unchanged.
- Docs and the agent's `describe` now say lengths are metres: `units`
  is `{"length": "m", …}` (was `"as given"`), as hexmesh isn't
  scale-free (GUIDE, *Current limitations*).

**One density per network, said up front** (decision 0003 note
2026-11-10; task 0132).
- README, GUIDE ("One density per network", with a worked example) and
  API.md state that `nang` and each layer's `nrad` are the same in every
  pipe of a connected network, what that costs, and what to do instead.
- A count change across a fitting (`switch_class_not_declared`, class 2
  beyond grading, or class 3) no longer names "a density switch" or "a
  topology switch (decision 0003)", which don't exist: the message says
  no fitting makes the change, and the error now carries a hint.  Code,
  `where` and `value` unchanged.

**Equal tees** (decision 0043 amendment 2026-11-10; task 0122).
- `Tee(branch_radius=R)`, the branch as wide as the main, builds: the
  oriented junction cube (Bošnjak et al. 2024), every block a transfinite
  hex.  Square and centred only: an equal lateral is
  `equal_lateral_angle_below_min` (`limits.EQUAL_LATERAL_ANGLE_MIN`, 90°),
  an offset `tee_offset_out_of_range`.  `run_length=None` resolves the
  length the cube needs (1.27 R bare); shorter is `run_length_too_short`.
- Meshed min corner SJ 0.511 at nang 8, 0.305 at 48; checkMesh v2406
  passes.  The crease where branch and main meet misses the wall by
  3.7 % R at nang 8 (1.1 % at 32).  First order only:
  `mesh(order=2)` rejects it, as it does the wye.
- **Breaking:** `equal_tee_unsupported` is gone: PCF equal tees are read as `Tee`, and
  the README's example error is now an insulated equal tee too short for
  the junction.
- New example `fittings.equal_tee`.
- A PCF junction too short for its layout (`run_length_too_short`,
  `branch_length_too_short`) now hints in the file's terms (tasks 0122,
  0125): which of the component's points to move (its END-POINTs, its
  BRANCH1-POINT, a Y piece's BRANCH1- and BRANCH2-POINTs), how far they
  are from its CENTRE-POINT and how far the junction needs them, or to
  thin its insulation; not `run_length=None`.
- A reduced tee's predicted-quality hint is in plain words (task 0125):
  "a run of X m or more each side of the centre reaches it (now Y)" and
  "no run length reaches it", so a PCF user can act on it too.  Codes
  unchanged.
- Above `limits.EQUAL_TEE_NANG_CLEAN` (48) an equal tee warns in
  `validate()`, before gmsh (task 0127): its meshed SJ falls with nang
  (0.293 at 64, measured; unmeasured above 64), which the predicted SJ
  doesn't see.

**What hexmesh changes in gmsh's mesh** (decision 0046 rule 5; task 0123).
- `Assembly.corrections`, after `mesh()`: for every fitting, the wall
  nodes projection moved and the second-order wall nodes placed (count,
  largest move absolute, in wall radii and in edge lengths), or "none",
  and the elements hexmesh wrote (0 today).  In `QualityReport.corrections`
  and its printed table, and in the CLI's `build` result.
- Notices: `Assembly.notices` (`HexmeshNotice`, not a warning) from
  `validate()`, and `notices` in the CLI's `validate` result.  The one
  notice, `elements_written_by_hexmesh`, waits for task 0124's opt-in.
- `limits.CORRECTION_MIN_MOVE` (1e-9 wall radii): the smallest move the
  record counts.
- `second_order_arc_nodes` (task 0130; decision 0046 amendment
  2026-11-10): a bend's high-order nodes placed on its arcs at
  `order=2`, in the same form.  A bend at order 2 no longer says "none".
- Second order is verified with FEniCSx (task 0077) on straights, bends
  and tees (Hex27); API.md and GUIDE say so, and what it isn't verified
  for.

**Volunteer runs** (decision 0044; task 0119).
- `python3 -m validation.volunteer`: `list`, `prepare`, `run`, `collect`
  and `check`, so someone with cluster time can run a held validation
  level and send back one `.contrib.json`, checked mechanically (schema,
  mesh hash, the level's own numbers, the stored level) and merged with
  the contributor's credit. `validation/VOLUNTEERS.md` is generated from
  the cards; the helical pipe's Re 3000, nang 24 level is the first.
- OpenFOAM runners: `path` (OpenFOAM already loaded) and
  `apptainer:<image>` (unverified until a first run), and the `native`
  runner's bashrc from `HEXMESH_OPENFOAM_RC`. `require_version` refuses
  another OpenFOAM version (`openfoam_version_mismatch`).

**Shoe taps on ducts** (decision 0031 stage 4; task 0063).
- `Tee(angle=…)` on a rectangular main: the branch leans downstream, its
  hole the branch section cut by the face (stretched by 1/sin α; an
  exact ellipse for a round branch). Rectangular, round and full-width
  taps, either face, O-H and H mains. Walls stay exact, with no node
  projection. `angle=90` meshes exactly as before.
- The room checks measure the hole's acute end, with hints;
  `run_length=None` resolves it. Below about 45° the quality tiers warn,
  naming a larger angle.
- **Breaking:** `angle_on_duct_tap` is retired; an angle outside (0, 90] raises
  `tee_angle_out_of_range`, as on pipes.

**Twisted straights, and junctions at any roll** (decision 0031 stage 3;
task 0062).
- `Straight(twist=…)` rotates the section about the axis, linearly from
  inlet to outlet, with a station per axial layer: every node is on an
  exact station face. Shells, ducts, grading and `stack_changes` work.
  `twist=0` meshes exactly as before.
- Limits (proposed to design): the roll per axial layer warns above
  `STRAIGHT_TWIST_WARN` (15°) and raises above `STRAIGHT_TWIST_MAX` (30°,
  `twist_per_layer_above_maximum`), naming the `n_layers` that passes.
  The wall shear (twist per length) is predicted before GMSH
  (`section_quality.twist_quality`) and goes through the usual SJ and
  non-orthogonality tiers, naming the length or twist that passes.
- A `Tee` or `Wye` with `toward=` between the period's rolls now twists
  the untwisted `Straight` before it by the rest, and the stored network
  holds both numbers. Otherwise `add()` names the twist needed and where.
- PCF: a set-on at an odd roll twists its host's upstream piece.

**Offset taps** (decision 0031 stage 2; task 0061).
- `Tee(offset=…)` moves the branch axis off the main axis, along the
  main's right after the roll, for tees and laterals. The saddle is the
  exact intersection of the offset cylinders. `offset=0` meshes exactly
  as before (bit-identical nodes).
- **Breaking** for a call by position only: `offset` sits after `angle`,
  so a `branch`, `face`, … given by position now lands one parameter
  early.  Pass them by keyword (every example and test does).
- Range: `|offset| + branch_radius < R`, and `|offset| ≤
  limits.TEE_MAX_OFFSET_RATIO × branch_radius` (1.0, proposed to
  design). Past h = r OCC's face fills fail erratically. Both raise
  `tee_offset_out_of_range`. Duct taps reject `offset`
  (`offset_on_duct_tap`).
- Quality falls slowly with the offset: at 90°, r/R 0.5, the predicted
  min SJ is 0.258 at h/R 0 and 0.209 at 0.4.
- PCF: offset set-ons (`TOSO`, `TORF`) now build, their offset measured
  from the branch straight. Tangential ones (`TTSO`, `TTRF`) are
  rejected by the offset range. **Breaking:** `seton_offset_unsupported` is retired;
  `seton_offset_branch` names a set-on without a branch straight, or
  whose branch axis misses its centre.

**Hints for equipment and study errors** (decision 0040; task 0111).
- 14 of the drum's 23 errors and 8 of the study file's 18 now carry a
  `hint` saying what to change. Examples: the axial range a shell nozzle
  fits in, the largest head offset, a Klöpper head's radii for a
  torispherical drum, and "rename 'paramters' to 'parameters'". Messages
  are unchanged.
- **Breaking: 12 codes retired.** A block layout that breaks its own rules
  (topology, cell counts, binding) is a bug in a fitting, not the user's
  input, so it is now an `InternalError` (`internal_invariant`) asking
  for a report. No shipped fitting reaches these errors: they come only
  from hand-built layouts. The retired codes: `block_vertices_not_distinct`,
  `block_division_conflict`, `block_grading_conflict`,
  `block_division_missing`, `block_layout_empty`, `block_vertex_unplaced`,
  `block_face_shared`, `block_port_face_unused`,
  `block_port_face_interior`, `block_port_faces_unbound`,
  `block_h_core_in_ring` and `port_roll_not_a_period`. `block_inverted`
  stays a `LayoutError`.

**Junctions predict non-orthogonality** (decision 0031; task 0104).
- `validate()` predicts a tee's, a duct tap's or a wye's worst
  non-orthogonality before GMSH, from its block layout. It warns above
  `OUTLINE_NONORTH_WARN` (70°) and rejects above `OUTLINE_NONORTH_MAX`
  (80°) with the new code `predicted_nonorth_above_maximum`. The message
  names the block and what lowers it.
- The prediction can be up to 3.4° optimistic at r/R ≥ 0.6, so
  `mesh()` also checks each junction's meshed non-orthogonality on the
  same tiers, as for switches. It adds a warning only where the
  prediction didn't already give one.
- The wye only warns, as for its scaled Jacobian, until its layout
  redesign.
- **New warnings on existing networks.** Every wye warns (72–82°), so
  these examples now warn: `fittings.wye`, `fittings.junction_walls`
  (its 30° wye, 81.8°), `sections.insulated_network`,
  `networks.bifurcation_tree` and `applications.cooling_channels`.
  Tees with r/R about 0.3 and narrow-face duct taps also warn. No
  example newly errors.

**The network builder reads angled tees** (decision 0031; task 0103).
- A PCF `TEE` whose branch leans becomes a lateral, `Tee(angle=…)`, at
  the angle measured between the branch and the downstream run.  Set-ons
  (`TEE-SET-ON`, `OLET`) lean the same way, and their host is split
  around the run the lean needs.
- Within 1° of square a tee is a plain 90° tee, as before.  Every
  existing network builds the same assembly.
- The `Tee` rejects what it can't mesh at `validate()`, by its quality
  tiers.  The message gives the angle, the smallest r/R that passes
  there and the file's line: a 35° lateral needs r/R 0.876.
- `tee_branch_angled` now means a branch leaning **upstream** of the
  build direction, which no `Tee` builds.  Its hint is to build from the
  other end (`inlet=`).  The code stays.

## 0.5.0 (2026-11-08)

The launch release.
- **For agents:** structured, coded errors, and the `hexmesh` command
  (`manifest`, `validate`, `estimate`, `describe`, `advise`, `apply`,
  `build`).  It answers in JSON, and only `build` needs gmsh.
- **From plant data:** PCF networks, with cut, join and merge, a shipped
  sample and `--insulation`.
- **Validation:** the manufactured-solution study is accepted, and no
  published result went through a hex that gmshToFoam inverted.
- **Fittings:** lateral tees (`Tee(angle=…)`) and second-order export.
- **Breaking:** Python 3.11 is the oldest supported.

**Breaking:** Python 3.10 is no longer supported (end of life, October
2026); 3.11 is the oldest (task 0113, decision 0039).  CI tests 3.11 and
the newest 3.x.

**A PCF sample ships with the package, and the commands read its
insulation** (task 0114).
- `hexmesh.examples.applications.pcf_line`: an insulated line, written
  for hexmesh, from a vessel nozzle through a reducing tee, an elbow, a
  concentric reducer and a bare valve.  `SAMPLE` is its path, and it's in
  the gallery.  The README's PCF code reads it, so it runs as written:
  35 712 cells, 28 800 bare.
- `--insulation` on every `hexmesh` command that reads a network: on a
  PCF file it means `to_assembly(insulation=True)`.  On a description it
  is `cli_input_unreadable`, since a description says where its
  insulation is.
- The README's quoted `equal_tee_unsupported` error is now what an
  equal-tee variant of the sample gives, checked by a test.

**Networks with a wye are faster to check** (task 0112).
- `Wye.layout` keeps its last 32 layouts, keyed on the wye's, the
  frames' and the spec's values, and returns a copy of each.
- `hexmesh advise` on the hero network halves, 2.9 s → 1.35 s: it builds
  2 layouts instead of 5.  Run as separate commands, `validate` and
  `estimate` are unchanged, at one layout each.
- In one Python process, the README's agent session (`validate`,
  `estimate`, `advise`, `apply`, `validate`) drops from about 6 s to
  3.7 s, since the repeats no longer rebuild the wall.
- Meshes are unchanged, byte for byte.

**No validation result went through a hex that gmshToFoam turned inside
out** (task 0108).
- The audit rebuilt every level of every case (199 meshes and side
  meshes, 128 distinct) and counted the hexes gmshToFoam's orientation
  test would flip.  Four MMS wye levels would be flipped (32 hexes), and
  all four were converted with `-keepOrientation`.  Everything else
  counts zero, and every mesh's worst scaled Jacobian is positive.
  `validation/tools/orientation_audit.py`, results in its JSON.
- **`hexmesh.study.openfoam`:** new `would_invert(msh)`, which counts
  those hexes on a written `.msh` without gmsh, and `foam_would_invert`
  and `msh_hexes`.  OpenFOAM v1912 and v2406 run the same test.
- **The validation drivers** pass `keep_orientation=True` whenever the
  worst scaled Jacobian is positive.  Each `case.json` says so, under
  `toolchain.conversion`.  `convert()`'s default is unchanged.  The
  GUIDE's OpenFOAM section says when to pass it.
- **A study's case stage does the same.**  It converts with
  `-keepOrientation` when the variant's worst scaled Jacobian is
  positive.  Otherwise it converts with the test on and warns
  `mesh_sj_not_positive`: the mesh has an inverted corner.

**The manufactured-solution study is accepted** (task 0074; V1,
`validation/mms/`).
- **Verified:** the straight, bend, spline, stack change and
  rectangular duct converge at the straight's order, and the wyes outside
  their split region.  The other fittings are reported.
- **The miter's first order is the scheme on its kinked grid lines:**
  least-squares gradients lift it to 1.67, the straight's 1.83 under the
  same scheme.
- **The reducer, transition and tees stay near first order with either
  gradient.**  Their wall faces keep a non-orthogonality that refinement
  doesn't shrink (reducer median 21–24°), and `fixedValue` doesn't
  correct for it.  Their geometry tightens (reducer, second order) or is
  exact (transition).
- **The duct taps' cell aspect doesn't grow under refinement.**
  `laplacianFoam`'s stall beyond k = 2 has a stopgap note in
  `docs/integrations/openfoam.md`.
- `study.openfoam.check_mesh` also returns `max_aspect_ratio`.

**The README's numbers are generated** (task 0078).

- `docs/gallery/build.py` rewrites two marked blocks of `README.md` on
  every run, `--markdown-only` included, and nothing else in the file:
  - the `insulated_tee` metrics, from `metrics.json`;
  - the validation table, one row per `case.json`.
- **`case.json` gains an optional `headline`**: the result in one line,
  with its numbers from RESULTS.md.  All 12 cases have one.
- **The validation table had drifted:**
  - it listed `rect_duct`, `square_bend` and `turbulent_pipe` as planned
    (they are accepted), and left out `mms` and `helical_pipe` (in
    progress);
  - the stenosis line quoted an older reattachment length (11.12 D); the
    accepted result is 10.97 D against the database's 11.03 D (−0.5 %);
  - the heated rod and Womersley lines quoted their gates (0.1 %, 1 %),
    not the results (0.01 %, 0.31 %).
- **A cut-away hero image** (`docs/gallery/img/hero.png`,
  `build.py --hero`): `insulated_network` with a quarter removed, so the
  fluid core, the steel and the insulation show through the tee and the
  wye.
- **New tests** (`tests/test_readme.py`):
  - the README's first code block builds the gallery's `insulated_tee`,
    with the cell count the metrics table quotes; a slow variant runs it
    as written, meshing included;
  - every relative link and image in `README.md`, `docs/WHY.md` and
    `docs/GUIDE.md` resolves, anchors included;
  - `CITATION.cff`'s version matches `pyproject.toml`'s.

**The light commands load neither gmsh nor scipy** (decision 0040,
amendment 2026-11-07; task 0107).

- gmsh is imported on first use, through `hexmesh._gmsh`; `Session`
  imports it when it starts.  `scipy.interpolate` is imported only where a
  spline edge is meshed.
- `import hexmesh.agent` takes 0.27 s, down from 0.52 s.  `hexmesh
  validate` on a small network takes 0.37 s, down from 0.64 s.
- Where gmsh can't load, `import hexmesh` and every command but `build`
  still work.  `build` and `Session` raise `GmshUnavailable` (an
  `ImportError`, code `gmsh_unavailable`); its hint gives the install
  command and, on Linux, the system libraries.
- Meshes are unchanged: all 28 gallery examples are byte-identical.

**Every user-facing error coded, internal errors marked** (decision 0040;
task 0106).

- The last 21 user-reachable bare `ValueError`, `TypeError`,
  `RuntimeError` and `NotImplementedError` raises now carry codes.  Each
  keeps its built-in class, so existing `except` clauses still work:
  - `SpecUsageError` (a `RuntimeError`) for `PipeSpec.core()` twice,
    `shell()` before `core()`, and a spec with no core;
  - `ReaderFileNotFound` (a `FileNotFoundError`) for a missing PCF file;
  - `study.openfoam.FoamCommandFailed` (a `RuntimeError`) for a failed
    OpenFOAM command;
  - `agent_input_type`, `fitting_declares_no_strategies`,
    `quality_mode_unknown` and `openfoam_value_uniform`;
  - `check_supported` raises `section_not_supported` itself.
- **`InternalError`** (code `internal_invariant`, a `RuntimeError`) marks
  a failed internal check: a bug in hexmesh, not in the input.  Its
  message asks for a report.  21 former bare raises use it.
- **Three rejections fixed** (found by the manifest's probe, task 0102):
  - a `Switch` on a circle now raises `switch_needs_rectangle`; it used
    to raise an `AttributeError`;
  - a duct tap on a shelled H rectangle now raises
    `junction_shells_unsupported`; it used to raise the internal Switch's
    `switch_changes_shells`;
  - an unsupported section (`n_outer = 8`) now raises
    `section_not_supported` in `add()`, before a `Tee` or `Wye` builds its
    layout.
- The support matrix now shows that a `Switch` on a shelled rectangle is
  supported; the probe had given it a shell-less outlet.
- **Hints:** 58 of 443 coded raises had one; now 134 of 464 do.  They are
  in spec and section errors, the fittings' fit checks (each with the
  length, angle, count or `rot` to use), the PCF and network builder, and
  the CLI.  For example, `nang_not_divisible` suggests "nang=4 or nang=6
  (a multiple of 2)".

**Laterals: `Tee(angle=…)`** (decision 0031 stage 1; task 0060).

- `angle` (degrees, default 90) leans the branch from the run's
  downstream direction: 45 is a 45° lateral.  The saddle is the exact
  cylinder–cylinder intersection, shells included; walls stay on their
  cylinders.  `angle=90` meshes identically to before.
- The room checks are measured on the acute side: `run_length` must
  exceed the hole's reach downstream, `branch_length` the turning
  station's distance along the leaning axis.
- The predicted-quality tiers are unchanged and set the range: a 45°
  lateral needs r/R ≥ 0.50, 35° needs 0.875, and 30° is rejected at every
  ratio.  Laterals below about 57° always warn.  A lateral's message
  names the smallest r/R that reaches the tier at its angle, and
  `run_length=None` falls back to the shortest run passing the minimum
  when none reaches the warning tier.
- **New limit `TEE_MAX_RATIO` (0.95).**  A pipe tee with r/R above it is
  rejected (`tee_ratio_above_max`), and r = R is `equal_tee_unsupported`.
  Up to 0.95 the meshed corner SJ is within 0.025 of the prediction; at
  0.99 it was 0.30 against 0.57.
- New codes `tee_angle_out_of_range` and `angle_on_duct_tap`.  Saved
  tees now write `"angle"`.

**Structured errors** (decision 0040; task 0094).

- Every error that bad input can cause is now a `hexmesh.HexmeshError`.
  It is still a `ValueError`, and it carries `code`, `where`, `value`,
  `limit` and `hint`.  `err.to_dict()` gives them as JSON data.
- The layers raise their own subclasses: `SpecError`, `AssemblyError`,
  `EquipmentError`, `LayoutError`, `ReaderError` and `StudyError`.
  Former `TypeError`s stay `TypeError`s (`SpecTypeError`,
  `AssemblyTypeError`, `StudyTypeError`).
- Warnings are `hexmesh.HexmeshWarning` (a `UserWarning`), with the same
  fields.
- Messages are unchanged.  The codes are listed in
  [API.md](docs/api/errors.md#errors-hexmesherrors).

**A JSON Schema of the saved description, and limits as data**
(decision 0040; task 0095).

- `hexmesh.agent.schema()` returns a JSON Schema (draft 2020-12) of
  `Assembly.to_dict()`.  `python3 -m hexmesh.agent.schema` prints it.
  It is generated from the registries, and every field has a type,
  unit (`x-unit`), description, range and default.
- `hexmesh.assembly.limits.LIMITS` holds every limit as
  `Limit(value, unit, kind, doc)`; the module constants are unchanged.
  The limits inline elsewhere moved into it: the miter cuts, the sweep
  caps, the wye angle range and the venturi divergent range.
- Four errors now name their limit in `limit` instead of giving its
  value: an unresolvable `n_layers`, the wye angle, and the cosine and
  venturi profile ranges.  Messages are unchanged.

**`describe` and `preview`** (decision 0040; task 0097).

- `hexmesh.agent.describe(x)` summarises an `Assembly`, its saved
  description or a `NetworkModel` as JSON data, without GMSH:
  - for an assembly: fittings, open ends with their patch names,
    junction angles, totals, and `validate()`'s warnings and error;
  - for a model: parts, connections, and the parts the builder would
    reject.
- `hexmesh.agent.preview(x, path)` draws it to a deterministic PNG, in
  three orthographic views and an isometric one.  It needs the new
  `preview` extra (matplotlib).

**Resolution advice and the `hexmesh` command** (decision 0040; task 0098).

- `hexmesh.agent.advise(asm, inputs)` chooses the counts from the flow:
  the fluid, a velocity or flow rate, an accuracy class, and a budget.
  It explains each choice and returns a resolution table.
  `apply(description, table)` writes the table into a description.
  - The counts come from `hexmesh/agent/calibration.json`, generated
    from the validation results.  A class no case measured says
    `"validated": false`.
  - Turbulent flow is graded to y⁺; it isn't validated yet.
- The `hexmesh` command: `schema`, `validate`, `estimate`, `describe`,
  `preview`, `advise`, `apply` and `build`.  It writes JSON with exit
  codes 0, 1 and 2.
- Validation results now record each level's `nang`, `nrad`, `nang_w`
  and `nang_h`.

**`hexmesh manifest`: one account of the suite for agents** (decision 0040;
task 0102).

- `hexmesh.agent.manifest()` and `hexmesh manifest`: the commands (from
  the CLI's parser), the workflow, a probed support matrix per fitting
  and section, `LIMITS`, `CODES`, the advisor's classes and their basis,
  the validation status per feature, and the conventions.
- The support matrix and the validation summary are package data,
  regenerated by `python3 -m hexmesh.agent._probe` and `python3 -m
  validation.tools.summary`; tests fail when either is stale.
- `hexmesh` is the console script a `pip install` creates; `python3 -m
  hexmesh.agent.cli` runs the same command without one.

**Cut, join and merge network models** (decision 0032; task 0066).

- `NetworkModel.select`, `cut`, `cut_at`, `join` and
  `NetworkModel.merge`: break a network at a valve, build each side, and
  join it back.  Or merge two files and join them at their shared end.
- Every cut, join and merge is logged in `model.log`, after the
  importer's entry.  `replay` re-applies the log to a fresh import, and
  `undo` reverts the last operation.
- The builder leaves cut ports as open ends.  It names an end at a cut,
  or at a selection's boundary, from its port.  Other names are
  unchanged.
- The readers moved to `hexmesh.interchange.importers`, and
  `hexmesh.interchange` exports `read_pcf` and `read_bathymetry`.
  `hexmesh.io.readers` still re-exports them.
- `hexmesh validate | estimate | describe | preview | advise | build`
  read a `.pcf` with `--spec SPEC.json`.

**Shells around a rectangle keep unequal counts** (decision 0041,
option B; task 0101).

- A stack of rectangular outlines no longer needs `nang_w = nang_h`.
  Every outline takes the core's `(nang_w, nang_h)`, so a 2:1 duct with
  a wall and lagging can be 8 × 4 throughout.
- A stack with a circle and a rectangle, a circle ↔ rectangle
  `Transition`, a round duct tap and `BundleSpec` keep equal counts per
  side: a circle carries one count.
- `advise` no longer ties a stack of rectangles, and names the fitting
  or layer that ties the counts.  `lagged_duct` at "medium" goes from
  936 000 to 526 500 cells.
- Nothing that built before changes.

**Second-order export** (decision 0034; task 0076).

- `Assembly.mesh(order=2)` (and `write(..., order=2)`) writes Hex27, or
  Hex20 with `incomplete=True`, with the high-order nodes on the true
  walls:
  - junction walls are re-projected;
  - bends are placed exactly on their arcs.
  Volume and wall area converge at order 4, against 2 for linear.
- An inverted second-order hex is an error naming the fitting.
- A `Wye` is rejected at order 2.
- `write_openfoam(order=2)` is refused, because `gmshToFoam` reads
  first-order elements only.

## 0.4.0 (2026-11-05)

**`convert(..., keep_orientation=True)`** (task 0074).

- `hexmesh.study.openfoam.convert` can pass `-keepOrientation` to
  `gmshToFoam`.  Without it, gmshToFoam (v2406) turned 6 valid hexes of
  a refined 90° wye inside out, and `checkMesh` failed.  It is off by
  default.

**Breaking: rectangular cores default to the H face** (decision 0036;
task 0087).

- A rectangular core is now one Cartesian patch (`layout="h"`), its
  walls graded by `first_cell=` or `mprg=` (the second cell from each
  wall over the first).  Circles keep the O-H face.
- Why: on the O-H rectangle the friction factor does not converge with
  refinement, and a Cartesian grid of the same cells converges at second
  order ([RESEARCH §7.11](docs/RESEARCH.md)).
- `nrad=` on a rectangular core without `layout="oh"` is now an error
  that names both fixes.
- Saved descriptions (`to_dict`, `Assembly.save`, study files) written
  before 0.4.0 have no `layout` key.  They still load as O-H and
  reproduce their meshes exactly.

**Migration.**  For each rectangular core with `nrad=`, either:

    .core("air", half_w=0.1, half_h=0.05, first_cell=0.001)     # H: grade the walls
    .core("air", half_w=0.1, half_h=0.05, nrad=3, layout="oh")  # keep the O-H face

Also in this release: H ports on duct taps and `Transition`s, shells
around an H core, the `Switch` length rule, and meshed non-orthogonality
in `mesh()`'s safety net (tasks 0084–0086).
