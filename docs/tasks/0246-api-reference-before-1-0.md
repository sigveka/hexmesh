# 0246 — The API reference before 1.0: the Tee's parameters by use, "required" said, every parameter explained, summaries that say what a name is for

- **Status:** ready (before 1.0; after 0233)
- **Decision:** [0080](../decisions/0080-user-guide-before-1-0-promise-one-way-in.md)
  (third extension, 2026-12-14);
  [0072](../decisions/0072-api-reference-readable.md) (the entry shape;
  its item 2.9: *Background* is links)
- **Depends on:** [0233](0233-api-reference-review-fixes.md) (the same
  pages, done; on `main` once its fix 6d21a11 passes CI).
- **Blocks:** [0236](0236-releases-0-9-and-1-0.md) part B.

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  The design session's review of the API reference (2026-12-14,
decision 0080's third extension) found the entry shape of 0072 working:
figure, signature, example, parameters, limits, details.  It breaks
down where one class serves many uses (the Tee: 21 parameters, about
3 100 words), where a required parameter shows `None` as its default,
and where a parameter's meaning is "resolved by `add()`".  The index's
summaries carry task numbers and design words, and many *Background*
lines are plain text, not the links 0072 asks for.

**Where.**  Docstrings in `hexmesh/` (the public names'), `tools/api_headings.py`
(the index and the entries' generated parts), `API.md`, `docs/api/*.md`,
`tests/project/test_api_headings.py`, `tests/project/test_docs_form.py`.
**No signature changes:** `docs/api-1.0.json` must not change, apart
from docstring text if the inventory holds any (check, and say so).

**Do.**
1. **The Tee's parameters by use.**  Split its parameter table into
   groups with a short heading each: *every tee* (`run_length`,
   `branch_length`, `branch_radius`, `n_run`, `n_branch`, `n_turn`,
   `roll`, `toward`); *laterals and offsets* (`angle`, `offset`);
   *duct taps* (`branch`, `face`, `margin`, `dome`, `sheet`, `n_wall`);
   *on an H main* (`n_radial`, `radial_grading`); *the branch port's
   wall* (`branch_first_cell`, `branch_radial_grading`); *reserved*
   (`branch_shells`).  Adjust the grouping if the code says otherwise.
   Then look at `Reducer`, `Transition`, `Switch` and `PipeSpec`: group
   theirs too where an entry has parameters that serve different uses.
   If `test_api_headings.py` checks that a table lists every parameter,
   keep that check true across the groups.
2. **"Required" said.**  Where a parameter's default is `None` but the
   code requires it (`Tee`'s `branch_length`; `branch_radius` for a
   pipe branch; any other: search the entries for "required"), the
   *Default* column says *required* (with the condition, and "checked
   in `add()`" or where it is checked).  The signature block stays as
   the code declares it.
3. **Every parameter explained.**  `margin`, `dome`, `sheet`: what each
   shapes in the duct tap's layout, with its unit or range, in a
   sentence each (a figure if one exists in RESEARCH or the gallery;
   don't make a new one here).  `branch_shells`: what it is reserved
   for ("separate branch wall layers, not yet supported": check
   `limitations.md`), and that users pass nothing.  Then scan every
   entry for "resolved by `add()`" or similar with no meaning, and fix
   each.
4. **Summaries that say what a name is for.**  The index's *What it is*
   column (each docstring's first sentence):
   - no task or decision numbers, no "rule N" (move them below the
     first sentence or into *Background*);
   - rewrite the ones in design words or shorthand, at least
     `Assembly` ("Interface-first pipe network": say what you do with
     it), `Connection` ("Port ↔ port"), `Cut`, `CrossSection`,
     `HexmeshNotice`, `GmshUnavailable`, `InternalError`, `convert`;
   - constants and mappings (`CODES`: "mapping, 333 keys";
     `ELEMENT_TYPES`): a few words on what they map, from the
     generator or a docstring.
5. **No docstring markup in the index.**  ``` ``x`` ``` becomes `` `x` ``
   and `*arg*` becomes `` `arg` `` in the generated cells (in
   `api_headings.py`'s `summary`, not by editing every docstring).
6. **Background as links** (0072 item 2.9).  Every `**Background:**`
   line on the API pages names decisions, tasks and RESEARCH sections
   as links.  Plain text that isn't a link goes or becomes one.
   Process numbers elsewhere in an entry's prose (outside
   *Background*) move into it.
7. **The fitting author's note.**  `fittings.md`'s *For a fitting's
   author* table moves below the overview (end of the page, or under a
   *Details* heading); keep its anchor.
8. **Tests.**
   - `test_docs_form.py` (or `test_api_headings.py`): no `task 0` /
     `decision 0` in the index's summaries; no `**Background:**` line on
     the API pages with a number that isn't inside a link.
   - Plant one of each and see it fail, then restore.
9. CHANGELOG *Unreleased* (Docs): one line.

**Accept.**
- The Tee entry's parameters are in groups, with every parameter in
  exactly one; the other long entries grouped where they serve several
  uses.
- No required parameter shows only `None` as its documented default.
- No parameter's meaning is "resolved by `add()`" alone.
- The index has no process numbers and no RST markup; `Assembly`'s
  summary says what you do with it.
- Every *Background* line's numbers are links.
- `docs/api-1.0.json` unchanged in names, arguments and defaults.
- The docs tests and the fast suite pass; the site builds.

## Agent notes

## Questions for design

## Outcome
