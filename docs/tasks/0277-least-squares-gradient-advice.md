# 0277 — Advise the least-squares gradient on junction-heavy meshes

- **Status:** done (2026-12-26; CI run 52008757404 green at c58c1bb, promoted)
- **Decision:** [0089](../decisions/0089-checkmesh-skewness-and-gradients.md)
  (point 4)
- **Depends on:** none.
- **Blocks:** 0236 part B.

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  On skewed cells, OpenFOAM's Gauss gradient loses its order
of accuracy and the least-squares gradient keeps it (Syrakos et al.,
RESEARCH §7.21).  Hexmesh's own manufactured solutions show the same
(§7.14):
- the miter: order 1.14 with Gauss, 1.67 with least squares (straight
  pipe: 1.83);
- the tee: 1.06 → 1.30 with shells, 1.07 → 1.51 without.

Every validation case uses `Gauss linear`, and nothing tells a user
that junction cells favour another scheme.

**Where.**  `docs/guide/what-to-watch.md` (a new entry), the
`first-simulation` page if its case shows `gradSchemes` (say whether it
does), `CHANGELOG.md`.  No code change; the validation cases keep their
schemes (decision 0089 point 4).

**Do.**
1. **Check the numbers** in `validation/mms/RESULTS.md`: which scheme
   line the least-squares runs used (`leastSquares`, or
   `pointCellsLeastSquares`), and that the orders above are the ones
   recorded.  Quote them from that file, not from this task.
2. **The entry**, in *What to watch*'s form (You see / Why / What to
   do):
   - you see: lower order or noisier fields at tees, miters and wyes
     than in the straights;
   - why: Gauss gradients aren't consistent on skewed cells (Syrakos et
     al., with the reference); hexmesh's numbers from step 1;
   - what to do: `gradSchemes { default leastSquares; }` (or the scheme
     step 1 found), and when not to (if the results file shows a case
     where it hurt, say so);
   - next to it, a pointer to the existing entry on sloped walls (that
     error is the wall gradient's, and least squares doesn't remove
     it).
3. **The first simulation page:** if it writes `gradSchemes`, add one
   sentence pointing to the entry; don't change its case.

**Accept.**
- The entry, with numbers that match `validation/mms/RESULTS.md`.
- The docs-form and link tests pass.

**Out of scope.**  Changing any validation case's schemes; adding
`fvSchemes` writing to `hexmesh.study.openfoam`.

## Agent notes

- **The scheme (step 1):** the least-squares runs used
  `pointCellsLeastSquares` (`validation/mms/RESULTS.md`, *The design
  answers' checks*, the `<case>_lsq` series).  The entry recommends that
  scheme, and says `leastSquares` wasn't measured.
- **The numbers (step 1):** the file swaps the task's tee lines.  With
  shells, 1.07 → 1.51; without, 1.06 → 1.30.  The entry quotes the file.
  Also from it: straight 1.60 → 1.83, transition 0.97 → 1.24, reducer
  0.95 → 0.97.
- **When not to:** no case got worse with it.  The reducer gains nothing
  (its error is the wall gradient's, by the file's own boundary
  non-orthogonality table), so the entry says what least squares won't
  fix, beside the sloped-wall entry.  The wyes weren't run with it: their
  split region doesn't refine (`WYE_N_SPLIT_MAX`), so the entry points
  to that entry instead.
- **The first simulation page** writes `gradSchemes { default Gauss
  linear; }` in its elbow case.  One sentence after its `fvSchemes`
  heading points to the entry; the case is unchanged.
- **Measured with `laplacianFoam`**, a diffusion problem: the entry says
  so.

## Questions for design

None.

## Outcome

- **Files:** `docs/guide/what-to-watch.md` (the entry *Junction cells
  want a least-squares gradient*, beside the sloped-wall entry, and a
  row in the page's table), `docs/guide/first-simulation.md` (one
  sentence), `CHANGELOG.md`.  No code; the validation cases keep their
  schemes.
- **The numbers** match `validation/mms/RESULTS.md`'s *Check 3* table.
- **Tests:** docs form 97 passed; the before-push link check passes.
- **Surprise:** the task had the tee's two lines swapped.

