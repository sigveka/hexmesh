# 0236 — Releases 0.9.0 and 1.0.0: the exit criteria checked, the last removal, the tags

- **Status:** ready (part A now; part B after the tasks under *Depends on*)
- **Decision:** [0042](../decisions/0042-road-to-1-0.md) (the exit
  criteria and its notes), [0068](../decisions/0068-write-openfoam-case-out-of-1-0.md)
  (the removal), [0074](../decisions/0074-vattenfall-les-not-a-1-0-criterion.md),
  [0075](../decisions/0075-no-runs-beyond-this-machine-before-1-0.md),
  [0076](../decisions/0076-kth-duct-not-a-1-0-criterion.md)
- **Depends on:** part A: none.  Part B: [0079](0079-validation-taylor-bubble.md),
  [0188](0188-hints-from-validation.md), [0189](0189-export-check-nek.md),
  [0199](0199-case-sheets-plots-glossary.md),
  [0200](0200-validation-bundles-compare.md),
  [0232](0232-essens-toc-marking.md), [0233](0233-api-reference-review-fixes.md),
  [0235](0235-documentation-sweep-before-1-0.md), and part A.
- **Blocks:** 1.0.

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  No task cut the releases.  `docs/RELEASING.md` puts the
promised removal (`write_openfoam_case`, task 0220 step 4) in "the last
release before 1.0", so there are two: 0.9.0 with the removal, then
1.0.0.  Design checked decision 0042's criteria on 2026-12-13, at
`main` = a0c7336:

| 0042 criterion | Met by | State |
|---|---|---|
| 1. DESIGN §9 empty; `io.readers` removed | §9 shows *(none)*; 0150 removed the path | met |
| 2. Equal tees and laterals, angled tees from PCF (0103), insulated wyes, crosses rejected | the 0.6 and 0.7 milestones; 0103 done | met |
| 3. Per-arc counts on `CircleShape` | 0147 | met |
| 4. Every fitting family validated: Štigler tee (0162), the bend (0050), 0104, 0109, the helical pipe (0075) | all done; 0162 reported as `missed` | met |
| 5. The surface reviewed and frozen | `docs/api-1.0.json`, `test_api_inventory.py` | met: see step A2 |
| 6. Wheels and sdist on each GitHub release | 0149 | met (A4 checks again) |
| 7. Hints (0111) | 0111 done | met |
| Note 2026-11-18: export checks | 0189 (Nek) | **open** |
| Note 2026-11-21 and 0075: the ladder, the hints | 0188 | **open** |
| Note 2026-11-28 and 0076: new cases 0079, 0120 | 0120 done; 0079 | **open** |
| Note 2026-11-28: the docs site live | 0137, 0172 | met |
| Note 2026-11-28: 0198, 0199, 0200 | 0198 done; 0199, 0200 | **open** |
| Note 2026-11-29: the CLI rework (0203, 0204) | both done | met |
| Note 2026-11-29: maintainability (0209–0213) | all done | met |
| 0068: `write_openfoam_case` removed | 0220 step 4 | **open**: part A |

Out of 1.0 by decision: 0180 (0076), 0186's level 2, 0187, 0168 (0075),
0202 (0074).

The surface changed after v0.8.0 in seven commits to
`docs/api-1.0.json`, each from a decision: 0061 (0204's CLI), 0062
(0211's types), 0064 (0214), 0068 (0220's deprecation), 0069 (0221,
0222).  Between 0.9.0 and 1.0.0 it changes by fixes only (0042's note
of 2026-11-16).

**Where.**  `docs/RELEASING.md` (follow it; it has the commands),
`pyproject.toml` (the version), `CHANGELOG.md`,
`hexmesh/io/writers/openfoam.py`, `hexmesh/io/__init__.py`,
`hexmesh/io/writers/__init__.py`, `tests/io_formats/test_openfoam_output.py`,
`docs/api-1.0.json`.

**Do.**

*Part A: 0.9.0, now.*
1. **The removal** (task 0220 step 4), as `RELEASING.md`'s *Before 1.0*
   checklist lists it.  Tick its box, regenerate `docs/api-1.0.json`
   (`python3 tools/api_inventory.py`), and mark 0220 done.
2. **The surface since v0.8.0.**  Diff `docs/api-1.0.json` against the
   tag (`git diff v0.8.0 -- docs/api-1.0.json`).  Every change must trace
   to one of the decisions above or be a fix with a CHANGELOG line.  List
   anything that doesn't under *Questions for design* and stop.
3. **The CHANGELOG** per `RELEASING.md` §3: *Unreleased* becomes 0.9.0,
   with a five-line summary on top.  Mark every breaking entry since
   v0.8.0 (the removal at least), found the way §3 says, with the tag
   checked out in a worktree.
4. **Release 0.9.0** per `RELEASING.md` §1–7: the version, the quick
   validation checks, the gallery, CI green on `main`, the tag and the
   GitHub release with the wheel and sdist, and the install line after.
   **The tag and the release need the user's OK.**

*Part B: 1.0.0, after the tasks under Depends on.*
5. **Check the table above again:** each open row is met, or a decision
   takes it out.  Record the check under *Outcome* with the commit.
6. **The surface since 0.9.0:** fixes only, each with a CHANGELOG line
   (`git diff v0.9.0 -- docs/api-1.0.json`).  Anything else goes to
   *Questions for design*.
7. **The 1.0 wording.**  Find text that says "before 1.0", "0.8" or
   "release candidate" on the reader pages (README, the guide, the
   validation pages, `docs/WHY.md`, the badges) and set it to 1.0.  The
   records (decisions, tasks) keep their history.
8. **Release 1.0.0** as in step 4, with the user's OK for the tag.
9. **After the tag:** the README's install line and the site show 1.0.0;
   open a `## Unreleased` for 1.x.

**Accept.**
- Part A: `grep -rn write_openfoam_case hexmesh tests` finds nothing;
  `test_api_inventory.py` passes; v0.9.0 is a GitHub release with a
  wheel and sdist that install by URL.
- Part B: every row of the table is met or out by a decision; v1.0.0 is
  a GitHub release on a commit `main` carries, CI's gate green, its
  wheel installs by URL, and the site shows 1.0.0.

**Out of scope.**  PyPI and conda-forge (0042 criterion 6: not for
1.0).  The 1.x tasks named above.

## Agent notes

## Questions for design

## Outcome
