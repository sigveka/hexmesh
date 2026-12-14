# 0199 — Case sheets, standard plots, a glossary and a scorecard for every validation case

- **Status:** done (2026-12-14: the tee's picture from level 1, decision 0075)
- **Decision:** [0060](../decisions/0060-validation-readable-and-solver-neutral.md)
  points 1 and 2
- **Depends on:** none: it works from the stored `results.json`.  The flow
  pictures need fields, so they come where a level runs (0198's
  `extract`, or a run already planned).
- **Blocks:** none.  Before 1.0.

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  The user (2026-11-28): validation should be "easy to understand
for humans (both the code, setup and results)", and asked for more
visualisation.

**The layout is settled** (the user, 2026-11-28: "very nice"): the
mock-up in [`docs/mockups/bend-case-sheet.html`](../mockups/bend-case-sheet.html),
drawn from the bend's stored results.  Follow its order and parts:
- the question;
- the verdict box with "How sure";
- the setup (dimensioned geometry, boundary conditions in words, the
  section drawn from the level's parameters, reference and gates);
- the results (profiles per station, gate margins, convergence, run
  history, the flow picture, the solver-side spread);
- "Run it" (the six stages, here and in your own solver, the volunteer
  level);
- glossary terms as inline explanations on hover or tap.
The generator writes the sheet as a page on the docs site, with a short
Markdown summary in the README.  The mock-up is a reference, not a
template to copy by hand.

**Do.**
1. **The glossary** (`validation/GLOSSARY.md`, and on the docs site), in
   plain words, a short paragraph each, with a small picture where it
   helps:
   - gate; V1–V4; a miss;
   - level and `refined(k)`; the fixed-wall family;
   - observed order; Richardson extrapolation; GCI; oscillatory
     convergence;
   - y⁺ and wall functions;
   - steady plateau against time mean; flow-through;
   - export check.
2. **The standard plots** (`validation/tools/plots.py`, one style), from
   `results.json`:
   - **result against reference,** with the gate band shaded and the
     verdict in the title;
   - **convergence:** each gated quantity against h (cells^(-1/3)),
     with the extrapolated value and its GCI band.  An oscillatory
     series is drawn as such, with its range;
   - **time history** where a level stores one (the bend's and the tee's
     transients), with the averaging window and the stop;
   - SVG for the sheet, PNG for the gallery.
3. **The case sheet**, generated (`python3 -m validation sheet <case>`)
   into the top of each case's README, between markers, so the
   hand-written method stays below.  Every case has the same layout:
   - the question in one sentence;
   - a dimensioned sketch of the geometry (from the assembly: lengths,
     D, radii, as a simple 2-D drawing);
   - the mesh picture with its named groups coloured (the gallery's
     renderer);
   - the boundary conditions in physical words, one line per group;
   - the reference, with its citation;
   - the gates;
   - the verdict;
   - the plots from step 2;
   - links to the glossary and to `RESULTS.md`.
   Write a one-sentence question and the boundary-condition lines for
   each case in its `case.json` (new fields, schema updated), so the
   sheet is data, not prose in the generator.
4. **The flow pictures.**  Where the slices live (the design session,
   2026-11-29): a level's slice is committed as compressed VTK in
   `validation/<case>/slices/` if it is at most 2 MB.  A larger one keeps
   only its rendered images, with the slice deleted.  The tee's level-1
   slice is 0.2 MB.  The pictures: for the bend, the tee, the helical pipe, the
   square bend and the stenosis.  Use a slice from the finest level that
   runs next anyway (0186's level 2, 0197's levels), or the cheapest
   level that shows the feature, if it runs in under an hour.  Render it
   offscreen in a pinned container (pyvista or ParaView), never as a
   hexmesh dependency.  List which cases got one and which wait.
5. **The scorecard** on the Validation page and the docs site: every case
   × verdict, and each gate's margin as a bar (how far inside or outside
   the band).  Export checks in their own table (decision 0057).
6. **Check for a newcomer:** have someone, or a fresh agent session with
   only the sheet, answer "what does this case test, and did it pass,
   and how sure are we?" for three cases.  Record the answers and fix
   what they got wrong.
7. Tests: every case's sheet generates; each plot is written for a case
   that has the data; `case.json`'s new fields are in the schema.
   CHANGELOG.

**Accept.**
- Every case has a sheet with its plots.
- The glossary is on the site.
- The scorecard shows every case.
- The newcomer check is recorded.
- Flow pictures listed (done or waiting, with the run they wait for).

**Note (the design session, 2026-11-29): `show` reads its own way
today.**  Task 0203's `python3 -m validation show` reads `case.json`, the
card and `results.json` directly, because the sheet generator didn't
exist yet.  This task's generator feeds `show`: one source for the
sheet's content, the docs page and the terminal.

## Agent notes

- **Step 1, the glossary** (`validation/GLOSSARY.md`): every term the
  task lists, plus bulk velocity, samples, stages; two pictures drawn
  by `validation/tools/plots.py`'s `glossary_pictures()` (Richardson
  with its GCI band, converging against oscillatory), made-up values,
  so they carry no results hash.  A full `plots` run redraws them.
- **Hover text:** Essens drops `<abbr>` and inline `<svg>` but keeps a
  Markdown link's title (`docs/integrations/essens.md`, 2026-12-02).
  So a term in a sheet is a link to its glossary entry with the short
  explanation as its title: hover text on the site and on GitHub.
- **Step 3's data:** `case.json` gains `question` (one sentence) and
  `conditions` (one line per place, plain words), in the schema; the
  14 cases have them.  Checked against `problem.json` and the drivers
  (the turbulent pipe's Re 19 000 to 10⁵; no case is V4 yet, so the
  glossary's V4 row says so).
- **Step 3, the sheet** (`validation/tools/sheet.py`, `python3 -m
  validation sheet <case> [--write]`): between `<!-- sheet:start -->`
  and `<!-- sheet:end -->` under each README's title.  `content(case)`
  is the one source: `case.json`, the driver's `recheck` (each gate's
  value and verdict), `figure.png`, the gallery's mesh picture
  (`img/<label>.png` beside its `_section`).  BibTeX keys in a
  reference read as "Štigler, Klas & Šperka (2014)" linked to the DOI.
  `show` takes the question, the conditions and the gate values from it.
  A bundle line only for a case with `problem.json` and a driver
  `reference` (Poiseuille, the bend).  Not yet: the dimensioned
  geometry sketch, and step 2's standard plots (the sheet shows each
  case's existing `figure.png` meanwhile).
- **Step 2, first plot: each gate against its band**
  (`validation/<case>/gates.svg`, `plots.gate_chart`): every gate whose
  limit is a number, as the share of its band the stored result uses,
  the band shaded, the value beside each point, a miss in red past the
  band, the verdict in the title; 11 cases (heated_rod, mms and
  square_bend have no numeric gate).  SVG, text as text (8–52 kB),
  the results' hash in its description (`svg_stale`, tested as the
  PNGs are).  The sheet shows it above `figure.png`.  Still to do: the
  convergence plot, done in the shared `plots.convergence` instead of a
  new picture: a converging quantity series (`values` or a stored
  `rich`) gets its finest level ± its GCI as an error bar, each stored
  GCI drawn once; with `exact` it also gets its extrapolated value's
  |error| as a star at half the finest h (Poiseuille's Δp 0.049 %, u_max
  0.009 %).  Error-norm series (mms, heated_rod) get no bar: a norm's
  GCI is about the size of the norm and says nothing.  Six figures
  changed (poiseuille, turbulent_pipe, square_bend, helical_pipe,
  stenosis_pulsatile, mms/img/slope.png's hash only).
- **Step 2, the time history** (`validation/turbulent_bend/history.svg`,
  `plots.history_chart`): K against time in flow-throughs for the gated
  time-accurate levels (k = 1, 2), the averaging window shaded, chunk
  ends ticked, the time mean dashed, the stop rule and time in the
  legend; the start-up transient clipped.  The tee's follow once 0186
  stores its histories.
- **Step 3, the dimensioned sketch** (`validation/<case>/img/sketch.svg`,
  `validation/tools/sketch.py`): drawn from the case's `assembly()`,
  each fitting's `path()` stations projected on the network's plane
  (the inlet across the page, or from above when the network is taller
  than wide), every layer's outline as its two walls, dimensioned with
  each straight's length, a bend's R and angle, a reducer's length and
  narrowest diameter, the section left of the inlet (a rectangle by its
  sides, its lengths in D_h = 4A/P).  11 cases, 5–12 kB; the hash of
  `mesh.py` in the description, tested for staleness.  Not drawn: mms
  (every fitting) and the helical pipe (a coil doesn't project on a
  plane; its README shows it).  The sheet shows it after the facts.
- **Step 4, refined: matplotlib, not a 3-D renderer.**  Every picture
  is a plane slice, a 2-D plot: `validation/tools/slices.py` reads the
  VTK PolyData OpenFOAM's `cuttingPlane` writes, keeps a zlib float32
  copy in `slices/<level>.vtp` when at most 2 MB (else deletes it), and
  draws |U|/U_b per cell polygon into `img/flow_<level>.png`.  No
  container or hexmesh dependency is needed; pyvista/ParaView stay
  unused.  Tests: `tests/test_validation_slices.py` (OpenFOAM's
  uncompressed UInt64 form, the round trip, the 2 MB rule).
- **Step 4, found: the tee's slice had no flow in it.**  `postProcess
  -dict` loads no field without `-fields`; `write_slice` now passes
  `-fields '(U p pMean)'` (docs/integrations/openfoam.md).  The 0.2 MB
  level-1 slice of 2026-11-29 was geometry only.
- **Step 4, the pictures (2026-12-03, the user: "run the cheap runs").**
  Each run went to scratch (`--work`, `--json` in the scratchpad,
  `--keep-work`), so the committed results were untouched; each
  reproduced its stored numbers; `slices.cut` sliced the kept case at
  its last time; the runs were deleted after.  2 cores each, beside the
  tee's 4.
  | case | level | plane | wall time | slice kept |
  |---|---|---|---|---|
  | stenosis | k2 | y = 0, the axis | 32 min | 343 kB |
  | turbulent_bend | fixed_k1, steady SST | z = 0, the bend's plane | minutes (its stored run: 111 s) | 184 kB |
  | square_bend | matched_k2 | y = 0, the symmetry plane | ≤ 20 min | 273 kB |
  | helical_pipe | re1800_n8 (reported, not gated) | y = 0 through the coil axis; one tube section drawn | ≤ 20 min | 71 kB |
  | junction_loss (the tee) | **done 2026-12-14 from fixed_div_a_q0.6_k1, steady (decision 0075); see Outcome.**  Before: k2 time-accurate (div_a q 0.6): stopped 2026-12-04 at 1.22 flow-throughs (84.5 h); its kept state deleted 2026-12-03 for disk space (the user), to be re-run from the start on better hardware | y = 0, the branch axes | — | waits for that run; cut with fields (`slices.cut`) from its last time |
  The bend's picture is a steady RANS run, not a gated time-accurate
  level; its caption says so.
- **A bug found on the way** (task 0200's `compare`, fixed in 6722742):
  recheck rows say "fail", and `compare` looked for "miss", so a
  failing series read pass.
- **Step 5, the scorecard** (in `validation/README.md`, between
  markers): every case and export check, its verdict, gates met, and its
  tightest gate as a bar of the share of the band used (`used()` reads
  "within X %", "within A of B", "≤ X", "≥ X", "≈ C (± T)"; other gates
  have no bar).  The tee's ξ_PG reads 3.5× its band.

- **Step 6, the newcomer check (2026-12-04, the user's OK):** a fresh
  agent session given only three sheets (Poiseuille, the turbulent bend,
  the tee), their pictures and the glossary, with no repository or web,
  answered "what does it test, did it pass, how sure are we?".
  - **Right on all three:** what each case tests and against what, the
    verdicts (accepted, in progress with 16 of 16 gates met, missed on
    ξ_PG), and the reference strengths.  It read the tee's miss as solid
    (converged, GCI 0.012) and Poiseuille as very sure.
  - **What it got wrong or couldn't tell, and the fixes:**
    - the verdict line read "in progress: in progress": now "not judged
      yet" (`sheet.py`);
    - the bend's K: it saw the 19 % change between the two levels only in
      the history plot, and read "K 0.262 (Ito 0.263)" as better than it
      is.  RESULTS.md says so, but the sheet didn't.  The tee's ξ_MGb
      passes at k = 3 while its extrapolated 0.468 lies outside the band:
      also in RESULTS.md, not on the sheet.  Fix: the sheet now shows
      `case.json`'s `notes` (the schema's "a caveat a reader needs before
      trusting the comparison") under the verdict, and the bend and the
      tee have notes saying these things;
    - steady or time-accurate: the bend's note says the gated levels are
      time-accurate runs to a steady plateau, and the flow picture a
      steady RANS run of level fixed_k1, not a gated level;
    - "0.6 in the run so far" (the tee's conditions): now "q = 0.6 in
      every stored level";
    - undefined words: the glossary gains *Realised flow* and *Precursor*,
      and *Bulk velocity* says it's written w_vol in the bend.
  - **Not fixed here; proposed below:** see *Outcome*'s follow-ups.
- **Step 7, the tests:** most were there from steps 1–5 (every sheet
  current and linking only what exists, the glossary's anchors, the
  scorecard, the gates chart, the sketch, every plot current and
  embedded, the slices).  Added to `tests/validation_suite/test_validation_sheet.py`:
  the schema holds `question` and `conditions` and refuses bad ones
  (too short, wrong type, no `where`, an unknown key), and every flow
  picture names a stored level of its case, is under 100 kB and is on
  the sheet (the four done: stenosis, the bend, the square bend, the
  helical pipe).

## Questions for design

## Outcome

Done 2026-12-14.  Steps 1–3 and 5–7 were done by 2026-12-04; step 4's
fifth picture, the tee's, came from level 1 (decision 0075, item 4).

- **The tee's flow picture (2026-12-14, the user's OK to run detached):**
  `fixed_div_a_q0.6_k1` (steady SST, Spalding wall function, 4 cores) run
  to scratch with `--keep-work`.
  - **Matches the stored level:** the same 54 848 cells and 8000 steps;
    ξ_PG 0.67036 and ξ_MGb 0.44830 agree with `results.json` to every
    stored digit; the precursor's f is 1.91 % above McKeon.  Wall time
    1431 s against the stored 1185 s, not a timing
    measurement: the machine wasn't kept quiet for it.
  - **The slice:** `slices.cut` on y = 0, the plane of both branch axes,
    with U and p at the last time (8000).  4617 cells, kept as
    `validation/junction_loss/slices/fixed_div_a_q0.6_k1.vtp` (163 kB).
  - **The picture:** `img/flow_fixed_div_a_q0.6_k1.png` (29 kB), |U|/U_b
    with U_b = 1 m/s (Re 10⁵, ν 10⁻⁶, D 0.1 m).  It is cropped to the
    junction, 2.5 D upstream to 4.5 D downstream and 3.5 D up the branch,
    because the whole tee is 50 D long and the junction would be a few
    pixels.  It shows the separation on the branch's upstream wall, the
    jet along its downstream wall, and the slowed run downstream.  The
    caption says it's a steady level-1 run, not a gated level.
  - The kept case (145 MB) was deleted after the cut.
  - The sheet shows it (regenerated), and the step's state table is
    now complete: the bend, the tee, the helical pipe, the square bend
    and the stenosis all have one.

- **Step 6 and 7's files:** `validation/tools/sheet.py` (`notes`, the
  in-progress wording); `validation/GLOSSARY.md`; the bend's and the
  tee's `case.json`; the 14 sheets regenerated (three changed: the bend,
  the tee, and the pulsatile stenosis, whose existing note now shows);
  `docs/gallery/VALIDATION.md`; `tests/validation_suite/test_validation_sheet.py`
  (2 tests); CHANGELOG.
- **Follow-ups, proposed (from the newcomer check):**
  - each sketch labels what its lengths are (upstream, downstream, a
    sampling plane) and where Δp is taken; the tee has no sketch;
  - cell counts per level on the sheet (now only in RESULTS.md);
  - the gate limits' internal references, "(decision 0063)",
    "(task 0049)", in plain words, and McKeon and Ito cited by key;
  - the tee's terms (ξ_PG, ξ_MGb, Div a, q, u + T) and the bend's K
    defined on the page or in the glossary;
  - the bend's peak-side gate passes at x/R −0.309 at 10.7 D, near the
    axis, and three planes give exactly −0.439: the newcomer read it as
    a weak gate.  A question for design, not a wording fix;
  - the measurement uncertainty of the V3 references on their sheets.

## Design note (2026-12-12): the tee's picture at level 1

Decision [0075](../decisions/0075-no-runs-beyond-this-machine-before-1-0.md), item 4: the tee's flow picture comes from a steady
fixed-wall level-1 run (0186's `fixed_div_a_q0.6_k1`; minutes), made as
step 4's other pictures were: to scratch, its numbers checked against the
stored ones, sliced, then deleted.  The caption says the level.  Don't
wait for level 2.
