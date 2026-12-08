# 0197 — Volunteer cards for the two stenosis cases: the level each study lacks

- **Status:** done
- **Decision:** [0044](../decisions/0044-volunteer-runs.md) (volunteer
  runs); [0055](../decisions/0055-cards-for-every-case-ci-without-openfoam.md)
  (the card format)
- **Case:** `validation/stenosis/` (steady, V2) and
  `validation/stenosis_pulsatile/` (pulsatile, V2)
- **Depends on:** 0190 (the resumable chunks and the `mapFields` start,
  built for the bend); 0196 (`of.num`).
- **Blocks:** none.  Not a 1.0 criterion: both cases are accepted
  already.  The cards would strengthen their convergence claims.

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  The user (2026-11-27): "Write the volunteer cards we need for
validation".  The rule (2026-11-18): every case that can use more
hardware is a volunteer case.  The design session went through the
cases without cards (2026-11-27):
- **The stenosis, steady:** k2–k4 (122 688, 414 072, 981 504 cells) are
  **oscillatory** for u_peak and both reattachment lengths, so there's
  no order and no GCI (`RESULTS.md`).  A k5 level, and k6 if it can be
  run, tests whether the series turns monotone.  k4 took 17 705 s here
  on 4 cores.
- **The stenosis, pulsatile:** k1–k3 give an observed order of 1.05
  against the schemes' 2, and *"the coarse level is outside the
  asymptotic range"* (`RESULTS.md`).  A k4 level gives three levels,
  k2–k4, that may all lie inside it.  k3 took 6.8 h per period on 4
  cores, and 3 periods from rest.
- **No card needed:** the square bend (converged: order 3.8–5.3, GCI
  ≤ 0.08 %); the turbulent pipe, the rectangular duct and the V1 cases
  (cheap, and within their gates).

The other cards are covered elsewhere:
- the tee: 0168, after 0186;
- the bend: done in 0190.  0169 is superseded by it;
- the Taylor bubble (0079), the Vattenfall T-junction (0120) and the KTH
  duct (0180): each task writes its own card.

**Do.**
0. **First, here: the steady stenosis's k2–k4 on v2406** (the user,
   2026-11-27), so the volunteer levels extend a series made on the
   same version.
   - **Cost:** 760 s, 5 647 s and 17 705 s on 4 cores on v1912, about
     6.7 h in all.  Check `pgrep -af pytest` and free memory first, and
     don't time it while another session's heavy run is on.
   - **Stored:** with `wall_s` and `cores` (0185) and the environment
     (0184).  The v1912 levels are replaced, not kept beside them.
     `RESULTS.md` keeps a short table of the v1912 values for comparison.
   - **Report:** each quantity, v1912 against v2406.  Is the series still
     oscillatory?  Do the gates still pass (u_peak, both reattachment
     lengths)?  A gate that changes verdict goes under *Questions for
     design*, and the card waits.
   - **The run directories:** deleted after collecting.
   - **Not in scope:** the other v1912 cases (Poiseuille, heated rod,
     layered conduction).  They are cheap and converged.  Moving them is
     a separate question.
1. **Hooks** for both drivers: `check_level`, `prepare`, `run`,
   `collect`, `recompute`, as in the bend's (`validation/turbulent_bend/run.py`).
   `main()` and the stored levels stay unchanged.
2. **The steady stenosis:**
   - **levels offered:** `k5` (about 1.9 M cells, estimated from k4 by
     (5/4)³) and `k6` (about 3.3 M) if its memory stays under the
     card's stated limit;
   - **start:** from rest, or by `mapFields` from k4's stored state if it
     can be recreated cheaply.  Say which;
   - **the version (the user, 2026-11-27: "We should rerun the lower
     levels locally now"):** the stored levels are **v1912**.  The card
     runs on **v2406**, so step 0 reruns the lower levels here first;
   - **the result:** whether k3–k5 (and k4–k6) are monotone, and if so
     the order, the extrapolation and the GCI, by the same method as
     the stored ones.
3. **The pulsatile stenosis:**
   - **level offered:** `k4` (981 504 cells, the same mesh as the steady
     k4);
   - **resumable** per period, as the bend's transient is per chunk.
     It starts from k3's periodic state by `mapFields`, which saves the
     two warm-up periods if 0190's start carries over, and runs to the
     case's periodic test;
   - **cost:** estimated from k3 (cells × 2.37, steps per period about
     × 1.3): about 20 h a period on 4 cores here.  Measure a fraction of
     a period here, as 0190 did, and state the card's requirements as a
     range;
   - **the result:** the order over k2–k4, against k1–k3's 1.05.
4. **Requirements on both cards:** measured, or estimated with the
   method (decision 0044), plus peak memory and disk.  Delete the run
   directories after measuring (disk is limited).
5. **The docs:** the two cards in `VOLUNTEERS.md` (regenerated), and each
   case's README says which level is offered and why.
6. **Tests** (no OpenFOAM): each card's levels pass `check_level`.
   `prepare` with `mesh_only` writes the expected cell count.  The
   resume tests follow 0196's (a stand-in solver).
7. **Tags:** `volunteer-stenosis-1`, on a `main` commit, with the user's
   OK.  Each card names its tag.

**Accept.**
- Both cards in `VOLUNTEERS.md`, with measured or stated requirements.
- The tests pass.
- The tag pushed with the user's OK.
- The v1912 question answered or asked.

## Agent notes

- **Step 0 done (2026-11-27):** k2-k4 rerun here on v2406
  (`opencfd/openfoam-default:2406`, Docker), 4 processes, from rest,
  hexmesh c5790d9; `--json` to a scratch file, then it replaced
  `validation/stenosis/results.json` (same `extra`; the levels now carry
  `wall_s` 769, 6235 and 17 685 s, `cores` 4, the environment, and no
  `source` caveat: the v1912 values had been reposted from fields).
  Nothing else was running; 6.9 h in all.
- **v1912 against v2406:** k2 and k4 bit-identical in every stored
  quantity; k3 from the 9th-10th significant digit (u_peak
  4.723710492759 → …493112; τ_w reattachment 11.405468790 → …819; the
  probe's 11.019001647 → …702; mass balance 2.0e-11 → 1.3e-11).  Time
  steps and "steady from t" the same; solver time 760/5647/17 705 s →
  684/5924/17 042 s.  Checked that the old levels ran on a native v1912
  and the new on v2406 (their `environment`).
- **The series** converges oscillatorily as before (u_peak 4.7038,
  4.7237, 4.7168; τ_w reattachment 11.123, 11.405, 11.402).  **The
  gates' verdicts are unchanged**: no question for design.
- **Follow-on edits:** `RESULTS.md` (the run note, the Levels table's
  solver times, a "v1912 and v2406" table in place of the k2-only
  cross-check), figure regenerated (`validation.tools.plots`);
  `case.json`'s toolchain v2406/docker and the driver's default runner
  `of.V2406`, like the other v2406 cases; README.  The run directories
  were deleted by the driver as each level was stored.
- **Hooks (step 1), both drivers:** `check_level`, `recompute`,
  `solve_s` and a `recheck` over the three finest stored levels
  (`series_levels`), so a contributed k5 moves the gates to k3–k5 and a
  pulsatile k4 to k2–k4.  `recompute` reproduces the stored k2–k4 (and
  the pulsatile levels) exactly.  The steady march now keeps
  `chunks.json`, and the pulsatile run `periods.json`: a stopped run
  resumes after its last chunk or period.  Volunteer levels download
  the DNS files they're compared with.
- **The steady start is from rest** (step 2 asked which): no k4 state
  is stored to map from, and remaking one costs 4.9 h, about a quarter
  of k5's run.
- **Measured here (desktop, 4 processes, v2406 in Docker, 2026-12-07):**
  | | k5 | k6 |
  |---|--:|--:|
  | cells | 1 917 000 | 3 312 576 |
  | mesh, setup | 681 s, 158 s | 1 176 s, 283 s |
  | max non-orthogonality, skewness | 41.4°, 0.52 | 42.2°, 0.52 |
  | peak memory meshing, solving | 1.81 GB, 2.43 GB | 3.03 GB, 4.13 GB |
  | dir after setup, with one state | 0.67 GB, 0.90 GB | 1.19 GB, 1.58 GB |
  | s/step (short solves) | 4.04 (261 steps), 4.72 (49) | 9.4–9.9 (45) |
  - **Steps to t = 20:** k3 8 891, k4 11 972 (× 1.35, about 4/3), so
    about 15 000 for k5 and 18 000 for k6; the cards say ~20 h and
    ~50 h.  k6 is offered: its card states 4.1 GB, which an ordinary
    8 GB desktop has (the other cards' levels state up to 3.6 GB).
- **The tag is `volunteer-4`, not `volunteer-stenosis-1`** (step 7):
  task 0206, after this task was written, made one tag for every open
  level (`test_the_page_teaches_only_the_validation_command`).  The
  stenosis levels need code `volunteer-3` lacks, so all four cards move
  to `volunteer-4`, `volunteer-3` joins `OLD_TAGS`, and `TAG_READY` is
  False until the tag exists (the page says to clone `main` meanwhile).
- **The pulsatile start maps from k2, not k3** (step 3 said k3): the
  run makes its own source, so it costs the source's run.  k2 reached
  periodic in 3 periods in 2.7 h here (11 949 steps, change 4.8e-5);
  k3 took 6.8 h a period, so about 20 h.  Both map onto k4 the same
  way; k2 saves 17 h.  `MAP_FROM = {"k4": "k2"}`.
- **The mapped start, checked in OpenFOAM** (v2406, Docker, 4
  processes, 2026-12-07; the real stages, stopped after k4's first
  phase): k2 from rest to periodic in `source/`, `mapFields
  -consistent` onto k4 at k2's last time (t = 48.98; the log ends with
  `End`), the inlet's boundary block restored, and k4 from there to the
  next period's start (t = 50.27, `start.json`) and its first phase
  (t = 51.13): 1 136 steps in 15 425 s, 13.6 s a step, settling to 11.5
  s.  The source directory was deleted after mapping.
- **k4's cost:** k2 took 3 983 steps a period, k3 6 120, so k4 about
  8 000: 25–30 h a period.  The periodic test compares two periods, so
  at least two after mapping: 54–63 h with the source; a third adds
  25–30 h.  The task's estimate was about 20 h a period, three from
  rest.  Peak memory 1.53 GB (1.0 GB meshing); disk 0.70 GB with two
  saved times, 0.21 GB each, and a period keeps its 12 phases until it
  ends, so about 3.2 GB at most (stated as an estimate).
- **No `reproduce` on the pulsatile card:** a full level keeps the
  throat peak inside `comparison`, not as a top-level value, so
  `check` couldn't compare a second contribution with a stored k4.  The
  field is optional (`c.get`).
- **`list --open`'s cheapest level** is now the steady k5 (~20 h);
  `test_list_open_is_cheapest_first_with_the_command` says so.

## Questions for design

## Outcome

Done 2026-12-08.  The tag `volunteer-4` is on 7912bbb (`main`, CI's
full run 48004866254 green), pushed with the user's OK; then
`TAG_READY = True` and `VOLUNTEERS.md` regenerated.  The bend card's
note no longer says a `volunteer-bend-2` run directory resumes on the
tag: the bend driver was restructured since (task 0213) and nothing
tests that; it says to finish such a run on its own tag, whose
contribution `check` accepts.

- **Files:** `validation/stenosis/{mesh,run,openfoam}.py` (k5, k6; the
  hooks; the steady march resumes from `chunks.json`),
  `validation/stenosis_pulsatile/{run,openfoam,quantities}.py` (the
  hooks; `map_start`; the run resumes from `periods.json`; k4 maps from
  k2), `validation/stenosis/volunteer.json` and
  `validation/stenosis_pulsatile/volunteer.json` (new), the other three
  cards moved to `volunteer-4`, `validation/volunteer.py` (`OLD_TAGS`,
  `TAG_READY = False`), `VOLUNTEERS.md` (regenerated), both case
  READMEs, the README's volunteer line, `img/sketch.svg` (regenerated:
  `mesh.py` changed); tests: `tests/validation_suite/test_stenosis_volunteer.py`
  (new, 12), `test_volunteer.py` and `test_validation_cli.py` (the tag,
  the cheapest open level).
- **The cards:**
  | case | level | cells | wall time at 4 cores | memory | disk |
  |---|---|--:|--:|--:|--:|
  | stenosis | k5 | 1 917 000 | ~20 h | 2.4 GB | ~1.2 GB |
  | stenosis | k6 | 3 312 576 | ~50 h | 4.1 GB | ~2 GB |
  | stenosis_pulsatile | k4 | 981 504 | ~60 h | 1.5 GB | ~3.2 GB |
- **Tests:** tests/validation_suite and the page tests 749 passed, 20
  skipped.
- **The v1912 question:** answered in step 0 (no gate changed).
- **Tag:** `volunteer-4` on 7912bbb, 2026-12-08.
