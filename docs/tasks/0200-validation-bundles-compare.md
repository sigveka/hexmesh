# 0200 — Bundles for other solvers and `validation compare`: Poiseuille, the bend and the tee

- **Status:** done (2026-12-14; the tee on its fixed-wall level 1, decision 0075)
- **Decision:** [0060](../decisions/0060-validation-readable-and-solver-neutral.md)
  point 4; [0063](../decisions/0063-gates-at-realised-conditions-compare-series.md)
- **Depends on:** 0198 (the stages and formats).  The tee's bundle and
  `compare` use 0186's fixed-wall level 1 (decision [0075](../decisions/0075-no-runs-beyond-this-machine-before-1-0.md));
  level 2 and 0187 are 1.x.
- **Blocks:** none.  Before 1.0.

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  The user (2026-11-28) wants the validation cases "to run for
other exporters": a user of another solver should be able to run a case
and get the same verdict.

**Do.**
1. **Convert the bend and the tee** to stages (0198's form):
   - `mesh.py`, `problem.json`, `openfoam.py`, `quantities.py`;
   - the precursor, chunked runs and time means from `validation/tools`;
   - every stored level reproduces from its stored fields within the
     card's tolerances, by `evaluate` on re-extracted samples where the
     fields exist, or by rerunning the cheapest level;
   - the volunteer cards and tags keep working.
2. **The bundle** per case (`python3 -m validation bundle <case> [--level
   L]`).  Built locally only, into the git-ignored `bundles/`: not
   committed, not on the docs site, not on a release (the user,
   2026-12-02; a note on decision 0060).  Delete a bundle when you're done
   with it, since the bend's is 305 MB:
   - the mesh in each checked format (`.msh` 2.2/4.1, `.unv`, `.su2`,
     CGNS where the gmsh build has it), with the group names;
   - `problem.json`;
   - the reference as CSV;
   - the samples layout and an example `samples.csv`;
   - a README: what to run, and what each boundary condition means in
     OpenFOAM, code_saturne, SU2 and Fluent terms (a table; Fluent named
     only from its documentation, as decision 0056 says).
3. **`python3 -m validation compare <case> <samples.csv> [--level L]`:**
   the verdict against the same gates, the same table as `run`, and the
   standard plots (0199) with the user's values beside ours.
4. **Test the vocabulary against a second solver:**
   - Poiseuille's bundle in code_saturne and SU2, from their existing
     export checks (0181, 0183), producing `samples.csv` and passing
     `compare`;
   - say what `problem.json` lacked, and fix it.
   The bend and the tee in a second solver are 0187's step 3 (the tee in
   code_saturne), which should use this bundle if it lands first.
5. Docs: the validation README's "Run a case in your own solver"
   section, giving the `bundle` command (there is no download).  The sheet
   (0199) names the command, not a link.  CHANGELOG.

**Accept.**
- Three bundles.
- `compare` gives the stored verdict from our own samples.
- Poiseuille passes `compare` from code_saturne and SU2.
- The bend's and the tee's levels reproduce on the converted drivers.

## Agent notes

- **Step 1, the bend:** done by task 0213 (13/14 and step 2): `mesh.py`,
  `problem.json`, `openfoam.py`, `quantities.py`; the chunked run from
  `validation/tools/march.py`.  Its compare from samples needs step 4's
  fixes (below).
- **`compare`** (`validation/cli.py`, `cmd_compare`):
  - takes a directory of samples files (or its `samples/`), or one file
    for a case with one set; the decision's `samples.csv` is one file
    per set here, as 0198 made them;
  - puts them in a level directory, runs the mesh stage (for
    `mesh.json`: cells, counts, quality), `evaluate` and `plot`, then
    the table `run` gives: our stored level against yours (`REPRODUCE`)
    and the gates with your level in place of ours;
  - refuses a case whose `evaluate` reads a solver stage's files, saying
    so, rather than mixing our run's files with the user's samples;
  - our own Poiseuille coarse samples (from `run --to extract`) give the
    stored values (Δ 3e-8 against 1e-5) and every gate passes.
- **`bundle`** (`validation/tools/bundle.py`, `cmd_bundle`): the level's
  mesh stage, then `mesh/` (our MSH 2.2 as is, MSH 4.1, `.unv`, `.su2`;
  `.cgns` where gmsh has CGNS, said otherwise), `mesh.json`,
  `problem.json`, `reference.csv` (a driver's optional
  `reference(args)`), `samples/` (the case's
  `example_samples/<level>/`), a README, and a zip.
  - the group names and the 5184 hexes read back from MSH 4.1 and
    `.unv` with gmsh; `.su2` has the three markers by name;
  - the README's boundary-condition table: OpenFOAM as our runs,
    code_saturne and SU2 as their export checks set them for
    Poiseuille (the developed-profile inlet marked untried), Fluent from
    its documentation only (decision 0056);
  - Poiseuille's coarse samples (68 KB) are committed as the example,
    so `compare` is tested without OpenFOAM, and the bundle's samples
    compare as ours.
- **The bend from samples** (step 4's "what `problem.json` lacked",
  found on the bend, and fixed):
  - `evaluate` read OpenFOAM-side files: `setup.json` (mesh facts,
    checkMesh) and `run.json` (the precursor's f, the run's record).
    Now the mesh facts come from the mesh stage (`mesh/meshes.json`), f
    from a samples file (`samples/precursor.csv`, kind `value`, new in
    the schema: one row for the whole run), and checkMesh and the run's
    record from an optional `solver.json` that `extract` writes.  With
    f alone, the precursor's record is computed as our run computes it
    (f against McKeon at the bend's Re), equal to the stored one;
  - the gates are on the time-accurate levels, not the steady ones.
    Their values (f, K, the planes' RMS and peak side) all come from
    samples of the final fields, so a time-accurate level evaluates
    from samples too, with `run.json` optional.  The averaged fields'
    samples are optional for every level;
  - `problem.json` lacked the turbulence model (only notes named
    OpenFOAM's wall functions): a `turbulence` entry (model, wall,
    inlet), new in the schema;
  - it described the steady levels' time only: a variant may now carry
    `initial` and `time` as well as boundaries, and the gated levels
    name the bend's `time_accurate` variant (Courant limit, the
    K and LDA-point bands over a flow-through, at most 12
    flow-throughs, the time mean reported, not gated);
  - a driver may give `stored_level(data, name)` (the bend's
    time-accurate levels are records under `extra`), `COMPARE_LEVEL`
    (the bend: `transient_fixed_k2`, where the plane gates are) and
    `COMPARE_NOTE` (printed in the bundle's README);
  - `compare` gives the gates with the user's level even when no stored
    level matches it;
  - checked: the bend k1, run through extract today, evaluates key for
    key as the pre-port run did and within 2e-7 of the stored K, with
    `solver.json` and from three samples files alone; recheck is
    unchanged for the bend and Poiseuille.  The bend's k2 bundle is
    305 MB (43 MB zipped), so the docs site can't simply host every
    level's bundle; it isn't published there yet.
- **Step 4, SU2** (2026-12-02): `validation/exports/su2/run.py --samples
  DIR` writes Poiseuille's samples from an SU2 run (`compare_samples`:
  SU2 is vertex-based, so each face's value is the mean of its four
  nodes', its area from its nodes; the planes are the mesh's faces at
  the plane's x, inlet and outlet the markers' faces).  The coarse
  level (k = 1, 5184 hexes, 2 min):
  - against Poiseuille at the flow SU2 carries, Δp is −0.61 % and u_max
    −0.99 % (`dp_err_mesh`, `u_max_err_mesh`); mass is conserved to
    0.37 %;
  - but SU2 carries 15.6 % less flow than the inlet velocity implies
    (`q_err`; the export check's `inlet_deficit`, 0.84): the inlet's
    rim nodes are the wall's, held at zero.  Against the imposed
    velocity, Δp is −13.9 % and u_max −15.2 %;
  - `compare` puts this one level into our three-level series, so the
    extrapolated Δp mixes two solvers and reads "oscillatory, fail".
  Both raise the questions below.  code_saturne is not tried yet: its
  image isn't on this machine (20 GB of disk free).

### Steps 6–9 (decision 0063), 2026-12-02

- **Step 6, Poiseuille at the realised flow.**  `problem.json` gains a
  `flow` entry (Q, U_b, Re; schema too: `rate`, `bulk_velocity`,
  `reynolds`, optional `reynolds_limit` for a gated Re) and the
  references `dp_ref_q`, `u_max_ref_q`.  `quantities.flow` gives
  `dp_ref_q`, `dp_n` (Δp over it), `dp_err_q[_signed]`, the same for
  u_max, `q_err_signed` and `re`, from the outlet flow.  `recheck` and
  the tests gate on them; Richardson takes `dp_n` and `u_max_n` (exact 1)
  at the ratios of the levels' `n_arc`.
  - The stored levels' samples weren't kept, so each level ran again
    (coarse from `example_samples/`, medium and fine rerun in scratch,
    OpenFOAM v1912, native): Δp and u_max reproduce the stored values
    within 6e-8.  Their measured flows are now stored (`q_in`, `q_out`
    and the realised-flow values, with `flow_from`).
  - Against the decision's table: Δp +1.607 / +0.494 / +0.176 % (table
    +1.606 / +0.493 / +0.175), extrapolated +0.049 % (+0.048), order
    1.81 (1.81); u_max +0.206 / +0.031 / −0.001 %, order 2.43 (about
    2.4).  The 0.001 % differences are the stored values' 4-digit
    rounding, which the decision's derivation went through.  Every gate
    passes.
  - Flow error −1.138 / −0.285 / −0.071 %, Re 98.86 / 99.71 / 99.93:
    exactly the inscribed polygon's area error, 4 n_arc sides.
- **Step 7, the bend.**  `problem.json`: `flow` with `reynolds_limit`
  0.01, and an optional `inlet` sample set (each face's flux), which
  `extract` now writes.  `quantities.realised(k, q)`: from the inlet's
  samples when there; for the stored levels, our inlet's flow, which is
  the precursor's U_b (a volume mean, so its flow per meshed area) times
  the meshed section, since the inlet maps the precursor's cells face by
  face.  That formula reproduces Poiseuille's measured flow to 5 digits
  (−1.1384 %).  `recheck` gates the realised Re on every gated level:
  time-accurate k = 1 Re 49 679 (−0.64 %), k = 2 Re 49 920 (−0.16 %):
  **pass**.  The tee waits on 0186 and 0187.
- **Step 8, `compare` over a series.**  `--level L DIR`, repeatable (or
  the samples after the case for one level).  A driver names
  `GATE_LEVELS` (Poiseuille: coarse, medium, fine; the bend: the two
  time-accurate levels) and `LEVEL_ERRORS`, the values shown beside
  ours per level.  With every gate level, `recheck` runs on the user's
  levels alone: ours, and our records kept under the same names, are
  dropped.  Otherwise each gate reads "not judged (needs …)" and the
  verdict is "incomplete".  A `mesh.json` in the user's directory is
  used instead of our mesh stage, so another series' ratios come from
  its meshes; our values aren't compared with a different mesh's.
  `validation/exports/su2/run.py --samples` now writes each level's
  `mesh.json`.  Tested on hand-written samples of our three levels
  (pass) and on one level (incomplete).
- **SU2's series through `compare`** (SU2 v8.6.0, task 0183's meshes
  k = 1, 2, 3: n_arc 6, 12, 18, so ratios 2 then 1.5 from `mesh.json`;
  rerun 2026-12-02 with `--samples`, 1 thread, k = 3 took about 70 min):
  **pass, every gate.**

  | k | Q − Q_stated | Re | Δp at the realised flow | u_max at the realised flow |
  |---|---|---|---|---|
  | 1 | −15.30 % | 84.70 | +1.691 % | +0.147 % |
  | 2 | −7.93 % | 92.07 | +0.420 % | +0.036 % |
  | 3 | −5.44 % | 94.56 | +0.187 % | +0.016 % |

  Δp: converging, order 2.01, extrapolated +0.002 %, GCI 0.23 %.
  u_max: converging, order 2.05, extrapolated +0.0003 %, GCI 0.02 %.
  At the stated velocity the same runs read −14 % (k = 1); at the flow
  they carried, SU2 is as close to Poiseuille as our runs are, and
  converges at second order.  One level alone gives "incomplete" (exit
  0).  The per-level rows beside ours say when a mesh differs from our
  level's (k = 3 against our k = 4).
- **Not done:** the tee (after 0186 and 0187).  Poiseuille from
  code_saturne is done (below, 2026-12-08).
- **Poiseuille from code_saturne through `compare`** (2026-12-08; the
  image was on this machine for task 0229):
  - `src/cs_user_poiseuille.cpp` also writes `faces.csv`: each interior
    face on a plane of `problem.json` (x = 0.3, 0.4, 0.5; the driver
    writes them in as `HEXMESH_PLANES`), its p and U interpolated
    between its two cells with the solver's own face weight
    (`mq->weight`), and each inlet and outlet face with its volume flux
    along +x (the outward boundary mass flux, ρ = 1, inlet's negated).
  - `run.py --samples DIR`: `compare_samples` turns `faces.csv` into the
    sets' `.csv` files with their columns, and `mesh_record` writes each
    level's `mesh.json`, as the SU2 check's.  Two tests without the
    solver (`test_export_drivers.py`).
  - **Run** (code_saturne 9.2.0, 1 process, k = 1, 2, 3: 5 184, 41 472,
    139 968 cells): the stored Δp errors reproduced (+1.65 / +0.41 /
    +0.18 % at U_b, order 2.04); each set has one face per section
    cell; the inlet and outlet fluxes sum to the solver's mass flow to
    1e-9.
  - **`compare poiseuille --level coarse k1 --level medium k2 --level
    fine k3`: pass, every gate.**

    | k | Q − Q_stated | Re | Δp at the realised flow | u_max at the realised flow |
    |---|---|---|---|---|
    | 1 | −1.138 % | 98.86 | +1.654 % | +0.328 % |
    | 2 | −0.285 % | 99.71 | +0.405 % | +0.075 % |
    | 3 | −0.127 % | 99.87 | +0.180 % | +0.033 % |

    Δp extrapolated +0.005 %; u_max extrapolated +0.002 %, observed
    order 2.15.  Its flow errors are ours at k = 1 and 2: a cell-centred
    code carries the meshed section's flow, as OpenFOAM does, where
    vertex-based SU2 lost 15 % at k = 1.  Against our same-named levels
    the values differ by 1e-3 or less (different solvers), and k = 3
    is not our fine mesh (`compare` says so).
  - **What `problem.json` lacked:** nothing for code_saturne.  The
    planes' x, the sets' columns and the flux's sign along +x were
    enough to write the samples from a cell-centred code.
- **Step 9:** the bundle README's "What the gates judge", from
  `problem.json`'s `flow`: the realised flow, why (a vertex-based code's
  inlet rim nodes), and whether Re is gated.
- **Step 5:** the validation README's "Run a case in your own
  solver": the `bundle` command (built locally; delete it after, the
  bend's is 305 MB), `compare` over a series, and what the gates judge.
  The sheet (0199) names the command for the two cases that have a
  bundle.  `su2/run.py`'s `mesh_record` also removes the empty folder
  its mesh file leaves.

## Questions for design

1. **What the inlet condition states.**  Poiseuille's inlet is "velocity,
   uniform: 0.005 m/s".  In a vertex-based code (SU2) the inlet's rim
   nodes belong to the no-slip wall, so the same words give 15.6 % less
   flow at k = 1 (task 0183's inlet deficit), and the gates, written
   against the exact solution at the imposed velocity, read −14 %.
   Options: (a) state the inlet as a flow rate (q = Ū πR²) with a
   uniform profile, so each code imposes what carries that flow; (b)
   keep the velocity, and judge another solver's level against
   Poiseuille at its realised flow (`dp_err_mesh`, as the export check
   does).  That changes the quantity gated, not the limits; (c) both:
   state the flow rate and keep the gates.  The numbers:
   - the gates use the exact solution at the imposed velocity
     (`DP_EXACT`, `dp_err`).  Our meshed inlet is 1.14 % smaller than
     πR² at the coarse level (0.28 %, 0.07 % finer;
     `area_err_signed`), so our flow is short by as much; that shrinks
     at second order and our extrapolated values land within 0.03 %;
   - SU2's shortfall shrinks at first order: 15.9 %, 8.1 %, 5.5 % at
     k = 1, 2, 3 (task 0183's `inlet_deficit`), so even its finest
     level is −5.3 % against the imposed-velocity exact Δp, while
     within 0.3 % of Poiseuille at its realised flow (`dp_err`
     there);
   - (a) would change our stored levels by up to 1.1 % (coarse), and
     needs each code to impose the flow; (b) leaves them as they are,
     and is what the export checks already judge.
   Recommendation: (b): gate another solver's levels against
   Poiseuille at its realised flow, and say so in the bundle's README;
   our own levels keep their gates as fixed.
2. **`compare` and a convergence series.**  Poiseuille's gates are on
   three levels (extrapolated values, error over levels, observed
   order).  `compare` with one level puts it into our series, mixing
   solvers.  Options: (a) `compare` takes every level of a series
   (`--level coarse DIR1 --level medium DIR2 ...`) and gives the gates
   only when the series is whole, else each level's errors against the
   reference alone; (b) keep one level, and mark the series gates
   "ours, with your level" (as now).  Recommendation: (a).

**Answers** (design session, 2026-12-02; the user chose both;
[decision 0063](../decisions/0063-gates-at-realised-conditions-compare-series.md)):

1. **Neither (a) nor (b) as written: one rule for every solver, ours
   included.**  A gated quantity is compared with the reference at the
   conditions the run realised (the flow measured from the samples), with
   the geometry as specified (radius R, not the meshed area).
   `dp_ref_mesh` stays a diagnostic.  The design session's re-evaluation
   of our stored Poiseuille levels: Δp at the realised flow is +1.606 %,
   +0.493 %, +0.175 %, extrapolated +0.048 %, order 1.81; u_max is
   +0.21 %, +0.03 %, −0.002 %.  Every gate passes.
2. **(a):** `compare` takes several levels, judges a series gate only on
   the user's complete series, and otherwise gives per-level errors and
   says "not judged (needs …)", with the verdict "incomplete".

**Steps added by the answers:**

6. **Poiseuille at the realised flow:**
   - `quantities.py` gives the reference at the realised flow, radius R
     (`dp_ref_q`, `u_max_ref_q`, or names you prefer), and the gates use
     it;
   - `problem.json` states the intended flow rate (and Re) as the
     problem.  "Uniform velocity" is how our runs impose it;
   - `q_err` and Re are reported for every level;
   - re-evaluate the stored levels from their samples, or from stored
     fields; rerun the coarse level if neither is kept.  They must agree
     with the decision's table to its rounding.  If they don't, record
     it here;
   - update `case.json`'s gate wording, the headline, `RESULTS.md`, the
     recheck tolerances and the README.
7. **The bend and the tee:** report the realised flow and Re for each
   level, and gate Re within 1 % on the levels that carry the gates.  If
   a stored gated level misses that, record it under *Questions for
   design*, and don't widen the limit.
8. **`compare` over a series:** `--level L DIR`, repeatable; series
   gates only on the user's complete series; otherwise each level's
   errors beside our same level's, and "incomplete".  Test it on SU2's
   three Poiseuille levels (task 0183's k = 1, 2, 3; their refinement
   ratios come from `mesh.json`), and with one level.  Record SU2's
   verdict and observed orders under *Outcome*, whatever they are.
9. **The bundle's README** says the gates use the realised flow, and
   why (a vertex-based code's inlet rim nodes are the wall's).

## Outcome

Done 2026-12-14.  The tee was the open part (decision 0075: its bundle
and `compare` on fixed-wall level 1); Poiseuille and the bend were done
by 2026-12-08 (*Agent notes*).

- **Step 7, the tee's realised flow and Re:**
  - `problem.json` gains `flow` (Q = U π R² of the branch carrying the
    total, Re 10⁵, `reynolds_limit` 0.01, with the note that our runs
    impose each velocity branch's flow exactly);
  - the `ports` set gains a `flux` column: each branch's volume flow,
    out positive, the sum of its boundary faces' `phi` at the run's end.
    `extract` writes it and `quantities.read` reads it;
  - `quantities.realised(total, re, flux)`: from the ports' fluxes, or,
    for a stored level without them, the imposed flow (0.00 %);
    `evaluate` stores it as each level's `flow`;
  - `recheck` gates the realised Re on every level a gate judges
    (`re_row`): today one, div_a_q0.6_k3, Re 100 000 (+0.00 %), pass.
    The sheet reads 5 of 6 gates met; RESULTS.md has the row and why.
  - **`GATE_LEVELS`** (the refined SST series k = 1, 2, 3 and the
    time-accurate fixed-wall level) and **`LEVEL_ERRORS`** (ξ_PG, ξ_MGb,
    the realised Re's error): `compare` named every stored level as
    needed before, the realizable k-ε comparisons included.
- **The run (2026-12-14, the user's OK, detached):**
  `fixed_div_a_q0.6_k1` again, to scratch, on the new extract.
  - ξ_PG and ξ_MGb identical to the stored values, as in 0199's run.
  - **The ports' fluxes:** a −7.85398e-3 m³/s (−πR², exact), c
    +4.71239e-3 (0.6 of it, exact), b +3.14065e-3, the pressure outlet,
    closing the balance to 0.01 % at the steady run's last iteration.
    Realised Re 100 000 to 13 digits.
  - Its samples (128 kB) are the bundle's example:
    `validation/junction_loss/example_samples/fixed_div_a_q0.6_k1/`.
  - **`compare junction_loss <those samples> --level
    fixed_div_a_q0.6_k1`:** ξ_PG and ξ_MGb the same as ours (difference
    0, tolerance 1e-6), "The same values as ours"; verdict *incomplete*,
    naming the four gate levels.  As the decision expects: level 1
    carries no gate of its own.
  - The run (about 150 MB) and `compare`'s `runs/` output deleted.
- **The bundle:** `bundle junction_loss --level fixed_div_a_q0.6_k1`:
  the mesh in four formats (37 MB; no CGNS in this gmsh), `problem.json`,
  the reference, the example samples, and the README with *What the
  gates judge* and the `flux` column.  Built to scratch and deleted.
- **Accept:** three bundles (Poiseuille, the bend, the tee); `compare`
  gives the stored values from our samples (all three); Poiseuille
  passes `compare` from SU2 and code_saturne; the bend's and the tee's
  levels reproduce on the converted drivers (the tee's level 1 to every
  digit, twice).
- **Tests:** `test_validation_stages.py` gains the tee's realised Re
  (the imposed flow, a 2 % short flux failing the 1 % gate, the row).
  Validation suite and the README and gallery tests: 649 passed.  ruff
  and mypy clean.
- **Not here:** the tee's level 2 and the tee in code_saturne (0186,
  0187: 1.x, decision 0075).
