# 0200 — Bundles for other solvers and `validation compare`: Poiseuille, the bend and the tee

- **Status:** in progress (Poiseuille and the bend; the tee after 0186 and 0187)
- **Decision:** [0060](../decisions/0060-validation-readable-and-solver-neutral.md)
  point 4
- **Depends on:** 0198 (the stages and formats).  0186/0187 for the tee,
  whose runs are in flight on today's driver.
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
   L]`, also on the docs site):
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
   section; the sheet (0199) links each case's bundle.  CHANGELOG.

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

## Questions for design

## Outcome
