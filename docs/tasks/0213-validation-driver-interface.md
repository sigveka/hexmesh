# 0213 — One validation driver interface: the shared parts once, all 14 drivers ported

- **Status:** done (2026-12-04)
- **Decision:** [0062](../decisions/0062-maintainability-before-1-0.md) (item 5);
  [0060](../decisions/0060-validation-readable-and-solver-neutral.md) (the stages)
- **Depends on:** 0198 (the stage pipeline, proved on Poiseuille).
- **Blocks:** none.  Before 1.0.  0199 and 0200 gain from it; coordinate
  the order with them.

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  14 drivers define `meshes`, `run_level`, `recheck`,
`write_case`, `results`, `table` and `analyse` by convention, with no
shared interface.  Task 0208's fix had to be made in seven of them, and
the tee repeated the bend's record-order bug.

**Do.**
1. **The interface:** a typed `Protocol` (or a small base class; say
   which and why) in `validation/tools`.
   - Its methods are 0198's stages: mesh, setup, run, extract, evaluate,
     plot.
   - It declares the case's levels and its gates.
   - A driver supplies only what is its own: geometry, boundary
     conditions, sampling, the quantity and its reference.
2. **The shared parts, once:**
   - the chunked transient run: resume, the record written before
     tidying, `housekeeping.tidy`;
   - level bookkeeping and the run state;
   - `recheck`;
   - result tables and `results.json`;
   - OpenFOAM version and Docker selection, which stays where 0203 put it.
3. **Port all 14 drivers,** one per commit, the cheapest first.
   - Port the tee (`junction_loss`) now, whole: the steady levels and
     the time-accurate path, before 0186's level 2 is rerun, so that
     run uses one driver throughout (design session, 2026-12-04, Q2).
     Its checks are step 4's, plus `tests/test_tee_resume.py` passing
     and a level-1 time-accurate run of one chunk giving the same
     `chunk_record` keys as before.  Tell the user when it's pushed:
     the rerun waits for it.
   - A driver that can't fit without distortion is recorded with the
     reason, under *Questions for design*.
4. **Behaviour preserved,** checked after each port:
   - `python3 -m validation recheck <case>` gives the stored numbers;
   - the mesh fingerprints (format 2) of each level are unchanged;
   - the cheapest level of each case, where it runs in minutes, still
     runs to the same verdict.  No long reruns.
5. **Volunteers:**
   - `volunteer.py` and the cards use the interface;
   - contributions from older tags are still checked;
   - check that tagged clones aren't affected.  They run their own code.
6. **Report:** each driver's lines before and after, and the shared
   module's.  CONTRIBUTING's *Run a validation case*, and `validation/README`
   on how to add a case, are rewritten for the interface.  CHANGELOG.

**Accept.**
- All 14 drivers, or all but recorded exceptions, use the interface.
- `recheck` and the fingerprints are unchanged for every case.
- Adding a case is documented against the interface.

## Agent notes

**The interface** is `validation/tools/driver.py`'s `Driver`, a
`Protocol`, not a base class.  Drivers are modules loaded by path
(`volunteer.driver`), and a module satisfies a Protocol as it is: there
is nothing to inherit or instantiate, and `import`-time behaviour is
unchanged.  A driver declares the following, and nothing else:
- `CASE`;
- `LEVEL_ARGS`: level → its arguments.  Not `LEVELS`, which most
  drivers already use with their own shapes;
- `FILES`: stage → (reads, writes), plus `OPTIONAL` and `SOURCES`;
- `MSH`;
- the six stage functions, each of a `stages.Level`;
- `recheck(data)`.

`problems(module)` names what a module lacks.

**Shared, once:**
- `stages(drv, runner)` and `level(drv, name, d)`;
- `run_stages`;
- `run_level`: a level stored with its wall time, its directory
  deleted unless `--keep-work`;
- the volunteer hooks `prepare`, `run` and `collect`.

`volunteer.driver(case)` wraps an interface driver (`_Hooks`), so the
tool and the cards call the stages.  `check_level` still limits which
levels volunteers run, and older drivers are returned as they were.
Contributions from older tags are checked by today's fingerprint and
`recompute`, as before.

**Ported:**
- **poiseuille** (1/14): stage functions over `mesh.py`, `openfoam.py`
  and `quantities.py`; `main()` uses `run_level`; its own hooks are
  gone.  `recheck` is unchanged.  The try-out gives the card's `dp`
  exactly, the mesh matches, and coarse reproduces (+3.0e-08, −3.6e-08).
- **heated_rod** (2/14):
  - split into `mesh.py`, `problem.json`, `openfoam.py` and
    `quantities.py`, with a new volume sample kind (`samples/cells.csv`)
    and the wall's heat flow per face, as laplacianFoam discretises it,
    made in `extract`;
  - `run.py` went from 381 to 225 lines;
  - level 1 of both series, run before and after the port on the same
    runner, gives the same values, key for key.  The only new key is
    `cores` (1), which the shared `run_level` records;
  - `recheck` is unchanged, and `validation run heated_rod --level
    graded-1` reproduces it (+0.0);
  - `--end-time` was dropped: the cap is `problem.json`'s.  The stage
    form of `run` now also serves a case without a volunteer card,
    taking `--runner` as given;
  - `REPRODUCE`: `dt0` and `l2_err` at 1e-6.  A driver without
    `REPRODUCE` says so instead of "reproduced".
- **layered_conduction** (3/14):
  - split into `mesh.py`, `problem.json`, `openfoam.py` and
    `quantities.py`;
  - `problem.json` gained `variants` (fixed and convection replace the
    outer wall's condition; a level names its variant), sample sets with
    a `region`, and the `convection` and `coupled` condition kinds (all
    added to the schema);
  - `run.py` went from 453 to 218 lines;
  - level 1 of both variants, run before and after the port on v2406,
    gives the same values key for key, plus `cores` (1);
  - the stored levels are 4-digit roundings from RESULTS.md; the port
    is within 5.2e-5 of them, and `REPRODUCE` is 1e-4 on `t0_err`,
    `t1_err` and `t2_err`;
  - level 1 takes 280 to 420 s a variant here (the README's "~1 min"
    is v1912's);
  - `--end-time` was dropped: the cap is `problem.json`'s
    (75 000 × k).
- **rect_duct** (4/14):
  - split into `mesh.py`, `problem.json`, `openfoam.py` and
    `quantities.py`; `run.py` went from 595 to 304 lines;
  - the mesh stage writes a directory, `mesh/`: the gmsh file and its
    roles for the hexmesh kinds (`h`, `hg`, `oh`), or the Cartesian
    control's `blockMeshDict` body, and `mesh.json` names which.  The
    setup stage runs gmshToFoam or blockMesh to match;
  - the run stage is Poiseuille's (`openfoam.run`, shared), and so are
    the dictionaries;
  - the extract is not shared with Poiseuille's.  Poiseuille's puts a
    plane face's centre at its vertices' mean, while the rect duct (and
    OpenFOAM) uses the area-weighted centroid, `face_geometry`.  Sharing
    would move the profile and centre-fit values off the stored
    full-precision levels.  Follow-up: Poiseuille's extract on
    `face_geometry`, after which one extract serves both;
  - every mesh kind at k = 1 for a/b 1 and 2 (7 levels), run before and
    after the port on v2406, gives the same values key for key.  The one
    difference is that `n_proc` is gone: `cores` records it;
  - against the stored levels (hexmesh of 2026-11-03), the port is
    within 3.4e-9 on f·Re, u_c and the profile error; `REPRODUCE` is 1e-6
    on `fRe` and `u_c`;
  - `recheck` prints the same 50 lines before and after;
  - the schema's inlet `profile` gained `developed` (the exact developed
    profile of the section, scaled to the meshed area);
  - `--end-time` was dropped: the cap is `problem.json`'s.
- **square_bend** (5/14):
  - split into `mesh.py`, `problem.json`, `openfoam.py` and
    `quantities.py`; `run.py` went from 539 to 287 lines;
  - the inlet match (`match_inlet`) is now a level of its own,
    `inlet_k2`.  `main` runs it and stores its values as `results.json`'s
    `inlet` extra, as before; the matched levels take `l_up` from there
    (`LEVEL_ARGS` lists them once it is stored);
  - the interpolation from cell centres (linear in the Delaunay
    tetrahedra of the 40 nearest) is solver-neutral, so it is in
    `quantities.sample`.  A bend level's extract samples at the measured
    points and the symmetry lines, a station at a time as before.  The
    inlet level's extract writes its cells, and evaluate samples them,
    because the check at x* + 0.25 D can only be placed once x* is
    known;
  - extract writes a `samples/` directory, as its files differ by level
    kind;
  - the schema's point and line sets may name generated points
    (`points`, a description) instead of coordinates;
  - `matched_k1`, `rig_k1` and `inlet_k2`, run before and after the port
    on v2406, give the same values exactly, x* included; `recheck`
    prints the same 34 lines;
  - the run stage is Poiseuille's (shared); `--end-time` was dropped:
    the cap is `problem.json`'s;
  - `REPRODUCE` is empty: the gated quantities are per station, which
    the flat comparison doesn't reach.
- **heated_pipe** (6/14):
  - split into `mesh.py`, `problem.json`, `openfoam.py` and
    `quantities.py`; `run.py` went from 613 to 216 lines; `recheck` prints the same lines;
  - the run stage marches in chunks of 500 iterations until Nu, dT_b/dx
    and the solid drops each change by less than 1e-6 between chunks
    (`problem.json`'s `time.stop`).  After each chunk it writes the
    extract's samples into `d/probe` and computes the quantities from
    them, so convergence is judged on exactly the values evaluate
    reports.  `run.json` records the march, and a stopped march starts
    again from the set-up state;
  - k1, run before and after the port on v2406, gives the same values
    key for key (2 000 iterations; 1 869 s before, 1 650 s after);
  - against the stored k1 (rounded from RESULTS.md, hexmesh
    `d1baada+local`), Nu agrees within 1e-6, and so do the errors
    against the meshed reference (`dt_steel_err`, `dt_insulation_err`,
    `dtb_dx_err`), to their 3 digits.  But the absolute values are off:
    `dt_steel` and `dt_insulation` 0.29 % lower, `dtb_dx` 0.86 % higher.
    The old driver gives today's values too, so the port isn't the
    cause.  It looks like a different meshed reference when RESULTS.md
    was written.  `REPRODUCE` is on `nu` (1e-5) and the two errors
    (5e-3); rerunning the stored levels at full precision would settle
    it (about 17 h);
  - `run heated_pipe` without `--level` now names a level to run (any
    case on the interface without volunteer levels); the CLI test for a
    case with no runnable level uses junction_loss, the last to be
    ported;
  - `--end-time` was dropped: the cap is `problem.json`'s.
- **turbulent_pipe** (7/14):
  - split into `mesh.py` (with the cases: Re_b, DNS, wall cell, wall
    treatment), `problem.json`, `openfoam.py` and `quantities.py`;
    `run.py` went from 566 to 259 lines;
  - extract writes the cells, the wall's faces (unit normal, the wall
    cell's distance along it) and a new sample kind, `series`: the
    pressure gradient `meanVelocityForce` applies, each iteration (in the
    schema).  The wall shear and the drift come from it in evaluate;
  - the run stage is Poiseuille's (shared).  `run.py` re-exports the
    templates the turbulent bend and junction loss use (`CONTROL`,
    `SCHEMES`, `SOLUTION`, `TURBULENCE`, `FVOPTIONS`, `CREATE_PATCH`,
    `WALL`, `DIMS`);
  - lowre_550, wf_550, wfs_550 and wfs_1e5 at k1, run before and after
    the port on v2406, give the same values key for key; `recheck`
    prints the same 24 lines;
  - against the stored levels (hexmesh of 2026-11-05), today's
    wall-function levels are within 3e-8 and lowre_550_k1 within
    8.8e-6.  `REPRODUCE` is 2e-5 on `f` and `uc_over_ub`;
  - `--end-time` was dropped: the cap is `problem.json`'s.
- **womersley** (8/14):
  - first a fix (its own commit): task 0196 had put `of.num(...)` inside
    the fields of two plain `str.format` templates (Womersley's and the
    pulsatile stenosis's `CONTROL`), so both drivers failed at their
    first controlDict with `KeyError: 'of'`.  The callers pass `of.num`
    text now; a new architecture rule rejects a call inside a plain
    template's field (docstrings aside), and flags the old template;
  - split into `mesh.py`, `problem.json` (the exact Womersley inlet as a
    `developed` profile `with` α and A), `openfoam.py` and
    `quantities.py`; `run.py` went from 642 to 311 lines;
  - levels k1, k2, k4 and `<level>-dt2`.  A dt2 level's setup starts from
    its base level's directory, `../<base>/case`, which its stamps
    don't cover; `main` keeps the base until then, as before;
  - the run stage marches period by period, sampling each period's
    planes (the extract's samples, in `probe/`) to judge periodicity,
    and keeps the last period's writes for extract.  `run.json` records
    the march and the inlet check;
  - k1 and k1-dt2, run before and after the port on v2406, give the same
    values key for key; `recheck` prints the same 10 lines;
  - the stored levels are rounded from RESULTS.md: today's k1 is within
    1.0e-6 on `dpdx_amplitude` (6 digits) and 1.7e-5 on
    `profile_max_all` (3).  `REPRODUCE` is 1e-5 and 1e-3.
- **stenosis** (9/14):
  - split into `mesh.py`, `problem.json`, `openfoam.py` and
    `quantities.py`; `run.py` went from 701 to 302 lines;
  - extract writes every cell's axial velocity, the wall faces (unit
    normal, the wall cell's distance and velocity) and the inlet and
    outlet fluxes; the slabs, fits and wall shear are in evaluate.  The
    run stage marches in chunks, judging each on those samples;
  - the DNS file has no licence, so it stays out of the repository: main
    downloads it into the work directory's `reference/`, and evaluate
    compares with it when it is there (an optional read,
    `../reference/re500_vel.dat`, so it enters the stamp);
  - `--end-time` is `problem.json`'s `max_time` now, and `--repost`
    is gone: rerun a kept level's extract and evaluate stages instead;
  - coarse and k2 (np 2), run before and after the port on v2406, give
    the same values key for key (`n_proc` is now `cores`); `recheck`
    prints the same 9 lines.  Against the stored k2, today's is within
    1.5e-6 (`x_reattachment_probe`), so `REPRODUCE` is 1e-5;
  - a parallel run leaves `log.pimpleFoam.<t>.decomposePar` and the like
    beside the chunks' logs: extract takes only the chunks' (found by k2
    at np 2, not by coarse).
- **The Womersley port dropped three names** (`_header`, `_vectors`,
  `time_name`) that the pulsatile stenosis took from it; the pulsatile
  baseline found it.  Fixed in the Womersley commit, and a new test
  checks every name a driver takes from another case's module.
- **stenosis_pulsatile** (10/14):
  - split into `mesh.py` (the steady stenosis's), `problem.json`,
    `openfoam.py` and `quantities.py`; `run.py` went from 669 to
    320 lines;
  - the twelve phases to write and sample at (the DNS files' flow-rate
    phases and the nominal ones) are data in `problem.json` now, so the
    run stage doesn't need the DNS files; `main` recomputes them from the
    files and stops if they differ;
  - extract converts the `sets` function object's lines (axis, probe,
    the eight station diameters) at the last period's phases to CSV; the
    rows, features and DNS comparison are in evaluate, which compares
    when the six files are in the work directory's `reference/` (optional
    reads, so they enter the stamp);
  - levels coarse … k4 and `<level>-co0.25`, whose setup warm-starts
    from its base level's directory;
  - `resample` is gone: rerun a kept level's extract and evaluate;
  - coarse and coarse-co0.25, run before and after the port on v2406,
    give the same values key for key (rows, comparison, extras);
    `recheck` prints the same 6 lines, and the `sets` dictionary text is
    the same character for character.  The stored levels are rounded
    from RESULTS.md, so `REPRODUCE` is empty.
- **helical_pipe** (11/14):
  - split into `mesh.py`, `problem.json`, `openfoam.py` and
    `quantities.py`; `run.py` went from 728 to 321 lines;
  - the volunteer hooks are the stages now; the run directory keeps the
    layout volunteers' runs have had (`case/`, `source/` until mapped,
    `source.json`), and `solve_s`, `check_level` and `recompute` stay;
  - a mapped start: the mesh stage writes the source level's mesh too
    (`mesh/source.msh`), setup sets up `source/`, and the run stage
    solves it, maps its field and deletes it, as the volunteer `run`
    did.  Its record goes to `extra.json`, which the interface now
    merges into `results.json`'s extras (`run_level`) and returns from
    `collect`;
  - the interface's `collect` refuses a level only when it isn't
    finished: a level may say `finished` (here: converged, or at the
    5000-step limit, as `re3000_n8` is); else `converged` decides as
    before;
  - `--end-time` is `problem.json`'s `max_iterations`;
  - re1800_n8 (np 2), run before and after the port on v2406, gives the
    same values key for key (`f_history` too; new keys `cores` and
    `finished`); its mesh is byte-identical, so volunteers' mesh
    fingerprints hold; `recheck` prints the same 9 lines.  Against the
    stored level, f is within 1.3e-9 (`REPRODUCE` 1e-6);
  - the mapped start, checked in scratch with `MAP_FROM = {12: 8}` and a
    100-step limit on both drivers (the real n16 → n24 is hours here):
    the same values and the same source f.  The source record now has
    `solve_s` (as volunteers' had) and takes `f_vs_stored` from the
    committed `results.json` (as volunteers' did; the old `main` used
    the `--json` store, the same file by default).
  - a mapped start's source mesh record is `mesh/source.json`, not a
    key of `mesh.json`, whose schema allows no other keys (found while
    porting MMS; a test checks it on a small rod).
- **mms** (12/14):
  - split into `mesh.py` (the case catalogue: `CASES`, the scheme and
    wall-flux variants), `problem.json`, `openfoam.py` and
    `quantities.py`; `run.py` went from 772 to 345 lines;
  - what only gmsh knows goes out of the mesh stage as files: each hex's
    vertex centroid, fitting and block (`mesh/hexes.csv`) and
    `mesh/fittings.json` (names, focus, the wave numbers from the k = 1
    mesh, gmshToFoam's would-be flips, the largest edge ratio).
    `mesh.json`'s schema has no room for them;
  - extract writes every cell (centre, volume, T, at a patch, at a wall),
    every interior face's two cells, and every wall face's cell and
    non-orthogonality; evaluate matches cells to hexes and computes the
    errors from those;
  - a level's arguments carry its `fvSchemes` edits and wall condition,
    so they enter the stamps; levels `<case>_k1` … `_k4`;
  - the level's `focus` is the focus fittings' errors, as stored before:
    `results()` overwrote the names under the same key in the old driver
    too.  The new plot (`plots/fittings.png`, per-fitting errors) reads
    the names from `mesh/fittings.json`;
  - `REPRODUCE` takes a dotted name (`all.l2`) now, and a quantity the
    stored level lacks is reported "not compared" instead of raising:
    `run womersley --level k2-dt2` raised a KeyError, its stored level
    being a summary without the amplitude.  A test checks every ported
    driver's `REPRODUCE` names numbers its stored levels have;
  - `--end-time` is gone: it is `problem.json`'s `max_iterations` (200);
  - six cases at k = 1 and 2 (straight, tee, transition_lsq,
    duct_tap_rect_lim, reducer_s005_flux, wye60_shell), run before and
    after the port on v2406, give the same values key for key; within
    1e-12 of the stored levels (`REPRODUCE` 1e-6); `recheck` prints the
    same 34 lines.
- **turbulent_bend** (13/14):
  - split into `mesh.py` (the families, the bend network and the
    precursor), `problem.json` (lengths in D, so the code computes the
    same floats), `openfoam.py` and `quantities.py`; `run.py` went from
    1372 to 472 lines;
  - the mesh stage writes the bend's and the precursor's meshes (and a
    time-accurate level's source meshes, the level below) and
    `mesh/meshes.json`; setup converts them into the layout volunteers'
    runs have had (`precursor/`, `bend/`; `level/`, `source/`);
  - extract writes each LDA plane's slab of cells and K's two slabs
    (and the averaged fields' twins); evaluate interpolates and takes K.
    The time-accurate run judges its chunks, and records its source's
    final K, with the same functions in memory;
  - levels: the steady families at k = 1 … 4 and
    `transient_fixed_k1` … `_k4`; the `--transient` studies (stored
    as extras) stay `main`'s;
  - `REPRODUCE` is `k_bend` only: the planes' keys (`2.43`) hold a dot,
    which a dotted name can't address;
  - k1 and fixed_k1 (steady), run before and after the port on v2406,
    give the same values key for key (new key `finished`); within 2e-7
    of the stored K; `recheck` prints the same 18 lines; every constant
    and dictionary template is the old one's;
  - the time-accurate path, checked in scratch with both drivers'
    `transient_run` capped (`max_ft`, `washout_ft` 1e-6) through their
    volunteer hooks on transient_fixed_k2: the same k1 and k2 meshes
    byte for byte, the same setup, source start (703 steps), source
    chunk and `source.json`, mapped start, `0/` fields, controlDict and
    cell zones, and the k2 chunk's first 4 steps identical.  The user
    stopped both there (one core each, about 3 min per step): the k2
    chunk's end, its extract and evaluate, and the averaged fields
    weren't compared.
- **The chunked run, once** (step 2; the user chose: a stand-in solver's
  tests, and the cheapest level of each driver that runs in minutes):
  - `validation/tools/march.py`: `march(chunk, stop=, limit=, record=,
    after=)`.  It reads the record back (resume), runs a chunk, appends
    its row, writes the record, then calls `after(rows, done)` to tidy:
    the record is always written before anything is tidied (task 0208).
    `stop` and `limit` are asked before the first chunk too, so a
    finished march resumes into nothing;
  - the six drivers' loops are on it: heated pipe, Womersley, stenosis,
    pulsatile stenosis, helical pipe (its `f_history.json` is the
    record), turbulent bend (`chunks.json`).  Each keeps its chunk and
    its stop rule; the helper is injected by `run.py` (the bend's
    `openfoam.py` loads it, as it loads its other tools) and enters the
    run stage's sources;
  - one order changed: the helical pipe purged old times before writing
    its record; now after.  The values don't depend on it (f is read
    from the latest time, which the purge keeps);
  - the pulsatile stenosis and the bend, old loop against new on a
    stand-in solver (scratch): the same `run.json` and the same
    sequence of solver, sample, inlet and prune calls for the pulsatile
    stenosis (periodic, at the period limit, one period); for the bend
    the same record, `chunks.json` and tidied times when converging, at
    the flow-through limit, by the Q4 window, and when stopped after
    two chunks and resumed;
  - real runs, old driver (bd5c534) against new, key for key: heated
    pipe k1 (converged at 2000 iterations, 28 min), Womersley k1,
    stenosis coarse and helical re1800_n8 give the same values; only
    timing keys differ.
- **Step 6, the report** (lines from `wc -l`; *before* is every `.py`
  in the case folder at 3f3f5b5, the commit before the first port;
  *after* is `run.py`, and every `.py` in the folder now):

  | Case | before | `run.py` after | all after |
  |---|---:|---:|---:|
  | heated_pipe | 613 | 218 | 866 |
  | heated_rod | 384 | 225 | 576 |
  | helical_pipe | 696 | 324 | 964 |
  | layered_conduction | 455 | 219 | 655 |
  | mms | 772 | 345 | 1068 |
  | poiseuille | 632 | 381 | 884 |
  | rect_duct | 595 | 304 | 814 |
  | square_bend | 539 | 287 | 833 |
  | stenosis | 701 | 305 | 978 |
  | stenosis_pulsatile | 669 | 322 | 964 |
  | turbulent_bend | 1372 | 473 | 1767 |
  | turbulent_pipe | 566 | 259 | 822 |
  | womersley | 644 | 314 | 951 |
  | **13 cases** | **8638** | **3876** | **12142** |

  Shared modules from this task: `validation/tools/driver.py` 192
  lines, `march.py` 53 (`stages.py`, 266, is 0198's).
  - `run.py` halves, but each case's code grows by about 40 % in all.
    The growth is the stage boundaries: each stage writes its files and
    the next reads them back (the samples' CSVs, `setup.json`,
    `run.json`), where the old drivers passed values in memory, and
    each new module has its docstring and loader.  The duplicated loops
    and bookkeeping are gone, so a fix such as 0208's is made once.
  - junction_loss (1618 lines at 3f3f5b5, 1720 now with 0186's
    changes) isn't ported yet: it waits for 0186.
- **Step 6, the docs:** `validation/README.md`'s *How a case runs* now
  covers every case but the tee and the chunked run.  A new section,
  *Adding a case*, gives the files, the names `run.py` defines and the
  shared tools, with `heated_rod` as the example.  CONTRIBUTING's *Run
  a validation case* points to it.  The CHANGELOG has the entry.  The
  CLI's "doesn't run as stages yet (Poiseuille does)" lost its stale
  parenthesis.

- **junction_loss** (14/14, 2026-12-04; answer 2: whole, before 0186's
  level-2 rerun):
  - split into `mesh.py` (the families, the tee and the precursor),
    `problem.json` (new; it validates against the schema),
    `openfoam.py` (the dictionaries, the cases, the steady and the
    time-accurate runs, `cycle_check`, the slice) and `quantities.py`
    (the coefficients, the profile and the time-mean statistics, from
    the samples alone).  `run.py` went from 1755 to 521 lines, and the
    four files hold 2240;
  - levels (204): every configuration and q at k = 1, 2, 3, steady
    (refined and fixed wall) and time-accurate (fixed wall); the rke,
    rke + nutk and from-rest transient studies at the two convergence
    points; the Reynolds check.  `main` adds any other combination of
    its options as a level when asked.  Every stored level is one but
    `q5stop_fixed_div_a_q0.6_k1` (0050 Q5's stop, a method the driver no
    longer has; the old `level_argv` couldn't name it either);
  - the samples: the ports' areas, each branch's layer pressures for
    every field of the steady window and for their mean (or pMean), and
    on a time-accurate level the station layers' p at every step
    (`zones.csv`, `stations.csv`); the precursor's f.  The layers are
    written exactly as the old code computed them, so evaluate does the
    same arithmetic.  The wall's y⁺ is a solver fact (`solver.json`);
  - the time-accurate run is on the shared march: `transient/start.json`
    (the precursor, the steady start, the flow-through, Co) and
    `transient/chunks.json` (each chunk's record and running mean) in
    place of `history.json`.  `--max-hours` stays an option of `main`
    (a module setting the run stage reads, not a level argument: a
    capped run is the same level stopped early).  The slice is still
    written beside the level, `<level>_midplane.vtp`;
  - the steady levels run as every stored one did (8000 iterations, the
    mean over the last 2400, 12 fields).  The old defaults (4000, 1000,
    10) had never made a stored level; the README passed the stored
    values.  `--end-time`, `--window` and `--samples` are gone;
  - `reference()` (the CSV's rows) is `measured()`, and `reference(args)`
    is the bundle's table, as the other drivers'.  `bundle
    junction_loss` works; the sheet now offers it;
  - the CLI's path for a case on its own driver (`level_argv`,
    `_driver_command`, `_run_driver`) is gone with its last user.  The
    tests for "a case without stages" stand a bare driver in;
  - checks: `recheck` and `analyse`, old and new on `results.json`, give
    the same rows; the meshes of `div_a_q0.6_k1`, `fixed_div_a_q0.6_k1`
    (and its precursor) and `com_c_q0.2_k1` are byte-identical to the
    old driver's; `validation run junction_loss --level
    fixed_div_a_q0.6_k1 --np 4` reproduces ξ_PG and ξ_MGb to +0.0, and
    its values match the stored level key for key (plus `finished`);
  - the time-accurate level 1, old driver and new, each capped after
    one chunk (`--max-hours 0.0001`, 2 processes): the same precursor,
    steady start and flow-through; the chunk's record the same keys and
    values (1878 steps to t = 4.375 s, one attempt; the clock 4199 s
    against 4203 s); U, p, k, ω and ν_t after the chunk byte-identical,
    and the controlDict and station zones too.  Neither can read
    coefficients after one chunk: pMean starts at 2 flow-throughs.  The
    old driver failed inside its run, the new one at extract;
  - `tests/test_tee_resume.py` passes on the re-exported names.

- **Answer 1 done (2026-12-04): the contribution file is opt-in.**
  `validation/cli.py`'s `run`:
  - `--contribute` on a level that isn't open to volunteers (a stage
    level such as `poiseuille --level coarse`, or a case run by its own
    driver such as the tee) is refused before anything runs, naming
    `list --open`;
  - on a card level without `--contribute`, `collect` writes the record
    into the run folder, `check` runs on it as stage 4, and the folder
    goes afterwards unless `--keep` (which keeps the record there and
    says where).  Nothing lands in the working folder.  With
    `--contribute`, the file goes to the working folder as before and
    the run folder is deleted after collect;
  - the try-out still ends "A try-out: nothing to send."; stage 3 reads
    "collect: the run's record"; `check`'s hint and help say "the
    .contrib.json that `run --contribute` wrote".
  - VOLUNTEERS.md: the open levels' commands already had `--contribute`;
    the try-out's sample output and its "Accepted means…" paragraph
    changed (no file to delete), and Poiseuille's card's `returns`.
  - Tests (`tests/validation_suite/test_validation_cli.py`): the fake
    `collect` writes where it's told; a run without the flag leaves no
    `.contrib.json` in the working folder and no run folder (with
    `--keep`, the record is in the run folder); with it, the file is in
    the working folder; refused on a stage level and on the tee.

## Questions for design

Raised with the user by the coding session; the user sent both here on
2026-12-04.

1. **Should any run make a contribution file, by choice?**  The user's
   answer: *"Can it just be voluntary (opt-in) to write a contribution
   file?"*  Today (`validation/cli.py`, `run`):
   - a level on a volunteer card always writes
     `<case>-<level>.contrib.json` (prepare, run, collect, check);
     `--contribute` only adds where to send it and the credit;
   - a level run as stages (`run <case> --level L`, 0198) or by the
     case's own driver writes none.
   So the user's wording is a change in two ways: the file would be
   written only with `--contribute`, and on any level, not only a card's.
   For the design session to settle (a decision, not a coding choice):
   - **What is checked without a card.**  `volunteer.check` compares the
     mesh with the one the card's tag makes, and the card fixes the
     OpenFOAM version and the requirements.  A level without a card has
     no pinned tag: check against the contributor's commit
     (`environment.hexmesh`) instead, or require a tagged commit?
   - **What it counts as.**  A contributed result for a level the
     maintainers already ran: a second opinion stored beside it, a
     replacement, or only a report?  Decision 0044's credit and
     `results.json`'s `contributed` field assume a card level.
   - **Default off for card levels too?**  A card level's file costs
     nothing and the try-out relies on it (`check` runs on it); making
     it opt-in there changes VOLUNTEERS.md's steps.
2. **The tee's steady levels on the stage interface before 0186/0187?**
   Step 3 ports the tee (`junction_loss`, 1720 lines) only after 0186's
   level 2 is stored.  That level was stopped at 1.22 flow-throughs and
   its state deleted on 2026-12-03 (task 0199): it reruns from the start
   on better hardware, with no date.  The steady levels (k = 1, 2, 3,
   stored) don't depend on it.  Port them now, as stages, leaving the
   time-accurate path on the old driver until 0186 ends (two code paths
   in one case for a while), or keep the tee whole and wait?  0200's tee
   bundle and 0168's card wait on the same port.

**Answers (the design session with the user, 2026-12-04).**

1. **Opt-in, open levels only.  No new decision: decision 0061 already
   says it.**  Its command table gives `run … --contribute` as "the
   same, plus the machine record and the contribution file", so a run
   without the flag writes no file.  The code deviates from 0061 there.
   - **Bring the code in line:** `<case>-<level>.contrib.json` is
     written to the working folder only with `--contribute`.
   - **Without the flag:** a card level, and a try-out, still runs
     `check` as stage 4.  It checks a record kept inside the run folder,
     deleted with it unless `--keep`.  So the try-out still checks the
     setup, and nothing is left to send.
   - **Only levels open to volunteers** (on a card) take
     `--contribute`.  A level already stored here refuses it, saying the
     level isn't open and pointing to `list --open`.  So the
     questions of what is checked without a card, and what a second
     result counts as, don't arise.  Reproductions of stored levels can
     come later if a volunteer asks for them, as a decision of their
     own.
   - VOLUNTEERS.md's steps and the card text gain the flag where they
     tell volunteers to send a file.  A test that a run without the
     flag leaves no `.contrib.json` in the working folder.
2. **Port the tee now, whole** (the user chose this over the split):
   step 3 is changed above.  The rerun of 0186's level 2 starts from
   t = 0 on other hardware, so porting first changes no driver
   mid-run, and it avoids two code paths in one case.  0200's tee
   bundle and 0168's card then build on the ported driver.

## Outcome

- **All 14 drivers are on the interface** (`validation/tools/driver.py`'s
  `Driver`), the tee last.  The shared parts are in `driver.py` (192
  lines) and `march.py` (53).  `recheck` gives the stored rows for every
  case, and the meshes are byte-identical where checked (notes above,
  per case).
- **Lines:** the 13 cases' table is in the notes; the tee's `run.py`
  went from 1755 to 521, and its four files hold 2240.
- **Docs:** `validation/README.md`'s *How a case runs* covers every
  case; *Adding a case* is written against the interface.  CHANGELOG.
- **Answer 1:** the contribution file is opt-in (`--contribute`), on
  open levels only.
- **Tests:** the fast suite passes (see the commit); new tests in
  `test_validation_cli.py` for the tee's stage levels and the opt-in.
- **Surprises:** the tee's stored steady levels ran with options its
  defaults didn't give (8000/2400/12), so the defaults couldn't
  reproduce them; and a time-accurate level stopped before averaging
  begins has no coefficients in either driver.
- **Proposed follow-ups:** for 0186's rerun, a `--max-hours` that
  stops before 2 flow-throughs leaves no level to store (as before);
  extract could report the run's state instead of failing.  For 0168,
  the tee's volunteer card can now use the stage hooks.
