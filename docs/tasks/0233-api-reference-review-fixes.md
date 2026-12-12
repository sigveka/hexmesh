# 0233 — The API reference after review: the figures' ports and views, dense list items, the unnamed names

- **Status:** ready
- **Decision:** [0072](../decisions/0072-api-reference-readable.md),
  [0070](../decisions/0070-docs-visual-first-reader-grouping.md)
- **Depends on:** task 0231 (done).

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  The design session reviewed task 0231 (2026-12-11).  The task meets
decision 0072, but the figures have one error and a few things that confuse
readers.  The task's own follow-ups 3–5 are taken here.

| # | Finding | Evidence |
|---|---|---|
| 1 | **The wye figure is mirrored.**  It says "seen from above", but `PLAN = (X, -Y)` puts `right` (−y) at the top of the screen, so it is seen from below | `Wye(angle=60, …)` at the start frame: the first outlet (`left`) at y = +0.3, the second (`right`) at y = −0.3.  From above, with the flow to the right of the screen, `left` is at the top; the figure draws `port1` at the bottom |
| 2 | **The figures' port names aren't the API's** | they show `port1`/`port2`; `Tee.port_names = ("run", "branch")`, `Wye.port_names = ("left", "right")`, the names the entries' *Returns* use |
| 3 | **A lone `*,` line in keyword-only signatures** reads as a stray mark (operator colour) | the `Tee` block, `docs/tasks/img/0231-tee-light.png` |
| 4 | **"Seen down the inlet" reads both ways** (looking downstream, or into the inlet, a mirror) | the drawings look downstream: `END = (-Y, Z)` puts `right` on the right |
| 5 | **The wye's roll drawing is cluttered** | overlapping outlines, the `roll=0` label crosses a dashed line, the arc doesn't show its direction |
| 6 | **Five index rows have no description** (`—`), **and some rows tell history** | `BoundaryType`, `export`, `load_study`, `status`, `Study`; "as it was before task 0094" (`AssemblyTypeError`, `SpecTypeError`) |
| 7 | **List items over 60 words aren't counted** | 0231's table: 29, 15 of them in `fittings.md` |
| 8 | **Writing into a missing folder fails obscurely** | `write_openfoam("foam/pipe.msh")`: a `FileNotFoundError` on a temporary roles file; `write`: gmsh's `Unable to open file` (0231, step 4) |
| 9 | **10 public names no section mentions** | `BoundaryType`, `BundleSpec`, `CrossSection`, `FillResult`, `FORMATTERS`, `jsonable`, `LayerSpec`, `MaterialGraph`, `PART_TYPES`, `port_type` |

**Where.**  `docs/gallery/api_figures.py` and `docs/gallery/img/api_*.png`;
`docs/api/*.md`; `API.md`; `tools/api_headings.py`;
`tests/project/test_docs_form.py`; the docstrings in item 6;
`hexmesh/assembly/` (the writers' entry points) and `hexmesh/errors.py`
(item 8).

**Do.**
1. **Wye view** (item 1): a true top view (`PLAN = (X, Y)` or the
   equivalent), so `left` is at the top.  Check each figure's view
   against the library the same way, by printing the outlets' positions.
   Record the check under *Agent notes*.
2. **Port names** (item 2): label the tee `run` and `branch` and the wye
   `left` and `right`, from `port_names`, not the default interface
   names.  Update the alt texts.
3. **Signatures** (item 3): write `*` on the opening line (`Tee(*,`) or
   otherwise so the block reads as code.  Keep `--check` and its test
   working.
4. **Views** (item 4): say "looking downstream" (or "looking down the
   flow") in the figures and alt texts, everywhere they say "seen down
   the inlet".
5. **Wye roll drawing** (item 5): one outline per state, the labels clear
   of lines, the arc with an arrowhead from `roll=0` to `roll=90`.
6. **Index rows** (item 6): give the five names a docstring first line
   (the index is generated from it).  Drop history wording from the
   first lines.  Record citations in first lines are task 0188's; leave
   them.
7. **List items** (item 7): the form test counts list items as it counts
   paragraphs (over 60 words fails; *Details* exempt as for paragraphs).
   Make the 29 into tables, shorter items or sub-lists.
8. **Missing folder** (item 8): `write` and `write_openfoam` into a
   folder that doesn't exist raise one coded `AssemblyError` naming the
   folder, before gmsh writes anything.  Add the code to `CODES` and a
   test for each.  This is code, so the push is a full run.
9. **Unmentioned names** (item 9): each gets a short entry (one line, its
   signature where it has one) on its page, or a row in a section's
   table.  The index then links to that anchor, not just the page.
10. **Screenshots** of the tee and wye entries, light and dark, as 0231
    did.
11. **The *Fittings* page opens with what each fitting is** (from task
    0235's sweep, C5, 2026-12-12).  Its *Overview* starts with the methods
    `ports`, `validate` and `cell_count`, which users don't call.  Open
    instead with a table of the fittings (name, what it is, a thumbnail
    from the gallery), and move the three methods to a short note at the
    end of the overview.

**Accept.**
- The wye's top view puts `left` at the top; each figure's view checked
  against the library.
- The figures use the API's port names and "looking downstream".
- No index row is `—`; no first line tells history.
- The form test counts list items; it passes on every page.
- `write`/`write_openfoam` into a missing folder: one coded
  `AssemblyError` naming it, tested.
- Every public name has an anchor of its own.
- `api_headings.py --check`, the docs tests and the site build pass;
  `docs/api-1.0.json` unchanged except for the new error code, if it's
  listed there.

**Out of scope.**  Old `API.md` anchors on the site: they land on GitHub;
the site needs Essens to keep `<a id>` (asked of the Essens session,
2026-12-11).  Record citations in docstrings (task 0188).

## Agent notes

## Questions for design

## Outcome
